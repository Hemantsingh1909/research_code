import json
from pathlib import Path

from research_framework.experiments.phase5_6_forensic import (
    _build_run_inventory,
    _metric_integrity,
)


ROOT = Path(__file__).resolve().parents[1]
PHASE5_5 = ROOT / "experiments" / "diagnostics" / "phase5_5"


def test_phase5_6_audit_inventory_has_all_original_runs():
    rows = _build_run_inventory(PHASE5_5)

    assert len(rows) == 45
    assert len({(row["task_id"], row["baseline_id"], row["run_id"]) for row in rows}) == 45


def test_phase5_6_metric_integrity_explains_report_count():
    rows = _build_run_inventory(PHASE5_5)
    integrity = _metric_integrity(PHASE5_5, rows)

    assert integrity["original_runs"] == 45
    assert integrity["successful_generations"] == 40
    assert integrity["run_record_verification_fields"] == 43
    assert integrity["final_verification_files"] == 35
    assert integrity["repair_attempt_verification_files"] == 18
    assert len(integrity["failed_b2_runs_with_attempt_reports"]) == 3


def test_phase5_6_reference_validation_passes():
    rows = _build_run_inventory(PHASE5_5)
    integrity = _metric_integrity(PHASE5_5, rows)

    assert all(
        item["status"] == "passed"
        for item in integrity["reference_oracle_validation"]
    )
    assert all(
        item["status"] == "passed"
        for item in integrity["docker_reference_validation"]
    )
