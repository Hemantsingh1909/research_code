from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class RequirementSpec(BaseModel):
    """One independently defined benchmark requirement."""

    requirement_id: str = Field(min_length=1)
    description: str = Field(min_length=1)
    acceptance_criteria: list[str] = Field(min_length=1)
    mandatory: bool = True


class InterfaceSpec(BaseModel):
    """A public operation that generated software must expose."""

    name: str = Field(min_length=1)
    kind: Literal["function", "class", "method"] = "function"
    signature: str = Field(min_length=1)
    description: str = Field(min_length=1)


class CallableInvocation(BaseModel):
    """One public callable invocation in an acceptance sequence."""

    callable_name: str = Field(min_length=1)
    input: dict[str, Any] = Field(default_factory=dict)
    capture: str | None = None
    mutate_result: Literal["clear"] | None = None
    result_transform: Literal["first", "titles"] | None = None


class SetupAction(BaseModel):
    """Independent test setup performed before public API invocation."""

    action: Literal["write_file"]
    path: str = Field(min_length=1)
    content: str


class AcceptanceTest(BaseModel):
    """A deterministic test oracle independent of generated software."""

    test_id: str = Field(min_length=1)
    requirement_ids: list[str] = Field(min_length=1)
    description: str = Field(min_length=1)
    operation: str = Field(min_length=1)
    input: dict[str, Any] = Field(default_factory=dict)
    operation_sequence: list[CallableInvocation] = Field(default_factory=list)
    setup: list[SetupAction] = Field(default_factory=list)
    result_source: Literal["return", "file"] = "return"
    result_path: str | None = None
    expected_output: Any = None
    expected_error: str | None = None

    @model_validator(mode="after")
    def validate_expected_result(self) -> AcceptanceTest:
        if self.expected_output is None and self.expected_error is None:
            raise ValueError(
                "Acceptance test requires expected_output or expected_error"
            )
        if self.result_source == "file" and not self.result_path:
            raise ValueError("File result_source requires result_path")
        return self


class EdgeCase(BaseModel):
    """A required robustness scenario."""

    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    test_id: str = Field(min_length=1)


class ErrorBehavior(BaseModel):
    """A required error-handling contract."""

    condition: str = Field(min_length=1)
    expected_error: str = Field(min_length=1)
    message: str = Field(min_length=1)


class OracleProvenance(BaseModel):
    """Provenance for an independently authored evaluation oracle."""

    source: str = Field(min_length=1)
    independent_of_generation: bool
    generated_by_model: bool = False

    @model_validator(mode="after")
    def validate_independence(self) -> OracleProvenance:
        if not self.independent_of_generation or self.generated_by_model:
            raise ValueError(
                "Benchmark oracles must be independent and not model-generated"
            )
        return self


class AdapterSpec(BaseModel):
    """An explicit generated-application invocation contract."""

    adapter_type: Literal["python_callable", "cli", "json", "rest"]
    entry_point: str = Field(min_length=1)
    operation_map: dict[str, str] = Field(default_factory=dict)
    base_url: str | None = None
    method: str = "POST"

    @model_validator(mode="after")
    def validate_adapter(self) -> AdapterSpec:
        if self.adapter_type == "rest" and not self.base_url:
            raise ValueError("REST adapters require base_url")
        if self.adapter_type != "rest" and self.base_url is not None:
            raise ValueError("Only REST adapters may define base_url")
        return self


