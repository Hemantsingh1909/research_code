
import pytest

from research_framework.models import (
    DecisionInput,
    DecisionPolicy,
    VerificationSummary,
)
from research_framework.phase4 import build_decision_input, evaluate_decision


def make_input(
    *,
    passed=10,
    failed=0,
    mutation=1.0,
    ruff=True,
    bandit=True,
    traceability=1.0,
    reliability=None,
    critical=0,
):
    return DecisionInput(
        task_id="TEST-001",
        verification=VerificationSummary(
            tests_passed=passed,
            tests_failed=failed,
            mutation_score=mutation,
            ruff_passed=ruff,
            bandit_passed=bandit,
            critical_security_findings=critical,
            traceability_coverage=traceability,
        ),
        agent_reliability=(
    {"generator": 0.9}
    if reliability is None
    else reliability
),
    )


def test_complete_evidence_is_accepted():
    result = evaluate_decision(make_input())

    assert result.decision == "accept"
    assert result.mandatory_gates_passed


def test_functional_failures_require_repair():
    result = evaluate_decision(
        make_input(passed=6, failed=5)
    )

    assert result.decision == "repair"
    assert "functional_tests" in result.failed_gates


def test_critical_security_finding_causes_rejection():
    result = evaluate_decision(
        make_input(critical=1)
    )

    assert result.decision == "reject"
    assert not result.mandatory_gates_passed


def test_missing_reliability_requires_repair():
    result = evaluate_decision(
        make_input(reliability={})
    )

    assert result.decision == "repair"
    assert "agent_reliability_missing" in result.failed_gates


def test_low_mutation_score_requires_repair():
    result = evaluate_decision(
        make_input(mutation=0.50)
    )

    assert result.decision == "repair"
    assert "mutation_score" in result.failed_gates


def test_missing_mutation_evidence_requires_repair():
    result = evaluate_decision(
        make_input(mutation=None)
    )

    assert result.decision == "repair"
    assert "mutation_testing_not_run" in result.failed_gates


def test_low_reliability_requires_repair():
    result = evaluate_decision(
        make_input(reliability={"generator": 0.59})
    )

    assert result.decision == "repair"
    assert "agent_reliability" in result.failed_gates


def test_high_reliability_does_not_override_failed_functional_tests():
    result = evaluate_decision(
        make_input(passed=6, failed=5, reliability={"generator": 0.99})
    )

    assert result.decision == "repair"
    assert "functional_tests" in result.failed_gates


def test_build_decision_input_uses_context_specific_reliability():
    verification = {
        "task_id": "TASK-001",
        "critical_security_findings": 0,
        "checks": {
            "functional_tests_docker": {
                "tests_passed": 10,
                "tests_failed": 0,
            },
            "mutation_testing": {
                "mutation_report": {"mutation_score": 1.0},
            },
            "ruff": {"returncode": 0},
            "bandit": {"returncode": 0},
        },
        "traceability": {
            "requirement_test_evidence_coverage": 1.0,
            "requirements_without_test_evidence": [],
        },
    }
    reliability = {
        "per_context_reliability": {
            "generator|code_generation|Python|coding": {
                "posterior_mean": 0.75,
            }
        }
    }

    decision_input = build_decision_input(
        verification,
        reliability_report=reliability,
    )

    assert decision_input.agent_reliability == {
        "generator|code_generation|Python|coding": 0.75
    }
