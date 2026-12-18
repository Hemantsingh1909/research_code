from pathlib import Path

import pytest

from research_framework.experiments import generic_verifier
from research_framework.experiments.generic_verifier import (
    DockerExecution,
    GenericVerifier,
    RESTAdapter,
    VerificationReport,
)
from research_framework.experiments.task_dataset import (
    AcceptanceTest,
    AdapterSpec,
    BenchmarkTask,
)


def make_task(
    *,
    operation: str = "add",
    expected_output: object = 5,
    expected_error: str | None = None,
    adapter: AdapterSpec | None = None,
) -> BenchmarkTask:
    adapter_data = (
        adapter.model_copy(
            update={"operation_map": {operation: operation}}
        ).model_dump(mode="json")
        if adapter
        else None
    )
    return BenchmarkTask.model_validate(
        {
            "schema_version": "1.0",
            "task_id": "TASK-P5-001",
            "title": "Test task",
            "description": "A test benchmark task.",
            "language": "Python",
            "complexity": "basic",
            "public_interface": [
                {
                    "name": "add",
                    "kind": "function",
                    "signature": "add(a: int, b: int) -> int",
                    "description": "Add integers.",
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
                    "description": "Add integers.",
                    "operation": operation,
                    "input": {"a": 2, "b": 3},
                    "expected_output": expected_output,
                    "expected_error": expected_error,
                }
            ],
            "requirement_test_mapping": {"REQ-1": ["TEST-1"]},
            "oracle_provenance": {
                "source": "Hand-authored independent test",
                "independent_of_generation": True,
                "generated_by_model": False,
            },
            "adapter": adapter_data,
        }
    )


def no_static_analysis(_: Path) -> list[object]:
    return []


def write_application(source_dir: Path, content: str) -> None:
    source_dir.mkdir(parents=True, exist_ok=True)
    (source_dir / "application.py").write_text(content, encoding="utf-8")


def verify(
    task: BenchmarkTask,
    source_dir: Path,
    *,
    baseline_id: str = "B1",
    use_docker: bool = False,
    docker_runner=None,
    monkeypatch=None,
) -> VerificationReport:
    if monkeypatch:
        monkeypatch.setattr(
            generic_verifier,
            "_run_static_analysis",
            no_static_analysis,
        )
    return GenericVerifier(
        use_docker=use_docker,
        docker_runner=docker_runner,
    ).verify(
        task,
        source_dir,
        baseline_id=baseline_id,
        experiment_id="EXP-1",
        run_id="RUN-1",
    )


def test_successful_python_callable_test(tmp_path, monkeypatch):
    task = make_task(
        adapter=AdapterSpec(
            adapter_type="python_callable",
            entry_point="application.py",
        )
    )
    write_application(
        tmp_path,
        "def add(a: int, b: int) -> int:\n"
        "    return a + b\n",
    )

    report = verify(task, tmp_path, monkeypatch=monkeypatch)

    assert report.verification_status == "passed"
    assert report.passed_tests == 1
    assert report.requirement_coverage == 1.0
    assert report.requirement_satisfaction == 1.0


def test_failed_python_callable_test(tmp_path, monkeypatch):
    task = make_task(expected_output=99)
    task = task.model_copy(
        update={
            "adapter": AdapterSpec(
                adapter_type="python_callable",
                entry_point="application.py",
            )
        }
    )
    write_application(
        tmp_path,
        "def add(a: int, b: int) -> int:\n"
        "    return a + b\n",
    )

    report = verify(task, tmp_path, monkeypatch=monkeypatch)

    assert report.verification_status == "failed"
    assert report.failed_tests == 1
    assert report.requirement_satisfaction == 0.0


def test_missing_oracle_is_rejected(tmp_path, monkeypatch):
    task = make_task()
    task = task.model_copy(update={"acceptance_tests": []})

    with pytest.raises(ValueError, match="no acceptance oracle"):
        verify(task, tmp_path, monkeypatch=monkeypatch)


def test_missing_adapter_is_unsupported(tmp_path, monkeypatch):
    task = make_task()
    write_application(
        tmp_path,
        "def add(a: int, b: int) -> int:\n"
        "    return a + b\n",
    )

    report = verify(task, tmp_path, monkeypatch=monkeypatch)

    assert report.verification_status == "unsupported"
    assert report.unsupported_tests == 1
    assert report.requirement_coverage == 0.0


