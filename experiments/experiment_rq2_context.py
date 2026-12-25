"""RQ2: counterfactual decision changes under contextual constraints."""

from __future__ import annotations

from copy import deepcopy

import matplotlib.pyplot as plt
import pandas as pd

from cloudguardian.pipeline import run_pipeline
from evaluation.oracle import independently_check_policy
from experiments.common import FIGURES, TABLES, ensure_output_dirs
from simulator.scenario_generator import generate_scenario


def run(seed: int = 42) -> pd.DataFrame:
    ensure_output_dirs()
    base = generate_scenario(seed, 0, "database_overload")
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
    )
    base.policy.update(
        failover_allowed=True,
        scale_allowed=True,
        restart_allowed=True,
        rollback_allowed=True,
    )
    cases = [("A_baseline", base)]
    for label, change in (
        ("B_standby_unavailable", ("recovery", "standby_available", False)),
        ("C_low_business_impact", ("business", "criticality", "LOW")),
        ("D_failover_forbidden", ("policy", "failover_allowed", False)),
        ("E_replication_unhealthy", ("recovery", "replication_healthy", False)),
        ("F_migration_active", ("recovery", "migration_in_progress", True)),
    ):
        scenario = deepcopy(base)
        area, key, value = change
        target = {
            "recovery": scenario.recovery_context,
            "business": scenario.business_context,
            "policy": scenario.policy,
        }[area]
        target[key] = value
        if label == "C_low_business_impact":
            scenario.business_context.update(
                affected_users_fraction=0.15, transaction_importance=0.2, sla_severity=0.2
            )
        scenario.scenario_id = label
        cases.append((label, scenario))

    expected_decisions = {
        "A_baseline": "FAILOVER",
        "B_standby_unavailable": "SCALE",
        "C_low_business_impact": "MONITOR",
        "D_failover_forbidden": "SCALE",
        "E_replication_unhealthy": "SCALE",
        "F_migration_active": "SCALE",
    }
    rows = []
    for label, scenario in cases:
        result = run_pipeline(scenario)
        action = result["decision"]["decision"]
        rows.append(
            {
                "case": label,
                "decision": action,
                "expected_decision": expected_decisions[label],
                "oracle_match": action == expected_decisions[label],
                "decision_changes_from_baseline": action != expected_decisions["A_baseline"],
                "readiness_score": result["readiness"]["readiness_score"],
                "impact_score": result["business_impact"]["impact_score"],
                "policy_violation": independently_check_policy(
                    action, scenario.policy, scenario.recovery_context
                ),
            }
        )
    frame = pd.DataFrame(rows)
    frame.to_csv(TABLES / "rq2.csv", index=False)
    figure, axis = plt.subplots(figsize=(9, 4.8))
    action_positions = {name: index for index, name in enumerate(sorted(frame["decision"].unique()))}
    axis.bar(frame["case"], [action_positions[action] for action in frame["decision"]], color="#4c72b0")
    axis.set(
        title="RQ2: Selected action under controlled context changes",
        ylabel="Selected action",
        yticks=list(action_positions.values()),
        yticklabels=list(action_positions.keys()),
    )
    axis.tick_params(axis="x", rotation=25)
    axis.grid(axis="y", alpha=0.2)
    figure.tight_layout()
    figure.savefig(FIGURES / "rq2_context_decisions.png", dpi=300)
    plt.close(figure)
    return frame
