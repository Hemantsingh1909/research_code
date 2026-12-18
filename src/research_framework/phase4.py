
from __future__ import annotations

import argparse
import json
from pathlib import Path

from research_framework.models import (
    DecisionInput,
    DecisionOutput,
)


WEIGHTS = {
    "functional": 0.30,
    "mutation": 0.20,
    "static_analysis": 0.15,
    "traceability": 0.15,
    "agent_reliability": 0.20,
}


def evaluate_decision(data: DecisionInput) -> DecisionOutput:
    """Evaluate software using independent verification evidence."""

    verification = data.verification
    policy = data.policy

    reasons: list[str] = []
    failed_gates: list[str] = []

    total_tests = verification.tests_passed + verification.tests_failed

    functional_score = (
        verification.tests_passed / total_tests
        if total_tests > 0 else 0.0
    )

    mutation_score = verification.mutation_score or 0.0

    static_score = (
        int(verification.ruff_passed)
        + int(verification.bandit_passed)
    ) / 2

    traceability_score = verification.traceability_coverage

    reliability_values = list(data.agent_reliability.values())

    reliability_score = (
        sum(reliability_values) / len(reliability_values)
        if reliability_values else 0.0
    )

    acceptance_score = (
        WEIGHTS["functional"] * functional_score
        + WEIGHTS["mutation"] * mutation_score
        + WEIGHTS["static_analysis"] * static_score
        + WEIGHTS["traceability"] * traceability_score
        + WEIGHTS["agent_reliability"] * reliability_score
    )

    # Critical security findings trigger immediate rejection.
    if verification.critical_security_findings > 0:
        failed_gates.append("critical_security_findings")
        reasons.append(
            "Critical security findings require rejection."
        )
        decision = "reject"

    else:
        # Functional verification gate.
        if total_tests == 0:
            failed_gates.append("functional_tests_not_run")
            reasons.append("No functional test evidence is available.")

        elif (
            policy.require_all_functional_tests
            and verification.tests_failed > 0
        ):
            failed_gates.append("functional_tests")
            reasons.append(
                f"{verification.tests_failed} functional tests failed."
            )

        # Static analysis gate.
        if policy.require_static_analysis_pass:
            if not verification.ruff_passed:
                failed_gates.append("ruff")
                reasons.append("Ruff reported code-quality issues.")

            if not verification.bandit_passed:
                failed_gates.append("bandit")
                reasons.append("Bandit did not pass.")

        # Mutation testing gate.
        if policy.require_mutation_testing:
            if verification.mutation_score is None:
                failed_gates.append("mutation_testing_not_run")
                reasons.append("Mutation testing evidence is missing.")

            elif mutation_score < policy.minimum_mutation_score:
                failed_gates.append("mutation_score")
                reasons.append(
                    "Mutation score is below the required threshold."
                )

        # Traceability gate.
        if (
            traceability_score
            < policy.minimum_traceability_coverage
        ):
            failed_gates.append("traceability")
            reasons.append(
                "Requirement traceability coverage is insufficient."
            )

        # Mandatory evidence gate.
        if verification.missing_mandatory_evidence:
            failed_gates.append("mandatory_evidence")
            reasons.append(
                "Mandatory evidence is missing: "
                + ", ".join(
                    verification.missing_mandatory_evidence
                )
            )

        # Agent reliability gate.
        if not reliability_values:
            failed_gates.append("agent_reliability_missing")
            reasons.append(
                "No contextual agent reliability estimates were supplied."
            )

        elif any(
            not 0 <= value <= 1
            for value in reliability_values
        ):
            failed_gates.append("invalid_agent_reliability")
            reasons.append(
                "Agent reliability values must be between 0 and 1."
            )

        elif any(
            value < policy.minimum_agent_reliability
            for value in reliability_values
        ):
            failed_gates.append("agent_reliability")
            reasons.append(
                "At least one agent is below the reliability threshold."
            )

        decision = "repair" if failed_gates else "accept"

    if decision == "accept":
        reasons.append(
            "All mandatory acceptance gates passed."
        )

    return DecisionOutput(
        task_id=data.task_id,
        decision=decision,
        acceptance_score=round(acceptance_score, 4),
        mandatory_gates_passed=len(failed_gates) == 0,
        reasons=reasons,
        failed_gates=failed_gates,
        evidence_summary={
            "functional_score": round(functional_score, 4),
            "mutation_score": verification.mutation_score,
            "static_analysis_score": round(static_score, 4),
            "traceability_score": traceability_score,
            "agent_reliability_score": round(reliability_score, 4),
            "weights": WEIGHTS,
            "acceptance_score_type": "heuristic_weighted_score",
            "calibration_note": "Not a calibrated probability.",
        },
    )


