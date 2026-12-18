import json

import pytest

from research_framework.reliability import ReliabilityRegistry
from research_framework.reliability_integration import process_experiment_log


def outcome(
    evidence_id: str,
    *,
    success: bool = True,
    independently_verified: bool = True,
    verifier_id: str = "verifier-1",
    verification_source: str = "independent_test_suite",
    language: str = "Python",
) -> dict[str, object]:
    return {
        "timestamp_utc": "2026-12-18T08:00:00+00:00",
        "experiment_id": "TASK-001",
        "event_type": "agent_outcome_verified",
        "evidence_id": evidence_id,
        "agent_id": "generator",
        "role": "code_generation",
        "task_id": "TASK-001",
        "language": language,
        "task_category": "coding",
        "success": success,
        "independently_verified": independently_verified,
        "verifier_id": verifier_id,
        "verification_source": verification_source,
    }


def write_log(path, records: list[object]) -> None:
    path.write_text(
        "".join(json.dumps(record) + "\n" for record in records),
        encoding="utf-8",
    )


def test_valid_success_updates_reliability(tmp_path):
    log = tmp_path / "experiment.jsonl"
    write_log(log, [outcome("E-001")])

    report = process_experiment_log(log)

    assert report["accepted_evidence_records"] == 1
    context = report["per_context_reliability"][
        "generator|code_generation|Python|coding"
    ]
    assert context["posterior_mean"] == pytest.approx(2 / 3)
    assert context["successes"] == 1
    assert context["failures"] == 0


def test_valid_failure_updates_reliability(tmp_path):
    log = tmp_path / "experiment.jsonl"
    write_log(log, [outcome("E-002", success=False)])

    report = process_experiment_log(log)

    context = report["per_context_reliability"][
        "generator|code_generation|Python|coding"
    ]
    assert context["posterior_mean"] == pytest.approx(1 / 3)
    assert context["successes"] == 0
    assert context["failures"] == 1


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"independently_verified": False}, "independently_verified"),
        ({"verifier_id": ""}, "verifier_id"),
        ({"verification_source": ""}, "verification_source"),
    ],
)
def test_invalid_verification_evidence_is_rejected(
    tmp_path,
    changes,
    reason,
):
    record = outcome("E-invalid")
    record.update(changes)
    log = tmp_path / "experiment.jsonl"
    write_log(log, [record])

    report = process_experiment_log(log)

    assert report["rejected_evidence_records"] == 1
    assert report["accepted_evidence_records"] == 0
    assert reason in report["rejection_details"][0]["reason"]


def test_duplicate_evidence_is_not_counted_twice(tmp_path):
    log = tmp_path / "experiment.jsonl"
    write_log(log, [outcome("E-duplicate"), outcome("E-duplicate")])

    report = process_experiment_log(log)

    assert report["accepted_evidence_records"] == 1
    assert report["duplicate_evidence_records"] == 1
    assert report["rejected_evidence_records"] == 1
    context = report["per_context_reliability"][
        "generator|code_generation|Python|coding"
    ]
    assert context["observations"] == 1


def test_malformed_json_and_unrelated_events_are_reported(tmp_path):
    log = tmp_path / "experiment.jsonl"
    log.write_text(
        '{"event_type":"experiment_started"}\n'
        "{not-json}\n"
        '{"event_type":"phase3_verification_completed"}\n',
        encoding="utf-8",
    )

    report = process_experiment_log(log)

    assert report["records_processed"] == 3
    assert report["verified_outcomes_found"] == 0
    assert report["malformed_json_records"] == 1
    assert report["per_context_reliability"] == {}


def test_empty_evidence_log_produces_empty_registry(tmp_path):
    log = tmp_path / "experiment.jsonl"
    log.write_text("", encoding="utf-8")

    report = process_experiment_log(log)

    assert report["accepted_evidence_records"] == 0
    assert report["per_agent_reliability"] == {}
    assert report["per_context_reliability"] == {}


def test_different_contexts_have_separate_models(tmp_path):
    log = tmp_path / "experiment.jsonl"
    write_log(
        log,
        [
            outcome("E-python", language="Python"),
            outcome("E-java", success=False, language="Java"),
        ],
    )

    report = process_experiment_log(log)

    python = report["per_context_reliability"][
        "generator|code_generation|Python|coding"
    ]
    java = report["per_context_reliability"][
        "generator|code_generation|Java|coding"
    ]
    assert python["posterior_mean"] == pytest.approx(2 / 3)
    assert java["posterior_mean"] == pytest.approx(1 / 3)


def test_report_contains_posterior_mean_and_variance(tmp_path):
    log = tmp_path / "experiment.jsonl"
    write_log(log, [outcome("E-variance")])

    report = process_experiment_log(log)

    context = report["per_context_reliability"][
        "generator|code_generation|Python|coding"
    ]
    assert context["posterior_mean"] == pytest.approx(2 / 3)
    assert context["posterior_variance"] > 0
    assert report["evidence_ids_used"] == ["E-variance"]


def test_repeated_ingestion_does_not_change_posterior(tmp_path):
    log = tmp_path / "experiment.jsonl"
    write_log(log, [outcome("E-repeat")])
    registry = ReliabilityRegistry()

    first = process_experiment_log(log, registry=registry)
    second = process_experiment_log(log, registry=registry)

    first_context = first["per_context_reliability"][
        "generator|code_generation|Python|coding"
    ]
    second_context = second["per_context_reliability"][
        "generator|code_generation|Python|coding"
    ]
    assert first_context["posterior_mean"] == pytest.approx(2 / 3)
    assert second_context["posterior_mean"] == pytest.approx(2 / 3)
    assert second_context["observations"] == 1
    assert second["duplicate_evidence_records"] == 1
