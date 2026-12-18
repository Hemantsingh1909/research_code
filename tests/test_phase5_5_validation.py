from research_framework.experiments.phase5_5_validation import summarize


def test_summary_uses_correct_denominators():
    records = [
        {
            "baseline_id": "B1",
            "task_id": "TASK-P5-001",
            "generation_status": "success",
            "interface_compliance": "PASS",
            "generation_latency_seconds": [10.0],
            "total_execution_time_seconds": 12.0,
            "verification": {
                "verification_status": "passed",
                "interface_compliance": {"status": "PASS"},
                "infrastructure_errors": 0,
            },
        },
        {
            "baseline_id": "B1",
            "task_id": "TASK-P5-001",
            "generation_status": "failed",
            "interface_compliance": None,
            "generation_latency_seconds": [],
            "total_execution_time_seconds": 2.0,
            "verification": None,
        },
    ]

    summary = summarize(records)
    values = summary["baseline_task"]["B1/TASK-P5-001"]

    assert values["runs"] == 2
    assert values["generation_success_rate"] == 0.5
    assert values["interface_compliance_rate"] == 1.0
    assert summary["successful_generations"] == 1
    assert summary["run_record_verification_fields"] == 1
    assert values["functional_pass_rate"] == 1.0
    assert values["verification_infrastructure_failure_rate"] == 0.0


def test_b2_repair_success_uses_final_attempt():
    records = [
        {
            "baseline_id": "B2",
            "task_id": "TASK-P5-001",
            "generation_status": "success",
            "interface_compliance": "PASS",
            "generation_latency_seconds": [10.0],
            "total_execution_time_seconds": 12.0,
            "repair_attempts": [
                {"verification_status": "failed"},
                {"verification_status": "passed"},
            ],
            "verification": {
                "verification_status": "passed",
                "interface_compliance": {"status": "PASS"},
                "infrastructure_errors": 0,
            },
        }
    ]

    values = summarize(records)["baseline_task"]["B2/TASK-P5-001"]

    assert values["repair_success_rate"] == 1.0
    assert values["mean_repair_attempts"] == 2.0
