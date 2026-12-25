"""g3: transparent dependency-aware ranking of root-cause candidates."""

from __future__ import annotations

from cloudguardian.telemetry import metric_stress_score
from config import SITUATION_THRESHOLDS


def infer_root_causes(
    evidence: dict,
) -> dict:
    """Rank candidates from the bounded observations supplied by g1."""
    target_id = evidence["target_id"]
    observations = evidence["observations"]
    downstream_stress = any(
        observation["resource_id"] != target_id
        and (
            observation["metric_states"]["cpu"] in {"DEGRADED", "CRITICAL"}
            or observation["metric_states"]["memory"] in {"DEGRADED", "CRITICAL"}
            or observation["state"] in {"DEGRADED", "CRITICAL"}
        )
        for observation in observations
    )
    candidates = []
    for observation in observations:
        resource_id = observation["resource_id"]
        metrics = observation["metrics"]
        stress = metric_stress_score(metrics)
        status = observation["state"]
        if status == "NORMAL" and stress < 0.55:
            continue
        status_bonus = {"NORMAL": 0.0, "WARNING": 0.05, "DEGRADED": 0.15, "CRITICAL": 0.25}.get(
            status, 0.0
        )
        distance = observation["distance"]
        proximity_weight = 1.0 / (1.0 + 0.05 * distance)
        symptom_discount = (
            0.65
            if resource_id == target_id
            and downstream_stress
            and metrics["cpu"] < SITUATION_THRESHOLDS["cpu"]["degraded"]
            and metrics["memory"] < SITUATION_THRESHOLDS["memory"]["degraded"]
            else 1.0
        )
        score = min(1.0, max(0.0, (stress + status_bonus) * proximity_weight * symptom_discount))
        candidates.append(
            {
                "resource_id": resource_id,
                "score": round(score, 4),
                "distance": distance,
                "status": status,
            }
        )
    candidates.sort(key=lambda row: (-row["score"], row["resource_id"]))
    return {
        "candidates": candidates,
        "top_candidate": candidates[0]["resource_id"] if candidates else None,
        "number_of_resources_examined": len(observations),
        "context_resources": [observation["resource_id"] for observation in observations],
    }
