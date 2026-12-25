"""RQ1: evaluate root-cause ranking under bounded dependency depths."""

from __future__ import annotations

from time import perf_counter

import matplotlib.pyplot as plt
import pandas as pd

from cloudguardian.pipeline import run_pipeline
from evaluation.metrics import false_attribution_rate, top_k_accuracy, wilson_interval
from experiments.common import FIGURES, TABLES, ensure_output_dirs
from simulator.scenario_generator import generate_scenarios


def run(seed: int = 42, count: int = 500) -> pd.DataFrame:
    ensure_output_dirs()
    scenarios = generate_scenarios(count=count, seed=seed)
    rows = []
    for depth in (0, 1, 2):
        candidates = []
        truths = []
        scenario_ids = []
        false_positive = []
        counts = []
        latencies = []
        for scenario in scenarios:
            started = perf_counter()
            result = run_pipeline(scenario, dependency_depth=depth)
            latencies.append((perf_counter() - started) * 1000.0)
            ranked = [item["resource_id"] for item in result["root_cause"]["candidates"]]
            candidates.append(ranked)
            truths.append(scenario.ground_truth_root_cause)
            scenario_ids.append(scenario.scenario_id)
            false_positive.append(
                scenario.ground_truth_root_cause is None and bool(ranked) and result["situation"]["state"] == "NORMAL"
            )
            counts.append(result["number_of_resources_examined"])
        rows.append({
                "dependency_depth": depth,
                "stratum": "ALL",
                "scenario_count": count,
                "incident_scenarios": sum(truth is not None for truth in truths),
                "top1_rca_accuracy": top_k_accuracy(candidates, truths, 1),
                "top3_rca_accuracy": top_k_accuracy(candidates, truths, 3),
                "false_attribution_rate": false_attribution_rate(candidates, truths),
                "healthy_false_attribution_rate": sum(false_positive) / max(sum(t is None for t in truths), 1),
                "mean_resources_examined": sum(counts) / len(counts),
                "mean_decision_latency_ms": sum(latencies) / len(latencies),
                "labeled_incident_scenarios": sum(truth is not None for truth in truths),
            })
        overall_successes = sum(
            bool(prediction) and prediction[0] == truth
            for prediction, truth in zip(candidates, truths)
            if truth is not None
        )
        overall_denominator = sum(truth is not None for truth in truths)
        overall_lower, overall_upper = wilson_interval(
            overall_successes, overall_denominator
        )
        rows[-1]["top1_wilson_95_lower"] = overall_lower
        rows[-1]["top1_wilson_95_upper"] = overall_upper
        for cause_distance in sorted({scenario.cause_depth for scenario in scenarios}):
            selected = [
                i for i, scenario in enumerate(scenarios)
                if scenario.ground_truth_root_cause is not None
                and scenario.cause_depth == cause_distance
            ]
            if not selected:
                continue
            subset_predictions = [candidates[i] for i in selected]
            subset_truths = [truths[i] for i in selected]
            successes = sum(
                bool(prediction) and prediction[0] == truth
                for prediction, truth in zip(subset_predictions, subset_truths)
            )
            lower, upper = wilson_interval(successes, len(selected))
            rows.append({
                "dependency_depth": depth,
                "stratum": f"cause_distance_{cause_distance}",
                "scenario_count": len(selected),
                "incident_scenarios": len(selected),
                "top1_rca_accuracy": top_k_accuracy(subset_predictions, subset_truths, 1),
                "top1_wilson_95_lower": lower,
                "top1_wilson_95_upper": upper,
                "top3_rca_accuracy": top_k_accuracy(subset_predictions, subset_truths, 3),
                "false_attribution_rate": false_attribution_rate(subset_predictions, subset_truths),
                "healthy_false_attribution_rate": float("nan"),
                "mean_resources_examined": sum(counts[i] for i in selected) / len(selected),
                "mean_decision_latency_ms": sum(latencies[i] for i in selected) / len(selected),
                "labeled_incident_scenarios": len(selected),
            })
    frame = pd.DataFrame(rows)
    frame.to_csv(TABLES / "rq1.csv", index=False)
    figure, axis = plt.subplots(figsize=(7, 4.5))
    overall = frame[frame["stratum"] == "ALL"]
    axis.plot(overall["dependency_depth"], overall["top1_rca_accuracy"], marker="o", label="Top-1")
    axis.plot(overall["dependency_depth"], overall["top3_rca_accuracy"], marker="s", label="Top-3")
    axis.set(xlabel="Dependency depth (hops)", ylabel="RCA accuracy", ylim=(0, 1), title="RQ1: RCA accuracy by bounded context")
    axis.grid(True, alpha=0.25)
    axis.legend()
    figure.tight_layout()
    figure.savefig(FIGURES / "rq1_rca_accuracy.png", dpi=300)
    plt.close(figure)
    figure, axis = plt.subplots(figsize=(7, 4.5))
    axis.plot(overall["dependency_depth"], overall["mean_resources_examined"], marker="o", color="#c44e52")
    axis.set(xlabel="Dependency depth (hops)", ylabel="Mean resources examined", title="RQ1: Bounded-context cost")
    axis.grid(True, alpha=0.25)
    figure.tight_layout()
    figure.savefig(FIGURES / "rq1_resources_examined.png", dpi=300)
    plt.close(figure)
    return frame
