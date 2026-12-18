from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from .agents import CodeGenerator, RequirementAnalyst, SoftwareDesigner
from .experiment_logger import ExperimentLogger
from .ollama_client import OllamaClient


def _clean_code(content: str) -> str:
    text = content.strip()
    match = re.fullmatch(r"```(?:python)?\s*\n?(.*?)\n?```", text, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() + "\n" if match else text + "\n"


def run_phase2(
    task_id: str,
    description: str,
    runs_dir: Path,
    model: str | None = None,
    *,
    experiment_id: str | None = None,
) -> Path:
    task_dir = runs_dir / task_id
    task_dir.mkdir(parents=True, exist_ok=True)
    logger = ExperimentLogger(
        task_dir / "experiment.jsonl",
        experiment_id or task_id,
    )
    client = OllamaClient(model=model)
    logger.log(
        "experiment_started",
        {
            "provider": "ollama_local",
            "task_description": description,
            "temperature": client.temperature,
            **client.environment_metadata(),
        },
    )

    requirements = RequirementAnalyst(client, logger).analyze(task_id, description)
    design = SoftwareDesigner(client, logger).design(
        task_id,
        requirements,
        interface_contract=description,
    )
    code = CodeGenerator(client, logger).generate(
        task_id,
        requirements,
        design,
        interface_contract=description,
    )

    artifacts = {
        "requirements.json": requirements.model_dump(mode="json"),
        "design.json": design.model_dump(mode="json"),
        "code_generation.json": code.model_dump(mode="json"),
    }
    for filename, data in artifacts.items():
        (task_dir / filename).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    generated_root = task_dir / "generated"
    for file in code.files:
        relative = Path(file.path)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"Unsafe generated file path rejected: {file.path}")
        destination = generated_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(_clean_code(file.content), encoding="utf-8")

    logger.log("experiment_artifacts_written", {"task_id": task_id, "files": [f.path for f in code.files]})
    return task_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the three-agent Ollama Phase 2 pipeline")
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--task", required=True)
    parser.add_argument("--runs", default="runs", type=Path)
    parser.add_argument("--model", default=None)
    args = parser.parse_args()
    path = run_phase2(args.task_id, args.task, args.runs, args.model)
    print(f"Phase 2 completed. Artifacts saved to: {path.resolve()}")
    print("Generated code has not been executed or independently verified.")


if __name__ == "__main__":
    main()
