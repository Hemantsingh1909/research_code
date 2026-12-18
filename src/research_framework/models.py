from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Requirement(BaseModel):
    requirement_id: str
    description: str
    rationale: str = ""
    acceptance_criteria: list[str] = Field(default_factory=list)
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    risk_level: Literal["low", "medium", "high", "critical"] = "medium"
    mandatory: bool = True
    assumptions: list[str] = Field(default_factory=list)


class RequirementsOutput(BaseModel):
    task_summary: str
    scope_in: list[str] = Field(default_factory=list)
    scope_out: list[str] = Field(default_factory=list)
    ambiguities: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    requirements: list[Requirement]
    clarification_needed: bool = False


class ModuleSpec(BaseModel):
    module_name: str
    responsibility: str
    interfaces: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)


class DesignDecision(BaseModel):
    decision: str
    rationale: str
    alternatives_considered: list[str] = Field(default_factory=list)


class DesignOutput(BaseModel):
    architecture_summary: str
    modules: list[ModuleSpec]
    data_models: list[str] = Field(default_factory=list)
    public_interfaces: list[str] = Field(default_factory=list)
    design_decisions: list[DesignDecision] = Field(default_factory=list)
    requirement_to_module_mapping: dict[str, list[str]] = Field(default_factory=dict)
    error_handling: list[str] = Field(default_factory=list)
    testing_strategy: list[str] = Field(default_factory=list)


class GeneratedFile(BaseModel):
    path: str
    purpose: str
    content: str


class CodeGenerationOutput(BaseModel):
    implementation_summary: str
    files: list[GeneratedFile]
    implementation_notes: list[str] = Field(default_factory=list)
    known_limitations: list[str] = Field(default_factory=list)


class EvidenceRecord(BaseModel):
    evidence_id: str
    requirement_id: str | None = None
    evidence_type: str
    outcome: Literal["pass", "fail", "warning", "not_run"]
    description: str
    source: str


class AgentOutcome(BaseModel):
    agent_name: str
    task_category: str
    success: bool
    independently_verified: bool = False


class VerificationSummary(BaseModel):
    """Aggregated results from independent verification."""

    tests_passed: int = Field(ge=0)
    tests_failed: int = Field(ge=0)

    mutation_score: float | None = Field(default=None, ge=0, le=1)

    ruff_passed: bool
    bandit_passed: bool

    critical_security_findings: int = Field(default=0, ge=0)

    traceability_coverage: float = Field(ge=0, le=1)

    missing_mandatory_evidence: list[str] = Field(default_factory=list)


class DecisionPolicy(BaseModel):
    """Configurable thresholds for risk-sensitive acceptance."""

    minimum_mutation_score: float = Field(default=0.80, ge=0, le=1)
    minimum_traceability_coverage: float = Field(default=0.95, ge=0, le=1)
    minimum_agent_reliability: float = Field(default=0.60, ge=0, le=1)

    require_all_functional_tests: bool = True
    require_static_analysis_pass: bool = True
    require_mutation_testing: bool = True


class DecisionInput(BaseModel):
    """All information required by the decision engine."""

    task_id: str

    verification: VerificationSummary

    agent_reliability: dict[str, float] = Field(default_factory=dict)

    policy: DecisionPolicy = Field(default_factory=DecisionPolicy)


class DecisionOutput(BaseModel):
    """Auditable software acceptance decision."""

    task_id: str

    decision: Literal["accept", "repair", "reject"]

    acceptance_score: float = Field(ge=0, le=1)

    mandatory_gates_passed: bool

    reasons: list[str] = Field(default_factory=list)

    failed_gates: list[str] = Field(default_factory=list)

    evidence_summary: dict[str, object] = Field(default_factory=dict)

