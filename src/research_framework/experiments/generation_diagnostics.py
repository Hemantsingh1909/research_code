from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from research_framework.experiment_logger import sha256_text
from research_framework.experiments.baseline_runner import (
    run_baseline,
    task_prompt,
)
from research_framework.experiments.generic_verifier import GenericVerifier
from research_framework.experiments.task_dataset import load_task
from research_framework.ollama_client import OllamaClient


def _source_hashes(source_dir: Path) -> dict[str, str]:
    return {
        str(path.relative_to(source_dir)): hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        for path in sorted(source_dir.rglob("*"))
        if path.is_file()
    }


def _load_log(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _failure_explanation(
    compliance: dict[str, Any],
) -> str:
    if compliance["status"] == "PASS":
        return "Interface compliance passed."
    missing = [
        item["name"]
        for item in compliance["required_callables"]
        if not item["exists"]
    ]
    incorrect = [
        item["name"]
        for item in compliance["required_callables"]
        if item["exists"] and not item["signature_matches"]
    ]
    parts = []
    if missing:
        parts.append(f"Missing callables: {', '.join(missing)}")
    if incorrect:
        parts.append(
            f"Incorrect signatures: {', '.join(incorrect)}"
        )
    if not compliance["entry_point_exists"]:
        parts.append(
            f"Missing entry point: {compliance['entry_point']}"
        )
    return "; ".join(parts) or "Interface compliance failed."


def create_diagnostic_report(
    *,
    task_id: str,
    baseline_id: str,
    run_number: int,
    output_dir: Path,
    model: str,
    experiment_id: str,
    client: OllamaClient | None = None,
) -> dict[str, Any]:
    """Run generation-only diagnostics and write an auditable report."""

    task = load_task(
        Path("datasets/tasks") / f"{task_id}.json"
    )
    result = run_baseline(
        baseline_id,
        task,
        output_dir,
        run_number=run_number,
        model=model,
        experiment_id=experiment_id,
        verify=False,
        client=client,
    )
    task_dir = result.task_dir
    log = _load_log(task_dir / "experiment.jsonl")
    code_generation_path = task_dir / "code_generation.json"
    code_generation = (
        json.loads(code_generation_path.read_text(encoding="utf-8"))
        if code_generation_path.exists()
        else {}
    )
    generated_dir = task_dir / "generated"
    if generated_dir.is_dir():
        compliance = GenericVerifier(
            use_docker=False
        ).assess_interface(task, generated_dir).model_dump(mode="json")
    else:
        compliance = {
            "status": "INFRASTRUCTURE_ERROR",
            "entry_point": (
                task.adapter.entry_point
                if task.adapter is not None
                else ""
            ),
            "entry_point_exists": False,
            "required_files_exist": False,
            "required_callables": [],
            "input_contract_status": "UNSUPPORTED",
            "output_contract_status": "UNSUPPORTED",
            "errors": ["No generated source directory was written"],
        }

    prompt_records = []
    raw_responses = []
    for record in log:
        if record.get("event_type") == "experiment_started":
            prompt_records.append(
                {
                    "agent": "b1",
                    "system_prompt": record.get("system_prompt"),
                    "user_prompt": record.get("task_prompt"),
                    "prompt_sha256": record.get("prompt_sha256"),
                    "prompt_eval_count": None,
                }
            )
        if record.get("event_type") == "agent_completed":
            prompt_records.append(
                {
                    "agent": record.get("agent_name"),
                    "system_prompt": record.get("system_prompt"),
                    "user_prompt": record.get("user_prompt"),
                    "prompt_sha256": record.get("prompt_sha256"),
                    "prompt_eval_count": record.get("prompt_eval_count"),
                }
            )
            raw = record.get("raw_response")
            if raw is not None:
                raw_responses.append(
                    {
                        "agent": record.get("agent_name"),
                        "raw_response": raw,
                        "raw_response_sha256": sha256_text(raw),
                        "eval_count": record.get("eval_count"),
                    }
                )

    extracted = {
        item["path"]: item["content"]
        for item in code_generation.get("files", [])
    }
    written = {
        str(path.relative_to(generated_dir)): path.read_text(
            encoding="utf-8"
        )
        for path in sorted(generated_dir.rglob("*"))
        if path.is_file()
    }
    report = {
        "task_id": task_id,
        "baseline_id": baseline_id,
        "run_number": run_number,
        "experiment_id": experiment_id,
        "common_generation_prompt": task_prompt(task),
        "prompt_records": prompt_records,
        "raw_ollama_responses": raw_responses,
        "extracted_source_files": extracted,
        "written_source_files": written,
        "source_hashes": _source_hashes(generated_dir),
        "interface_compliance": compliance,
        "failure_explanation": (
            _failure_explanation(compliance)
            if compliance["status"] != "INFRASTRUCTURE_ERROR"
            else "Generation infrastructure failure; no source was written"
        ),
        "generation_status": result.status,
        "generation_error": result.error,
    }

    report_path = (
        task_dir / "generation_diagnostic.json"
    )
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create generation-only LLM diagnostics"
    )
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--baseline", choices=["B1", "B5"], required=True)
    parser.add_argument("--run-number", type=int, required=True)
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default="qwen2.5-coder:7b")
    args = parser.parse_args()

    report = create_diagnostic_report(
        task_id=args.task_id,
        baseline_id=args.baseline,
        run_number=args.run_number,
        output_dir=args.output,
        model=args.model,
        experiment_id=args.experiment_id,
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
