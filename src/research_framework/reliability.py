
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class BetaReliability:
    """Beta-Bernoulli reliability estimate."""

    alpha: float = 1.0
    beta: float = 1.0
    successes: int = 0
    failures: int = 0

    @property
    def mean(self) -> float:
        a = self.alpha + self.successes
        b = self.beta + self.failures
        return a / (a + b)

    @property
    def variance(self) -> float:
        """Posterior variance of the reliability probability."""
        a = self.alpha + self.successes
        b = self.beta + self.failures
        return (a * b) / ((a + b) ** 2 * (a + b + 1))

    @property
    def observations(self) -> int:
        return self.successes + self.failures

    def update(self, success: bool, independently_verified: bool) -> None:
        if not independently_verified:
            raise ValueError(
                "Reliability may only be updated from independently verified outcomes"
            )

        if success:
            self.successes += 1
        else:
            self.failures += 1

    def summary(self) -> dict[str, float | int]:
        return {
            "alpha_prior": self.alpha,
            "beta_prior": self.beta,
            "successes": self.successes,
            "failures": self.failures,
            "observations": self.observations,
            "posterior_mean": self.mean,
            "posterior_variance": self.variance,
        }


@dataclass(frozen=True)
class ContextKey:
    """Identifies the context in which an agent is evaluated."""

    agent_id: str
    role: str
    language: str
    task_category: str

    def __post_init__(self) -> None:
        for name, value in (
            ("agent_id", self.agent_id),
            ("role", self.role),
            ("language", self.language),
            ("task_category", self.task_category),
        ):
            if not value.strip():
                raise ValueError(f"{name} cannot be empty")


@dataclass
class ReliabilityRegistry:
    """Maintains independent reliability estimates by agent context."""

    models: dict[ContextKey, BetaReliability] = field(default_factory=dict)
    evidence_ledger: dict[str, dict[str, object]] = field(default_factory=dict)

    def get_model(self, context: ContextKey) -> BetaReliability:
        if context not in self.models:
            self.models[context] = BetaReliability()
        return self.models[context]

    def observe(
        self,
        context: ContextKey,
        *,
        evidence_id: str,
        task_id: str,
        success: bool,
        independently_verified: bool,
        verifier_id: str,
        verification_source: str | None = None,
        timestamp_utc: str | None = None,
        provenance: dict[str, object] | None = None,
    ) -> None:
        """Record one independently verified agent outcome."""

        if not independently_verified:
            raise ValueError("Unverified evidence cannot update reliability")

        if not evidence_id.strip() or not task_id.strip() or not verifier_id.strip():
            raise ValueError("Evidence ID, task ID and verifier ID are required")

        if evidence_id in self.evidence_ledger:
            raise ValueError(f"Duplicate evidence ID: {evidence_id}")

        self.get_model(context).update(
            success=success,
            independently_verified=True,
        )

        ledger_entry: dict[str, object] = {
            "agent_id": context.agent_id,
            "role": context.role,
            "language": context.language,
            "task_category": context.task_category,
            "task_id": task_id,
            "verifier_id": verifier_id,
            "success": success,
            "independently_verified": True,
        }

        if verification_source is not None:
            ledger_entry["verification_source"] = verification_source
        if timestamp_utc is not None:
            ledger_entry["timestamp_utc"] = timestamp_utc
        if provenance is not None:
            ledger_entry["provenance"] = dict(provenance)

        self.evidence_ledger[evidence_id] = ledger_entry

    def summary(self) -> dict[str, object]:
        return {
            "contexts": {
                f"{key.agent_id}|{key.role}|{key.language}|{key.task_category}":
                    model.summary()
                for key, model in self.models.items()
            },
            "evidence_count": len(self.evidence_ledger),
        }
