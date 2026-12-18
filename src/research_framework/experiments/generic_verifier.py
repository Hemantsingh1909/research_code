from __future__ import annotations

import hashlib
import ast
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, Protocol

from pydantic import BaseModel, Field

from research_framework.experiments.task_dataset import (
    AcceptanceTest,
    AdapterSpec,
    BenchmarkTask,
    CallableInvocation,
)


TestStatus = Literal[
    "passed",
    "failed",
    "skipped",
    "unsupported",
    "infrastructure_error",
]


class TestResult(BaseModel):
    test_id: str
    requirement_ids: list[str]
    status: TestStatus
    expected: Any = None
    actual: Any = None
    error: str | None = None
    stdout: str = ""
    stderr: str = ""
    exit_code: int | None = None
    execution_time_seconds: float = 0.0
    timeout: bool = False


class StaticAnalysisResult(BaseModel):
    tool: str
    version: str | None = None
    command: list[str]
    returncode: int | None
    findings: list[dict[str, object]] = Field(default_factory=list)
    stdout: str = ""
    stderr: str = ""


class MutationResult(BaseModel):
    status: Literal["unsupported", "completed"]
    mutants_total: int = 0
    mutants_killed: int = 0
    mutants_survived: int = 0
    mutation_score: float | None = None
    reason: str | None = None


class CallableCompliance(BaseModel):
    name: str
    required_location: str
    exists: bool
    signature_matches: bool
    expected_parameters: list[str]
    actual_parameters: list[str]
    error: str | None = None


class InterfaceComplianceReport(BaseModel):
    status: Literal["PASS", "FAIL", "UNSUPPORTED", "INFRASTRUCTURE_ERROR"]
    entry_point: str
    entry_point_exists: bool
    required_files_exist: bool
    required_callables: list[CallableCompliance]
    input_contract_status: Literal["PASS", "FAIL", "UNSUPPORTED"]
    output_contract_status: Literal["PASS", "FAIL", "UNSUPPORTED"]
    errors: list[str] = Field(default_factory=list)


class VerificationReport(BaseModel):
    experiment_id: str
    run_id: str
    task_id: str
    baseline_id: str
    generated_source_hashes: dict[str, str]
    oracle_version: str
    oracle_sha256: str
    verification_timestamp: str
    verification_duration_seconds: float
    python_version: str
    docker_image: str
    docker_digest: str | None = None
    total_tests: int
    passed_tests: int
    failed_tests: int
    skipped_tests: int
    unsupported_tests: int
    infrastructure_errors: int
    test_results: list[TestResult]
    requirement_to_test_mapping: dict[str, list[str]]
    requirement_coverage: float
    requirement_satisfaction: float
    requirements_without_test_evidence: list[str] = Field(
        default_factory=list
    )
    verification_status: Literal[
        "passed",
        "failed",
        "infrastructure_error",
        "unsupported",
    ]
    interface_compliance: InterfaceComplianceReport
    static_analysis: list[StaticAnalysisResult]
    mutation_testing: MutationResult
    raw_output: dict[str, object] = Field(default_factory=dict)


@dataclass
class DockerExecution:
    returncode: int | None
    stdout: str
    stderr: str
    execution_time_seconds: float
    timeout: bool = False
    infrastructure_error: str | None = None


class DockerRunner(Protocol):
    def run(
        self,
        command: list[str],
        *,
        timeout: int,
    ) -> DockerExecution:
        ...


class SubprocessDockerRunner:
    def run(
        self,
        command: list[str],
        *,
        timeout: int,
    ) -> DockerExecution:
        started = time.perf_counter()
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            return DockerExecution(
                returncode=result.returncode,
                stdout=result.stdout,
                stderr=result.stderr,
                execution_time_seconds=time.perf_counter() - started,
            )
        except subprocess.TimeoutExpired as exc:
            return DockerExecution(
                returncode=None,
                stdout=exc.stdout or "",
                stderr=exc.stderr or "",
                execution_time_seconds=time.perf_counter() - started,
                timeout=True,
                infrastructure_error="Docker execution timed out",
            )
        except OSError as exc:
            return DockerExecution(
                returncode=None,
                stdout="",
                stderr=str(exc),
                execution_time_seconds=time.perf_counter() - started,
                infrastructure_error=f"Docker infrastructure failure: {exc}",
            )


