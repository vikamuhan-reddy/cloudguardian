"""Data loaders and plain-English reference metadata for the dashboard."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT_DIR / "results"
METADATA_DIR = ROOT_DIR / "data" / "generated"

STAGE_INFO = [
    {
        "id": "g1",
        "title": "Evidence",
        "short": "Gather clues",
        "plain": "Collects live numbers (CPU, memory, delay, errors), status flags, and nearby connected services around the alerting resource.",
        "formula": "Obs = {(r, metrics, status, dist, edges) for r in N_k(target)}",
        "color": "#2563EB",
        "icon": "1",
    },
    {
        "id": "g2",
        "title": "Situation",
        "short": "Rate severity",
        "plain": "Checks if the alerting service looks healthy, warning, degraded, or critical by comparing its metrics against clear thresholds.",
        "formula": "state = max(threshold_state(cpu, mem, latency, error), declared_status)",
        "color": "#0284C7",
        "icon": "2",
    },
    {
        "id": "g3",
        "title": "Root Cause",
        "short": "Rank suspects",
        "plain": "Scores every nearby service by how stressed it is. If a connected dependency is struggling while the front-end CPU is low, the front-end is discounted as a symptom.",
        "formula": "r_j = clip((s_j + b_j) / (1 + 0.05 * d_j) * delta_j, 0, 1)",
        "color": "#7C3AED",
        "icon": "3",
    },
    {
        "id": "g4",
        "title": "Readiness",
        "short": "Check safety",
        "plain": "Asks: can we safely recover right now? Checks if a backup server exists, data copies are healthy, no migration is running, and policy allows failover.",
        "formula": "Q = 0.35*standby + 0.25*replication + 0.20*no_migration + 0.20*policy",
        "color": "#0D9488",
        "icon": "4",
    },
    {
        "id": "g5",
        "title": "Impact",
        "short": "Measure stakes",
        "plain": "Asks: how much does this hurt users and the business? Combines service criticality, affected users, transaction value, and SLA urgency.",
        "formula": "I = 0.40*criticality + 0.25*users + 0.20*tx_importance + 0.15*sla",
        "color": "#D97706",
        "icon": "5",
    },
    {
        "id": "g6",
        "title": "Decision",
        "short": "Apply rules",
        "plain": "First blocks any action forbidden by policy or missing prerequisites. Then picks the safest sensible action from what remains.",
        "formula": "admissible = Filter(ACTIONS, policy, recovery)\nchosen = apply_priority_rules(admissible, state, impact, readiness, rca)",
        "color": "#DC2626",
        "icon": "6",
    },
    {
        "id": "g7",
        "title": "Explanation",
        "short": "Explain clearly",
        "plain": "Writes a clear human-readable summary of the already-chosen action and why other actions were ruled out — without changing the decision.",
        "formula": "text = template(selected_action, top_cause, Q, I, rejected_actions)",
        "color": "#059669",
        "icon": "7",
    },
]

FAMILY_META: dict[str, dict[str, str]] = {
    "database_overload": {
        "label": "Hidden Dependency",
        "short": "Overloaded backend causes slow front-end",
        "story": "The front-end API looks slow with lots of errors, yet its CPU is fine. The real culprit is a stressed service deeper in the chain.",
        "watch_for": "Drag the search radius k from 0 to 2 and watch the top suspect jump from the symptom to the real cause!",
        "icon": "🗄️",
    },
    "dependency_failure": {
        "label": "Dependency Fault",
        "short": "Failure hidden 1–4 hops away",
        "story": "Similar to database overload, a connected dependency at random depth (1–4 hops) is failing while the target only shows secondary symptoms.",
        "watch_for": "Notice that if the fault is 3 or 4 hops away, a bounded radius of k=2 intentionally cannot see it.",
        "icon": "🔗",
    },
    "standby_unavailable": {
        "label": "Standby Unavailable",
        "short": "Failover unsafe without standby",
        "story": "A connected service is overloaded, but both standby capacity and healthy data replication are offline.",
        "watch_for": "Check the Action Gatekeeper: FAILOVER is automatically blocked to protect data safety.",
        "icon": "🛡️",
    },
    "low_criticality": {
        "label": "Low-Impact Alert",
        "short": "Real fault, tiny business stake",
        "story": "A dependency is stressed, but criticality, affected users, transaction value, and SLA urgency are all low.",
        "watch_for": "Instead of triggering a risky intervention, CloudGuardian recommends MONITOR.",
        "icon": "🔕",
    },
    "policy_restriction": {
        "label": "Policy Restriction",
        "short": "Company rule forbids switching over",
        "story": "Even when the incident is serious, organizational policy explicitly marks failover as disallowed.",
        "watch_for": "Policy acts as a hard guardrail before ranking actions — FAILOVER is rejected with reason ACTION_FORBIDDEN_BY_POLICY.",
        "icon": "📋",
    },
    "target_failure": {
        "label": "Target Self-Failure",
        "short": "Target itself is the root cause",
        "story": "The alerting API gateway itself has critically high CPU/memory — its dependencies are fine.",
        "watch_for": "With k=2, CloudGuardian checks neighbors and still points right back to target-000, recommending RESTART.",
        "icon": "🎯",
    },
    "multiple_candidate_causes": {
        "label": "Tied Root Causes",
        "short": "Tied suspects trigger human escalation",
        "story": "Two sibling dependencies at the same depth show identical critical stress.",
        "watch_for": "Because the top two suspects are within 0.04 points of each other, CloudGuardian refuses to guess and chooses ESCALATE.",
        "icon": "⚖️",
    },
    "healthy": {
        "label": "Healthy Baseline",
        "short": "Everything operating normally",
        "story": "All services are within healthy metric ranges and normal declared status.",
        "watch_for": "No suspects, no panic — CloudGuardian cleanly selects NO_ACTION.",
        "icon": "✅",
    },
}

ACTION_META: dict[str, dict[str, str]] = {
    "NO_ACTION": {
        "color": "#059669",
        "bg": "#ECFDF5",
        "border": "#A7F3D0",
        "label": "No Action",
        "plain": "Everything looks healthy. Leave the system alone.",
        "risk_note": "Zero disruption",
    },
    "MONITOR": {
        "color": "#0284C7",
        "bg": "#F0F9FF",
        "border": "#BAE6FD",
        "label": "Monitor",
        "plain": "Watch closely without intervening — severity or business impact is low.",
        "risk_note": "Very low risk",
    },
    "ESCALATE": {
        "color": "#7C3AED",
        "bg": "#F5F3FF",
        "border": "#DDD6FE",
        "label": "Escalate",
        "plain": "Bring in a human engineer (e.g., tied root causes or no safe automated option).",
        "risk_note": "Low operational risk",
    },
    "SCALE": {
        "color": "#2563EB",
        "bg": "#EFF6FF",
        "border": "#BFDBFE",
        "label": "Scale",
        "plain": "Add capacity to absorb load when failover is blocked, unsafe, or impact is moderate.",
        "risk_note": "Moderate-low risk",
    },
    "RESTART": {
        "color": "#D97706",
        "bg": "#FFFBEB",
        "border": "#FDE68A",
        "label": "Restart",
        "plain": "Restart the target service when the target itself is the top suspect.",
        "risk_note": "Moderate risk",
    },
    "ROLLBACK": {
        "color": "#EA580C",
        "bg": "#FFF7ED",
        "border": "#FED7AA",
        "label": "Rollback",
        "plain": "Revert to a previous version if scaling is unavailable and rollback is ready.",
        "risk_note": "Higher risk",
    },
    "FAILOVER": {
        "color": "#DC2626",
        "bg": "#FEF2F2",
        "border": "#FECACA",
        "label": "Failover",
        "plain": "Switch traffic to a healthy standby when impact is high AND readiness checks all pass.",
        "risk_note": "Highest risk — strictly gated",
    },
}

STATUS_COLORS = {
    "NORMAL": {"fill": "#ECFDF5", "stroke": "#10B981", "text": "#065F46", "badge": "#10B981"},
    "WARNING": {"fill": "#FFFBEB", "stroke": "#F59E0B", "text": "#92400E", "badge": "#F59E0B"},
    "DEGRADED": {"fill": "#FFF7ED", "stroke": "#F97316", "text": "#9A3412", "badge": "#F97316"},
    "CRITICAL": {"fill": "#FEF2F2", "stroke": "#EF4444", "text": "#991B1B", "badge": "#EF4444"},
}

REJECTION_PLAIN = {
    "ACTION_NOT_ALLOWED_BY_POLICY": "Excluded from the policy allow-list",
    "ACTION_FORBIDDEN_BY_POLICY": "Blocked by company policy toggle",
    "STANDBY_UNAVAILABLE": "No standby backup server available",
    "REPLICATION_UNHEALTHY": "Data replication is out of sync or unhealthy",
    "MIGRATION_IN_PROGRESS": "A live migration is currently running",
    "ROLLBACK_UNAVAILABLE": "No rollback point is available",
    "SCALING_UNAVAILABLE": "Auto-scaling capacity is unavailable",
}

RESOURCE_SHORT = {
    "API_GATEWAY": "API GW",
    "LOAD_BALANCER": "LB",
    "WEB_SERVER": "WEB",
    "APPLICATION_SERVER": "APP",
    "DATABASE": "DB",
    "CACHE": "CACHE",
    "QUEUE": "QUEUE",
}

TOUR_PRESETS = [
    {
        "family": "database_overload",
        "seed": 42,
        "depth": 2,
        "title": "Hidden Dependency Overload",
        "subtitle": "See why checking neighbors beats staring at the slow API alone.",
        "badge": "Best First Demo",
        "icon": "🗄️",
    },
    {
        "family": "standby_unavailable",
        "seed": 42,
        "depth": 2,
        "title": "Backup Not Ready",
        "subtitle": "Watch failover get blocked automatically to prevent data loss.",
        "badge": "Safety Gate",
        "icon": "🛡️",
    },
    {
        "family": "low_criticality",
        "seed": 42,
        "depth": 2,
        "title": "Low-Impact Alert",
        "subtitle": "Same technical fault, low business stake → calmly monitor instead.",
        "badge": "Business Context",
        "icon": "🔕",
    },
    {
        "family": "multiple_candidate_causes",
        "seed": 42,
        "depth": 2,
        "title": "Two Equally Broken Servers",
        "subtitle": "Ambiguous suspects → refuse to guess and escalate to humans.",
        "badge": "Humility",
        "icon": "⚖️",
    },
    {
        "family": "policy_restriction",
        "seed": 42,
        "depth": 2,
        "title": "Policy Blocks Failover",
        "subtitle": "Company rules override technical eagerness before action ranking.",
        "badge": "Governance",
        "icon": "📋",
    },
    {
        "family": "target_failure",
        "seed": 42,
        "depth": 2,
        "title": "Target Self-Failure",
        "subtitle": "When the front-end itself is actually broken → restart it.",
        "badge": "Precision",
        "icon": "🎯",
    },
]


def _load_json(path: Path) -> Any:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


@st.cache_data(show_spinner=False)
def load_experiment_artifacts() -> dict[str, Any]:
    """Load precomputed RQ1-RQ4 JSON/CSV outputs and scenario metadata."""
    rq1_data = _load_json(RESULTS_DIR / "rq1.json")
    rq2_data = _load_json(RESULTS_DIR / "rq2.json")
    rq3_data = _load_json(RESULTS_DIR / "rq3.json")
    rq4_data = _load_json(RESULTS_DIR / "rq4.json")
    ablation_data = _load_json(RESULTS_DIR / "ablation.json")
    sensitivity_data = _load_json(RESULTS_DIR / "sensitivity.json")
    worked_trace = _load_json(METADATA_DIR / "worked_trace_standby_unavailable.json") or {}
    family_path = RESULTS_DIR / "tables" / "rq3_by_family.csv"
    rq3_family = pd.read_csv(family_path) if family_path.exists() else pd.DataFrame()
    return {
        "rq1": pd.DataFrame(rq1_data) if rq1_data else pd.DataFrame(),
        "rq2": pd.DataFrame(rq2_data) if rq2_data else pd.DataFrame(),
        "rq3": pd.DataFrame(rq3_data) if rq3_data else pd.DataFrame(),
        "rq4": pd.DataFrame(rq4_data) if rq4_data else pd.DataFrame(),
        "ablation": pd.DataFrame(ablation_data) if ablation_data else pd.DataFrame(),
        "sensitivity": pd.DataFrame(sensitivity_data) if sensitivity_data else pd.DataFrame(),
        "worked_trace": worked_trace,
        "rq3_family": rq3_family,
        "main_meta": _load_json(METADATA_DIR / "scenario_metadata.json") or {},
        "rq3_meta": _load_json(METADATA_DIR / "rq3_holdout_metadata.json") or {},
    }


def explain_decision_rule(result: dict, target_id: str) -> str:
    """Return a plain-English summary of which g6 priority rule fired."""
    decision = result["decision"]["decision"]
    sev = result["decision"]["decision_factors"]["severity_score"]
    impact = result["decision"]["decision_factors"]["business_impact"]
    ready = result["decision"]["decision_factors"]["recovery_readiness"]
    top = result["root_cause"]["top_candidate"]
    candidates = result["root_cause"]["candidates"]
    admissible = set(result["decision"]["admissible_actions"])
    ambiguous = (
        len(candidates) > 1
        and candidates[0]["score"] - candidates[1]["score"] <= 0.04
        and candidates[0]["status"] in {"DEGRADED", "CRITICAL"}
        and candidates[1]["status"] in {"DEGRADED", "CRITICAL"}
    )
    if sev == 0.0:
        return "Severity is NORMAL, so no intervention is needed."
    if sev < 0.70:
        return "Severity is only WARNING (below DEGRADED), so monitoring is safer than intervening."
    if impact < 0.35:
        return f"Business impact is LOW ({impact:.2f} < 0.35), so CloudGuardian monitors instead of taking risky action."
    if ambiguous and decision == "ESCALATE":
        return (
            f"The top two suspects ({candidates[0]['resource_id']} and {candidates[1]['resource_id']}) "
            f"are nearly tied ({candidates[0]['score']:.2f} vs {candidates[1]['score']:.2f}), so a human should decide."
        )
    if top == target_id and decision == "RESTART":
        return f"The target itself ({target_id}) is the #1 suspect and RESTART is allowed."
    if decision == "FAILOVER":
        return (
            f"High business impact ({impact:.2f} ≥ 0.60), strong readiness ({ready:.2f} ≥ 0.65), "
            f"and all failover safety gates passed."
        )
    if decision == "SCALE":
        if "FAILOVER" not in admissible:
            reasons = [
                REJECTION_PLAIN.get(r["reason"], r["reason"])
                for r in result["decision"]["rejected_actions"]
                if r["action"] == "FAILOVER"
            ]
            reason_txt = f" ({reasons[0].lower()})" if reasons else ""
            return f"FAILOVER was blocked{reason_txt}, so CloudGuardian stepped down to SCALE."
        if impact < 0.60:
            return f"Business impact ({impact:.2f}) is below the failover threshold (0.60), so SCALE is safer."
        if ready < 0.65:
            return f"Recovery readiness ({ready:.2f}) is below the failover threshold (0.65), so SCALE is safer."
        return "SCALE was the highest-priority admissible action."
    if decision == "ROLLBACK":
        return "Higher-priority options (failover/scale) were unavailable, so ROLLBACK was chosen."
    if decision == "RESTART":
        return "Other interventions were unavailable, leaving RESTART as the best admissible option."
    if decision == "ESCALATE":
        return "No preferred automated intervention was available, so CloudGuardian escalated to an operator."
    return "Selected by the deterministic policy-constrained rule hierarchy."
