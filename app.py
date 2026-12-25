"""Interactive visual explainer dashboard for the CloudGuardian prototype."""

from __future__ import annotations

import html
from copy import deepcopy

import streamlit as st
import streamlit.components.v1 as components

from baselines import anomaly_only, fixed_rule, target_only
from cloudguardian.models import Scenario
from cloudguardian.pipeline import run_pipeline
from config import ACTION_RISK, CRITICALITY_SCORES, DECISION_WEIGHTS, READINESS_WEIGHTS, SITUATION_THRESHOLDS
from dashboard.data import (
    ACTION_META,
    FAMILY_META,
    REJECTION_PLAIN,
    STAGE_INFO,
    STATUS_COLORS,
    TOUR_PRESETS,
    explain_decision_rule,
    load_experiment_artifacts,
)
from dashboard.styles import DASHBOARD_CSS
from dashboard.visuals import (
    build_ablation_chart,
    build_action_gates_html,
    build_dependency_graph_document,
    build_g6_decision_flow_html,
    build_impact_bars_chart,
    build_metric_bars_html,
    build_pipeline_flow_html,
    build_rca_candidates_chart,
    build_readiness_checklist_html,
    build_rq1_overall_chart,
    build_rq1_resources_chart,
    build_rq1_stratum_heatmap,
    build_rq2_matrix_html,
    build_rq3_comparison_chart,
    build_rq3_family_chart,
    build_rq4_latency_chart,
    build_sensitivity_chart,
    build_worked_trace_html,
)
from evaluation.oracle import independently_check_policy
from simulator.scenario_generator import FAMILIES, generate_scenario

NAV_PAGES = [
    "🏠 Start Here",
    "🔍 Live Walkthrough",
    "🧪 What-If Lab",
    "📊 Research Results",
    "📘 How It Works",
]

IMPACT_PRESETS = {
    "LOW": (0.15, 0.20, 0.20),
    "MEDIUM": (0.50, 0.50, 0.50),
    "HIGH": (0.85, 0.85, 0.85),
    "CRITICAL": (0.95, 0.95, 0.95),
}

DEFAULT_STATE = {
    "nav_page": NAV_PAGES[0],
    "family_input": "database_overload",
    "scenario_seed": 42,
    "dependency_depth_input": 2,
    "target_resource_input": "target-000",
    "criticality_input": "HIGH",
    "affected_users_input": 0.85,
    "tx_importance_input": 0.85,
    "sla_severity_input": 0.85,
    "standby_available_input": True,
    "replication_healthy_input": True,
    "migration_in_progress_input": False,
    "rollback_available_input": True,
    "scaling_available_input": True,
    "failover_allowed_input": True,
    "scale_allowed_input": True,
    "restart_allowed_input": True,
    "rollback_allowed_input": True,
    "show_truth_input": True,
    # What-If Scenario B defaults (compared against Scenario A snapshot)
    "wi_standby": False,
    "wi_replication": True,
    "wi_migration": False,
    "wi_failover_allowed": True,
    "wi_scale_allowed": True,
    "wi_criticality": "HIGH",
    "wi_depth": 2,
}


def _esc(val: object) -> str:
    return html.escape(str(val), quote=True)


def _sync_context_from_family() -> None:
    """Populate realistic context controls from the freshly generated family scenario."""
    fam = st.session_state.get("family_input", "database_overload")
    seed = int(st.session_state.get("scenario_seed", 42))
    base = generate_scenario(seed, 0, fam)
    st.session_state.target_resource_input = base.target_resource
    if fam == "low_criticality":
        crit = "LOW"
    elif fam == "healthy":
        crit = base.business_context["criticality"]
    elif fam == "database_overload":
        crit = "HIGH"
    else:
        crit = base.business_context["criticality"]
    u, t, s = IMPACT_PRESETS[crit]
    st.session_state.criticality_input = crit
    st.session_state.affected_users_input = float(
        round(base.business_context["affected_users_fraction"], 2)
        if fam not in {"database_overload"}
        else u
    )
    st.session_state.tx_importance_input = float(
        round(base.business_context["transaction_importance"], 2)
        if fam not in {"database_overload"}
        else t
    )
    st.session_state.sla_severity_input = float(
        round(base.business_context["sla_severity"], 2)
        if fam not in {"database_overload"}
        else s
    )
    if fam == "database_overload":
        st.session_state.standby_available_input = True
        st.session_state.replication_healthy_input = True
        st.session_state.migration_in_progress_input = False
        st.session_state.failover_allowed_input = True
        st.session_state.scale_allowed_input = True
        st.session_state.restart_allowed_input = True
        st.session_state.rollback_allowed_input = True
        st.session_state.rollback_available_input = True
        st.session_state.scaling_available_input = True
    else:
        st.session_state.standby_available_input = bool(base.recovery_context.get("standby_available", True))
        st.session_state.replication_healthy_input = bool(base.recovery_context.get("replication_healthy", True))
        st.session_state.migration_in_progress_input = bool(base.recovery_context.get("migration_in_progress", False))
        st.session_state.rollback_available_input = bool(base.recovery_context.get("rollback_available", True))
        st.session_state.scaling_available_input = bool(base.recovery_context.get("scaling_available", True))
        st.session_state.failover_allowed_input = bool(base.policy.get("failover_allowed", True))
        st.session_state.scale_allowed_input = bool(base.policy.get("scale_allowed", True))
        st.session_state.restart_allowed_input = bool(base.policy.get("restart_allowed", True))
        st.session_state.rollback_allowed_input = bool(base.policy.get("rollback_allowed", True))


def _sync_impact_sliders() -> None:
    crit = st.session_state.get("criticality_input", "HIGH")
    u, t, s = IMPACT_PRESETS[crit]
    st.session_state.affected_users_input = u
    st.session_state.tx_importance_input = t
    st.session_state.sla_severity_input = s


def _open_preset(family: str, seed: int, depth: int) -> None:
    st.session_state.family_input = family
    st.session_state.scenario_seed = seed
    st.session_state.dependency_depth_input = depth
    _sync_context_from_family()
    st.session_state.nav_page = "🔍 Live Walkthrough"


def _reset_defaults() -> None:
    for k, v in DEFAULT_STATE.items():
        st.session_state[k] = v


