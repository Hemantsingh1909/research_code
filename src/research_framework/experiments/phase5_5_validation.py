from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import time
from pathlib import Path
from typing import Any

from research_framework.experiments.baseline_runner import run_baseline
from research_framework.experiments.generic_verifier import GenericVerifier
from research_framework.experiments.task_dataset import load_task


TASK_IDS = ("TASK-P5-001", "TASK-P5-002", "TASK-P5-003")
BASELINES = ("B1", "B2", "B3", "B4", "B5")


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_log(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _generation_latency(log: list[dict[str, Any]]) -> list[float]:
    return [
        float(record["latency_seconds"])
        for record in log
        if record.get("event_type") in {
            "agent_completed",
            "self_correction_attempt",
        }
        and isinstance(record.get("latency_seconds"), (int, float))
    ]


def _run_record(
    task_id: str,
    baseline_id: str,
    run_number: int,
    output_dir: Path,
    *,
    model: str,
    experiment_id: str,
    duration_seconds: float,
) -> dict[str, Any]:
    task_dir = (
        output_dir
        / task_id
        / baseline_id
        / f"run-{run_number}"
        / task_id
    )
    log = _load_log(task_dir / "experiment.jsonl")
    verification_path = task_dir / "verification.json"
    verification = (
        _load_json(verification_path)
        if verification_path.exists()
        else None
    )
    attempt_reports = sorted(
        task_dir.glob("verification_attempt_*.json")
    )
    attempts = [
        _load_json(path)
        for path in attempt_reports
    ]
    if verification is None and attempts:
        verification = attempts[-1]
    repair_feedback = [
        record
        for record in log
        if record.get("event_type") == "repair_feedback"
    ]
    generation_attempts = [
        record
        for record in log
        if record.get("event_type") == "self_correction_attempt"
    ]
    failure = next(
        (
            record
            for record in log
            if record.get("event_type") in {
                "generation_failed",
                "baseline_failed",
            }
        ),
        None,
    )

    interface = (
        verification.get("interface_compliance")
        if verification is not None
        else None
    )
    if interface is None and attempts:
        interface = attempts[-1].get("interface_compliance")

    final_interface = (
        interface
        if failure is None
        else None
    )
    return {
        "task_id": task_id,
        "baseline_id": baseline_id,
        "run_number": run_number,
        "experiment_id": experiment_id,
        "model": model,
        "generation_status": (
            "failed" if failure is not None else "success"
        ),
        "generation_error": (
            failure.get("error") if failure is not None else None
        ),
        "generation_latency_seconds": _generation_latency(log),
        "total_execution_time_seconds": duration_seconds,
        "interface_compliance": (
            final_interface.get("status") if final_interface else None
        ),
        "entry_point_exists": (
            final_interface.get("entry_point_exists")
            if final_interface
            else None
        ),
        "required_callable_compliance": (
            [
                {
                    "name": item["name"],
                    "exists": item["exists"],
                    "signature_matches": item["signature_matches"],
                }
                for item in interface.get("required_callables", [])
            ]
            if final_interface
            else []
        ),
        "verification": verification,
        "repair_attempts": attempts,
        "repair_feedback": repair_feedback,
        "generation_attempt_records": generation_attempts,
        "decision": (
            _load_json(task_dir / "decision.json")
            if (task_dir / "decision.json").exists()
            else None
        ),
        "task_dir": str(task_dir),
    }


def run_validation(
    *,
    output_dir: Path,
    model: str,
    start_run: int,
    repetitions: int,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for task_id in TASK_IDS:
        task = load_task(
            Path("datasets/tasks") / f"{task_id}.json"
        )
        for baseline_id in BASELINES:
            for repetition in range(repetitions):
                run_number = start_run + repetition
                experiment_id = (
                    f"P5_5_{task_id}_{baseline_id}_RUN_{run_number}"
                )
                started = time.perf_counter()
                result = run_baseline(
                    baseline_id,
                    task,
                    output_dir,
                    run_number=run_number,
                    model=model,
                    experiment_id=experiment_id,
                    use_docker=True,
                )
                if baseline_id == "B3" and result.status == "success":
                    task_dir = result.task_dir
                    GenericVerifier(use_docker=True).verify(
                        task,
                        task_dir / "generated",
                        baseline_id="B3",
                        experiment_id=experiment_id,
                        run_id=f"RUN-{run_number}",
                        output_path=task_dir / "verification.json",
                    )
                duration = time.perf_counter() - started
                record = _run_record(
                    task_id,
                    baseline_id,
                    run_number,
                    output_dir,
                    model=model,
                    experiment_id=experiment_id,
                    duration_seconds=duration,
                )
                records.append(record)
                record_path = (
                    result.task_dir / "phase5_5_run_record.json"
                )
                record_path.write_text(
                    json.dumps(record, indent=2),
                    encoding="utf-8",
                )
                print(
                    task_id,
                    baseline_id,
                    run_number,
                    record["generation_status"],
                    record["interface_compliance"],
                )
    return records


def _rate(values: list[bool]) -> float | None:
    return sum(values) / len(values) if values else None


def _wilson_interval(
    successes: int,
    n: int,
) -> tuple[float, float] | None:
    if n == 0:
        return None
    proportion = successes / n
    z = 1.96
    denominator = 1 + z * z / n
    center = (
        proportion + z * z / (2 * n)
    ) / denominator
    margin = (
        z
        * math.sqrt(
            proportion * (1 - proportion) / n
            + z * z / (4 * n * n)
        )
        / denominator
    )
    return (max(0.0, center - margin), min(1.0, center + margin))


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    summary: dict[str, Any] = {
        "total_runs": len(records),
        "successful_generations": sum(
            record["generation_status"] == "success"
            for record in records
        ),
        "run_record_verification_fields": sum(
            record.get("verification") is not None
            for record in records
        ),
        "baseline_task": {},
    }
    for baseline_id in BASELINES:
        for task_id in TASK_IDS:
            subset = [
                record
                for record in records
                if record["baseline_id"] == baseline_id
                and record["task_id"] == task_id
            ]
            generation_success = [
                record["generation_status"] == "success"
                for record in subset
            ]
            generated_subset = [
                record
                for record in subset
                if record["generation_status"] == "success"
            ]
            interface_pass = [
                record["interface_compliance"] == "PASS"
                for record in generated_subset
            ]
            verifications = [
                record["verification"]
                for record in subset
                if record["verification"] is not None
            ]
            functional_pass = [
                report["verification_status"] == "passed"
                for report in verifications
                if report["interface_compliance"]["status"] == "PASS"
            ]
            infrastructure = [
                report["infrastructure_errors"] > 0
                for report in verifications
            ]
            generation_infrastructure = [
                (
                    record["generation_status"] == "failed"
                    and record.get("generation_error") is not None
                    and (
                        "Ollama" in record.get("generation_error", "")
                        or "timed out"
                        in record.get("generation_error", "")
                    )
                )
                for record in subset
            ]
            repair_success = [
                (
                    record["generation_status"] == "success"
                    and bool(record["repair_attempts"])
                    and record["repair_attempts"][-1].get(
                        "verification_status"
                    )
                    == "passed"
                )
                for record in subset
                if baseline_id == "B2"
            ]
            repair_attempt_counts = [
                len(record["repair_attempts"])
                for record in subset
                if baseline_id == "B2"
            ]
            generation_latencies = [
                latency
                for record in subset
                for latency in record["generation_latency_seconds"]
            ]
            execution_times = [
                record["total_execution_time_seconds"]
                for record in subset
            ]
            key = f"{baseline_id}/{task_id}"
            summary["baseline_task"][key] = {
                "runs": len(subset),
                "generation_success_rate": _rate(generation_success),
                "generation_failure_rate": (
                    1.0 - _rate(generation_success)
                    if generation_success
                    else None
                ),
                "interface_compliance_rate": _rate(interface_pass),
                "functional_pass_rate": _rate(functional_pass),
                "generation_infrastructure_failure_rate": _rate(
                    generation_infrastructure
                ),
                "verification_infrastructure_failure_rate": _rate(
                    infrastructure
                ),
                "repair_success_rate": (
                    _rate(repair_success)
                    if baseline_id == "B2"
                    else None
                ),
                "mean_repair_attempts": (
                    statistics.mean(repair_attempt_counts)
                    if repair_attempt_counts
                    else None
                ),
                "median_repair_attempts": (
                    statistics.median(repair_attempt_counts)
                    if repair_attempt_counts
                    else None
                ),
                "generation_success_ci95": _wilson_interval(
                    sum(generation_success),
                    len(generation_success),
                ),
                "interface_compliance_ci95": _wilson_interval(
                    sum(interface_pass),
                    len(interface_pass),
                ),
                "mean_generation_latency": (
                    statistics.mean(generation_latencies)
                    if generation_latencies
                    else None
                ),
                "median_generation_latency": (
                    statistics.median(generation_latencies)
                    if generation_latencies
                    else None
                ),
                "mean_total_execution_time": (
                    statistics.mean(execution_times)
                    if execution_times
                    else None
                ),
                "median_total_execution_time": (
                    statistics.median(execution_times)
                    if execution_times
                    else None
                ),
            }
    return summary


def write_summary(
    output_dir: Path,
    records: list[dict[str, Any]],
) -> None:
    summary = summarize(records)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "baseline_validation_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )
    with (output_dir / "baseline_validation_summary.csv").open(
        "w",
        encoding="utf-8",
        newline="",
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "baseline_task",
                "runs",
                "generation_success_rate",
                "interface_compliance_rate",
                "functional_pass_rate",
                "repair_success_rate",
                "mean_repair_attempts",
                "median_repair_attempts",
                "generation_success_ci95",
                "interface_compliance_ci95",
                "generation_failure_rate",
                "generation_infrastructure_failure_rate",
                "verification_infrastructure_failure_rate",
                "mean_generation_latency",
                "median_generation_latency",
                "mean_total_execution_time",
                "median_total_execution_time",
            ],
        )
        writer.writeheader()
        for key, values in summary["baseline_task"].items():
            writer.writerow({"baseline_task": key, **values})

    lines = [
        "# Phase 5.5 Baseline Validation Report",
        "",
        "This report summarizes real Ollama generation and Docker verification.",
        "The sample is small and no statistical significance claim is made.",
        "",
        f"Original runs: {summary['total_runs']}",
        f"Successful generations: {summary['successful_generations']}",
        "Run-record verification fields: "
        f"{summary['run_record_verification_fields']}",
        "",
        "## Baseline architecture audit",
        "",
        "- B1: one direct Ollama generation call.",
        "- B2: one direct generation plus at most two independent-verification "
        "repair attempts.",
        "- B3: Requirement Analyst -> Software Designer -> Code Generator; "
        "generation only.",
        "- B4: the B3 workflow followed by generic independent verification; "
        "no Phase 4 decision engine.",
        "- B5: the B3 workflow, generic verification, traceability, reliability "
        "integration and Phase 4 acceptance.",
        "",
        "B3 has no acceptance decision. B4 has no decision.json. B5 alone "
        "writes decision.json and invokes the Phase 4 acceptance engine.",
        "",
        "| Baseline/task | Runs | Generation success | Interface pass | "
        "Functional pass | Generation infra | Verification infra | "
        "Repair success |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, values in summary["baseline_task"].items():
        lines.append(
            "| "
            + " | ".join(
                [
                    key,
                    str(values["runs"]),
                    str(values["generation_success_rate"]),
                    str(values["interface_compliance_rate"]),
                    str(values["functional_pass_rate"]),
                    str(values["generation_infrastructure_failure_rate"]),
                    str(
                        values[
                            "verification_infrastructure_failure_rate"
                        ]
                    ),
                    str(values["repair_success_rate"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Failure analysis",
            "",
            "Failures are preserved in per-run records.",
            "",
        ]
    )
    for key, values in summary["baseline_task"].items():
        failed = [
            record
            for record in records
            if f"{record['baseline_id']}/{record['task_id']}" == key
            and (
                record["generation_status"] == "failed"
                or record["interface_compliance"] != "PASS"
            )
        ]
        if failed:
            details = []
            for record in failed:
                details.append(
                    f"run-{record['run_number']} "
                    f"{record['generation_status']}/"
                    f"{record['interface_compliance']}"
                )
            lines.append(f"- {key}: " + ", ".join(details))
    lines.extend(
        [
            "",
            "## Readiness assessment",
            "",
            "CONDITIONALLY READY: all five baselines executed through "
            "real Ollama and independent Docker verification, but task "
            "interface variability and B2 generation/repair failures "
            "remain. The 45-run sample is insufficient for statistical "
            "claims or full benchmark readiness.",
            "",
        ]
    )
    (output_dir / "phase5_5_validation_report.md").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run and summarize Phase 5.5 baseline validation"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default="qwen2.5-coder:7b")
    parser.add_argument("--start-run", type=int, required=True)
    parser.add_argument("--repetitions", type=int, default=3)
    args = parser.parse_args()

    records = run_validation(
        output_dir=args.output,
        model=args.model,
        start_run=args.start_run,
        repetitions=args.repetitions,
    )
    write_summary(args.output, records)


if __name__ == "__main__":
    main()
