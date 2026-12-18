from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal, Protocol

from pydantic import BaseModel, Field

from research_framework.experiment_logger import ExperimentLogger, sha256_text
from research_framework.experiments.task_dataset import BenchmarkTask, load_dataset
from research_framework.models import CodeGenerationOutput
from research_framework.ollama_client import OllamaClient
from research_framework.phase2 import run_phase2
from research_framework.experiments.generic_verifier import GenericVerifier
from research_framework.phase4 import (
    build_decision_input,
    evaluate_decision,
)
from research_framework.reliability_integration import process_experiment_log
from research_framework.traceability import EvidenceGraph


class BaselineConfiguration(BaseModel):
    """One reproducible baseline execution configuration."""

    baseline_id: Literal["B1", "B2", "B3", "B4", "B5"]
    task_id: str = Field(min_length=1)
    run_number: int = Field(ge=1)
    model: str | None = None
    prompt_version: str = Field(min_length=1)


@dataclass
class BaselineRunResult:
    """Result of one baseline adapter execution."""

    baseline_id: str
    task_id: str
    run_number: int
    status: Literal["success", "failed"]
    task_dir: Path
    source_hashes: dict[str, str]
    error: str | None = None
    decision: dict[str, object] | None = None


class BaselineAdapter(Protocol):
    """Common baseline execution contract."""

    def run(
        self,
        task: BenchmarkTask,
        output_dir: Path,
        *,
        run_number: int,
        model: str | None,
        experiment_id: str | None = None,
        verify: bool = True,
    ) -> BaselineRunResult:
        ...


def task_prompt(task: BenchmarkTask) -> str:
    """Build the common task specification used by B1 and B5."""

    acceptance_tests = []
    for test in task.acceptance_tests:
        item = test.model_dump(mode="json")
        item.pop("expected_output", None)
        item.pop("expected_error", None)
        acceptance_tests.append(item)

    return (
        "Implement the following benchmark task.\n"
        f"TASK_ID: {task.task_id}\n"
        f"TITLE: {task.title}\n"
        f"DESCRIPTION: {task.description}\n"
        "PUBLIC_INTERFACE:\n"
        + json.dumps(
            [item.model_dump(mode="json") for item in task.public_interface],
            indent=2,
        )
        + "\nFUNCTIONAL_REQUIREMENTS:\n"
        + json.dumps(
            [
                item.model_dump(mode="json")
                for item in task.functional_requirements
            ],
            indent=2,
        )
        + "\nNON_FUNCTIONAL_REQUIREMENTS:\n"
        + json.dumps(
            [
                item.model_dump(mode="json")
                for item in task.non_functional_requirements
            ],
            indent=2,
        )
        + "\nEDGE_CASES:\n"
        + json.dumps(
            [item.model_dump(mode="json") for item in task.edge_cases],
            indent=2,
        )
        + "\nINDEPENDENT_ACCEPTANCE_TESTS:\n"
        + json.dumps(acceptance_tests, indent=2)
        + "\nERROR_HANDLING:\n"
        + json.dumps(
            [
                item.model_dump(mode="json")
                for item in task.error_handling
            ],
            indent=2,
        )
        + "\nADAPTER_CONTRACT:\n"
        + json.dumps(
            task.adapter.model_dump(mode="json")
            if task.adapter is not None
            else None,
            indent=2,
        )
        + "\nENTRY_POINT_FILE:\n"
        + (
            task.adapter.entry_point
            if task.adapter is not None
            else "UNSPECIFIED"
        )
        + "\nREQUIRED_MODULE_LEVEL_CALLABLES:\n"
        + json.dumps(
            [
                {
                    "name": item.name,
                    "signature": item.signature,
                }
                for item in task.public_interface
            ],
            indent=2,
        )
    )


def _clean_code(content: str) -> str:
    text = content.strip()
    match = re.fullmatch(
        r"```(?:python)?\s*\n?(.*?)\n?```",
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )
    return (match.group(1).strip() if match else text) + "\n"


def _source_hashes(task_dir: Path) -> dict[str, str]:
    generated = task_dir / "generated"
    if not generated.exists():
        return {}
    return {
        str(path.relative_to(generated)): hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        for path in sorted(generated.rglob("*"))
        if path.is_file()
    }