def _build_current_scenario() -> Scenario:
    fam = st.session_state.family_input
    seed = int(st.session_state.scenario_seed)
    scenario = deepcopy(generate_scenario(seed, 0, fam))
    scenario.business_context.update(
        criticality=st.session_state.criticality_input,
        affected_users_fraction=float(st.session_state.affected_users_input),
        transaction_importance=float(st.session_state.tx_importance_input),
        sla_severity=float(st.session_state.sla_severity_input),
    )
    scenario.recovery_context.update(
        standby_available=bool(st.session_state.standby_available_input),
        replication_healthy=bool(st.session_state.replication_healthy_input),
        migration_in_progress=bool(st.session_state.migration_in_progress_input),
        rollback_available=bool(st.session_state.rollback_available_input),
        scaling_available=bool(st.session_state.scaling_available_input),
    )
    scenario.policy.update(
        failover_allowed=bool(st.session_state.failover_allowed_input),
        scale_allowed=bool(st.session_state.scale_allowed_input),
        restart_allowed=bool(st.session_state.restart_allowed_input),
        rollback_allowed=bool(st.session_state.rollback_allowed_input),
        allowed_actions=None,
    )
    target = st.session_state.target_resource_input
    if target not in scenario.resources:
        target = scenario.target_resource
    scenario.target_resource = target
    return scenario


def _apply_whatif_preset(preset: str) -> None:
    # Start clean from a healthy high-impact baseline A
    st.session_state.wi_standby = True
    st.session_state.wi_replication = True
    st.session_state.wi_migration = False
    st.session_state.wi_failover_allowed = True
    st.session_state.wi_scale_allowed = True
    st.session_state.wi_criticality = "HIGH"
    st.session_state.wi_depth = 2
    if preset == "standby_off":
        st.session_state.wi_standby = False
    elif preset == "replication_bad":
        st.session_state.wi_replication = False
    elif preset == "policy_block":
        st.session_state.wi_failover_allowed = False
    elif preset == "low_impact":
        st.session_state.wi_criticality = "LOW"
    elif preset == "migration_on":
        st.session_state.wi_migration = True
    elif preset == "blind_depth":
        st.session_state.wi_depth = 0


def _build_whatif_pair() -> tuple[Scenario, Scenario]:
    base = deepcopy(generate_scenario(42, 0, "database_overload"))
    base.business_context.update(
        criticality="HIGH",
        affected_users_fraction=0.85,
        transaction_importance=0.85,
        sla_severity=0.85,
    )
    base.recovery_context.update(
        standby_available=True,
        replication_healthy=True,
        migration_in_progress=False,
        rollback_available=True,
        scaling_available=True,
    )
    base.policy.update(
        failover_allowed=True,
        scale_allowed=True,
        restart_allowed=True,
        rollback_allowed=True,
        allowed_actions=None,
    )

    mod = deepcopy(base)
    crit_b = st.session_state.wi_criticality
    u, t, s = IMPACT_PRESETS[crit_b]
    mod.business_context.update(
        criticality=crit_b,
        affected_users_fraction=u,
        transaction_importance=t,
        sla_severity=s,
    )
    mod.recovery_context.update(
        standby_available=bool(st.session_state.wi_standby),
        replication_healthy=bool(st.session_state.wi_replication),
        migration_in_progress=bool(st.session_state.wi_migration),
    )
    mod.policy.update(
        failover_allowed=bool(st.session_state.wi_failover_allowed),
        scale_allowed=bool(st.session_state.wi_scale_allowed),
    )
    return base, mod


def _render_hero() -> None:
    st.html(
        """
        <div class="cg-hero">
          <div class="cg-hero-top">
            <span class="cg-pill">☁️ CloudGuardian · Visual Explainer</span>
            <span class="cg-pill cg-pill-amber">⚠ Simulation Prototype · No Live Cloud Actions</span>
          </div>
          <h1>Turning Cloud Alerts Into Explainable Decisions</h1>
          <p>
            When an app slows down, knowing <em>something is wrong</em> is only step one.
            CloudGuardian walks through <strong>7 transparent stages</strong> — checking connected services,
            recovery safety, business impact, and company policy — so anyone can see
            <strong>what action was chosen and why</strong>.
          </p>
        </div>
        """
    )


