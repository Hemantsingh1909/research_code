import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from research_framework.experiments.baseline_runner import (
    BaselineConfiguration,
    run_baseline,
    task_prompt,
)
from research_framework.experiments.task_dataset import load_task
from research_framework.agents import SoftwareDesigner
from research_framework.models import CodeGenerationOutput
from research_framework.models import DesignOutput, RequirementsOutput


class FakeClient:
    model = "qwen2.5-coder:7b"
    temperature = 0.1

    def __init__(self) -> None:
        self.prompts: list[str] = []

    def environment_metadata(self) -> dict[str, object]:
        return {"model": self.model, "model_digest": "sha256:test"}

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[CodeGenerationOutput],
    ) -> SimpleNamespace:
        del system_prompt, schema
        self.prompts.append(user_prompt)
        code = CodeGenerationOutput(
            implementation_summary="Fake direct implementation",
            files=[
                {
                    "path": "src/application.py",
                    "purpose": "Benchmark implementation",
                    "content": "def placeholder():\n    return 1\n",
                }
            ],
        )
        return SimpleNamespace(
            parsed=code,
            model=self.model,
            prompt_eval_count=10,
            eval_count=20,
            duration_seconds=0.01,
            raw_response=code.model_dump_json(),
        )


captured_phase2_prompts: list[str] = []