def _write_code_generation(
    task_dir: Path,
    code: CodeGenerationOutput,
) -> dict[str, str]:
    task_dir.mkdir(parents=True, exist_ok=True)
    (task_dir / "code_generation.json").write_text(
        code.model_dump_json(indent=2),
        encoding="utf-8",
    )

    generated_root = task_dir / "generated"
    for file in code.files:
        relative = Path(file.path)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"Unsafe generated file path rejected: {file.path}")
        destination = generated_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(_clean_code(file.content), encoding="utf-8")

    return _source_hashes(task_dir)


class B1DirectAdapter:
    """Single LLM direct-generation baseline."""

    prompt_version = "phase5-b1-v1"
    system_prompt = """You are a Python software engineer. Implement the complete
benchmark task from the supplied specification. Return only structured source
files. The entry-point filename, callable names and signatures are mandatory.
Create the exact entry-point file at the generated source root. Every required
public callable must be a module-level function in that entry point. Do not
implement required callables only as class methods. Do not replace the entry
point with a wrapper or CLI placeholder. Use helper modules only when the
entry point imports or re-exports required functions. Do not invent an
alternate entry point."""

    def __init__(
        self,
        client: OllamaClient | None = None,
        verifier: GenericVerifier | None = None,
        use_docker: bool = True,
    ) -> None:
        self.client = client
        self.verifier = verifier
        self.use_docker = use_docker

    def run(
        self,
        task: BenchmarkTask,
        output_dir: Path,
        *,
        run_number: int,
        model: str | None,
        experiment_id: str | None = None,
        verify: bool = True,
    ) -> BaselineRunResult:
        task_dir = output_dir / task.task_id
        experiment_id = (
            experiment_id
            or f"{task.task_id}-B1-RUN-{run_number}"
        )
        logger = ExperimentLogger(
            task_dir / "experiment.jsonl",
            experiment_id,
        )
        prompt = task_prompt(task)
        task_dir.mkdir(parents=True, exist_ok=True)

        try:
            client = self.client or OllamaClient(model=model)
            logger.log(
                "experiment_started",
                {
                    "baseline_id": "B1",
                    "task_id": task.task_id,
                    "run_number": run_number,
                    "provider": "ollama_local",
                    "model": client.model,
                    "prompt_version": self.prompt_version,
                    "task_spec_sha256": sha256_text(
                        task.model_dump_json()
                    ),
                    "prompt_sha256": sha256_text(
                        self.system_prompt + "\n" + prompt
                    ),
                    "temperature": client.temperature,
                    "system_prompt": self.system_prompt,
                    "task_prompt": prompt,
                    **client.environment_metadata(),
                },
            )
            result = client.generate(
                self.system_prompt,
                prompt,
                CodeGenerationOutput,
            )
            code = result.parsed
            if not isinstance(code, CodeGenerationOutput):
                raise TypeError("B1 generator returned an invalid schema")

            source_hashes = _write_code_generation(task_dir, code)
            if verify:
                verifier = self.verifier or GenericVerifier(
                    use_docker=self.use_docker
                )
                verifier.verify(
                    task,
                    task_dir / "generated",
                    baseline_id="B1",
                    experiment_id=experiment_id,
                    run_id=f"RUN-{run_number}",
                    output_path=task_dir / "verification.json",
                )
            logger.log(
                "agent_completed",
                {
                    "task_id": task.task_id,
                    "baseline_id": "B1",
                    "agent_name": "single_llm_generator",
                    "prompt_version": self.prompt_version,
                    "schema_version": "1.0",
                    "schema_name": "CodeGenerationOutput",
                    "provider": "ollama_local",
                    "model": result.model,
                    "prompt_sha256": sha256_text(
                        self.system_prompt + "\n" + prompt
                    ),
                    "prompt_eval_count": result.prompt_eval_count,
                    "eval_count": result.eval_count,
                    "latency_seconds": round(
                        result.duration_seconds,
                        4,
                    ),
                    "structured_output_valid": True,
                    "raw_response": result.raw_response,
                    "source_hashes": source_hashes,
                },
            )
            return BaselineRunResult(
                baseline_id="B1",
                task_id=task.task_id,
                run_number=run_number,
                status="success",
                task_dir=task_dir,
                source_hashes=source_hashes,
            )
        except Exception as exc:
            logger.log(
                "generation_failed",
                {
                    "baseline_id": "B1",
                    "task_id": task.task_id,
                    "run_number": run_number,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                },
            )
            return BaselineRunResult(
                baseline_id="B1",
                task_id=task.task_id,
                run_number=run_number,
                status="failed",
                task_dir=task_dir,
                source_hashes={},
                error=f"{type(exc).__name__}: {exc}",
            )


