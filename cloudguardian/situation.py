"""g2: multi-signal operational situation classification."""

from __future__ import annotations

from typing import Any


def assess_situation(evidence: dict[str, Any]) -> dict:
    """Classify the target from normalized g1 evidence, not raw scenario state."""
    target = evidence["target"]
    states = target["metric_states"]
    severity_order = {"NORMAL": 0, "WARNING": 1, "DEGRADED": 2, "CRITICAL": 3}
    max_state = max(states.values(), key=severity_order.__getitem__)
    reasons = [
        f"{metric} classified as {state.lower()}"
        for metric, state in states.items()
        if state != "NORMAL"
    ]
    declared_state = target["declared_status"]
    if declared_state == "CRITICAL":
        max_state = "CRITICAL"
        reasons.append("resource status is critical")
    elif declared_state == "DEGRADED" and severity_order[max_state] < severity_order["DEGRADED"]:
        max_state = "DEGRADED"
        reasons.append("resource status is degraded")
    elif declared_state == "WARNING" and max_state == "NORMAL":
        max_state = "WARNING"
        reasons.append("resource status is warning")
    return {"state": max_state, "reasons": reasons, "metric_states": states}
