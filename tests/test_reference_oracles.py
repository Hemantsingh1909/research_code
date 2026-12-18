from pathlib import Path

import pytest

from research_framework.experiments import generic_verifier
from research_framework.experiments.generic_verifier import GenericVerifier
from research_framework.experiments.task_dataset import load_dataset


ROOT = Path(__file__).resolve().parents[1]
TASKS = load_dataset(ROOT / "datasets" / "tasks")
REFERENCE_ROOT = ROOT / "datasets" / "reference_implementations"


def no_static_analysis(_: Path) -> list[object]:
    return []


@pytest.mark.parametrize("task", TASKS, ids=[task.task_id for task in TASKS])
def test_all_reference_implementations_pass_oracles(task, monkeypatch):
    monkeypatch.setattr(
        generic_verifier,
        "_run_static_analysis",
        no_static_analysis,
    )
    report = GenericVerifier(use_docker=False).verify(
        task,
        REFERENCE_ROOT / task.task_id,
        baseline_id="REFERENCE",
        experiment_id="ORACLE-VALIDATION",
        run_id=task.task_id,
    )

    assert report.verification_status == "passed"
    assert report.passed_tests == len(task.acceptance_tests)
    assert report.requirement_coverage == 1.0
    assert report.requirement_satisfaction == 1.0
    assert report.interface_compliance.status == "PASS"
    assert {
        item.name
        for item in report.interface_compliance.required_callables
    } == {
        interface.name
        for interface in task.public_interface
    }


def test_deliberately_incorrect_reference_fails(monkeypatch):
    task = TASKS[0]
    monkeypatch.setattr(
        generic_verifier,
        "_run_static_analysis",
        no_static_analysis,
    )
    source_dir = ROOT / "datasets" / "reference_implementations" / task.task_id
    incorrect = source_dir / "incorrect_application.py"
    incorrect.write_text(
        "def create(item_id: str, name: str) -> dict:\n"
        "    return {'item_id': item_id, 'name': name}\n"
        "def read(item_id: str) -> dict | None:\n"
        "    return None\n"
        "def update(item_id: str, name: str) -> bool:\n"
        "    return True\n"
        "def delete(item_id: str) -> bool:\n"
        "    return True\n"
        "def create_then_read(item_id: str, name: str) -> dict:\n"
        "    return {'item_id': item_id, 'name': 'wrong'}\n"
        "def create_update_read(item_id: str, old_name: str, "
        "new_name: str) -> dict:\n"
        "    return {'item_id': item_id, 'name': 'wrong'}\n"
        "def create_delete_read(item_id: str, name: str) -> dict:\n"
        "    return {'delete': True, 'read': None}\n"
        "def create_invalid(item_id: str, name: str) -> bool:\n"
        "    raise ValueError('invalid')\n",
        encoding="utf-8",
    )
    task = task.model_copy(
        update={
            "adapter": task.adapter.model_copy(
                update={"entry_point": "incorrect_application.py"}
            )
        }
    )
    try:
        report = GenericVerifier(use_docker=False).verify(
            task,
            source_dir,
            baseline_id="INCORRECT",
            experiment_id="NEGATIVE-VALIDATION",
            run_id="RUN-1",
        )
        assert report.failed_tests > 0
        assert report.verification_status == "failed"
    finally:
        incorrect.unlink(missing_ok=True)