def phase2_runner(
    task_id: str,
    prompt: str,
    runs_dir: Path,
    model: str | None,
    *,
    experiment_id: str | None = None,
) -> Path:
    del model
    captured_phase2_prompts.append(prompt)
    task_dir = runs_dir / task_id
    task_dir.mkdir(parents=True, exist_ok=True)
    (task_dir / "code_generation.json").write_text(
        json.dumps(
            {
                "implementation_summary": "Fake phase2 implementation",
                "files": [
                    {
                        "path": "src/application.py",
                        "purpose": "Benchmark implementation",
                        "content": "def placeholder():\n    return 1\n",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (task_dir / "experiment.jsonl").write_text(
        json.dumps(
            {
                "experiment_id": experiment_id or task_id,
                "event_type": "experiment_started",
                "task_description": prompt,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    generated = task_dir / "generated" / "src"
    generated.mkdir(parents=True, exist_ok=True)
    (generated / "application.py").write_text(
        "def placeholder():\n    return 1\n",
        encoding="utf-8",
    )
    return task_dir


def verification_runner(
    task_id: str,
    runs_dir: Path,
    use_docker: bool,
) -> dict[str, object]:
    del task_id, runs_dir, use_docker
    return {
        "task_id": task_id,
        "checks": {
            "functional_tests_docker": {
                "tests_passed": 4,
                "tests_failed": 0,
            },
            "mutation_testing": {
                "mutation_report": {"mutation_score": 1.0}
            },
            "ruff": {"returncode": 0},
            "bandit": {"returncode": 0},
        },
        "traceability": {
            "requirement_test_evidence_coverage": 1.0,
            "requirements_without_test_evidence": [],
        },
    }


@pytest.mark.parametrize(
    "task_id",
    ["TASK-P5-001", "TASK-P5-002"],
)
def test_b1_direct_adapter_runs_two_benchmark_tasks(
    tmp_path,
    task_id,
):
    task = load_task(
        Path.cwd() / "datasets" / "tasks" / f"{task_id}.json"
    )
    client = FakeClient()

    result = run_baseline(
        "B1",
        task,
        tmp_path,
        run_number=1,
        client=client,
    )

    assert result.status == "success"
    assert result.source_hashes
    assert task_prompt(task) in client.prompts
    assert "application.py" in client.prompts[0]
    assert (result.task_dir / "code_generation.json").exists()
    assert (result.task_dir / "verification.json").exists()


@pytest.mark.parametrize(
    "task_id",
    ["TASK-P5-001", "TASK-P5-002"],
)
def test_b5_complete_adapter_runs_two_benchmark_tasks(
    tmp_path,
    task_id,
):
    task = load_task(
        Path.cwd() / "datasets" / "tasks" / f"{task_id}.json"
    )

    result = run_baseline(
        "B5",
        task,
        tmp_path,
        run_number=1,
        phase2_runner=phase2_runner,
        use_docker=False,
    )

    assert result.status == "success"
    assert result.decision is not None
    assert result.decision["decision"] == "repair"
    assert (result.task_dir / "reliability_report.json").exists()
    assert (result.task_dir / "decision.json").exists()
    assert (result.task_dir / "traceability.json").exists()
    assert captured_phase2_prompts[-1] == task_prompt(task)
    experiment_id = json.loads(
        (result.task_dir / "experiment.jsonl").read_text(
            encoding="utf-8"
        )
    )["experiment_id"]
    assert experiment_id == f"{task_id}-B5-RUN-1"


@pytest.mark.parametrize("baseline_id", ["B2", "B3", "B4"])
def test_all_baseline_dispatchers_run(
    tmp_path,
    baseline_id,
):
    task = load_task(
        Path.cwd() / "datasets" / "tasks" / "TASK-P5-001.json"
    )

    if baseline_id == "B2":
        result = run_baseline(
            baseline_id,
            task,
            tmp_path,
            run_number=1,
            client=FakeClient(),
            verify=False,
        )
    else:
        result = run_baseline(
            baseline_id,
            task,
            tmp_path,
            run_number=1,
            phase2_runner=phase2_runner,
            verify=False,
        )

    assert result.status == "success"
    assert result.baseline_id == baseline_id


def test_baseline_configuration_validates_run_number():
    with pytest.raises(ValueError):
        BaselineConfiguration(
            baseline_id="B1",
            task_id="TASK-P5-001",
            run_number=0,
            prompt_version="phase5-b1-v1",
        )


def test_b1_failure_is_recorded(tmp_path):
    task = load_task(
        Path.cwd() / "datasets" / "tasks" / "TASK-P5-001.json"
    )

    class FailingClient(FakeClient):
        def generate(
            self,
            system_prompt: str,
            user_prompt: str,
            schema: type[CodeGenerationOutput],
        ) -> SimpleNamespace:
            del system_prompt, user_prompt, schema
            raise RuntimeError("generation failed")

    result = run_baseline(
        "B1",
        task,
        tmp_path,
        run_number=1,
        client=FailingClient(),
    )

    assert result.status == "failed"
    assert "generation failed" in result.error
    assert "generation_failed" in (
        result.task_dir / "experiment.jsonl"
    ).read_text(encoding="utf-8")


def test_generation_prompt_excludes_expected_outputs():
    task = load_task(
        Path.cwd() / "datasets" / "tasks" / "TASK-P5-001.json"
    )
    prompt = task_prompt(task)

    assert "ADAPTER_CONTRACT" in prompt
    assert "application.py" in prompt
    assert "expected_output" not in prompt


def test_historical_run_directory_is_not_overwritten(tmp_path):
    task = load_task(
        Path.cwd() / "datasets" / "tasks" / "TASK-P5-001.json"
    )
    historical = (
        tmp_path
        / task.task_id
        / "B1"
        / "run-1"
    )
    historical.mkdir(parents=True)
    marker = historical / "historical.txt"
    marker.write_text("preserve", encoding="utf-8")

    with pytest.raises(FileExistsError, match="Refusing"):
        run_baseline(
            "B1",
            task,
            tmp_path,
            run_number=1,
            client=FakeClient(),
        )

    assert marker.read_text(encoding="utf-8") == "preserve"


def test_designer_receives_complete_interface_contract():
    class CapturingClient:
        def generate(self, system_prompt, user_prompt, schema):
            del system_prompt, schema
            captured["prompt"] = user_prompt
            return SimpleNamespace(
                parsed=DesignOutput(
                    architecture_summary="",
                    modules=[],
                    requirement_to_module_mapping={},
                ),
                model="test",
                prompt_eval_count=0,
                eval_count=0,
                duration_seconds=0.0,
                raw_response="{}",
            )

    captured: dict[str, str] = {}
    requirements = RequirementsOutput(
        task_summary="test",
        requirements=[],
    )
    contract = "ADAPTER_CONTRACT: application.py"
    def log(*args, **kwargs):
        del args, kwargs

    logger = SimpleNamespace(log=log)
    SoftwareDesigner(CapturingClient(), logger).design(
        "TASK-P5-001",
        requirements,
        interface_contract=contract,
    )

    assert contract in captured["prompt"]


def test_b2_repair_attempts_are_capped(tmp_path):
    task = load_task(
        Path.cwd() / "datasets" / "tasks" / "TASK-P5-001.json"
    )

    class CountingClient(FakeClient):
        calls = 0

        def generate(self, system_prompt, user_prompt, schema):
            self.calls += 1
            result = super().generate(
                system_prompt,
                user_prompt,
                schema,
            )
            del system_prompt, schema
            return result

    client = CountingClient()
    result = run_baseline(
        "B2",
        task,
        tmp_path,
        run_number=1,
        client=client,
        verify=False,
    )

    assert result.status == "success"
    assert client.calls == 3
    assert len(
        list((result.task_dir / "intermediate_sources").iterdir())
    ) == 3


def test_b4_runs_independent_verification(tmp_path):
    task = load_task(
        Path.cwd() / "datasets" / "tasks" / "TASK-P5-001.json"
    )

    class CapturingVerifier:
        called = False

        def verify(self, *args, **kwargs):
            del args, kwargs
            self.called = True
            return SimpleNamespace()

    verifier = CapturingVerifier()
    result = run_baseline(
        "B4",
        task,
        tmp_path,
        run_number=1,
        phase2_runner=phase2_runner,
        verifier=verifier,
    )

    assert result.status == "success"
    assert verifier.called
    assert (result.task_dir / "verification.json").exists() is False
