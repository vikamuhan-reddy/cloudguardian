"""RQ3: oracle-conformance comparison on a separate seeded scenario set."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

from baselines.anomaly_only import predict as anomaly_predict
from baselines.fixed_rule import predict as fixed_predict
from cloudguardian.pipeline import run_pipeline
from evaluation.metrics import wilson_interval
from evaluation.oracle import independently_check_policy
from experiments.common import FIGURES, TABLES, ensure_output_dirs
from simulator.scenario_generator import generate_scenarios


def run(seed: int = 42, count: int = 500) -> pd.DataFrame:
    ensure_output_dirs()
    holdout_seed = seed + 1_000_003
    scenarios = generate_scenarios(count=count, seed=holdout_seed)
    oracle_actions = [scenario.ground_truth_action for scenario in scenarios]
    pipeline_results = [run_pipeline(scenario, dependency_depth=2) for scenario in scenarios]
    predictions = {
        "Fixed-rule": [fixed_predict(scenario) for scenario in scenarios],
        "CloudGuardian": [result["decision"]["decision"] for result in pipeline_results],
    }
    rows = []
    family_rows = []
    for method, actions in predictions.items():
        successes = sum(action == truth for action, truth in zip(actions, oracle_actions))
        lower, upper = wilson_interval(successes, count)
        violations = sum(
            independently_check_policy(action, scenario.policy, scenario.recovery_context)
            for action, scenario in zip(actions, scenarios)
        )
        rows.append(
            {
                "method": method,
                "oracle_conformance_rate": successes / count,
                "wilson_95_lower": lower,
                "wilson_95_upper": upper,
                "independently_checked_policy_violation_rate": violations / count,
                "scenario_count": count,
                "evaluation_seed": holdout_seed,
                "metric_interpretation": "agreement with synthetic scenario rubric; not external accuracy",
            }
        )
        for family in sorted({scenario.family for scenario in scenarios}):
            indices = [i for i, scenario in enumerate(scenarios) if scenario.family == family]
            family_successes = sum(actions[i] == oracle_actions[i] for i in indices)
            family_lower, family_upper = wilson_interval(family_successes, len(indices))
            family_rows.append(
                {
                    "method": method,
                    "family": family,
                    "scenario_count": len(indices),
                    "oracle_conformance_rate": family_successes / len(indices),
                    "wilson_95_lower": family_lower,
                    "wilson_95_upper": family_upper,
                    "policy_violation_rate": sum(
                        independently_check_policy(
                            actions[i],
                            scenarios[i].policy,
                            scenarios[i].recovery_context,
                        )
                        for i in indices
                    )
                    / len(indices),
                }
            )

    alert_predictions = [anomaly_predict(scenario) == "ALERT" for scenario in scenarios]
    incident_truth = [scenario.ground_truth_root_cause is not None for scenario in scenarios]
    true_positive = sum(p and t for p, t in zip(alert_predictions, incident_truth))
    false_positive = sum(p and not t for p, t in zip(alert_predictions, incident_truth))
    true_negative = sum(not p and not t for p, t in zip(alert_predictions, incident_truth))
    false_negative = sum(not p and t for p, t in zip(alert_predictions, incident_truth))
    detection_successes = true_positive + true_negative
    detection_lower, detection_upper = wilson_interval(detection_successes, count)
    rows.append(
        {
            "method": "Anomaly-only",
            "oracle_conformance_rate": float("nan"),
            "wilson_95_lower": float("nan"),
            "wilson_95_upper": float("nan"),
            "independently_checked_policy_violation_rate": float("nan"),
            "scenario_count": count,
            "evaluation_seed": holdout_seed,
            "metric_interpretation": "incident-presence detection against independent cause-existence label",
            "detection_accuracy": detection_successes / count,
            "detection_wilson_95_lower": detection_lower,
            "detection_wilson_95_upper": detection_upper,
            "detection_precision": true_positive / max(true_positive + false_positive, 1),
            "detection_recall": true_positive / max(true_positive + false_negative, 1),
            "detection_specificity": true_negative / max(true_negative + false_positive, 1),
        }
    )

    frame = pd.DataFrame(rows)
    frame.to_csv(TABLES / "rq3.csv", index=False)
    pd.DataFrame(family_rows).to_csv(TABLES / "rq3_by_family.csv", index=False)
    figure, (action_axis, detection_axis) = plt.subplots(1, 2, figsize=(10, 4.5))
    action_frame = frame[frame["method"] != "Anomaly-only"]
    action_axis.bar(
        action_frame["method"],
        action_frame["oracle_conformance_rate"],
        yerr=[
            action_frame["oracle_conformance_rate"] - action_frame["wilson_95_lower"],
            action_frame["wilson_95_upper"] - action_frame["oracle_conformance_rate"],
        ],
        capsize=4,
        color=["#dd8452", "#4c72b0"],
    )
    action_axis.set(ylabel="Synthetic oracle conformance", ylim=(0, 1), title="Action-selecting methods")
    action_axis.grid(axis="y", alpha=0.25)
    detection_axis.bar(
        ["Anomaly-only"],
        [detection_successes / count],
        yerr=[
            [detection_successes / count - detection_lower],
            [detection_upper - detection_successes / count],
        ],
        capsize=4,
        color="#999999",
    )
    detection_axis.set(ylabel="Incident detection accuracy", ylim=(0, 1), title="Detection-only method")
    detection_axis.grid(axis="y", alpha=0.25)
    figure.suptitle("RQ3: Synthetic holdout evaluation (distinct output types)")
    figure.tight_layout()
    figure.savefig(FIGURES / "rq3_baseline_comparison.png", dpi=300)
    plt.close(figure)
    return frame
