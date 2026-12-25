"""RQ4: simulation timing and bounded-context examination counts."""

from __future__ import annotations

from statistics import mean, median, stdev
from time import perf_counter

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from cloudguardian.dependency import build_dependency_graph, bounded_neighborhood
from cloudguardian.models import Scenario
from cloudguardian.pipeline import run_pipeline
from experiments.common import FIGURES, TABLES, ensure_output_dirs
from simulator.resource_generator import make_resource


def _large_scenario(size: int, seed: int) -> Scenario:
    resources = {
        "api-03": make_resource("api-03", "API_GATEWAY", cpu=95, memory=87, latency_ms=900, error_rate=7, status="DEGRADED")
    }
    for index in range(1, size):
        resource_id = f"resource-{index:04d}"
        kind = "DATABASE" if index == min(2, size - 1) else "APPLICATION_SERVER"
        is_cause = index == min(2, size - 1)
        resources[resource_id] = make_resource(
            resource_id,
            kind,
            cpu=94 if is_cause else 35,
            memory=82 if is_cause else 45,
            latency_ms=210 if is_cause else 80,
            error_rate=0.8,
            status="DEGRADED" if is_cause else "NORMAL",
        )
    dependencies = [
        ("api-03" if index == 1 else f"resource-{index - 1:04d}", f"resource-{index:04d}", "DEPENDS_ON")
        for index in range(1, size)
    ]
    return Scenario(
        scenario_id=f"overhead-{size}-{seed}",
        seed=seed,
        target_resource="api-03",
        resources=resources,
        dependencies=dependencies,
        business_context={
            "criticality": "HIGH",
            "affected_users_fraction": 0.8,
            "transaction_importance": 0.8,
            "sla_severity": 0.8,
        },
        recovery_context={
            "standby_available": True,
            "replication_healthy": True,
            "migration_in_progress": False,
            "rollback_available": True,
            "scaling_available": True,
        },
        policy={"failover_allowed": True, "scale_allowed": True},
        ground_truth_root_cause=f"resource-{min(2, size - 1):04d}",
        ground_truth_action="FAILOVER",
        family="overhead",
    )


def run(seed: int = 42, repetitions: int = 30, warmups: int = 5) -> pd.DataFrame:
    ensure_output_dirs()
    if repetitions < 2 or warmups < 0:
        raise ValueError("RQ4 requires at least two repetitions and nonnegative warmups")
    rows = []
    for size in (10, 25, 50, 100, 250, 500):
        scenario = _large_scenario(size, seed)
        graph = build_dependency_graph(scenario.resources, scenario.dependencies)
        traversal_times = []
        pipeline_times = []
        examined = []
        # Exclude interpreter/import/cache warm-up calls from the reported samples.
        for _ in range(warmups):
            bounded_neighborhood(graph, scenario.target_resource, depth=2)
            run_pipeline(scenario, dependency_depth=2)
        for _ in range(repetitions):
            start = perf_counter()
            context = bounded_neighborhood(graph, scenario.target_resource, depth=2)
            traversal_times.append((perf_counter() - start) * 1000.0)
            examined.append(len(context))
            start = perf_counter()
            run_pipeline(scenario, dependency_depth=2)
            pipeline_times.append((perf_counter() - start) * 1000.0)
        rows.append(
            {
                "graph_size": size,
                "repetitions": repetitions,
                "warmups_excluded": warmups,
                "resources_examined_mean": mean(examined),
                "graph_traversal_ms_mean": mean(traversal_times),
                "graph_traversal_ms_sd": stdev(traversal_times) if repetitions > 1 else 0.0,
                "graph_traversal_ms_p50": median(traversal_times),
                "graph_traversal_ms_p95": float(np.percentile(traversal_times, 95)),
                "pipeline_latency_ms_mean": mean(pipeline_times),
                "pipeline_latency_ms_sd": stdev(pipeline_times) if repetitions > 1 else 0.0,
                "pipeline_latency_ms_p50": median(pipeline_times),
                "pipeline_latency_ms_p95": float(np.percentile(pipeline_times, 95)),
            }
        )
    frame = pd.DataFrame(rows)
    frame.to_csv(TABLES / "rq4.csv", index=False)
    figure, axis = plt.subplots(figsize=(7.5, 4.5))
    axis.errorbar(
        frame["graph_size"],
        frame["pipeline_latency_ms_mean"],
        yerr=frame["pipeline_latency_ms_sd"],
        marker="o",
        capsize=3,
        label="Pipeline",
    )
    axis.errorbar(
        frame["graph_size"],
        frame["graph_traversal_ms_mean"],
        yerr=frame["graph_traversal_ms_sd"],
        marker="s",
        capsize=3,
        label="Bounded traversal",
    )
    axis.set(xlabel="Simulated graph resources", ylabel="Latency (ms)", title="RQ4: Simulated reasoning overhead")
    axis.grid(True, alpha=0.25)
    axis.legend()
    figure.tight_layout()
    figure.savefig(FIGURES / "rq4_latency.png", dpi=300)
    plt.close(figure)
    return frame
