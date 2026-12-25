"""g7: deterministic explanation of the decision, without changing it."""

from __future__ import annotations


def generate_recommendation(
    decision: dict,
    root_cause: dict,
    situation: dict,
    readiness: dict,
    impact: dict,
) -> dict:
    action = decision["decision"]
    candidate = root_cause.get("top_candidate")
    root_text = f"The leading root-cause candidate is {candidate}." if candidate else "No likely root cause was identified."
    reasons = [
        f"The target situation is {situation['state'].lower()}.",
        root_text,
        f"Recovery readiness is {readiness['readiness_score']:.2f} and business impact is {impact['impact_level'].lower()} ({impact['impact_score']:.2f}).",
    ]
    if decision.get("rejected_actions"):
        blocked = ", ".join(
            f"{entry['action']} ({entry['reason'].lower().replace('_', ' ')})"
            for entry in decision["rejected_actions"]
        )
        reasons.append(f"Some actions were excluded: {blocked}.")
    return {
        "selected_action": action,
        "text": f"Recommended Action: {action}\n\nReason:\n" + " ".join(reasons),
    }