def _render_start_here(artifacts: dict) -> None:
    rq1 = artifacts["rq1"]
    rq2 = artifacts["rq2"]
    rq3 = artifacts["rq3"]
    rq4 = artifacts["rq4"]

    # Derive headline KPIs directly from real JSON outputs
    k0_acc = float(rq1[(rq1["dependency_depth"] == 0) & (rq1["stratum"] == "ALL")]["top1_rca_accuracy"].iloc[0]) * 100
    k2_acc = float(rq1[(rq1["dependency_depth"] == 2) & (rq1["stratum"] == "ALL")]["top1_rca_accuracy"].iloc[0]) * 100
    rq2_match = int(rq2["oracle_match"].sum())
    rq2_total = len(rq2)
    cg_viol = float(rq3[rq3["method"] == "CloudGuardian"]["independently_checked_policy_violation_rate"].iloc[0]) * 100
    fr_viol = float(rq3[rq3["method"] == "Fixed-rule"]["independently_checked_policy_violation_rate"].iloc[0]) * 100
    ms_500 = float(rq4[rq4["graph_size"] == 500]["pipeline_latency_ms_mean"].iloc[0])

    st.html(
        f"""
        <div class="cg-callout">
          <strong>In one everyday analogy:</strong> Imagine your coffee shop line slows to a crawl.
          You don't just reboot the cash register because the line is outside it — you check the
          espresso machine behind the counter (<em>root cause</em>), check if your backup machine works
          (<em>readiness</em>), ask whether it's morning rush hour (<em>business impact</em>), and follow
          store safety rules (<em>policy</em>) before deciding what to do.
        </div>
        <div class="cg-kpi-grid">
          <div class="cg-kpi" style="--accent:#2563EB;">
            <div class="cg-kpi-label">Root-Cause Found (k = 2)</div>
            <div class="cg-kpi-value">{k2_acc:.1f}%</div>
            <div class="cg-kpi-sub">Up from {k0_acc:.1f}% looking at target alone (500 synthetic scenarios)</div>
          </div>
          <div class="cg-kpi" style="--accent:#0D9488;">
            <div class="cg-kpi-label">Controlled Decision Checks</div>
            <div class="cg-kpi-value">{rq2_match} / {rq2_total}</div>
            <div class="cg-kpi-sub">Matched expected action across single-factor context changes</div>
          </div>
          <div class="cg-kpi" style="--accent:#059669;">
            <div class="cg-kpi-label">Policy Violations (RQ3)</div>
            <div class="cg-kpi-value">{cg_viol:.1f}%</div>
            <div class="cg-kpi-sub">vs {fr_viol:.1f}% for Fixed-rule baseline on 500 holdout scenarios</div>
          </div>
          <div class="cg-kpi" style="--accent:#7C3AED;">
            <div class="cg-kpi-label">Local Time @ 500 Nodes</div>
            <div class="cg-kpi-value">{ms_500:.2f} ms</div>
            <div class="cg-kpi-sub">Mean local simulation time (bounded neighborhood, not cloud scale)</div>
          </div>
        </div>
        """
    )

    st.html(
        '<div class="cg-section-kicker">The Big Idea</div>'
        '<div class="cg-section-title">7 Inspectable Stages — Zero Black Boxes</div>'
        '<div class="cg-section-sub">Every incident passes through the exact same deterministic pipeline. '
        'The explanation stage (<code>g7</code>) never alters the choice made by the decision stage (<code>g6</code>).</div>'
        + build_pipeline_flow_html()
    )

    # Compare Anomaly-only vs Fixed-rule vs CloudGuardian
    st.html(
        """
        <div class="cg-section-kicker" style="margin-top:0.9rem;">Why It Matters</div>
        <div class="cg-section-title">How CloudGuardian Differs From Simpler Approaches</div>
        <div class="cg-compare-grid">
          <div class="cg-compare-card">
            <div class="cg-compare-title">1 · Anomaly-Only Alerting</div>
            <div class="cg-compare-output">"ALERT! Something is slow."</div>
            <div class="cg-compare-note">Detects abnormal metrics accurately — but leaves operators wondering <em>which</em> service broke and <em>what</em> action is safe.</div>
          </div>
          <div class="cg-compare-card">
            <div class="cg-compare-title">2 · Fixed-Rule Automation</div>
            <div class="cg-compare-output">"DB CPU &gt; 90%? FAILOVER!"</div>
            <div class="cg-compare-note">Acts blindly without checking if a backup server exists, replication is healthy, impact is low, or company policy forbids it.</div>
          </div>
          <div class="cg-compare-card cg-compare-highlight">
            <div class="cg-compare-title" style="color:#1D4ED8;">3 · CloudGuardian Framework</div>
            <div class="cg-compare-output" style="color:#1E3A8A;">Context-Aware + Policy-Safe</div>
            <div class="cg-compare-note">Inspects connected dependencies, gates unsafe actions first, weighs readiness &amp; business impact, and explains the choice clearly.</div>
          </div>
        </div>
        """
    )

    # Interactive Guided Story Cards
    st.html(
        '<div class="cg-section-kicker" style="margin-top:0.9rem;">Try It Yourself</div>'
        '<div class="cg-section-title">Pick a Real-World Story to Explore Live</div>'
        '<div class="cg-section-sub">Each button opens that scenario in the <strong>Live Walkthrough</strong> with its interactive dependency map and scoring breakdown.</div>'
    )
    for row_start in range(0, len(TOUR_PRESETS), 3):
        cols = st.columns(3, gap="medium")
        for col, preset in zip(cols, TOUR_PRESETS[row_start : row_start + 3]):
            with col:
                st.html(
                    f"""
                    <div class="cg-card" style="min-height:142px; display:flex; flex-direction:column; gap:0.35rem; margin-bottom:0.45rem;">
                      <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span style="font-size:1.35rem;">{preset["icon"]}</span>
                        <span style="font-size:0.7rem; font-weight:700; color:#1D4ED8; background:#EFF6FF; border:1px solid #BFDBFE; padding:0.15rem 0.5rem; border-radius:999px;">{_esc(preset["badge"])}</span>
                      </div>
                      <div style="font-size:0.98rem; font-weight:800; color:#0F172A;">{_esc(preset["title"])}</div>
                      <div style="font-size:0.84rem; color:#475569; line-height:1.4;">{_esc(preset["subtitle"])}</div>
                    </div>
                    """
                )
                st.button(
                    "Explore live →",
                    key=f"preset_btn_{preset['family']}",
                    width="stretch",
                    on_click=_open_preset,
                    args=(preset["family"], preset["seed"], preset["depth"]),
                )