class TestAdapter(Protocol):
    def execute(
        self,
        test: AcceptanceTest,
        source_dir: Path,
    ) -> tuple[Any, str | None]:
        ...


def _exception_name(exc: Exception) -> str:
    return type(exc).__name__


def _mutated_compare(operator: ast.cmpop) -> ast.cmpop:
    replacements: dict[type[ast.cmpop], type[ast.cmpop]] = {
        ast.Eq: ast.NotEq,
        ast.NotEq: ast.Eq,
        ast.Lt: ast.Gt,
        ast.LtE: ast.GtE,
        ast.Gt: ast.Lt,
        ast.GtE: ast.LtE,
        ast.Is: ast.IsNot,
        ast.IsNot: ast.Is,
    }
    replacement = replacements.get(type(operator))
    if replacement is None:
        return operator
    return replacement()


class PythonCallableAdapter:
    def __init__(self, spec: AdapterSpec) -> None:
        self.spec = spec

    def execute(
        self,
        test: AcceptanceTest,
        source_dir: Path,
    ) -> tuple[Any, str | None]:
        entry_point = source_dir / self.spec.entry_point
        if not entry_point.is_file():
            raise FileNotFoundError(
                f"Missing application entry point: {entry_point}"
            )

        import importlib.util

        module_name = f"benchmark_{hashlib.sha256(str(entry_point).encode()).hexdigest()[:12]}"
        spec = importlib.util.spec_from_file_location(module_name, entry_point)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load entry point: {entry_point}")
        module = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(source_dir))
        try:
            spec.loader.exec_module(module)
        finally:
            sys.path.remove(str(source_dir))

        try:
            for action in test.setup:
                if action.action == "write_file":
                    path = Path(action.path)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(action.content, encoding="utf-8")

            captures: dict[str, Any] = {}
            result: Any = None
            steps = test.operation_sequence
            if not steps:
                operation = self.spec.operation_map.get(
                    test.operation,
                    test.operation,
                )
                steps = [
                    CallableInvocation(
                        callable_name=operation,
                        input=test.input,
                    )
                ]

            for step in steps:
                callable_object = getattr(module, step.callable_name, None)
                if callable_object is None or not callable(callable_object):
                    raise AttributeError(
                        f"Missing callable operation: "
                        f"{step.callable_name}"
                    )
                result = callable_object(**step.input)
                if step.mutate_result == "clear":
                    result.clear()
                if step.capture:
                    captures[step.capture] = result
                if step.result_transform == "first":
                    result = result[0]
                elif step.result_transform == "titles":
                    result = [item["title"] for item in result]

            if captures:
                result = captures
            if test.result_source == "file":
                result = Path(test.result_path).read_text(encoding="utf-8")
            return result, None
        except Exception as exc:
            return None, f"{type(exc).__name__}: {exc}"


class CLIAdapter:
    def __init__(self, spec: AdapterSpec) -> None:
        self.spec = spec

    def execute(
        self,
        test: AcceptanceTest,
        source_dir: Path,
    ) -> tuple[Any, str | None]:
        entry_point = source_dir / self.spec.entry_point
        if not entry_point.is_file():
            raise FileNotFoundError(
                f"Missing application entry point: {entry_point}"
            )
        command = [sys.executable, str(entry_point)]
        command.extend(str(value) for value in test.input.values())
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        if result.returncode != 0:
            return None, f"Application exited with code {result.returncode}: {result.stderr}"
        return result.stdout.strip(), None