class B2SelfCorrectionAdapter:
    """Single-LLM generation with a bounded independent-verification repair loop."""

    prompt_version = "phase5-b2-v1"

    def __init__(
        self,
        client: OllamaClient | None = None,
        verifier: GenericVerifier | None = None,
        use_docker: bool = True,
        max_repairs: int = 2,
    ) -> None:
        self.client = client
        self.verifier = verifier
        self.use_docker = use_docker
        self.max_repairs = max_repairs

    def run(
        self,
        task: BenchmarkTask,
        output_dir: Path,
        *,
        run_number: int,
        model: str | None,
        experiment_id: str | None = None,
        verify: bool = True,
    ) -> BaselineRunResult:
        task_dir = output_dir / task.task_id
        experiment_id = experiment_id or f"{task.task_id}-B2-RUN-{run_number}"
        logger = ExperimentLogger(task_dir / "experiment.jsonl", experiment_id)
        prompt = task_prompt(task)
        task_dir.mkdir(parents=True, exist_ok=True)
        client = self.client or OllamaClient(model=model)
        verifier = self.verifier or GenericVerifier(use_docker=self.use_docker)
        versions_dir = task_dir / "intermediate_sources"
        versions_dir.mkdir(parents=True, exist_ok=True)

        try:
            logger.log(
                "experiment_started",
                {
                    "baseline_id": "B2",
                    "task_id": task.task_id,
                    "run_number": run_number,
                    "provider": "ollama_local",
                    "model": client.model,
                    "prompt_version": self.prompt_version,
                    "temperature": client.temperature,
                    "system_prompt": B1DirectAdapter.system_prompt,
                    "task_prompt": prompt,
                    **client.environment_metadata(),
                },
            )
            current_prompt = prompt
            for attempt in range(self.max_repairs + 1):
                result = client.generate(
                    B1DirectAdapter.system_prompt,
                    current_prompt,
                    CodeGenerationOutput,
                )
                code = result.parsed
                version_dir = versions_dir / f"version-{attempt + 1}"
                version_dir.mkdir(parents=True, exist_ok=True)
                source_hashes = _write_code_generation(version_dir, code)
                logger.log(
                    "self_correction_attempt",
                    {
                        "attempt": attempt + 1,
                        "task_id": task.task_id,
                        "prompt_sha256": sha256_text(
                            B1DirectAdapter.system_prompt + "\n"
                            + current_prompt
                        ),
                        "raw_response": result.raw_response,
                        "source_hashes": source_hashes,
                        "prompt_eval_count": result.prompt_eval_count,
                        "eval_count": result.eval_count,
                        "latency_seconds": round(
                            result.duration_seconds,
                            4,
                        ),
                    },
                )

                if verify:
                    report = verifier.verify(
                        task,
                        version_dir / "generated",
                        baseline_id="B2",
                        experiment_id=experiment_id,
                        run_id=f"RUN-{run_number}-ATTEMPT-{attempt + 1}",
                        output_path=(
                            task_dir
                            / f"verification_attempt_{attempt + 1}.json"
                        ),
                    )
                    if report.interface_compliance.status == "PASS":
                        if report.verification_status == "passed":
                            break
                        feedback = (
                            "Independent verification failed. "
                            f"Failed tests: "
                            f"{report.failed_tests}. "
                            "Correct behavior without changing the canonical "
                            "interface or acceptance outputs."
                        )
                    else:
                        feedback = (
                            "Interface compliance failed. "
                            + "; ".join(
                                report.interface_compliance.errors
                            )
                            + " Correct the exact entry point and callables."
                        )
                    logger.log(
                        "repair_feedback",
                        {
                            "attempt": attempt + 1,
                            "feedback": feedback,
                            "verification_status": report.verification_status,
                            "interface_compliance": (
                                report.interface_compliance.status
                            ),
                            "failed_tests": report.failed_tests,
                            "unsupported_tests": report.unsupported_tests,
                            "infrastructure_errors": (
                                report.infrastructure_errors
                            ),
                        },
                    )
                else:
                    compliance = verifier.assess_interface(
                        task,
                        version_dir / "generated",
                    )
                    if compliance.status == "PASS":
                        break
                    feedback = (
                        "Interface compliance failed. "
                        + "; ".join(compliance.errors)
                        + " Correct the exact entry point and callables."
                    )
                    logger.log(
                        "repair_feedback",
                        {
                            "attempt": attempt + 1,
                            "feedback": feedback,
                            "interface_compliance": compliance.status,
                        },
                    )

                if attempt >= self.max_repairs:
                    break
                current_prompt = (
                    prompt
                    + "\nPERMITTED REPAIR FEEDBACK:\n"
                    + feedback
                    + "\nDo not change the canonical interface."
                )

            final_dir = task_dir / "generated"
            final_dir.mkdir(parents=True, exist_ok=True)
            for source in (versions_dir / f"version-{attempt + 1}" / "generated").rglob("*"):
                if source.is_file():
                    destination = final_dir / source.relative_to(
                        versions_dir / f"version-{attempt + 1}" / "generated"
                    )
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(source.read_bytes())
            final_hashes = _source_hashes(task_dir)
            (task_dir / "code_generation.json").write_text(
                (versions_dir / f"version-{attempt + 1}" / "code_generation.json").read_text(
                    encoding="utf-8"
                ),
                encoding="utf-8",
            )
            return BaselineRunResult(
                baseline_id="B2",
                task_id=task.task_id,
                run_number=run_number,
                status="success",
                task_dir=task_dir,
                source_hashes=final_hashes,
            )
        except Exception as exc:
            logger.log(
                "generation_failed",
                {
                    "baseline_id": "B2",
                    "task_id": task.task_id,
                    "run_number": run_number,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                },
            )
            return BaselineRunResult(
                baseline_id="B2",
                task_id=task.task_id,
                run_number=run_number,
                status="failed",
                task_dir=task_dir,
                source_hashes={},
                error=f"{type(exc).__name__}: {exc}",
            )


