from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class ExperimentLogger:
    """Append-only JSONL logger. Existing records are never overwritten."""

    def __init__(self, path: Path, experiment_id: str) -> None:
        self.path = path
        self.experiment_id = experiment_id
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, event_type: str, payload: dict[str, Any]) -> None:
        record = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "experiment_id": self.experiment_id,
            "event_type": event_type,
            **payload,
        }
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")

    
    def log_agent_outcome(
        self,
        *,
        evidence_id: str,
        agent_id: str,
        role: str,
        task_id: str,
        language: str,
        task_category: str,
        success: bool,
        independently_verified: bool,
        verifier_id: str,
        verification_source: str,
    ) -> None:
        if not evidence_id.strip():
            raise ValueError("evidence_id cannot be empty")

        if not agent_id.strip() or not role.strip():
            raise ValueError("agent_id and role are required")

        if not independently_verified:
            raise ValueError(
                "Agent reliability requires independently verified outcomes"
            )

        if not verifier_id.strip() or not verification_source.strip():
            raise ValueError(
                "Verifier identity and verification source are required"
            )

        self.log(
            "agent_outcome_verified",
            {
                "evidence_id": evidence_id,
                "agent_id": agent_id,
                "role": role,
                "task_id": task_id,
                "language": language,
                "task_category": task_category,
                "success": success,
                "independently_verified": True,
                "verifier_id": verifier_id,
                "verification_source": verification_source,
            },
        )