class JSONAdapter:
    def __init__(self, spec: AdapterSpec) -> None:
        self.spec = spec

    def execute(
        self,
        test: AcceptanceTest,
        source_dir: Path,
    ) -> tuple[Any, str | None]:
        entry_point = source_dir / self.spec.entry_point
        if not entry_point.is_file():
            raise FileNotFoundError(
                f"Missing application entry point: {entry_point}"
            )
        result = subprocess.run(
            [sys.executable, str(entry_point)],
            input=json.dumps(test.input),
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        if result.returncode != 0:
            return None, f"Application exited with code {result.returncode}: {result.stderr}"
        try:
            return json.loads(result.stdout), None
        except json.JSONDecodeError as exc:
            return None, f"Invalid JSON output: {exc.msg}"


class RESTAdapter:
    def __init__(self, spec: AdapterSpec) -> None:
        self.spec = spec

    def execute(
        self,
        test: AcceptanceTest,
        source_dir: Path,
    ) -> tuple[Any, str | None]:
        _ = source_dir
        if not self.spec.base_url:
            raise ValueError("REST adapter requires base_url")
        url = self.spec.base_url.rstrip("/") + "/" + test.operation.lstrip("/")
        request = urllib.request.Request(
            url,
            data=json.dumps(test.input).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method=self.spec.method,
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8")), None
        except Exception as exc:
            return None, f"{_exception_name(exc)}: {exc}"


def _adapter(spec: AdapterSpec) -> TestAdapter:
    adapters: dict[str, type[TestAdapter]] = {
        "python_callable": PythonCallableAdapter,
        "cli": CLIAdapter,
        "json": JSONAdapter,
        "rest": RESTAdapter,
    }
    adapter_type = adapters.get(spec.adapter_type)
    if adapter_type is None:
        raise ValueError(f"Unsupported adapter type: {spec.adapter_type}")
    return adapter_type(spec)


def _source_hashes(source_dir: Path) -> dict[str, str]:
    return {
        str(path.relative_to(source_dir)): hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        for path in sorted(source_dir.rglob("*"))
        if path.is_file()
    }


def _signature_from_string(signature: str) -> tuple[list[str], str | None]:
    parsed = ast.parse(f"def {signature}:\n    pass")
    function = parsed.body[0]
    if not isinstance(function, ast.FunctionDef):
        raise ValueError("Invalid function signature")
    parameters = [
        argument.arg
        for argument in (
            function.args.posonlyargs
            + function.args.args
            + function.args.kwonlyargs
        )
    ]
    return parameters, (
        _normalize_annotation(function.returns)
        if function.returns is not None
        else None
    )


def _function_signature(
    source_file: Path,
    function_name: str,
) -> tuple[list[str], str | None] | None:
    tree = ast.parse(source_file.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name != function_name:
                continue
            parameters = [
                argument.arg
                for argument in (
                    node.args.posonlyargs
                    + node.args.args
                    + node.args.kwonlyargs
                )
            ]
            return parameters, (
                _normalize_annotation(node.returns)
                if node.returns is not None
                else None
            )
    for node in tree.body:
        if not isinstance(node, ast.ImportFrom) or node.module is None:
            continue
        if not any(
            alias.asname or alias.name == function_name
            for alias in node.names
        ):
            continue
        imported_file = source_file.parent / f"{node.module}.py"
        if imported_file.is_file():
            imported = _function_signature(imported_file, function_name)
            if imported is not None:
                return imported
    return None


def _normalize_annotation(annotation: ast.expr | None) -> str | None:
    if annotation is None:
        return None
    if isinstance(annotation, ast.Subscript):
        base = ast.unparse(annotation.value)
        if base in {"typing.Optional", "Optional"}:
            inner = _normalize_annotation(annotation.slice)
            return f"{inner}|None" if inner else "None"
        if base in {
            "typing.Dict",
            "Dict",
            "typing.List",
            "List",
        }:
            return "dict" if "Dict" in base else "list"
        return _normalize_annotation(annotation.value)
    if isinstance(annotation, ast.BinOp) and isinstance(
        annotation.op,
        ast.BitOr,
    ):
        values = {
            _normalize_annotation(annotation.left),
            _normalize_annotation(annotation.right),
        }
        return "|".join(sorted(value for value in values if value))
    normalized = ast.unparse(annotation)
    aliases = {
        "typing.Dict": "dict",
        "Dict": "dict",
        "typing.List": "list",
        "List": "list",
    }
    return aliases.get(normalized, normalized)


def _interface_compliance(
    task: BenchmarkTask,
    source_dir: Path,
) -> InterfaceComplianceReport:
    adapter = task.adapter
    if adapter is None:
        return InterfaceComplianceReport(
            status="UNSUPPORTED",
            entry_point="",
            entry_point_exists=False,
            required_files_exist=False,
            required_callables=[],
            input_contract_status="UNSUPPORTED",
            output_contract_status="UNSUPPORTED",
            errors=["Task does not define an explicit adapter contract"],
        )

    entry_point = source_dir / adapter.entry_point
    entry_point_exists = entry_point.is_file()
    errors: list[str] = []
    callables: list[CallableCompliance] = []

    if not entry_point_exists:
        errors.append(f"Missing required entry point: {adapter.entry_point}")

    expected_signatures: dict[str, tuple[list[str], str | None]] = {}
    for interface in task.public_interface:
        try:
            expected_signatures[interface.name] = _signature_from_string(
                interface.signature
            )
        except (SyntaxError, ValueError) as exc:
            errors.append(
                f"Invalid public interface signature for "
                f"{interface.name}: {exc}"
            )

    operation_names = set(adapter.operation_map.values())
    required_names = (
        {
            interface.name for interface in task.public_interface
        } | operation_names
        if adapter.adapter_type == "python_callable"
        else set()
    )

    for name in sorted(required_names):
        expected = expected_signatures.get(name)
        if expected is None:
            test = next(
                (
                    test
                    for test in task.acceptance_tests
                    if adapter.operation_map.get(test.operation) == name
                ),
                None,
            )
            expected = (
                (list(test.input.keys()), None)
                if test is not None
                else ([], None)
            )

        actual = None
        if entry_point_exists:
            try:
                actual = _function_signature(entry_point, name)
            except (OSError, SyntaxError) as exc:
                errors.append(
                    f"Cannot inspect required callable {name}: {exc}"
                )
        signature_matches = (
            actual is not None
            and actual[0] == expected[0]
            and (
                expected[1] is None
                or actual[1] == expected[1]
            )
        )
        callables.append(
            CallableCompliance(
                name=name,
                required_location=adapter.entry_point,
                exists=actual is not None,
                signature_matches=signature_matches,
                expected_parameters=expected[0],
                actual_parameters=actual[0] if actual else [],
                error=(
                    None
                    if signature_matches
                    else f"Required callable {name} is missing or has an "
                    "incorrect signature"
                ),
            )
        )

    input_contract_status = (
        "PASS"
        if (
            entry_point_exists
            and all(
                item.exists and item.signature_matches
                for item in callables
            )
        )
        else "FAIL"
    )
    output_contract_status = (
        "PASS"
        if all(
            test.expected_output is not None
            or test.expected_error is not None
            for test in task.acceptance_tests
        )
        else "FAIL"
    )
    status: Literal["PASS", "FAIL", "UNSUPPORTED", "INFRASTRUCTURE_ERROR"]
    if not entry_point_exists or input_contract_status == "FAIL":
        status = "FAIL"
    elif output_contract_status == "FAIL":
        status = "FAIL"
    else:
        status = "PASS"

    return InterfaceComplianceReport(
        status=status,
        entry_point=adapter.entry_point,
        entry_point_exists=entry_point_exists,
        required_files_exist=entry_point_exists,
        required_callables=callables,
        input_contract_status=input_contract_status,
        output_contract_status=output_contract_status,
        errors=errors,
    )


def _oracle_hash(task: BenchmarkTask) -> str:
    return hashlib.sha256(
        task.model_dump_json().encode("utf-8")
    ).hexdigest()


def _test_result(
    test: AcceptanceTest,
    *,
    status: TestStatus,
    expected: Any,
    actual: Any = None,
    error: str | None = None,
) -> TestResult:
    return TestResult(
        test_id=test.test_id,
        requirement_ids=test.requirement_ids,
        status=status,
        expected=expected,
        actual=actual,
        error=error,
    )


def _run_static_analysis(source_dir: Path) -> list[StaticAnalysisResult]:
    results: list[StaticAnalysisResult] = []
    for tool in ("ruff", "bandit"):
        command = [
            sys.executable,
            "-m",
            tool,
            "check",
            "--output-format=json",
            str(source_dir),
        ]
        if tool == "bandit":
            command = [
                sys.executable,
                "-m",
                tool,
                "-q",
                "-f",
                "json",
                "-r",
                str(source_dir),
            ]
        try:
            run = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            findings: list[dict[str, object]] = []
            if tool in {"bandit", "ruff"}:
                try:
                    payload = json.loads(run.stdout)
                    findings = (
                        payload.get("results", [])
                        if tool == "bandit"
                        else payload
                    )
                except json.JSONDecodeError:
                    findings = []
            results.append(
                StaticAnalysisResult(
                    tool=tool,
                    command=command,
                    returncode=run.returncode,
                    findings=findings,
                    stdout=run.stdout,
                    stderr=run.stderr,
                )
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            results.append(
                StaticAnalysisResult(
                    tool=tool,
                    command=command,
                    returncode=None,
                    stderr=str(exc),
                )
            )
    return results


def _requirement_metrics(
    task: BenchmarkTask,
    results: list[TestResult],
) -> tuple[float, float]:
    outcome = {result.test_id: result.status for result in results}
    covered = 0
    satisfied = 0
    requirement_ids = {
        item.requirement_id
        for item in (
            task.functional_requirements
            + task.non_functional_requirements
        )
    }
    for requirement_id in requirement_ids:
        test_ids = task.requirement_test_mapping.get(requirement_id, [])
        evidence = [
            outcome[test_id]
            for test_id in test_ids
            if test_id in outcome
            and outcome[test_id] in {"passed", "failed"}
        ]
        if evidence:
            covered += 1
        if evidence and all(status == "passed" for status in evidence):
            satisfied += 1

    total = len(requirement_ids)
    return (
        covered / total if total else 0.0,
        satisfied / total if total else 0.0,
    )


class GenericVerifier:
    """Task-aware independent verifier using explicit adapter contracts."""

    docker_image = "python:3.11-slim"

    def __init__(
        self,
        *,
        docker_runner: DockerRunner | None = None,
        use_docker: bool = True,
        timeout: int = 120,
    ) -> None:
        self.docker_runner = docker_runner or SubprocessDockerRunner()
        self.use_docker = use_docker
        self.timeout = timeout

    def verify(
        self,
        task: BenchmarkTask,
        generated_source_dir: Path,
        *,
        baseline_id: str,
        experiment_id: str,
        run_id: str,
        output_path: Path | None = None,
    ) -> VerificationReport:
        verification_started = time.perf_counter()
        if not isinstance(task, BenchmarkTask):
            raise ValueError("Invalid task specification")
        if not generated_source_dir.is_dir():
            raise ValueError(
                f"Generated source directory does not exist: "
                f"{generated_source_dir}"
            )
        if not task.acceptance_tests:
            raise ValueError("Task has no acceptance oracle")
        if any(
            not isinstance(test, AcceptanceTest)
            for test in task.acceptance_tests
        ):
            raise ValueError("Malformed acceptance oracle")

        test_results: list[TestResult] = []
        raw_output: dict[str, object] = {}
        adapter: TestAdapter | None = None

        interface_compliance = _interface_compliance(task, generated_source_dir)

        if task.adapter is None:
            for test in task.acceptance_tests:
                test_results.append(
                    _test_result(
                        test,
                        status="unsupported",
                        expected=test.expected_output,
                        error="Task does not define an explicit adapter contract",
                    )
                )
        elif interface_compliance.status != "PASS":
            for test in task.acceptance_tests:
                test_results.append(
                    _test_result(
                        test,
                        status="unsupported",
                        expected=test.expected_output,
                        error="Interface compliance failed; functional "
                        "execution was not attempted",
                    )
                )
        else:
            adapter = _adapter(task.adapter)
            for test in task.acceptance_tests:
                started = time.perf_counter()
                try:
                    if self.use_docker:
                        execution = self._docker_execute(
                            task.adapter,
                            test,
                            generated_source_dir,
                        )
                        raw_output[test.test_id] = {
                            "returncode": execution.returncode,
                            "stdout": execution.stdout,
                            "stderr": execution.stderr,
                            "timeout": execution.timeout,
                            "infrastructure_error": execution.infrastructure_error,
                        }
                        if execution.infrastructure_error:
                            test_results.append(
                                TestResult(
                                    test_id=test.test_id,
                                    requirement_ids=test.requirement_ids,
                                    status="infrastructure_error",
                                    expected=test.expected_output,
                                    error=execution.infrastructure_error,
                                    stdout=execution.stdout,
                                    stderr=execution.stderr,
                                    exit_code=execution.returncode,
                                    execution_time_seconds=execution.execution_time_seconds,
                                    timeout=execution.timeout,
                                )
                            )
                            continue
                        if execution.returncode != 0:
                            test_results.append(
                                TestResult(
                                    test_id=test.test_id,
                                    requirement_ids=test.requirement_ids,
                                    status="failed",
                                    expected=test.expected_output,
                                    error="Application exited with a non-zero code",
                                    stdout=execution.stdout,
                                    stderr=execution.stderr,
                                    exit_code=execution.returncode,
                                    execution_time_seconds=execution.execution_time_seconds,
                                )
                            )
                            continue
                        try:
                            payload = json.loads(execution.stdout)
                            actual = payload.get("actual")
                            error = payload.get("error")
                        except json.JSONDecodeError as exc:
                            test_results.append(
                                TestResult(
                                    test_id=test.test_id,
                                    requirement_ids=test.requirement_ids,
                                    status="infrastructure_error",
                                    expected=test.expected_output,
                                    error=f"Invalid verifier output: {exc.msg}",
                                    stdout=execution.stdout,
                                    stderr=execution.stderr,
                                    exit_code=execution.returncode,
                                )
                            )
                            continue
                    else:
                        actual, error = adapter.execute(
                            test,
                            generated_source_dir,
                        )
                    expected = (
                        test.expected_error
                        if test.expected_error is not None
                        else test.expected_output
                    )
                    if test.expected_error is not None:
                        status: TestStatus = (
                            "passed"
                            if error is not None
                            and test.expected_error in error
                            else "failed"
                        )
                    else:
                        status = (
                            "passed"
                            if error is None and actual == test.expected_output
                            else "failed"
                        )
                    test_results.append(
                        TestResult(
                            test_id=test.test_id,
                            requirement_ids=test.requirement_ids,
                            status=status,
                            expected=expected,
                            actual=actual,
                            error=error,
                            execution_time_seconds=time.perf_counter() - started,
                        )
                    )
                except Exception as exc:
                    test_results.append(
                        TestResult(
                            test_id=test.test_id,
                            requirement_ids=test.requirement_ids,
                            status="failed",
                            expected=test.expected_output,
                            error=f"{type(exc).__name__}: {exc}",
                            execution_time_seconds=time.perf_counter() - started,
                        )
                    )

        coverage, satisfaction = _requirement_metrics(task, test_results)
        requirement_ids = {
            item.requirement_id
            for item in (
                task.functional_requirements
                + task.non_functional_requirements
            )
        }
        evidence_test_ids = {
            result.test_id
            for result in test_results
            if result.status in {"passed", "failed"}
        }
        missing_requirements = sorted(
            requirement_id
            for requirement_id in requirement_ids
            if not (
                set(task.requirement_test_mapping.get(requirement_id, []))
                & evidence_test_ids
            )
        )
        status_counts = {
            status: sum(
                result.status == status for result in test_results
            )
            for status in (
                "passed",
                "failed",
                "skipped",
                "unsupported",
                "infrastructure_error",
            )
        }
        if interface_compliance.status == "FAIL":
            verification_status = "failed"
        elif status_counts["infrastructure_error"]:
            verification_status = "infrastructure_error"
        elif status_counts["unsupported"]:
            verification_status = "unsupported"
        elif status_counts["failed"]:
            verification_status = "failed"
        else:
            verification_status = "passed"

        report = VerificationReport(
            experiment_id=experiment_id,
            run_id=run_id,
            task_id=task.task_id,
            baseline_id=baseline_id,
            generated_source_hashes=_source_hashes(generated_source_dir),
            oracle_version=task.schema_version,
            oracle_sha256=_oracle_hash(task),
            verification_timestamp=datetime.now(timezone.utc).isoformat(),
            verification_duration_seconds=(
                time.perf_counter() - verification_started
            ),
            python_version=sys.version.split()[0],
            docker_image=self.docker_image,
            total_tests=len(test_results),
            passed_tests=status_counts["passed"],
            failed_tests=status_counts["failed"],
            skipped_tests=status_counts["skipped"],
            unsupported_tests=status_counts["unsupported"],
            infrastructure_errors=status_counts["infrastructure_error"],
            test_results=test_results,
            requirement_to_test_mapping=task.requirement_test_mapping,
            requirement_coverage=coverage,
            requirement_satisfaction=satisfaction,
            requirements_without_test_evidence=missing_requirements,
            verification_status=verification_status,
            interface_compliance=interface_compliance,
            static_analysis=_run_static_analysis(generated_source_dir),
            mutation_testing=self._mutation_report(
                task,
                generated_source_dir,
                adapter,
            ),
            raw_output=raw_output,
        )

        if output_path is not None:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                report.model_dump_json(indent=2),
                encoding="utf-8",
            )
        return report

    def assess_interface(
        self,
        task: BenchmarkTask,
        generated_source_dir: Path,
    ) -> InterfaceComplianceReport:
        """Assess only the declared interface contract."""

        if not isinstance(task, BenchmarkTask):
            raise ValueError("Invalid task specification")
        if not generated_source_dir.is_dir():
            raise ValueError(
                f"Generated source directory does not exist: "
                f"{generated_source_dir}"
            )
        return _interface_compliance(task, generated_source_dir)

    def _mutation_report(
        self,
        task: BenchmarkTask,
        source_dir: Path,
        adapter: TestAdapter | None,
    ) -> MutationResult:
        if adapter is None:
            return MutationResult(
                status="unsupported",
                reason="Mutation testing requires an explicit adapter",
            )

        mutants: list[tuple[Path, str]] = []
        for source_file in sorted(source_dir.rglob("*.py")):
            try:
                tree = ast.parse(source_file.read_text(encoding="utf-8"))
            except (SyntaxError, OSError):
                continue
            for index, node in enumerate(ast.walk(tree)):
                if isinstance(node, ast.Compare):
                    replacement = ast.copy_location(
                        ast.Compare(
                            left=node.left,
                            ops=[_mutated_compare(node.ops[0])],
                            comparators=node.comparators,
                        ),
                        node,
                    )
                    mutant_tree = ast.parse(
                        source_file.read_text(encoding="utf-8")
                    )
                    for candidate in ast.walk(mutant_tree):
                        if (
                            isinstance(candidate, ast.Compare)
                            and candidate.lineno == node.lineno
                            and candidate.col_offset == node.col_offset
                        ):
                            candidate.ops = replacement.ops
                            break
                    mutants.append(
                        (
                            source_file,
                            ast.unparse(mutant_tree),
                        )
                    )
                    if index >= 100:
                        break

        if not mutants:
            return MutationResult(
                status="unsupported",
                reason="No applicable generic mutants were generated",
            )

        killed = 0
        survived = 0
        with tempfile.TemporaryDirectory(prefix="phase5-mutant-") as temp:
            temp_root = Path(temp)
            for mutant_index, (source_file, content) in enumerate(mutants):
                mutant_dir = temp_root / f"mutant-{mutant_index}"
                for file in source_dir.rglob("*"):
                    if file.is_file():
                        relative = file.relative_to(source_dir)
                        destination = mutant_dir / relative
                        destination.parent.mkdir(parents=True, exist_ok=True)
                        destination.write_bytes(file.read_bytes())
                relative = source_file.relative_to(source_dir)
                (mutant_dir / relative).write_text(
                    content,
                    encoding="utf-8",
                )

                mutant_killed = False
                for test in task.acceptance_tests:
                    try:
                        actual, error = adapter.execute(test, mutant_dir)
                        passed = (
                            error is not None
                            and test.expected_error is not None
                            and test.expected_error in error
                        ) or (
                            error is None
                            and test.expected_error is None
                            and actual == test.expected_output
                        )
                    except Exception:
                        passed = test.expected_error is not None
                    if not passed:
                        mutant_killed = True
                        break
                if mutant_killed:
                    killed += 1
                else:
                    survived += 1

        total = killed + survived
        return MutationResult(
            status="completed",
            mutants_total=total,
            mutants_killed=killed,
            mutants_survived=survived,
            mutation_score=killed / total if total else None,
        )

    def _docker_execute(
        self,
        spec: AdapterSpec,
        test: AcceptanceTest,
        source_dir: Path,
    ) -> DockerExecution:
        harness = Path(__file__).with_name("docker_harness.py").resolve()
        source_dir = source_dir.resolve()
        command = [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--memory",
            "512m",
            "--cpus",
            "1",
            "--pids-limit",
            "64",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--read-only",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=64m",
            "--user",
            "65534:65534",
            "-v",
            f"{source_dir}:/workspace:ro",
            "-v",
            f"{harness}:/harness.py:ro",
            "-w",
            "/tmp",
            "-e",
            f"ADAPTER_JSON={json.dumps(spec.model_dump(mode='json'))}",
            "-e",
            f"TEST_JSON={json.dumps(test.model_dump(mode='json'))}",
            self.docker_image,
            "python",
            "/harness.py",
        ]
        return self.docker_runner.run(command, timeout=self.timeout)
