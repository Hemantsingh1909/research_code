import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from research_framework.experiments.task_dataset import (
    BenchmarkTask,
    load_dataset,
    load_task,
)


def valid_task(task_id: str = "TASK-P5-001") -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "task_id": task_id,
        "title": "Test task",
        "description": "A deterministic benchmark task.",
        "language": "Python",
        "complexity": "basic",
        "public_interface": [
            {
                "name": "add",
                "kind": "function",
                "signature": "add(a: int, b: int) -> int",
                "description": "Add two integers.",
            }
        ],
        "functional_requirements": [
            {
                "requirement_id": "REQ-1",
                "description": "Add integers.",
                "acceptance_criteria": ["The sum is returned."],
            }
        ],
        "acceptance_tests": [
            {
                "test_id": "TEST-1",
                "requirement_ids": ["REQ-1"],
                "description": "Positive integers.",
                "operation": "add",
                "input": {"a": 2, "b": 3},
                "expected_output": 5,
            }
        ],
        "requirement_test_mapping": {"REQ-1": ["TEST-1"]},
        "oracle_provenance": {
            "source": "Hand-authored independent benchmark specification",
            "independent_of_generation": True,
            "generated_by_model": False,
        },
    }


def test_task_schema_accepts_valid_task():
    task = BenchmarkTask.model_validate(valid_task())
    assert task.task_id == "TASK-P5-001"


def test_task_schema_rejects_invalid_task_id():
    with pytest.raises(ValidationError):
        BenchmarkTask.model_validate(valid_task("TASK-001"))


def test_dataset_loader_rejects_duplicate_task_ids(tmp_path):
    for filename in ("TASK-P5-001.json", "duplicate.json"):
        (tmp_path / filename).write_text(
            json.dumps(valid_task()),
            encoding="utf-8",
        )

    with pytest.raises(ValueError, match="Duplicate task ID"):
        load_dataset(tmp_path)


def test_dataset_loader_rejects_filename_mismatch(tmp_path):
    path = tmp_path / "wrong-name.json"
    path.write_text(json.dumps(valid_task()), encoding="utf-8")

    with pytest.raises(ValueError, match="does not match task ID"):
        load_task(path)


def test_dataset_loader_loads_real_tasks():
    tasks = load_dataset(Path.cwd() / "datasets" / "tasks")
    assert len(tasks) == 10
    assert len({task.task_id for task in tasks}) == 10
    assert all(
        task.oracle_provenance.independent_of_generation
        for task in tasks
    )
    assert all(task.adapter is not None for task in tasks)
    assert all(
        (
            test.operation_sequence
            or test.operation
            in set(task.adapter.operation_map)
            | {
                interface.name
                for interface in task.public_interface
            }
        )
        for task in tasks
        for test in task.acceptance_tests
        if task.adapter is not None
    )


def test_all_acceptance_operations_have_canonical_contracts():
    tasks = load_dataset(Path.cwd() / "datasets" / "tasks")

    for task in tasks:
        public_names = {
            interface.name for interface in task.public_interface
        }
        assert task.adapter is not None
        for test in task.acceptance_tests:
            if test.operation_sequence:
                assert all(
                    step.callable_name in public_names
                    for step in test.operation_sequence
                )
            else:
                direct = task.adapter.operation_map.get(
                    test.operation,
                    test.operation,
                )
                assert direct in public_names
