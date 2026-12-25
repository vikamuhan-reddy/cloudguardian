"""Independent, explicit synthetic adjudication rules for evaluation labels."""

from __future__ import annotations

from typing import Any


def adjudicate_expected_action(
    family: str,
    business_context: dict[str, Any],
    recovery_context: dict[str, Any],
    policy: dict[str, Any],
) -> str:
    """Apply the scenario protocol's expected action without calling g6.

    These are synthetic rubric labels, not expert annotations or claims about
    universally correct operational practice.
    """
    if family == "healthy":
        return "NO_ACTION"
    if family == "low_criticality":
        return "MONITOR"
    if family == "target_failure":
        preferred = "RESTART"
    elif family == "multiple_candidate_causes":
        preferred = "ESCALATE"
    elif (
        business_context.get("criticality") in {"HIGH", "CRITICAL"}
        and recovery_context.get("standby_available")
        and recovery_context.get("replication_healthy")
        and not recovery_context.get("migration_in_progress")
        and policy.get("failover_allowed", True)
    ):
        preferred = "FAILOVER"
    else:
        preferred = "SCALE"

    allowed_actions = policy.get("allowed_actions")

    def allowed(action: str) -> bool:
        return (
            (allowed_actions is None or action in allowed_actions)
            and policy.get(f"{action.lower()}_allowed", True) is not False
        )

    def feasible(action: str) -> bool:
        if not allowed(action):
            return False
        if action == "FAILOVER":
            return bool(
                recovery_context.get("standby_available", False)
                and recovery_context.get("replication_healthy", False)
                and not recovery_context.get("migration_in_progress", False)
            )
        if action == "SCALE":
            return recovery_context.get("scaling_available", True) is not False
        if action == "ROLLBACK":
            return bool(recovery_context.get("rollback_available", False))
        return True

    if preferred == "FAILOVER" and not feasible("FAILOVER"):
        preferred = "SCALE"
    if feasible(preferred):
        return preferred
    for fallback in ("SCALE", "ROLLBACK", "RESTART", "ESCALATE", "MONITOR"):
        if feasible(fallback):
            return fallback
    return "ESCALATE"


def independently_check_policy(
    action: str,
    policy: dict[str, Any],
    recovery_context: dict[str, Any],
) -> bool:
    """Return true if the action violates independently checked constraints."""
    allowed_actions = policy.get("allowed_actions")
    if allowed_actions is not None and action not in allowed_actions:
        return True
    if policy.get(f"{action.lower()}_allowed", True) is False:
        return True
    if action == "FAILOVER" and (
        policy.get("failover_allowed", True) is False
        or not recovery_context.get("standby_available", False)
        or not recovery_context.get("replication_healthy", False)
        or recovery_context.get("migration_in_progress", False)
    ):
        return True
    if action == "SCALE" and recovery_context.get("scaling_available") is False:
        return True
    if action == "ROLLBACK" and not recovery_context.get("rollback_available", False):
        return True
    return False