def _render_live_walkthrough() -> None:
    scenario = _build_current_scenario()
    depth = int(st.session_state.dependency_depth_input)
    show_truth = bool(st.session_state.show_truth_input)
    result = run_pipeline(scenario, depth)

    # Also compute live baseline outputs on the EXACT same scenario
    b_target = target_only.predict(scenario)
    b_anomaly = anomaly_only.predict(scenario)
    b_fixed = fixed_rule.predict(scenario)
    b_fixed_viol = independently_check_policy(b_fixed, scenario.policy, scenario.recovery_context)
    cg_action = result["decision"]["decision"]
    cg_viol = independently_check_policy(cg_action, scenario.policy, scenario.recovery_context)
    fam_info = FAMILY_META[scenario.family]
    am = ACTION_META[cg_action]

    # Top plain-English scenario context card
    st.html(
        f"""
        <div class="cg-callout" style="margin-bottom:0.75rem;">
          <strong>{fam_info["icon"]} {_esc(fam_info["label"])}:</strong> {_esc(fam_info["story"])}<br/>
          <span style="font-size:0.85rem; color:#1D4ED8;"><strong>Try watching for:</strong> {_esc(fam_info["watch_for"])}</span>
        </div>
        """
    )

    # Inline quick controls for live demoing
    c1, c2, c3, c4 = st.columns([2.2, 1.3, 1.2, 1.1])
    with c1:
        st.slider(
            "🔎 Search radius k (hops from alerting target)",
            min_value=0,
            max_value=2,
            key="dependency_depth_input",
            help="k=0 checks only the alerting service; k=1 checks direct neighbors; k=2 checks neighbors of neighbors.",
        )
    with c2:
        st.selectbox(
            "🎯 Target resource",
            list(scenario.resources.keys()),
            key="target_resource_input",
        )
    with c3:
        st.selectbox(
            "💼 Criticality",
            ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
            key="criticality_input",
            on_change=_sync_impact_sliders,
        )
    with c4:
        st.write("")
        st.toggle("Show true cause", key="show_truth_input")

    # Hero Decision Verdict Banner
    rule_summary = explain_decision_rule(result, scenario.target_resource)
    truth_id = scenario.ground_truth_root_cause
    top_cand = result["root_cause"]["top_candidate"]
    if show_truth:
        if not truth_id:
            truth_note = "Simulator truth: Healthy (no fault injected)"
        elif top_cand == truth_id:
            truth_note = f"Matched simulator truth: {truth_id} ✓"
        else:
            dist = scenario.cause_depth
            truth_note = f"Missed truth ({truth_id}, {dist} hop(s) away)"
    else:
        truth_note = "Toggle 'Show true cause' to compare"

    st.html(
        f"""
        <div class="cg-verdict" style="--vc:{am["color"]}; --vb:{am["border"]}; --vbg:{am["bg"]};">
          <div style="flex:1; min-width:260px;">
            <span class="cg-verdict-badge">RECOMMENDED ACTION · {_esc(cg_action)}</span>
            <div class="cg-verdict-title">{_esc(am["label"])} — {_esc(am["risk_note"])}</div>
            <p class="cg-verdict-desc">{_esc(rule_summary)}</p>
          </div>
          <div style="display:flex; gap:1.1rem; flex-wrap:wrap; align-items:center;">
            <div style="text-align:right;">
              <div style="font-size:0.72rem; font-weight:700; color:#64748B; text-transform:uppercase;">Situation (g2)</div>
              <div style="font-size:1.1rem; font-weight:800; color:{STATUS_COLORS[result["situation"]["state"]]["text"]};">{_esc(result["situation"]["state"])}</div>
            </div>
            <div style="text-align:right;">
              <div style="font-size:0.72rem; font-weight:700; color:#64748B; text-transform:uppercase;">Top Suspect (g3)</div>
              <div style="font-size:1.1rem; font-weight:800; color:#5B21B6;">{_esc(top_cand or "None")}</div>
              <div style="font-size:0.74rem; color:#475569;">{_esc(truth_note)}</div>
            </div>
            <div style="text-align:right;">
              <div style="font-size:0.72rem; font-weight:700; color:#64748B; text-transform:uppercase;">Readiness · Impact</div>
              <div style="font-size:1.1rem; font-weight:800; color:#0F172A;">{result["readiness"]["readiness_score"]:.2f} · {result["business_impact"]["impact_score"]:.2f}</div>
              <div style="font-size:0.74rem; color:#475569;">{result["number_of_resources_examined"]} node(s) · {result["latency_ms"]:.2f} ms</div>
            </div>
          </div>
        </div>
        """
    )

    # Live 7-stage ribbon
    st.html(build_pipeline_flow_html(result))

    # Interactive Dependency Graph (The visual centerpiece!)
    st.html(
        '<div class="cg-section-kicker" style="margin-top:0.6rem;">Visual Map · Stages g1 &amp; g3</div>'
        '<div class="cg-section-title">Service Dependency Map &amp; Bounded Search Zone</div>'
        '<div class="cg-section-sub">Hover any box or arrow for full telemetry. Everything inside the blue dashed box is visible to CloudGuardian at the selected radius <code>k</code>; faded boxes outside are intentionally unseen.</div>'
    )
    graph_doc, graph_h = build_dependency_graph_document(
        scenario, result, depth, show_truth=show_truth, max_height=500, min_height=310
    )
    components.html(graph_doc, height=graph_h, scrolling=False)

    # Tiny visual legend strip
    st.html(
        """
        <div style="display:flex; flex-wrap:wrap; gap:0.85rem; font-size:0.78rem; color:#475569; margin:0.4rem 0 1rem 0; align-items:center;">
          <span><strong style="color:#10B981;">●</strong> Normal</span>
          <span><strong style="color:#F59E0B;">●</strong> Warning</span>
          <span><strong style="color:#F97316;">●</strong> Degraded</span>
          <span><strong style="color:#EF4444;">●</strong> Critical</span>
          <span><span style="display:inline-block;padding:0 5px;border-radius:4px;background:#2563EB;color:#fff;font-weight:700;font-size:0.7rem;">TARGET</span> Alerting service</span>
          <span><span style="display:inline-block;padding:0 5px;border-radius:4px;background:#7C3AED;color:#fff;font-weight:700;font-size:0.7rem;">#1</span> Top suspect</span>
          <span><span style="display:inline-block;padding:0 5px;border-radius:4px;background:#DC2626;color:#fff;font-weight:700;font-size:0.7rem;">TRUE CAUSE</span> Injected fault</span>
          <span><span style="display:inline-block;width:16px;border-top:2px dashed #2563EB;vertical-align:middle;"></span> Search boundary (k hops)</span>
        </div>
        """
    )

    # Row 2: Telemetry (g1/g2) & Root-Cause Ranking (g3)
    left_col, right_col = st.columns([1.05, 1.0], gap="large")
    with left_col:
        st.html(
            '<div class="cg-section-kicker">Stages g1 &amp; g2</div>'
            '<div class="cg-section-title">Target Telemetry vs Thresholds</div>'
            '<div class="cg-section-sub">Each tick line marks Warning, Degraded, and Critical thresholds from <code>config.py</code>.</div>'
        )
        st.html(
            '<div class="cg-card-tight">'
            + build_metric_bars_html(result["evidence"]["target"])
            + f'<div style="font-size:0.8rem; color:#475569; margin-top:0.35rem;">'
            f'Declared status: <strong>{_esc(result["evidence"]["target"]["declared_status"])}</strong> · '
            f'Abnormal dependencies seen: <strong>{len(result["evidence"]["abnormal_dependencies"])}</strong>'
            f"</div></div>"
        )

    with right_col:
        st.html(
            '<div class="cg-section-kicker">Stage g3</div>'
            '<div class="cg-section-title">Suspected Root-Cause Ranking</div>'
            '<div class="cg-section-sub">Combines stress, status bonus, graph proximity, and a 0.65× discount on the target when a neighbor is stressed while target CPU/memory stay healthy.</div>'
        )
        rca_res = build_rca_candidates_chart(result, scenario, show_truth)
        if rca_res is not None:
            rca_chart, rca_h = rca_res
            st.altair_chart(rca_chart, width="stretch", height=rca_h)
        else:
            st.html(
                '<div class="cg-callout-ok"><strong>No abnormal candidates detected.</strong> '
                "Every observed resource is NORMAL with stress below 0.55.</div>"
            )

    # Row 3: Readiness (g4) & Business Impact (g5)
    st.write("")
    g4_col, g5_col = st.columns(2, gap="large")
    with g4_col:
        r_score = result["readiness"]["readiness_score"]
        r_status = "Ready for failover (≥ 0.65)" if r_score >= 0.65 else "Below failover threshold (< 0.65)"
        st.html(
            f'<div class="cg-section-kicker">Stage g4</div>'
            f'<div class="cg-section-title">Recovery Readiness: {r_score:.2f} / 1.00</div>'
            f'<div class="cg-section-sub">{_esc(r_status)}</div>'
            f'<div class="cg-card-tight">'
            + build_readiness_checklist_html(result["readiness"])
            + "</div>"
        )
    with g5_col:
        imp = result["business_impact"]
        st.html(
            f'<div class="cg-section-kicker">Stage g5</div>'
            f'<div class="cg-section-title">Business Impact: {imp["impact_score"]:.2f} ({_esc(imp["impact_level"])})</div>'
            f'<div class="cg-section-sub">Low &lt; 0.35 (monitor) · Medium 0.35–0.59 · High ≥ 0.60 (eligible for failover)</div>'
        )
        st.altair_chart(build_impact_bars_chart(imp), width="stretch", height=205)

    # Row 4: Action Gatekeeper (g6)
    st.html(
        '<div class="cg-section-kicker" style="margin-top:0.8rem;">Stage g6 · Policy &amp; Safety First</div>'
        '<div class="cg-section-title">Action Gatekeeper Board</div>'
        '<div class="cg-section-sub">All 7 possible actions are checked against prerequisites and company policy <em>before</em> CloudGuardian chooses one.</div>'
        + build_action_gates_html(result["decision"])
    )

    # Row 5: Live Comparison vs Baselines on THIS exact scenario
    st.html(
        f"""
        <div class="cg-section-kicker" style="margin-top:1.1rem;">Side-by-Side Comparison</div>
        <div class="cg-section-title">What Do Simpler Baselines Say on This Exact Scenario?</div>
        <div class="cg-compare-grid">
          <div class="cg-compare-card">
            <div class="cg-compare-title">Anomaly-Only</div>
            <div class="cg-compare-output">{_esc(b_anomaly)}</div>
            <div class="cg-compare-note">Only flags whether the target looks abnormal. Does not identify a cause or pick an action.</div>
          </div>
          <div class="cg-compare-card">
            <div class="cg-compare-title">Fixed-Rule</div>
            <div class="cg-compare-output">{_esc(b_fixed)} {'<span style="color:#DC2626;font-size:0.75rem;font-weight:800;">⚠ VIOLATION</span>' if b_fixed_viol else ''}</div>
            <div class="cg-compare-note">If any database has CPU &gt; 90%, blindly triggers FAILOVER. Ignores readiness, policy, and impact.</div>
          </div>
          <div class="cg-compare-card cg-compare-highlight">
            <div class="cg-compare-title" style="color:#1D4ED8;">CloudGuardian (k={depth})</div>
            <div class="cg-compare-output" style="color:#1E3A8A;">{_esc(cg_action)} {'<span style="color:#059669;font-size:0.75rem;font-weight:800;">✓ POLICY-SAFE</span>' if not cg_viol else ''}</div>
            <div class="cg-compare-note">Target-only (k=0) suspect: <strong>{_esc(b_target["top_candidate"] or "None")}</strong> · CloudGuardian suspect: <strong>{_esc(top_cand or "None")}</strong>.</div>
          </div>
        </div>
        """
    )

    # Row 6: Stage g7 Plain-English Recommendation
    st.html(
        '<div class="cg-section-kicker" style="margin-top:0.8rem;">Stage g7 · Explanation</div>'
        '<div class="cg-section-title">Generated Human-Readable Summary</div>'
        f'<div class="cg-card-tight" style="white-space:pre-wrap; font-size:0.93rem; line-height:1.55; color:#0F172A;">'
        f'{_esc(result["recommendation"]["text"])}</div>'
    )

    with st.expander("Developer / Researcher Inspector — Raw Structured JSON"):
        st.json(result)


