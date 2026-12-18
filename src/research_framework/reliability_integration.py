from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from research_framework.reliability import (
    BetaReliability,
    ContextKey,
    ReliabilityRegistry,
)


MANDATORY_FIELDS = (
    "evidence_id",
    "agent_id",
    "role",
    "task_id",
    "language",
    "task_category",
    "success",
    "independently_verified",
    "verifier_id",
    "verification_source",
)

TEXT_FIELDS = (
    "evidence_id",
    "agent_id",
    "role",
    "task_id",
    "language",
    "task_category",
    "verifier_id",
    "verification_source",
)

PROVENANCE_FIELDS = (
    "provider",
    "model_name",
    "model_version",
    "model_digest",
    "original_runtime_log_recovered",
    "provenance",
)


def _context_key(record: dict[str, Any]) -> ContextKey:
    return ContextKey(
        agent_id=record["agent_id"],
        role=record["role"],
        language=record["language"],
        task_category=record["task_category"],
    )


def _validate_outcome(record: dict[str, Any]) -> tuple[ContextKey | None, str | None]:
    missing = [field for field in MANDATORY_FIELDS if field not in record]
    if missing:
        return None, f"missing mandatory fields: {', '.join(missing)}"

    for field in TEXT_FIELDS:
        value = record[field]
        if not isinstance(value, str) or not value.strip():
            return None, f"{field} must be a non-empty string"

    if type(record["success"]) is not bool:
        return None, "success must be a Boolean"

    if type(record["independently_verified"]) is not bool:
        return None, "independently_verified must be a Boolean"

    if not record["independently_verified"]:
        return None, "independently_verified must be true"

    try:
        return _context_key(record), None
    except ValueError as exc:
        return None, str(exc)


def _provenance(record: dict[str, Any]) -> dict[str, object]:
    return {
        field: record[field]
        for field in PROVENANCE_FIELDS
        if field in record
    }


def _context_report(
    registry: ReliabilityRegistry,
) -> dict[str, dict[str, object]]:
    report: dict[str, dict[str, object]] = {}

    for context, model in registry.models.items():
        context_id = (
            f"{context.agent_id}|{context.role}|"
            f"{context.language}|{context.task_category}"
        )
        evidence_ids = sorted(
            evidence_id
            for evidence_id, entry in registry.evidence_ledger.items()
            if (
                entry["agent_id"] == context.agent_id
                and entry["role"] == context.role
                and entry["language"] == context.language
                and entry["task_category"] == context.task_category
            )
        )
        report[context_id] = {
            "agent_id": context.agent_id,
            "role": context.role,
            "language": context.language,
            "task_category": context.task_category,
            **model.summary(),
            "evidence_ids": evidence_ids,
        }

    return report


def _agent_report(registry: ReliabilityRegistry) -> dict[str, dict[str, object]]:
    successes: dict[str, int] = {}
    failures: dict[str, int] = {}
    evidence_ids: dict[str, list[str]] = {}

    for evidence_id, entry in registry.evidence_ledger.items():
        agent_id = str(entry["agent_id"])
        evidence_ids.setdefault(agent_id, []).append(evidence_id)
        if entry["success"]:
            successes[agent_id] = successes.get(agent_id, 0) + 1
        else:
            failures[agent_id] = failures.get(agent_id, 0) + 1

    report: dict[str, dict[str, object]] = {}
    for agent_id in sorted(evidence_ids):
        model = BetaReliability(
            successes=successes.get(agent_id, 0),
            failures=failures.get(agent_id, 0),
        )
        report[agent_id] = {
            **model.summary(),
            "evidence_ids": sorted(evidence_ids[agent_id]),
        }

    return report


def process_experiment_log(
    experiment_log: Path,
    *,
    output: Path | None = None,
    registry: ReliabilityRegistry | None = None,
) -> dict[str, object]:
    """Ingest verified outcomes and optionally write a reliability report."""

    registry = registry or ReliabilityRegistry()
    report: dict[str, object] = {
        "experiment_id": "unknown",
        "total_jsonl_records_processed": 0,
        "records_processed": 0,
        "verified_outcomes_found": 0,
        "accepted_evidence_records": 0,
        "rejected_evidence_records": 0,
        "duplicate_evidence_records": 0,
        "malformed_json_records": 0,
        "per_agent_reliability": {},
        "per_context_reliability": {},
        "evidence_ids_used": [],
        "rejection_details": [],
    }

    experiment_ids: set[str] = set()
    rejected_details: list[dict[str, object]] = []

    with experiment_log.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            report["records_processed"] = int(report["records_processed"]) + 1
            report["total_jsonl_records_processed"] = (
                int(report["total_jsonl_records_processed"]) + 1
            )

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                report["malformed_json_records"] = (
                    int(report["malformed_json_records"]) + 1
                )
                rejected_details.append(
                    {
                        "line_number": line_number,
                        "reason": f"malformed JSON: {exc.msg}",
                    }
                )
                continue

            if not isinstance(record, dict):
                report["malformed_json_records"] = (
                    int(report["malformed_json_records"]) + 1
                )
                rejected_details.append(
                    {
                        "line_number": line_number,
                        "reason": "JSON record must be an object",
                    }
                )
                continue

            experiment_id = record.get("experiment_id")
            if isinstance(experiment_id, str) and experiment_id.strip():
                experiment_ids.add(experiment_id)

            if record.get("event_type") != "agent_outcome_verified":
                continue

            report["verified_outcomes_found"] = (
                int(report["verified_outcomes_found"]) + 1
            )
            context, error = _validate_outcome(record)
            if error is not None or context is None:
                report["rejected_evidence_records"] = (
                    int(report["rejected_evidence_records"]) + 1
                )
                rejected_details.append(
                    {
                        "line_number": line_number,
                        "evidence_id": record.get("evidence_id"),
                        "reason": error,
                    }
                )
                continue

            evidence_id = record["evidence_id"]
            if evidence_id in registry.evidence_ledger:
                report["duplicate_evidence_records"] = (
                    int(report["duplicate_evidence_records"]) + 1
                )
                report["rejected_evidence_records"] = (
                    int(report["rejected_evidence_records"]) + 1
                )
                rejected_details.append(
                    {
                        "line_number": line_number,
                        "evidence_id": evidence_id,
                        "reason": "duplicate evidence ID",
                    }
                )
                continue

            registry.observe(
                context,
                evidence_id=evidence_id,
                task_id=record["task_id"],
                success=record["success"],
                independently_verified=True,
                verifier_id=record["verifier_id"],
                verification_source=record["verification_source"],
                timestamp_utc=record.get("timestamp_utc"),
                provenance=_provenance(record),
            )
            report["accepted_evidence_records"] = (
                int(report["accepted_evidence_records"]) + 1
            )

    if experiment_ids:
        report["experiment_id"] = sorted(experiment_ids)[0]

    report["per_agent_reliability"] = _agent_report(registry)
    report["per_context_reliability"] = _context_report(registry)
    report["evidence_ids_used"] = sorted(registry.evidence_ledger)
    report["rejection_details"] = rejected_details

    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest independently verified agent outcomes"
    )
    parser.add_argument("--experiment-log", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    report = process_experiment_log(
        Path(args.experiment_log),
        output=Path(args.output),
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