class BenchmarkTask(BaseModel):
    """A reproducible software-engineering benchmark task."""

    schema_version: str = "1.0"
    task_id: str = Field(pattern=r"^TASK-P5-\d{3}$")
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    language: str = "Python"
    complexity: Literal["basic", "intermediate", "advanced"]
    public_interface: list[InterfaceSpec] = Field(min_length=1)
    functional_requirements: list[RequirementSpec] = Field(min_length=1)
    non_functional_requirements: list[RequirementSpec] = Field(
        default_factory=list
    )
    edge_cases: list[EdgeCase] = Field(default_factory=list)
    error_handling: list[ErrorBehavior] = Field(default_factory=list)
    acceptance_tests: list[AcceptanceTest] = Field(min_length=1)
    requirement_test_mapping: dict[str, list[str]]
    oracle_provenance: OracleProvenance
    adapter: AdapterSpec | None = None

    @model_validator(mode="after")
    def validate_references(self) -> BenchmarkTask:
        requirement_ids = {
            requirement.requirement_id
            for requirement in self.functional_requirements
        }
        requirement_ids.update(
            requirement.requirement_id
            for requirement in self.non_functional_requirements
        )
        test_ids = {test.test_id for test in self.acceptance_tests}

        if len(requirement_ids) != (
            len(self.functional_requirements)
            + len(self.non_functional_requirements)
        ):
            raise ValueError("Requirement IDs must be unique")
        if len(test_ids) != len(self.acceptance_tests):
            raise ValueError("Acceptance test IDs must be unique")

        for test in self.acceptance_tests:
            unknown = set(test.requirement_ids) - requirement_ids
            if unknown:
                raise ValueError(
                    f"Test {test.test_id} references unknown requirements: "
                    f"{sorted(unknown)}"
                )

        for requirement_id, linked_tests in self.requirement_test_mapping.items():
            if requirement_id not in requirement_ids:
                raise ValueError(
                    f"Mapping references unknown requirement: {requirement_id}"
                )
            unknown = set(linked_tests) - test_ids
            if unknown:
                raise ValueError(
                    f"Mapping for {requirement_id} references unknown tests: "
                    f"{sorted(unknown)}"
                )
            if not linked_tests:
                raise ValueError(
                    f"Requirement {requirement_id} has no acceptance test"
                )

        missing = requirement_ids - set(self.requirement_test_mapping)
        if missing:
            raise ValueError(
                f"Requirements missing test mappings: {sorted(missing)}"
            )

        for test in self.acceptance_tests:
            if test.test_id not in {
                test_id
                for linked_tests in self.requirement_test_mapping.values()
                for test_id in linked_tests
            }:
                raise ValueError(
                    f"Acceptance test {test.test_id} is not mapped"
                )
            for requirement_id in test.requirement_ids:
                if test.test_id not in self.requirement_test_mapping.get(
                    requirement_id,
                    [],
                ):
                    raise ValueError(
                        f"Test {test.test_id} is not mapped to "
                        f"requirement {requirement_id}"
                    )

        if self.adapter is not None:
            public_names = {
                interface.name for interface in self.public_interface
            }
            for test in self.acceptance_tests:
                if test.operation_sequence:
                    invalid = {
                        step.callable_name
                        for step in test.operation_sequence
                    } - public_names
                    if invalid:
                        raise ValueError(
                            f"Test {test.test_id} invokes non-public "
                            f"callables: {sorted(invalid)}"
                        )
                else:
                    direct_callable = self.adapter.operation_map.get(
                        test.operation,
                        test.operation,
                    )
                    if direct_callable not in public_names:
                        raise ValueError(
                            f"Test {test.test_id} operation "
                            f"{test.operation} does not map to a public "
                            "callable"
                        )

            invalid_map_targets = set(
                self.adapter.operation_map.values()
            ) - public_names
            if invalid_map_targets:
                raise ValueError(
                    "Adapter operation_map targets non-public callables: "
                    f"{sorted(invalid_map_targets)}"
                )

        return self


def _parse_task(path: Path) -> BenchmarkTask:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed task JSON at {path}: {exc.msg}") from exc

    return BenchmarkTask.model_validate(data)


def load_task(path: Path) -> BenchmarkTask:
    """Load and validate one task specification."""

    task = _parse_task(path)
    expected_name = f"{task.task_id}.json"
    if path.name != expected_name:
        raise ValueError(
            f"Task filename {path.name} does not match task ID "
            f"{task.task_id}; expected {expected_name}"
        )
    return task


def load_dataset(directory: Path) -> list[BenchmarkTask]:
    """Load all task JSON files, rejecting duplicate task IDs."""

    if not directory.is_dir():
        raise ValueError(f"Task dataset directory does not exist: {directory}")

    tasks: list[BenchmarkTask] = []
    seen: set[str] = set()
    for path in sorted(directory.glob("*.json")):
        task = _parse_task(path)
        if task.task_id in seen:
            raise ValueError(f"Duplicate task ID: {task.task_id}")
        seen.add(task.task_id)
        expected_name = f"{task.task_id}.json"
        if path.name != expected_name:
            raise ValueError(
                f"Task filename {path.name} does not match task ID "
                f"{task.task_id}; expected {expected_name}"
            )
        tasks.append(task)

    if not tasks:
        raise ValueError(f"No task JSON files found in {directory}")
    return tasks


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate and summarize the Phase 5 benchmark dataset"
    )
    parser.add_argument("--tasks", type=Path, required=True)
    args = parser.parse_args()

    tasks = load_dataset(args.tasks)
    print(
        json.dumps(
            {
                "task_count": len(tasks),
                "task_ids": [task.task_id for task in tasks],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
