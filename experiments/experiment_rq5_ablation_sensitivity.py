"""Stage ablation, cutoff sensitivity (±10%), and worked g1–g7 trace generator."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd

from cloudguardian.decision import choose_decision
from cloudguardian.models import Scenario
from cloudguardian.pipeline import run_pipeline
from evaluation.metrics import wilson_interval
from evaluation.oracle import independently_check_policy
from experiments.common import FIGURES, GENERATED, TABLES, ensure_output_dirs, write_json
from simulator.scenario_generator import generate_scenario, generate_scenarios


def _evaluate_variant(
    scenarios: list[Scenario],
    baseline_actions: list[str],
    *,
    variant: str,
    description: str,
    depth: int = 2,
    disable_g4_score: bool = False,
    disable_g5_impact: bool = False,
    apply_admissibility_filter: bool = True,
    low_impact_threshold: float = 0.35,
    failover_impact_threshold: float = 0.60,
    failover_readiness_threshold: float = 0.65,
    ambiguity_margin: float = 0.04,
) -> dict[str, Any]:
    count = len(scenarios)
    matches = 0
    violations = 0
    flipped = 0

    for scenario, base_action in zip(scenarios, baseline_actions):
        full = run_pipeline(scenario, dependency_depth=depth)
        readiness = (
            {"readiness_score": 1.0, "factors": full["readiness"]["factors"]}
            if disable_g4_score
            else full["readiness"]
        )
        impact = (
            {"impact_score": 0.75, "impact_level": "HIGH", "factors": full["business_impact"]["factors"]}
            if disable_g5_impact
            else full["business_impact"]
        )
        dec = choose_decision(
            full["situation"],
            readiness,
            impact,
            scenario.recovery_context,
            scenario.policy,
            root_cause=full["root_cause"],
            target_resource_id=scenario.target_resource,
            low_impact_threshold=low_impact_threshold,
            failover_impact_threshold=failover_impact_threshold,
            failover_readiness_threshold=failover_readiness_threshold,
            ambiguity_margin=ambiguity_margin,
            apply_admissibility_filter=apply_admissibility_filter,
        )
        action = dec["decision"]
        if action == scenario.ground_truth_action:
            matches += 1
        if independently_check_policy(action, scenario.policy, scenario.recovery_context):
            violations += 1
        if action != base_action:
            flipped += 1

    lo, hi = wilson_interval(matches, count)
    return {
        "variant": variant,
        "description": description,
        "scenario_count": count,
        "oracle_matches": matches,
        "oracle_conformance_rate": matches / count,
        "wilson_95_lower": lo,
        "wilson_95_upper": hi,
        "policy_violations": violations,
        "policy_violation_rate": violations / count,
        "decisions_changed_vs_full": flipped,
    }


def build_worked_trace(seed: int = 42) -> dict[str, Any]:
    """Generate the compact end-to-end g1–g7 trace for RQ2 Case B (standby unavailable)."""
    scenario = deepcopy(generate_scenario(seed, 0, "database_overload"))
    scenario.scenario_id = "B_standby_unavailable"
    scenario.business_context.update(
        criticality="HIGH",
        affected_users_fraction=0.85,
        transaction_importance=0.85,
        sla_severity=0.85,
    )
    scenario.recovery_context.update(
        standby_available=False,
        replication_healthy=True,
        migration_in_progress=False,
        rollback_available=True,
        scaling_available=True,
    )
    scenario.policy.update(
        failover_allowed=True,
        scale_allowed=True,
        restart_allowed=True,
        rollback_allowed=True,
        allowed_actions=None,
    )
    result = run_pipeline(scenario, dependency_depth=2)
    return {
        "scenario_id": scenario.scenario_id,
        "family": scenario.family,
        "seed": seed,
        "dependency_depth": 2,
        "inputs": {
            "target": scenario.target_resource,
            "target_metrics": result["evidence"]["target"]["metrics"],
            "top_dep_id": result["root_cause"]["top_candidate"],
            "business_context": scenario.business_context,
            "recovery_context": scenario.recovery_context,
            "policy": {k: v for k, v in scenario.policy.items() if k != "allowed_actions"},
        },
        "pipeline_output": result,
        "independent_policy_violation": independently_check_policy(
            result["decision"]["decision"], scenario.policy, scenario.recovery_context
        ),
    }


def run(seed: int = 42, count: int = 500) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Run stage ablation and ±10% cutoff sensitivity on the RQ3 holdout seed."""
    ensure_output_dirs()
    holdout_seed = seed + 1_000_003
    scenarios = generate_scenarios(count=count, seed=holdout_seed)
    baseline_actions = [
        run_pipeline(sc, dependency_depth=2)["decision"]["decision"] for sc in scenarios
    ]

    ablation_specs = [
        ("Full CloudGuardian (g1–g7)", "Complete 7-stage pipeline (k = 2)", {}),
        ("w/o g3 dep. context (k = 0)", "Target-only observations; no neighbor RCA", {"depth": 0}),
        ("w/o g4 readiness score", "Forces Q = 1.00 (keeps policy/prereq filter)", {"disable_g4_score": True}),
        ("w/o g5 business impact", "Forces B = 0.75 (HIGH) for all scenarios", {"disable_g5_impact": True}),
        ("w/o g6 admissibility filter", "Skips policy & recovery gate filtering", {"apply_admissibility_filter": False}),
        (
            "w/o g4 + g5 + g6 filter",
            "No readiness, impact, or admissibility gates",
            {"disable_g4_score": True, "disable_g5_impact": True, "apply_admissibility_filter": False},
        ),
    ]
    ablation_rows = [
        _evaluate_variant(scenarios, baseline_actions, variant=name, description=desc, **kwargs)
        for name, desc, kwargs in ablation_specs
    ]
    ablation_df = pd.DataFrame(ablation_rows)
    ablation_df.to_csv(TABLES / "ablation.csv", index=False)

    sensitivity_specs = [
        ("Default cutoffs", "low=0.35, high=0.60, ready=0.65, margin=0.04", {}),
        ("Low-impact -10%", "low_impact = 0.315", {"low_impact_threshold": 0.315}),
        ("Low-impact +10%", "low_impact = 0.385", {"low_impact_threshold": 0.385}),
        ("Failover-impact -10%", "failover_impact = 0.540", {"failover_impact_threshold": 0.54}),
        ("Failover-impact +10%", "failover_impact = 0.660", {"failover_impact_threshold": 0.66}),
        ("Readiness -10%", "failover_readiness = 0.585", {"failover_readiness_threshold": 0.585}),
        ("Readiness +10%", "failover_readiness = 0.715", {"failover_readiness_threshold": 0.715}),
        ("Ambiguity margin -10%", "margin = 0.036", {"ambiguity_margin": 0.036}),
        ("Ambiguity margin +10%", "margin = 0.044", {"ambiguity_margin": 0.044}),
        (
            "All cutoffs -10%",
            "0.315 / 0.540 / 0.585 / 0.036",
            {
                "low_impact_threshold": 0.315,
                "failover_impact_threshold": 0.54,
                "failover_readiness_threshold": 0.585,
                "ambiguity_margin": 0.036,
            },
        ),
        (
            "All cutoffs +10%",
            "0.385 / 0.660 / 0.715 / 0.044",
            {
                "low_impact_threshold": 0.385,
                "failover_impact_threshold": 0.66,
                "failover_readiness_threshold": 0.715,
                "ambiguity_margin": 0.044,
            },
        ),
    ]
    sensitivity_rows = [
        _evaluate_variant(scenarios, baseline_actions, variant=name, description=desc, **kwargs)
        for name, desc, kwargs in sensitivity_specs
    ]
    sensitivity_df = pd.DataFrame(sensitivity_rows)
    sensitivity_df.to_csv(TABLES / "sensitivity.csv", index=False)

    worked_trace = build_worked_trace(seed=seed)
    write_json(GENERATED / "worked_trace_standby_unavailable.json", worked_trace)

    # Compact two-panel diagnostic figure
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    y1 = range(len(ablation_df))
    ax1.barh([i - 0.18 for i in y1], ablation_df["oracle_conformance_rate"] * 100, height=0.35, color="#2563EB", label="Rubric agreement (%)")
    ax1.barh([i + 0.18 for i in y1], ablation_df["policy_violation_rate"] * 100, height=0.35, color="#DC2626", label="Policy violations (%)")
    ax1.set_yticks(list(y1))
    ax1.set_yticklabels(ablation_df["variant"], fontsize=8.5)
    ax1.invert_yaxis()
    ax1.set(xlim=(0, 100), xlabel="Share of 500 scenarios (%)", title="Stage Ablation (RQ3 holdout)")
    ax1.legend(loc="lower right", fontsize=8)
    ax1.grid(axis="x", alpha=0.25)

    y2 = range(len(sensitivity_df))
    ax2.barh(list(y2), sensitivity_df["oracle_conformance_rate"] * 100, color="#0D9488")
    ax2.set_yticks(list(y2))
    ax2.set_yticklabels(sensitivity_df["variant"], fontsize=8.5)
    ax2.invert_yaxis()
    ax2.set(xlim=(0, 100), xlabel="Rubric agreement (%)", title="±10% Cutoff Sensitivity (0% violations)")
    ax2.grid(axis="x", alpha=0.25)

    fig.tight_layout()
    fig.savefig(FIGURES / "rq5_ablation_sensitivity.png", dpi=300)
    plt.close(fig)
    return ablation_df, sensitivity_df, worked_trace