Phase2Runner = Callable[..., Path]


class B3FixedRoleAdapter:
    """Fixed-role three-agent workflow without reliability acceptance."""

    def __init__(
        self,
        *,
        phase2_runner: Phase2Runner = run_phase2,
    ) -> None:
        self.phase2_runner = phase2_runner

    def run(
        self,
        task: BenchmarkTask,
        output_dir: Path,
        *,
        run_number: int,
        model: str | None,
        experiment_id: str | None = None,
        verify: bool = True,
    ) -> BaselineRunResult:
        del verify
        task_dir = output_dir / task.task_id
        experiment_id = experiment_id or f"{task.task_id}-B3-RUN-{run_number}"
        phase2_dir = self.phase2_runner(
            task.task_id,
            task_prompt(task),
            output_dir,
            model,
            experiment_id=experiment_id,
        )
        if phase2_dir != task_dir:
            raise ValueError("Phase 2 runner returned an unexpected task directory")
        return BaselineRunResult(
            baseline_id="B3",
            task_id=task.task_id,
            run_number=run_number,
            status="success",
            task_dir=task_dir,
            source_hashes=_source_hashes(task_dir),
        )


class B4IndependentVerificationAdapter:
    """Three-agent workflow with independent multi-channel verification."""

    def __init__(
        self,
        *,
        phase2_runner: Phase2Runner = run_phase2,
        verifier: GenericVerifier | None = None,
        use_docker: bool = True,
    ) -> None:
        self.phase2_runner = phase2_runner
        self.verifier = verifier
        self.use_docker = use_docker

    def run(
        self,
        task: BenchmarkTask,
        output_dir: Path,
        *,
        run_number: int,
        model: str | None,
        experiment_id: str | None = None,
        verify: bool = True,
    ) -> BaselineRunResult:
        task_dir = output_dir / task.task_id
        experiment_id = experiment_id or f"{task.task_id}-B4-RUN-{run_number}"
        phase2_dir = self.phase2_runner(
            task.task_id,
            task_prompt(task),
            output_dir,
            model,
            experiment_id=experiment_id,
        )
        if phase2_dir != task_dir:
            raise ValueError("Phase 2 runner returned an unexpected task directory")
        if verify:
            verifier = self.verifier or GenericVerifier(
                use_docker=self.use_docker
            )
            verifier.verify(
                task,
                task_dir / "generated",
                baseline_id="B4",
                experiment_id=experiment_id,
                run_id=f"RUN-{run_number}",
                output_path=task_dir / "verification.json",
            )
        return BaselineRunResult(
            baseline_id="B4",
            task_id=task.task_id,
            run_number=run_number,
            status="success",
            task_dir=task_dir,
            source_hashes=_source_hashes(task_dir),
        )