def test_invalid_task_spec_is_rejected(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="Invalid task specification"):
        verify({}, tmp_path, monkeypatch=monkeypatch)


def test_invalid_source_directory_is_rejected(tmp_path, monkeypatch):
    task = make_task()

    with pytest.raises(ValueError, match="does not exist"):
        verify(task, tmp_path / "missing", monkeypatch=monkeypatch)


def test_missing_entry_point_is_failed(tmp_path, monkeypatch):
    task = make_task(
        adapter=AdapterSpec(
            adapter_type="python_callable",
            entry_point="missing.py",
        )
    )
    tmp_path.mkdir(exist_ok=True)

    report = verify(task, tmp_path, monkeypatch=monkeypatch)

    assert report.interface_compliance.status == "FAIL"
    assert report.interface_compliance.entry_point_exists is False
    assert report.failed_tests == 0
    assert report.unsupported_tests == 1
    assert "Interface compliance failed" in report.test_results[0].error


def test_missing_required_callable_is_separate(tmp_path, monkeypatch):
    task = make_task(
        adapter=AdapterSpec(
            adapter_type="python_callable",
            entry_point="application.py",
        )
    )
    write_application(tmp_path, "def other():\n    return 1\n")

    report = verify(task, tmp_path, monkeypatch=monkeypatch)

    assert report.interface_compliance.status == "FAIL"
    assert report.interface_compliance.required_callables[0].exists is False
    assert report.failed_tests == 0
    assert report.unsupported_tests == 1


def test_incorrect_function_signature_is_separate(tmp_path, monkeypatch):
    task = make_task(
        adapter=AdapterSpec(
            adapter_type="python_callable",
            entry_point="application.py",
        )
    )
    write_application(tmp_path, "def add(a):\n    return a\n")

    report = verify(task, tmp_path, monkeypatch=monkeypatch)

    compliance = report.interface_compliance
    assert compliance.status == "FAIL"
    assert compliance.required_callables[0].signature_matches is False
    assert report.failed_tests == 0
    assert report.unsupported_tests == 1


def test_typing_alias_return_annotation_matches_canonical(
    tmp_path,
    monkeypatch,
):
    task = make_task(
        adapter=AdapterSpec(
            adapter_type="python_callable",
            entry_point="application.py",
        )
    )
    write_application(
        tmp_path,
        "from typing import Dict\n"
        "def add(a: int, b: int) -> Dict:\n"
        "    return {'sum': a + b}\n",
    )
    task = task.model_copy(
        update={
            "public_interface": [
                task.public_interface[0].model_copy(
                    update={
                        "signature": "add(a: int, b: int) -> dict"
                    }
                )
            ]
        }
    )

    report = verify(task, tmp_path, monkeypatch=monkeypatch)

    assert report.interface_compliance.status == "PASS"


def test_correct_interface_and_correct_behavior(tmp_path, monkeypatch):
    task = make_task(
        adapter=AdapterSpec(
            adapter_type="python_callable",
            entry_point="application.py",
        )
    )
    write_application(
        tmp_path,
        "def add(a: int, b: int) -> int:\n"
        "    return a + b\n",
    )

    report = verify(task, tmp_path, monkeypatch=monkeypatch)

    assert report.interface_compliance.status == "PASS"
    assert report.passed_tests == 1


def test_sequential_public_api_operations_preserve_state(
    tmp_path,
    monkeypatch,
):
    task = BenchmarkTask.model_validate(
        {
            "schema_version": "1.0",
            "task_id": "TASK-P5-001",
            "title": "Sequential API",
            "description": "Sequential public API test.",
            "language": "Python",
            "complexity": "basic",
            "public_interface": [
                {
                    "name": "create",
                    "kind": "function",
                    "signature": "create(item_id: str, name: str) -> dict",
                    "description": "Create.",
                },
                {
                    "name": "read",
                    "kind": "function",
                    "signature": "read(item_id: str) -> dict | None",
                    "description": "Read.",
                },
            ],
            "functional_requirements": [
                {
                    "requirement_id": "REQ-1",
                    "description": "Create and read.",
                    "acceptance_criteria": ["The created item is read."],
                }
            ],
            "acceptance_tests": [
                {
                    "test_id": "TEST-1",
                    "requirement_ids": ["REQ-1"],
                    "description": "Sequential create/read.",
                    "operation": "create_read",
                    "operation_sequence": [
                        {
                            "callable_name": "create",
                            "input": {
                                "item_id": "A1",
                                "name": "Alpha",
                            },
                        },
                        {
                            "callable_name": "read",
                            "input": {"item_id": "A1"},
                        },
                    ],
                    "expected_output": {
                        "item_id": "A1",
                        "name": "Alpha",
                    },
                }
            ],
            "requirement_test_mapping": {"REQ-1": ["TEST-1"]},
            "oracle_provenance": {
                "source": "Hand-authored sequential API test",
                "independent_of_generation": True,
                "generated_by_model": False,
            },
            "adapter": {
                "adapter_type": "python_callable",
                "entry_point": "application.py",
                "operation_map": {},
            },
        }
    )
    write_application(
        tmp_path,
        "_items = {}\n"
        "def create(item_id: str, name: str) -> dict:\n"
        "    _items[item_id] = {'item_id': item_id, 'name': name}\n"
        "    return dict(_items[item_id])\n"
        "def read(item_id: str) -> dict | None:\n"
        "    value = _items.get(item_id)\n"
        "    return dict(value) if value is not None else None\n",
    )

    report = verify(task, tmp_path, monkeypatch=monkeypatch)

    assert report.interface_compliance.status == "PASS"
    assert report.passed_tests == 1