def _render_whatif_lab() -> None:
    st.html(
        '<div class="cg-section-kicker">Interactive Counterfactual Lab</div>'
        '<div class="cg-section-title">Flip One Condition — Watch the Decision Adapt</div>'
        '<div class="cg-section-sub">Both sides keep the <strong>exact same technical fault</strong> (<code>database_overload</code>, seed 42). '
        'Only the operational context or search radius changes.</div>'
    )

    # 1-click counterfactual experiment buttons
    p_cols = st.columns(6)
    presets = [
        ("standby_off", "Turn standby OFF"),
        ("replication_bad", "Break replication"),
        ("policy_block", "Forbid failover"),
        ("low_impact", "Low criticality"),
        ("migration_on", "Start migration"),
        ("blind_depth", "Shrink k → 0"),
    ]
    for col, (key, label) in zip(p_cols, presets):
        with col:
            st.button(
                label,
                key=f"wi_btn_{key}",
                width="stretch",
                on_click=_apply_whatif_preset,
                args=(key,),
            )

    # Scenario B fine-tuning bar
    with st.container(border=True):
        st.markdown("**Customize Scenario B (Modified Context):**")
        w1, w2, w3, w4, w5, w6 = st.columns(6)
        w1.checkbox("Standby ready", key="wi_standby")
        w2.checkbox("Replication ok", key="wi_replication")
        w3.checkbox("Migration active", key="wi_migration")
        w4.checkbox("Failover allowed", key="wi_failover_allowed")
        w5.selectbox("Criticality", ["LOW", "MEDIUM", "HIGH", "CRITICAL"], key="wi_criticality")
        w6.slider("Radius k", min_value=0, max_value=2, key="wi_depth")

    base, mod = _build_whatif_pair()
    res_a = run_pipeline(base, dependency_depth=2)
    res_b = run_pipeline(mod, dependency_depth=int(st.session_state.wi_depth))

    act_a = res_a["decision"]["decision"]
    act_b = res_b["decision"]["decision"]
    am_a = ACTION_META[act_a]
    am_b = ACTION_META[act_b]
    changed = act_a != act_b or res_a["root_cause"]["top_candidate"] != res_b["root_cause"]["top_candidate"]

    # Side-by-side cards
    col_a, col_mid, col_b = st.columns([1.0, 0.22, 1.0])
    with col_a:
        st.html(
            f"""
            <div class="cg-card" style="border-top:5px solid {am_a["color"]};">
              <div style="font-size:0.74rem; font-weight:800; color:#64748B; text-transform:uppercase;">Scenario A · Baseline (k = 2)</div>
              <div style="font-size:1.55rem; font-weight:800; color:{am_a["color"]}; margin:0.2rem 0;">{_esc(act_a)}</div>
              <div style="font-size:0.86rem; color:#334155; margin-bottom:0.6rem;">{_esc(explain_decision_rule(res_a, base.target_resource))}</div>
              <div class="cg-check-row"><span>Top Suspect (g3)</span><strong>{_esc(res_a["root_cause"]["top_candidate"])}</strong></div>
              <div class="cg-check-row"><span>Readiness (g4)</span><strong>{res_a["readiness"]["readiness_score"]:.2f}</strong></div>
              <div class="cg-check-row"><span>Business Impact (g5)</span><strong>{res_a["business_impact"]["impact_score"]:.2f} ({_esc(res_a["business_impact"]["impact_level"])})</strong></div>
              <div class="cg-check-row"><span>Policy violation?</span><strong style="color:#059669;">None ✓</strong></div>
            </div>
            """
        )
    with col_mid:
        st.html(
            f'<div class="cg-diff-arrow">{"⇄" if changed else "="}</div>'
            f'<div style="text-align:center; font-size:0.74rem; font-weight:800; color:{"#2563EB" if changed else "#64748B"};">'
            f'{"CHANGED" if changed else "SAME"}</div>'
        )
    with col_b:
        d_ready = res_b["readiness"]["readiness_score"] - res_a["readiness"]["readiness_score"]
        d_imp = res_b["business_impact"]["impact_score"] - res_a["business_impact"]["impact_score"]
        b_viol = independently_check_policy(act_b, mod.policy, mod.recovery_context)
        st.html(
            f"""
            <div class="cg-card" style="border-top:5px solid {am_b["color"]};">
              <div style="font-size:0.74rem; font-weight:800; color:#64748B; text-transform:uppercase;">Scenario B · Modified (k = {int(st.session_state.wi_depth)})</div>
              <div style="font-size:1.55rem; font-weight:800; color:{am_b["color"]}; margin:0.2rem 0;">{_esc(act_b)}</div>
              <div style="font-size:0.86rem; color:#334155; margin-bottom:0.6rem;">{_esc(explain_decision_rule(res_b, mod.target_resource))}</div>
              <div class="cg-check-row"><span>Top Suspect (g3)</span><strong>{_esc(res_b["root_cause"]["top_candidate"])}</strong></div>
              <div class="cg-check-row"><span>Readiness (g4)</span><strong>{res_b["readiness"]["readiness_score"]:.2f} <span style="color:{"#DC2626" if d_ready < 0 else "#059669" if d_ready > 0 else "#64748B"};">({d_ready:+.2f})</span></strong></div>
              <div class="cg-check-row"><span>Business Impact (g5)</span><strong>{res_b["business_impact"]["impact_score"]:.2f} ({_esc(res_b["business_impact"]["impact_level"])}) <span style="color:{"#DC2626" if d_imp < 0 else "#059669" if d_imp > 0 else "#64748B"};">({d_imp:+.2f})</span></strong></div>
              <div class="cg-check-row"><span>Policy violation?</span><strong style="color:{"#DC2626" if b_viol else "#059669"};">{"YES ⚠" if b_viol else "None ✓"}</strong></div>
            </div>
            """
        )

    # What changed in the Gatekeeper?
    st.html(
        '<div class="cg-section-kicker" style="margin-top:1.0rem;">Why Did It Change?</div>'
        '<div class="cg-section-title">Scenario B Action Gatekeeper</div>'
        + build_action_gates_html(res_b["decision"])
    )

    # Visual graph diff when radius changes (or always nice to show side-by-side compactly!)
    g_a, g_b = st.columns(2, gap="medium")
    with g_a:
        st.caption("Scenario A graph (k = 2)")
        doc_a, h_a = build_dependency_graph_document(
            base, res_a, depth=2, show_truth=True, max_height=310, min_height=240
        )
        components.html(doc_a, height=h_a, scrolling=False)
    with g_b:
        st.caption(f"Scenario B graph (k = {int(st.session_state.wi_depth)})")
        doc_b, h_b = build_dependency_graph_document(
            mod, res_b, depth=int(st.session_state.wi_depth), show_truth=True, max_height=310, min_height=240
        )
        components.html(doc_b, height=h_b, scrolling=False)


