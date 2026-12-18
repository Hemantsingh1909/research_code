import pytest

from research_framework.reliability import BetaReliability
from research_framework.traceability import EvidenceGraph


def test_beta_prior_mean_is_half():
    assert BetaReliability().mean == 0.5


def test_reliability_updates_only_from_verified_evidence():
    model = BetaReliability()
    model.update(True, independently_verified=True)
    assert model.mean == pytest.approx(2 / 3)
    with pytest.raises(ValueError):
        model.update(False, independently_verified=False)


def test_reliability_failure_update():
    model = BetaReliability()
    model.update(False, independently_verified=True)
    assert model.mean == pytest.approx(1 / 3)


def test_traceability_reports_requirement_without_evidence():
    graph = EvidenceGraph()
    graph.add_node("REQ-1", "requirement")
    graph.add_node("CODE-1", "artifact")
    graph.link("REQ-1", "CODE-1")
    assert graph.missing_requirement_evidence() == ["REQ-1"]


def test_traceability_accepts_linked_evidence():
    graph = EvidenceGraph()
    graph.add_node("REQ-1", "requirement")
    graph.add_node("TEST-1", "evidence")
    graph.link("REQ-1", "TEST-1")
    assert graph.missing_requirement_evidence() == []


from research_framework.reliability import (
    ContextKey,
    ReliabilityRegistry,
)


def test_contexts_have_independent_reliability_models():
    registry = ReliabilityRegistry()

    python_context = ContextKey(
        "generator", "code_generation", "Python", "coding"
    )
    java_context = ContextKey(
        "generator", "code_generation", "Java", "coding"
    )

    registry.observe(
        python_context,
        evidence_id="E-001",
        task_id="TASK-001",
        success=True,
        independently_verified=True,
        verifier_id="verifier-1",
    )

    assert registry.get_model(python_context).mean == pytest.approx(2 / 3)
    assert registry.get_model(java_context).mean == pytest.approx(0.5)


def test_registry_rejects_unverified_evidence():
    registry = ReliabilityRegistry()
    context = ContextKey("generator", "coding", "Python", "coding")

    with pytest.raises(ValueError):
        registry.observe(
            context,
            evidence_id="E-002",
            task_id="TASK-001",
            success=True,
            independently_verified=False,
            verifier_id="verifier-1",
        )


def test_registry_rejects_duplicate_evidence():
    registry = ReliabilityRegistry()
    context = ContextKey("generator", "coding", "Python", "coding")

    arguments = {
        "evidence_id": "E-003",
        "task_id": "TASK-001",
        "success": True,
        "independently_verified": True,
        "verifier_id": "verifier-1",
    }

    registry.observe(context, **arguments)

    with pytest.raises(ValueError):
        registry.observe(context, **arguments)


def test_reliability_variance_is_positive():
    model = BetaReliability()
    assert model.variance > 0