def test_multiple_file_application(tmp_path, monkeypatch):
    task = make_task(
        adapter=AdapterSpec(
            adapter_type="python_callable",
            entry_point="application.py",
        )
    )
    write_application(
        tmp_path,
        "from helper import add\n",
    )
    (tmp_path / "helper.py").write_text(
        "def add(a: int, b: int) -> int:\n"
        "    return a + b\n",
        encoding="utf-8",
    )

    report = verify(task, tmp_path, monkeypatch=monkeypatch)

    assert report.interface_compliance.status == "PASS"
    assert report.interface_compliance.required_callables[0].exists is True
    assert report.passed_tests == 1


def test_missing_expected_output_is_rejected(tmp_path, monkeypatch):
    task = make_task(
        adapter=AdapterSpec(
            adapter_type="python_callable",
            entry_point="application.py",
        )
    )
    task = task.model_copy(
        update={
            "acceptance_tests": [
                task.acceptance_tests[0].model_copy(
                    update={"expected_output": None}
                )
            ]
        }
    )

    with pytest.raises(ValueError, match="Acceptance test"):
        BenchmarkTask.model_validate(task.model_dump())


def test_cli_adapter(tmp_path, monkeypatch):
    task = make_task(
        operation="add",
        expected_output="2",
        adapter=AdapterSpec(
            adapter_type="cli",
            entry_point="application.py",
        ),
    )
    task = task.model_copy(
        update={
            "acceptance_tests": [
                task.acceptance_tests[0].model_copy(
                    update={"input": {"value": "2"}}
                )
            ]
        }
    )
    write_application(
        tmp_path,
        "import sys\nprint(sys.argv[1])\n",
    )

    report = verify(task, tmp_path, monkeypatch=monkeypatch)

    assert report.passed_tests == 1


def test_json_adapter(tmp_path, monkeypatch):
    task = make_task(
        operation="add",
        expected_output={"a": 2, "b": 3},
        adapter=AdapterSpec(
            adapter_type="json",
            entry_point="application.py",
        ),
    )
    write_application(
        tmp_path,
        "import json, sys\n"
        "print(json.dumps(json.load(sys.stdin)))\n",
    )

    report = verify(task, tmp_path, monkeypatch=monkeypatch)

    assert report.passed_tests == 1


def test_rest_adapter(monkeypatch):
    spec = AdapterSpec(
        adapter_type="rest",
        entry_point="server",
        base_url="http://localhost:8000",
    )
    adapter = RESTAdapter(spec)
    test = AcceptanceTest(
        test_id="TEST-1",
        requirement_ids=["REQ-1"],
        description="REST call",
        operation="items",
        input={"name": "A"},
        expected_output={"status": 201},
    )

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            del args
            return False

        def read(self):
            return b'{"status": 201}'

    def urlopen(*args, **kwargs):
        del args, kwargs
        return Response()

    monkeypatch.setattr(generic_verifier.urllib.request, "urlopen", urlopen)

    actual, error = adapter.execute(test, Path("."))

    assert actual == {"status": 201}
    assert error is None


class MockDockerRunner:
    def __init__(self, execution: DockerExecution) -> None:
        self.execution = execution

    def run(self, command, *, timeout):
        del command, timeout
        return self.execution


