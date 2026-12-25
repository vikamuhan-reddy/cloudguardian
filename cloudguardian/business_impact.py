"""g5: normalized business-impact assessment."""

from __future__ import annotations

from typing import Any

from config import CRITICALITY_SCORES


def assess_business_impact(context: dict[str, Any]) -> dict:
    criticality = str(context.get("criticality", "MEDIUM")).upper()
    if criticality not in CRITICALITY_SCORES:
        raise ValueError(f"unsupported business criticality: {criticality}")
    users = min(max(float(context.get("affected_users_fraction", 0.5)), 0.0), 1.0)
    transaction_importance = min(max(float(context.get("transaction_importance", 0.5)), 0.0), 1.0)
    sla_severity = min(max(float(context.get("sla_severity", 0.5)), 0.0), 1.0)
    factors = {
        "criticality": CRITICALITY_SCORES[criticality],
        "affected_users": users,
        "transaction_importance": transaction_importance,
        "sla_severity": sla_severity,
    }
    score = (
        0.40 * factors["criticality"]
        + 0.25 * users
        + 0.20 * transaction_importance
        + 0.15 * sla_severity
    )
    level = "LOW" if score < 0.35 else "MEDIUM" if score < 0.60 else "HIGH"
    return {"impact_score": round(score, 4), "impact_level": level, "factors": factors}