def load_verification(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_reliability(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def build_decision_input(
    report: dict,
    reliability_report: dict | None = None,
) -> DecisionInput:
    if "verification_status" in report:
        static_analysis = {
            item.get("tool"): item
            for item in report.get("static_analysis", [])
            if isinstance(item, dict)
        }
        ruff = static_analysis.get("ruff", {})
        bandit = static_analysis.get("bandit", {})
        bandit_findings = bandit.get("findings", [])
        critical_security_findings = sum(
            1
            for finding in bandit_findings
            if isinstance(finding, dict)
            and str(finding.get("issue_severity", "")).upper() == "HIGH"
        )
        mutation = report.get("mutation_testing", {})
        return DecisionInput(
            task_id=report["task_id"],
            verification={
                "tests_passed": report.get("passed_tests", 0),
                "tests_failed": report.get("failed_tests", 0),
                "mutation_score": mutation.get("mutation_score"),
                "ruff_passed": ruff.get("returncode") == 0,
                "bandit_passed": bandit.get("returncode") == 0,
                "critical_security_findings": critical_security_findings,
                "traceability_coverage": report.get(
                    "requirement_coverage",
                    0.0,
                ),
                "missing_mandatory_evidence": report.get(
                    "requirements_without_test_evidence",
                    [],
                ),
            },
            agent_reliability=(
                {
                    context_id: float(summary["posterior_mean"])
                    for context_id, summary in reliability_report.get(
                        "per_context_reliability",
                        {},
                    ).items()
                    if isinstance(summary, dict)
                    and isinstance(
                        summary.get("posterior_mean"),
                        (int, float),
                    )
                }
                if reliability_report is not None
                else {}
            ),
        )

    checks = report["checks"]

    functional = checks["functional_tests_docker"]
    mutation = checks["mutation_testing"]
    ruff = checks["ruff"]
    bandit = checks["bandit"]

    traceability = report.get("traceability", {})

    mutation_report = mutation.get("mutation_report") or {}

    agent_reliability: dict[str, float] = {}
    if reliability_report is not None:
        contexts = reliability_report.get("per_context_reliability", {})
        if not isinstance(contexts, dict):
            raise ValueError("per_context_reliability must be an object")

        for context_id, context_summary in contexts.items():
            if not isinstance(context_summary, dict):
                raise ValueError(
                    f"Reliability context {context_id} must be an object"
                )
            posterior_mean = context_summary.get("posterior_mean")
            if isinstance(posterior_mean, (int, float)):
                agent_reliability[context_id] = float(posterior_mean)

    critical_security_findings = report.get("critical_security_findings")
    if critical_security_findings is None:
        critical_security_findings = checks.get("critical_security_findings")
    if critical_security_findings is None:
        critical_security_findings = bandit.get(
            "critical_security_findings", 0
        )

    return DecisionInput(
        task_id=report["task_id"],
        verification={
            "tests_passed": functional.get("tests_passed", 0),
            "tests_failed": functional.get("tests_failed", 0),
            "mutation_score": mutation_report.get("mutation_score"),
            "ruff_passed": ruff.get("returncode") == 0,
            "bandit_passed": bandit.get("returncode") == 0,
            "critical_security_findings": int(critical_security_findings),
            "traceability_coverage": traceability.get(
                "requirement_test_evidence_coverage", 0.0
            ),
            "missing_mandatory_evidence": traceability.get(
                "requirements_without_test_evidence", []
            ),
        },
        agent_reliability=agent_reliability,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Reliability-aware software decision engine"
    )

    parser.add_argument(
        "--verification",
        default="recovered_experiment/TASK-001/verification.json",
    )

    parser.add_argument(
        "--output",
        default="recovered_experiment/TASK-001/decision.json",
    )

    parser.add_argument(
        "--reliability",
        default=None,
        help="Optional reliability_report.json from reliability integration",
    )

    args = parser.parse_args()

    report = load_verification(Path(args.verification))
    reliability_report = (
        load_reliability(Path(args.reliability))
        if args.reliability
        else None
    )
    decision_input = build_decision_input(
        report,
        reliability_report=reliability_report,
    )

    result = evaluate_decision(decision_input)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    output_path.write_text(
        result.model_dump_json(indent=2),
        encoding="utf-8",
    )

    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
