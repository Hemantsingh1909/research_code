
import pytest
from pydantic import ValidationError

from research_framework.models import (
    VerificationSummary,
    DecisionPolicy,
    DecisionInput,
    DecisionOutput,
)


def test_verification_summary_validates_scores():
    summary = VerificationSummary(
        tests_passed=6,
        tests_failed=5,
        mutation_score=1.0,
        ruff_passed=False,
        bandit_passed=True,
        traceability_coverage=1.0,
    )

    assert summary.tests_passed == 6
    assert summary.mutation_score == 1.0


def test_invalid_mutation_score_is_rejected():
    with pytest.raises(ValidationError):
        VerificationSummary(
            tests_passed=6,
            tests_failed=0,
            mutation_score=1.5,
            ruff_passed=True,
            bandit_passed=True,
            traceability_coverage=1.0,
        )


def test_decision_input_uses_default_policy():
    summary = VerificationSummary(
        tests_passed=6,
        tests_failed=5,
        mutation_score=1.0,
        ruff_passed=False,
        bandit_passed=True,
        traceability_coverage=1.0,
    )

    decision_input = DecisionInput(
        task_id="TASK-001",
        verification=summary,
    )

    assert decision_input.policy.minimum_mutation_score == 0.80


def test_decision_output_rejects_invalid_decision():
    with pytest.raises(ValidationError):
        DecisionOutput(
            task_id="TASK-001",
            decision="maybe",
            acceptance_score=0.5,
            mandatory_gates_passed=False,
        )