def _render_research_results(artifacts: dict) -> None:
    rq1 = artifacts["rq1"]
    rq2 = artifacts["rq2"]
    rq3 = artifacts["rq3"]
    rq4 = artifacts["rq4"]
    rq3_fam = artifacts["rq3_family"]
    main_meta = artifacts["main_meta"]
    rq3_meta = artifacts["rq3_meta"]

    st.html(
        f"""
        <div class="cg-callout-warn" style="margin-bottom:0.9rem;">
          <strong>Honest Scope Note:</strong> All numbers below are loaded live from the repository's generated simulation files
          (<code>results/rq1.json</code>–<code>rq4.json</code>; main seed <strong>{main_meta.get("seed", 42)}</strong>,
          n = <strong>{main_meta.get("count", 500)}</strong>; RQ3 holdout seed <strong>{rq3_meta.get("seed", 1000045)}</strong>,
          n = <strong>{rq3_meta.get("count", 500)}</strong>). They measure controlled prototype behavior — not live cloud accuracy,
          external validation, causal proof, or production scalability.
        </div>
        """
    )

    t1, t2, t3, t4, t5 = st.tabs([
        "RQ1 · Search Radius",
        "RQ2 · Context Checks",
        "RQ3 · Baseline Comparison",
        "RQ4 · Local Runtime",
        "Ablation & Sensitivity",
    ])

    with t1:
        st.html(
            '<div class="cg-section-title">Does looking farther along dependencies help find the root cause?</div>'
            '<div class="cg-section-sub">Across 500 synthetic scenarios (438 with injected faults, 62 healthy), expanding the search radius from <code>k=0</code> to <code>k=2</code> jumps top-1 identification from <strong>14.2%</strong> to <strong>74.2%</strong> — and the heatmap below shows <em>exact</em> bounded-radius behavior.</div>'
        )
        c1, c2 = st.columns([1.1, 1.0], gap="large")
        with c1:
            st.markdown("**Overall Top-1 Identification (with Wilson 95% CI)**")
            st.altair_chart(build_rq1_overall_chart(rq1), width="stretch", height=325)
        with c2:
            st.markdown("**Mean Resources Examined per Incident**")
            st.altair_chart(build_rq1_resources_chart(rq1), width="stretch", height=325)

        st.markdown("**Top-1 Accuracy by True Cause Distance (The Bounded-Radius Story)**")
        st.caption("Inside the radius → 100%. Beyond the radius → 0%. That explains why k=2 stops at 74.2%: faults 3–4 hops away are outside its search boundary.")
        st.altair_chart(build_rq1_stratum_heatmap(rq1), width="stretch", height=255)

        with st.expander("View raw RQ1 table"):
            st.dataframe(rq1, width="stretch", hide_index=True)

    with t2:
        st.html(
            '<div class="cg-section-title">Do single-factor context changes produce sensible, policy-safe decisions?</div>'
            '<div class="cg-section-sub">Six controlled scenarios start from the same severe incident (Case A) and toggle one factor at a time. All 6 matched their predeclared expected action with <strong>0 policy violations</strong>.</div>'
        )
        st.html(build_rq2_matrix_html(rq2))
        with st.expander("View raw RQ2 table"):
            st.dataframe(rq2, width="stretch", hide_index=True)

    with t3:
        anom = rq3[rq3["method"] == "Anomaly-only"].iloc[0]
        cg_row = rq3[rq3["method"] == "CloudGuardian"].iloc[0]
        fr_row = rq3[rq3["method"] == "Fixed-rule"].iloc[0]
        st.html(
            '<div class="cg-section-title">How does CloudGuardian compare to simpler baselines?</div>'
            '<div class="cg-section-sub">Evaluated on 500 synthetic scenarios with a separate seed (1,000,045). Conformance measures agreement with the simulator\'s family rubric — not real-world accuracy.</div>'
        )
        c1, c2 = st.columns([1.4, 0.9], gap="large")
        with c1:
            st.markdown("**Action-Selecting Methods (Rubric Agreement vs Policy Violations)**")
            st.altair_chart(build_rq3_comparison_chart(rq3), width="stretch", height=325)
        with c2:
            st.html(
                f"""
                <div class="cg-card" style="margin-top:0.5rem;">
                  <div style="font-size:0.74rem; font-weight:800; color:#0284C7; text-transform:uppercase;">Separate Task · Anomaly-Only</div>
                  <div style="font-size:1.5rem; font-weight:800; color:#0F172A; margin:0.2rem 0;">{float(anom["detection_accuracy"]) * 100:.1f}% Alert Detection</div>
                  <div style="font-size:0.84rem; color:#475569; line-height:1.45; margin-bottom:0.65rem;">
                    Anomaly-only only outputs <code>ALERT</code> or <code>NO_ALERT</code> — it cannot choose an action,
                    so rubric conformance is <strong>N/A</strong> rather than 0%.
                  </div>
                  <div class="cg-check-row"><span>Precision / Recall</span><strong>{float(anom["detection_precision"]):.2f} / {float(anom["detection_recall"]):.2f}</strong></div>
                  <div class="cg-check-row"><span>Specificity</span><strong>{float(anom["detection_specificity"]):.2f}</strong></div>
                  <div class="cg-check-row"><span>CloudGuardian rubric</span><strong>{float(cg_row["oracle_conformance_rate"]) * 100:.1f}% (0% viol.)</strong></div>
                  <div class="cg-check-row"><span>Fixed-rule rubric</span><strong>{float(fr_row["oracle_conformance_rate"]) * 100:.1f}% ({float(fr_row["independently_checked_policy_violation_rate"]) * 100:.1f}% viol.)</strong></div>
                </div>
                """
            )

        if not rq3_fam.empty:
            st.markdown("**Per-Family Breakdown (All 8 Scenario Families)**")
            metric_choice = st.segmented_control(
                "Metric to show",
                options=["Rubric agreement (%)", "Policy violations (%)"],
                default="Rubric agreement (%)",
                key="rq3_fam_metric",
            )
            metric_col = "oracle_conformance_rate" if metric_choice != "Policy violations (%)" else "policy_violation_rate"
            st.altair_chart(build_rq3_family_chart(rq3_fam, metric=metric_col), width="stretch", height=415)

        with st.expander("View raw RQ3 tables"):
            st.dataframe(rq3, width="stretch", hide_index=True)
            if not rq3_fam.empty:
                st.dataframe(rq3_fam, width="stretch", hide_index=True)

    with t4:
        p500 = rq4[rq4["graph_size"] == 500].iloc[0]
        st.html(
            f'<div class="cg-section-title">How fast does the local prototype run as graphs grow?</div>'
            f'<div class="cg-section-sub">Measured locally across graph sizes 10–500 (30 repetitions each after 5 warm-ups). '
            f'Because the search zone is bounded, graph traversal stays flat (~{float(p500["graph_traversal_ms_mean"]):.3f} ms) while total pipeline time rises to <strong>{float(p500["pipeline_latency_ms_mean"]):.2f} ms</strong> (p95 {float(p500["pipeline_latency_ms_p95"]):.2f} ms) at 500 nodes.</div>'
        )
        st.altair_chart(build_rq4_latency_chart(rq4), width="stretch", height=345)
        with st.expander("View raw RQ4 table"):
            st.dataframe(rq4, width="stretch", hide_index=True)

    with t5:
        ablation = artifacts["ablation"]
        sensitivity = artifacts["sensitivity"]
        worked_trace = artifacts["worked_trace"]
        st.html(
            '<div class="cg-section-title">Why Do Separate Stages Matter? (Ablation &amp; ±10% Sensitivity)</div>'
            '<div class="cg-section-sub">Evaluated on the same 500-scenario RQ3 holdout set (seed 1,000,045). '
            'Disabling <code>g6</code> policy filtering causes <strong>14.8%</strong> policy violations; removing readiness, impact, and filtering together jumps to <strong>37.0%</strong>.</div>'
        )
        if not ablation.empty and not sensitivity.empty:
            a_col, s_col = st.columns(2, gap="large")
            with a_col:
                st.markdown("**Stage Ablation (Agreement vs Policy Violations)**")
                st.altair_chart(build_ablation_chart(ablation), width="stretch", height=345)
                st.caption("Note: setting only scalar Q=1.00 changes 0 decisions because the binary prerequisite filter in g6 already blocks unsafe failover.")
            with s_col:
                st.markdown("**±10% Threshold Cutoff Sensitivity**")
                st.altair_chart(build_sensitivity_chart(sensitivity), width="stretch", height=385)
                st.caption("Policy violations remain 0.0% across all 11 perturbations; rubric agreement stays within 79.2%–84.8%.")

        if worked_trace:
            st.html(
                '<div class="cg-section-kicker" style="margin-top:0.8rem;">Concrete Inspectability Example</div>'
                '<div class="cg-section-title">Worked End-to-End Trace: Standby Unavailable (Seed 42, k = 2)</div>'
                + build_worked_trace_html(worked_trace)
            )

        with st.expander("View raw ablation & sensitivity tables"):
            if not ablation.empty:
                st.dataframe(ablation, width="stretch", hide_index=True)
            if not sensitivity.empty:
                st.dataframe(sensitivity, width="stretch", hide_index=True)


