"""g6: policy-constrained deterministic operational action selection."""

from __future__ import annotations

from typing import Any

from config import ACTION_RISK, DECISION_WEIGHTS

ACTIONS = ("NO_ACTION", "MONITOR", "SCALE", "RESTART", "FAILOVER", "ROLLBACK", "ESCALATE")


def _rejection_reason(action: str, recovery: dict, policy: dict) -> str | None:
    allowed = policy.get("allowed_actions")
    if allowed is not None and action not in allowed:
        return "ACTION_NOT_ALLOWED_BY_POLICY"
    policy_key = f"{action.lower()}_allowed"
    if action not in {"NO_ACTION", "MONITOR", "ESCALATE"} and policy.get(policy_key) is False:
        return "ACTION_FORBIDDEN_BY_POLICY"
    if action == "FAILOVER":
        if not recovery.get("standby_available", False):
            return "STANDBY_UNAVAILABLE"
        if not recovery.get("replication_healthy", False):
            return "REPLICATION_UNHEALTHY"
        if recovery.get("migration_in_progress", False):
            return "MIGRATION_IN_PROGRESS"
    if action == "ROLLBACK" and not recovery.get("rollback_available", False):
        return "ROLLBACK_UNAVAILABLE"
    if action == "SCALE" and recovery.get("scaling_available") is False:
        return "SCALING_UNAVAILABLE"
    return None


def choose_decision(
    situation: dict,
    readiness: dict,
    business_impact: dict,
    recovery_context: dict[str, Any],
    policy: dict[str, Any],
    root_cause: dict | None = None,
    target_resource_id: str | None = None,
    *,
    low_impact_threshold: float = 0.35,
    failover_impact_threshold: float = 0.60,
    failover_readiness_threshold: float = 0.65,
    ambiguity_margin: float = 0.04,
    apply_admissibility_filter: bool = True,
) -> dict:
    rejected = {}
    admissible = []
    if apply_admissibility_filter:
        for action in ACTIONS:
            reason = _rejection_reason(action, recovery_context, policy)
            if reason:
                rejected[action] = reason
            else:
                admissible.append(action)
    else:
        admissible = list(ACTIONS)

    state = situation["state"]
    severity = {"NORMAL": 0.0, "WARNING": 0.30, "DEGRADED": 0.70, "CRITICAL": 1.0}[state]
    impact = float(business_impact["impact_score"])
    ready = float(readiness["readiness_score"])
    candidates = (root_cause or {}).get("candidates", [])
    ambiguous_candidates = (
        len(candidates) > 1
        and candidates[0]["score"] - candidates[1]["score"] <= ambiguity_margin
        and candidates[0]["status"] in {"DEGRADED", "CRITICAL"}
        and candidates[1]["status"] in {"DEGRADED", "CRITICAL"}
    )
    if severity == 0.0:
        preferred = "NO_ACTION"
    elif severity < 0.70:
        preferred = "MONITOR"
    elif impact < low_impact_threshold:
        preferred = "MONITOR"
    elif ambiguous_candidates and "ESCALATE" in admissible:
        preferred = "ESCALATE"
    elif (
        root_cause
        and root_cause.get("top_candidate") == target_resource_id
        and "RESTART" in admissible
    ):
        preferred = "RESTART"
    elif "FAILOVER" in admissible and impact >= failover_impact_threshold and ready >= failover_readiness_threshold:
        preferred = "FAILOVER"
    elif "SCALE" in admissible and (
        not apply_admissibility_filter or recovery_context.get("scaling_available", True)
    ):
        preferred = "SCALE"
    elif "ROLLBACK" in admissible and (
        not apply_admissibility_filter or recovery_context.get("rollback_available", False)
    ):
        preferred = "ROLLBACK"
    elif "RESTART" in admissible:
        preferred = "RESTART"
    elif "ESCALATE" in admissible:
        preferred = "ESCALATE"
    else:
        preferred = "MONITOR"

    if preferred not in admissible:
        # If policy excludes even conservative defaults, expose the invalid policy clearly.
        raise ValueError("policy leaves no admissible action for the current situation")

    weights = DECISION_WEIGHTS
    intervention_value = (
        weights.severity * severity + weights.impact * impact + weights.readiness * ready
    )
    score = intervention_value - ACTION_RISK[preferred] * (1.0 - severity)
    reason_codes = []
    if severity >= 0.70:
        reason_codes.append(f"{state}_INCIDENT")
    if impact >= 0.60:
        reason_codes.append("HIGH_BUSINESS_IMPACT")
    if preferred == "FAILOVER":
        reason_codes.extend(["STANDBY_AVAILABLE", "REPLICATION_HEALTHY"])
    return {
        "decision": preferred,
        "decision_score": round(max(0.0, min(1.0, score)), 4),
        "admissible_actions": admissible,
        "rejected_actions": [
            {"action": action, "reason": reason} for action, reason in rejected.items()
        ],
        "decision_factors": {
            "severity_score": severity,
            "business_impact": impact,
            "recovery_readiness": ready,
            "action_risk": ACTION_RISK[preferred],
            "scoring_weights": {
                "severity": weights.severity,
                "impact": weights.impact,
                "readiness": weights.readiness,
            },
        },
        "reason_codes": reason_codes,
    }