@pytest.mark.parametrize(
    ("execution", "expected_status"),
    [
        (
            DockerExecution(
                returncode=None,
                stdout="",
                stderr="",
                execution_time_seconds=0.1,
                timeout=True,
                infrastructure_error="Docker execution timed out",
            ),
            "infrastructure_error",
        ),
        (
            DockerExecution(
                returncode=None,
                stdout="",
                stderr="docker unavailable",
                execution_time_seconds=0.1,
                infrastructure_error="Docker infrastructure failure",
            ),
            "infrastructure_error",
        ),
    ],
)
def test_docker_infrastructure_failures_are_separate(
    tmp_path,
    monkeypatch,
    execution,
    expected_status,
):
    task = make_task(
        adapter=AdapterSpec(
            adapter_type="python_callable",
            entry_point="application.py",
        )
    )
    write_application(
        tmp_path,
        "def add(a: int, b: int) -> int:\n"
        "    return a + b\n",
    )

    report = verify(
        task,
        tmp_path,
        use_docker=True,
        docker_runner=MockDockerRunner(execution),
        monkeypatch=monkeypatch,
    )

    assert report.verification_status == expected_status
    assert report.infrastructure_errors == 1


def test_nonzero_application_exit_is_failed(tmp_path, monkeypatch):
    task = make_task(
        adapter=AdapterSpec(
            adapter_type="python_callable",
            entry_point="application.py",
        )
    )
    write_application(
        tmp_path,
        "def add(a: int, b: int) -> int:\n"
        "    return a + b\n",
    )
    execution = DockerExecution(
        returncode=1,
        stdout="",
        stderr="application failed",
        execution_time_seconds=0.1,
    )

    report = verify(
        task,
        tmp_path,
        use_docker=True,
        docker_runner=MockDockerRunner(execution),
        monkeypatch=monkeypatch,
    )

    assert report.verification_status == "failed"
    assert report.failed_tests == 1


def test_report_schema_and_baseline_independence(tmp_path, monkeypatch):
    task = make_task(
        adapter=AdapterSpec(
            adapter_type="python_callable",
            entry_point="application.py",
        )
    )
    write_application(
        tmp_path,
        "def add(a: int, b: int) -> int:\n"
        "    return a + b\n",
    )

    b1 = verify(task, tmp_path, baseline_id="B1", monkeypatch=monkeypatch)
    b5 = verify(task, tmp_path, baseline_id="B5", monkeypatch=monkeypatch)

    assert VerificationReport.model_validate(b1.model_dump())
    assert b1.generated_source_hashes == b5.generated_source_hashes
    assert [
        (result.test_id, result.status, result.actual)
        for result in b1.test_results
    ] == [
        (result.test_id, result.status, result.actual)
        for result in b5.test_results
    ]


def test_malformed_oracle_input_is_rejected(tmp_path, monkeypatch):
    task = make_task()
    task = task.model_copy(update={"acceptance_tests": [{}]})

    with pytest.raises(ValueError, match="Malformed acceptance oracle"):
        verify(task, tmp_path, monkeypatch=monkeypatch)


def test_docker_harness_adds_source_directory_to_import_path(
    monkeypatch,
):
    assert "/workspace" not in __import__("sys").path
    source = (
        Path(generic_verifier.__file__).with_name("docker_harness.py")
    )
    text = source.read_text(encoding="utf-8")
    assert 'sys.path.insert(0, "/workspace")' in text


def test_bandit_directory_scan_is_recursive(monkeypatch):
    source = (
        Path(generic_verifier.__file__)
    )
    text = source.read_text(encoding="utf-8")
    assert '"-r",\n                str(source_dir)' in text


def test_generic_mutation_policy_kills_compare_mutant(
    tmp_path,
    monkeypatch,
):
    task = make_task(
        adapter=AdapterSpec(
            adapter_type="python_callable",
            entry_point="application.py",
        )
    )
    task = task.model_copy(
        update={
            "acceptance_tests": [
                task.acceptance_tests[0].model_copy(
                    update={"input": {"a": 3, "b": 2}}
                )
            ]
        }
    )
    write_application(
        tmp_path,
        "def add(a: int, b: int) -> int:\n"
        "    if a > b:\n"
        "        return a + b\n"
        "    return 0\n",
    )

    report = verify(task, tmp_path, monkeypatch=monkeypatch)

    assert report.mutation_testing.status == "completed"
    assert report.mutation_testing.mutants_total >= 1
    assert report.mutation_testing.mutants_killed >= 1