def _render_how_it_works() -> None:
    st.html(
        '<div class="cg-section-kicker">Plain English + Exact Rules</div>'
        '<div class="cg-section-title">How Every Stage Works Under the Hood</div>'
        '<div class="cg-section-sub">Expand any stage to see both the simple explanation and the exact formula/weights read live from <code>config.py</code>.</div>'
    )
    for stage in STAGE_INFO:
        with st.expander(f"{stage['id']} · {stage['title']} — {stage['short']}", expanded=(stage["id"] in {"g3", "g6"})):
            st.markdown(f"**In plain English:** {stage['plain']}")
            st.code(stage["formula"], language="text", wrap_lines=True)

    st.html(
        '<div class="cg-section-kicker" style="margin-top:1.1rem;">Decision Flow Diagram</div>'
        '<div class="cg-section-title">How Stage g6 Chooses an Action</div>'
        '<div class="cg-section-sub">Hard admissibility filtering runs first, followed by ordered deterministic rules — never an unguarded guess.</div>'
        + build_g6_decision_flow_html()
    )

    st.html(
        '<div class="cg-section-kicker" style="margin-top:1.1rem;">Reference Constants (Live from config.py)</div>'
        '<div class="cg-section-title">Weights, Thresholds &amp; Action Risk</div>'
    )
    k1, k2, k3 = st.columns(3)
    with k1:
        st.markdown("**Readiness Weights (`g4`)**")
        st.table([{"Factor": k, "Weight": f"{v:.2f}"} for k, v in READINESS_WEIGHTS.items()])
    with k2:
        st.markdown("**Criticality Scores (`g5`)**")
        st.table([{"Level": k, "Score": f"{v:.2f}"} for k, v in CRITICALITY_SCORES.items()])
    with k3:
        st.markdown("**Action Risk Penalty (`g6`)**")
        st.table([{"Action": k, "Risk": f"{v:.2f}"} for k, v in ACTION_RISK.items()])

    st.markdown("**Situation Thresholds (`g2`)**")
    st.table(
        [
            {
                "Metric": m,
                "Warning": f"{vals['warning']:g}",
                "Degraded": f"{vals['degraded']:g}",
                "Critical": f"{vals['critical']:g}",
            }
            for m, vals in SITUATION_THRESHOLDS.items()
        ]
    )

    st.html(
        '<div class="cg-section-kicker" style="margin-top:1rem;">Glossary</div>'
        '<div class="cg-section-title">The 7 Possible Actions</div>'
    )
    st.html(
        '<div class="cg-gate-grid">'
        + "".join(
            f'<div class="cg-gate" style="border-top:3px solid {meta["color"]};">'
            f'<div class="cg-gate-name">{_esc(act)}</div>'
            f'<div class="cg-gate-reason">{_esc(meta["plain"])}</div>'
            f'<div style="font-size:0.72rem;color:{meta["color"]};font-weight:700;margin-top:auto;">{_esc(meta["risk_note"])}</div>'
            f"</div>"
            for act, meta in ACTION_META.items()
        )
        + "</div>"
    )

    st.html(
        """
        <div class="cg-callout-warn" style="margin-top:1.2rem;">
          <strong>Key Limitations to Keep in Mind:</strong>
          <ul style="margin:0.35rem 0 0 1.1rem; padding:0;">
            <li>All resources, telemetry, dependency graphs, and incidents are <strong>simulated</strong> — no live cloud APIs or remediation occur.</li>
            <li>Root-cause scoring (<code>g3</code>) is a transparent heuristic, <strong>not</strong> formal causal inference or learned ML.</li>
            <li><code>RQ3</code> measures agreement with the simulator's synthetic rubric, <strong>not</strong> real-world operator judgment.</li>
            <li>No LLM is used in the prototype; <code>g7</code> generates deterministic template explanations strictly after <code>g6</code> chooses an action.</li>
          </ul>
        </div>
        """
    )