class B5CompleteAdapter:
    """Complete framework adapter using existing Phase 2–4 APIs."""

    def __init__(
        self,
        *,
        phase2_runner: Phase2Runner = run_phase2,
        verifier: GenericVerifier | None = None,
        use_docker: bool = True,
    ) -> None:
        self.phase2_runner = phase2_runner
        self.verifier = verifier
        self.use_docker = use_docker

    def run(
        self,
        task: BenchmarkTask,
        output_dir: Path,
        *,
        run_number: int,
        model: str | None,
        experiment_id: str | None = None,
        verify: bool = True,
    ) -> BaselineRunResult:
        task_dir = output_dir / task.task_id
        prompt = task_prompt(task)

        try:
            experiment_id = (
                experiment_id
                or f"{task.task_id}-B5-RUN-{run_number}"
            )
            phase2_dir = self.phase2_runner(
                task.task_id,
                prompt,
                output_dir,
                model,
                experiment_id=experiment_id,
            )
            if phase2_dir != task_dir:
                raise ValueError(
                    "Phase 2 runner returned an unexpected task directory"
                )

            if not verify:
                return BaselineRunResult(
                    baseline_id="B5",
                    task_id=task.task_id,
                    run_number=run_number,
                    status="success",
                    task_dir=task_dir,
                    source_hashes=_source_hashes(task_dir),
                )

            verifier = self.verifier or GenericVerifier(
                use_docker=self.use_docker
            )
            verification_report = verifier.verify(
                task,
                task_dir / "generated",
                baseline_id="B5",
                experiment_id=experiment_id,
                run_id=f"RUN-{run_number}",
                output_path=task_dir / "verification.json",
            )
            verification = verification_report.model_dump(mode="json")
            verification_path = task_dir / "verification.json"
            if not verification_path.exists():
                raise FileNotFoundError(
                    "Generic verifier did not write verification.json"
                )

            graph = EvidenceGraph()
            for requirement in (
                task.functional_requirements
                + task.non_functional_requirements
            ):
                graph.add_node(
                    requirement.requirement_id,
                    "requirement",
                    description=requirement.description,
                )
            for result in verification_report.test_results:
                evidence_id = f"EVIDENCE-{result.test_id}"
                graph.add_node(
                    evidence_id,
                    "evidence",
                    outcome=result.status,
                    evidence_type="acceptance_test",
                )
                for requirement_id in result.requirement_ids:
                    graph.link(
                        requirement_id,
                        evidence_id,
                        "verified_by",
                    )
            traceability_path = task_dir / "traceability.json"
            traceability_path.write_text(
                json.dumps(graph.export(), indent=2),
                encoding="utf-8",
            )

            reliability_path = task_dir / "reliability_report.json"
            reliability = process_experiment_log(
                task_dir / "experiment.jsonl",
                output=reliability_path,
            )
            decision_input = build_decision_input(
                verification,
                reliability_report=reliability,
            )
            decision = evaluate_decision(decision_input)
            decision_path = task_dir / "decision.json"
            decision_path.write_text(
                decision.model_dump_json(indent=2),
                encoding="utf-8",
            )

            return BaselineRunResult(
                baseline_id="B5",
                task_id=task.task_id,
                run_number=run_number,
                status="success",
                task_dir=task_dir,
                source_hashes=_source_hashes(task_dir),
                decision=decision.model_dump(mode="json"),
            )
        except Exception as exc:
            logger = ExperimentLogger(
                task_dir / "experiment.jsonl",
                f"{task.task_id}-B5-RUN-{run_number}",
            )
            logger.log(
                "baseline_failed",
                {
                    "baseline_id": "B5",
                    "task_id": task.task_id,
                    "run_number": run_number,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                },
            )
            return BaselineRunResult(
                baseline_id="B5",
                task_id=task.task_id,
                run_number=run_number,
                status="failed",
                task_dir=task_dir,
                source_hashes=_source_hashes(task_dir),
                error=f"{type(exc).__name__}: {exc}",
            )


