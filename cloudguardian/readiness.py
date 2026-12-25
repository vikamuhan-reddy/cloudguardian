"""g4: recovery-readiness scoring."""

from __future__ import annotations

from typing import Any

from config import READINESS_WEIGHTS


def evaluate_readiness(
    recovery_context: dict[str, Any],
    policy: dict[str, Any],
) -> dict:
    factors = {
        "standby_health": float(bool(recovery_context.get("standby_available", False))),
        "replication_health": float(bool(recovery_context.get("replication_healthy", False))),
        "migration_safety": float(not bool(recovery_context.get("migration_in_progress", False))),
        "policy_availability": float(bool(policy.get("failover_allowed", True))),
    }
    score = sum(READINESS_WEIGHTS[key] * value for key, value in factors.items())
    return {"readiness_score": round(score, 4), "factors": factors}