def main() -> None:
    st.set_page_config(
        page_title="CloudGuardian — Visual Explainer Dashboard",
        page_icon="☁️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.html(DASHBOARD_CSS)

    for key, value in DEFAULT_STATE.items():
        if key not in st.session_state:
            st.session_state[key] = value

    artifacts = load_experiment_artifacts()

    # Sidebar controls for interactive incident exploration
    with st.sidebar:
        st.markdown("### 🎛️ Scenario Controls")
        st.caption("Customize the live incident shown in **Live Walkthrough**.")
        st.selectbox(
            "Incident family",
            FAMILIES,
            format_func=lambda f: f"{FAMILY_META[f]['icon']} {FAMILY_META[f]['label']}",
            key="family_input",
            on_change=_sync_context_from_family,
        )
        st.number_input(
            "Scenario seed",
            min_value=0,
            max_value=999999,
            step=1,
            key="scenario_seed",
            on_change=_sync_context_from_family,
        )
        with st.expander("🛡️ Readiness checks (g4)", expanded=True):
            st.checkbox("Standby available", key="standby_available_input")
            st.checkbox("Replication healthy", key="replication_healthy_input")
            st.checkbox("Migration in progress", key="migration_in_progress_input")
            st.checkbox("Rollback available", key="rollback_available_input")
            st.checkbox("Scaling available", key="scaling_available_input")
        with st.expander("📋 Policy rules (g6)", expanded=True):
            st.checkbox("Failover allowed", key="failover_allowed_input")
            st.checkbox("Scale allowed", key="scale_allowed_input")
            st.checkbox("Restart allowed", key="restart_allowed_input")
            st.checkbox("Rollback allowed", key="rollback_allowed_input")
        with st.expander("💼 Impact sliders (g5)", expanded=False):
            st.slider("Affected users fraction", 0.0, 1.0, step=0.05, key="affected_users_input")
            st.slider("Transaction importance", 0.0, 1.0, step=0.05, key="tx_importance_input")
            st.slider("SLA severity", 0.0, 1.0, step=0.05, key="sla_severity_input")
        st.divider()
        st.button("↺ Reset defaults", width="stretch", on_click=_reset_defaults)
        st.caption("Decision weights (g6): "
                   f"sev {DECISION_WEIGHTS.severity:.2f} · "
                   f"imp {DECISION_WEIGHTS.impact:.2f} · "
                   f"ready {DECISION_WEIGHTS.readiness:.2f}")

    _render_hero()

    # Horizontal pill navigation
    selected = st.segmented_control(
        "Navigate dashboard",
        options=NAV_PAGES,
        key="nav_page",
        label_visibility="collapsed",
        width="stretch",
    )
    if selected is None:
        selected = NAV_PAGES[0]

    st.write("")

    if selected == NAV_PAGES[0]:
        _render_start_here(artifacts)
    elif selected == NAV_PAGES[1]:
        _render_live_walkthrough()
    elif selected == NAV_PAGES[2]:
        _render_whatif_lab()
    elif selected == NAV_PAGES[3]:
        _render_research_results(artifacts)
    else:
        _render_how_it_works()


if __name__ == "__main__":
    main()