def run_baseline(
    baseline_id: Literal["B1", "B2", "B3", "B4", "B5"],
    task: BenchmarkTask,
    base_dir: Path,
    *,
    run_number: int = 1,
    model: str | None = None,
    client: OllamaClient | None = None,
    phase2_runner: Phase2Runner = run_phase2,
    verifier: GenericVerifier | None = None,
    use_docker: bool = True,
    experiment_id: str | None = None,
    verify: bool = True,
) -> BaselineRunResult:
    """Dispatch one supported baseline with an isolated run directory."""

    output_dir = (
        base_dir
        / task.task_id
        / baseline_id
        / f"run-{run_number}"
    )
    if output_dir.exists():
        raise FileExistsError(
            f"Refusing to overwrite historical run directory: {output_dir}"
        )
    output_dir.mkdir(parents=True, exist_ok=True)

    if baseline_id == "B1":
        return B1DirectAdapter(
            client=client,
            verifier=verifier,
            use_docker=use_docker,
        ).run(
            task,
            output_dir,
            run_number=run_number,
            model=model,
            experiment_id=experiment_id,
            verify=verify,
        )

    if baseline_id == "B2":
        return B2SelfCorrectionAdapter(
            client=client,
            verifier=verifier,
            use_docker=use_docker,
        ).run(
            task,
            output_dir,
            run_number=run_number,
            model=model,
            experiment_id=experiment_id,
            verify=verify,
        )

    if baseline_id == "B3":
        return B3FixedRoleAdapter(
            phase2_runner=phase2_runner,
        ).run(
            task,
            output_dir,
            run_number=run_number,
            model=model,
            experiment_id=experiment_id,
            verify=verify,
        )

    if baseline_id == "B4":
        return B4IndependentVerificationAdapter(
            phase2_runner=phase2_runner,
            verifier=verifier,
            use_docker=use_docker,
        ).run(
            task,
            output_dir,
            run_number=run_number,
            model=model,
            experiment_id=experiment_id,
            verify=verify,
        )

    return B5CompleteAdapter(
        phase2_runner=phase2_runner,
        verifier=verifier,
        use_docker=use_docker,
    ).run(
        task,
        output_dir,
        run_number=run_number,
        model=model,
        experiment_id=experiment_id,
        verify=verify,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run supported Phase 5 baseline adapters"
    )
    parser.add_argument("--tasks", type=Path, required=True)
    parser.add_argument(
        "--baselines",
        nargs="+",
        choices=["B1", "B2", "B3", "B4", "B5"],
        required=True,
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--runs-per-task", type=int, default=1)
    parser.add_argument("--model", default=None)
    parser.add_argument("--no-docker", action="store_true")
    args = parser.parse_args()

    tasks = load_dataset(args.tasks)
    results: list[dict[str, object]] = []
    for task in tasks:
        for baseline_id in args.baselines:
            for run_number in range(1, args.runs_per_task + 1):
                result = run_baseline(
                    baseline_id,
                    task,
                    args.output,
                    run_number=run_number,
                    model=args.model,
                    use_docker=not args.no_docker,
                )
                results.append(
                    {
                        "baseline_id": result.baseline_id,
                        "task_id": result.task_id,
                        "run_number": result.run_number,
                        "status": result.status,
                        "task_dir": str(result.task_dir),
                        "error": result.error,
                    }
                )

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
