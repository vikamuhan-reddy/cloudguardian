"""Run validation and all research experiments; write reproducible artifacts."""

from __future__ import annotations

import json
import argparse
import logging
import subprocess
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from config import MAIN_SCENARIO_COUNT, SEED, reproducibility_config
from experiments.common import (
    GENERATED,
    LOGS,
    RESULTS,
    SCENARIOS,
    TABLES,
    ensure_output_dirs,
    software_versions,
    write_json,
)
from experiments.experiment_rq1_dependency import run as run_rq1
from experiments.experiment_rq2_context import run as run_rq2
from experiments.experiment_rq3_baseline import run as run_rq3
from experiments.experiment_rq4_overhead import run as run_rq4
from experiments.experiment_rq5_ablation_sensitivity import run as run_rq5
from simulator.scenario_generator import generate_scenarios, scenario_to_dict


def _write_reports(
    tables: dict[str, pd.DataFrame],
    elapsed: float,
    tests: str,
    seed: int,
    scenario_count: int,
    rq4_repetitions: int,
    rq4_warmups: int,
) -> None:
    rq_lines = [
        "# CloudGuardian Experiment Report",
        "",
        "Simulation-based evidence only; these results do not establish production scalability or real-world safety.",
        "",
        f"- Seed: {seed}",
        f"- Main evaluation scenarios: {scenario_count}",
        f"- RQ4 repetitions per graph size: {rq4_repetitions}",
        f"- RQ4 excluded warm-up calls per size: {rq4_warmups}",
        f"- Total experiment runtime: {elapsed:.3f} seconds",
        "",
    ]
    for name, frame in tables.items():
        rq_lines.extend([f"## {name.upper()}", "", frame.to_markdown(index=False), ""])
        if name == "rq1":
            overall = frame[frame["stratum"] == "ALL"]
            best = overall.loc[overall["top1_rca_accuracy"].idxmax()]
            rq_lines.append(
                f"Observed top-1 accuracy was highest at k={int(best['dependency_depth'])} "
                f"({best['top1_rca_accuracy']:.3f}, Wilson 95% interval "
                f"{best['top1_wilson_95_lower']:.3f}–{best['top1_wilson_95_upper']:.3f}); "
                "results are specific to this synthetic generator."
            )
        elif name == "rq2":
            rq_lines.append(
                f"Independent expected-decision oracle agreement was "
                f"{frame['oracle_match'].mean():.3f}; policy violations observed: "
                f"{int(frame['policy_violation'].sum())}."
            )
        elif name == "rq3":
            cg = frame.loc[frame["method"] == "CloudGuardian"].iloc[0]
            rq_lines.append(
                f"CloudGuardian synthetic oracle-conformance was "
                f"{cg['oracle_conformance_rate']:.3f} "
                f"(Wilson 95% interval {cg['wilson_95_lower']:.3f}–{cg['wilson_95_upper']:.3f}); "
                f"independently checked policy violation rate was "
                f"{cg['independently_checked_policy_violation_rate']:.3f}."
            )
            rq_lines.append(
                "Anomaly-only emits ALERT/NO_ALERT and does not select an action; its decision "
                "oracle-conformance is not applicable. Incident-detection metrics compare its alert "
                "with the independent cause-existence label. The generated test set uses a seed "
                "different from RQ1, but remains synthetic and family-rubric-labeled; this is not "
                "external validation or evidence of generalization."
            )
        elif name == "rq4":
            largest = frame.iloc[-1]
            rq_lines.append(
                f"At {int(largest['graph_size'])} resources, mean bounded pipeline latency was "
                f"{largest['pipeline_latency_ms_mean']:.3f} ms "
                f"(sample SD {largest['pipeline_latency_ms_sd']:.3f} ms; "
                f"p50 {largest['pipeline_latency_ms_p50']:.3f} ms; "
                f"p95 {largest['pipeline_latency_ms_p95']:.3f} ms)."
            )
        rq_lines.append("")
    per_family_path = TABLES / "rq3_by_family.csv"
    if per_family_path.exists():
        per_family = pd.read_csv(per_family_path)
        rq_lines.extend(
            [
                "## RQ3 Per-family detail",
                "",
                per_family.to_markdown(index=False),
                "",
            ]
        )
    (ROOT / "docs" / "experiment_report.md").write_text("\n".join(rq_lines), encoding="utf-8")

    software = software_versions()
    repro = [
        "# Reproducibility",
        "",
        "## Commands",
        "",
        "```powershell",
        "python -m pip install -r requirements.txt",
        "python -m pytest -q",
        f"python -m experiments.run_all --seed {seed} --scenario-count {scenario_count} "
        f"--rq4-repetitions {rq4_repetitions} --rq4-warmups {rq4_warmups}",
        "streamlit run app.py",
        "```",
        "",
        "Run inside the project virtual environment (for example, `.\\.venv\\Scripts\\python.exe` on Windows) or any active Python 3.10+ interpreter.",
        "RQ3 evaluates a separate deterministic seed, not a train/test split over learned parameters (the prototype trains no model).",
        f"RQ4 excludes {rq4_warmups} warm-up calls and times the end-to-end simulation pipeline, including graph reconstruction; bounded traversal-only timing uses a prebuilt graph.",
        f"RQ3 evaluation seed: {seed + 1_000_003}; this is seed-separated but still uses the same synthetic generator, not independent external validation.",
        "",
        "## Recorded configuration",
        "",
        "```json",
        json.dumps(
            reproducibility_config(seed, scenario_count),
            indent=2,
            sort_keys=True,
        ),
        "```",
        "",
        "## Software/runtime",
        "",
        "```json",
        json.dumps(software, indent=2, sort_keys=True),
        "```",
        "",
        f"Test result recorded during this run: {tests}.",
        "Each experiment uses seed 42 by default; APIs accept another seed and scenario count.",
        "Timing values are local simulation measurements and should not be interpreted as production performance.",
    ]
    (ROOT / "docs" / "reproducibility.md").write_text("\n".join(repro), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=SEED, help="Deterministic random seed")
    parser.add_argument(
        "--scenario-count",
        type=int,
        default=MAIN_SCENARIO_COUNT,
        help="Number of scenarios for RQ1/RQ3",
    )
    parser.add_argument(
        "--rq4-repetitions",
        type=int,
        default=30,
        help="Number of timings per RQ4 graph size",
    )
    parser.add_argument("--rq4-warmups", type=int, default=5, help="Excluded timing warm-up calls")
    args = parser.parse_args()
    if args.scenario_count < 1 or args.rq4_repetitions < 2 or args.rq4_warmups < 0:
        parser.error("--scenario-count must be positive, --rq4-repetitions at least 2, and warmups nonnegative")

    ensure_output_dirs()
    logging.basicConfig(
        filename=LOGS / "experiment.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    started = perf_counter()
    test_run = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if test_run.stdout:
        print(test_run.stdout, end="")
    if test_run.stderr:
        print(test_run.stderr, file=sys.stderr, end="")
    if test_run.returncode:
        raise RuntimeError("Automated tests failed; experiments were not run.")
    test_summary = test_run.stdout.strip().splitlines()[-1]
    logging.info("Starting CloudGuardian experiments")

    scenarios = generate_scenarios(args.scenario_count, args.seed)
    with (SCENARIOS / f"main_seed_{args.seed}.jsonl").open("w", encoding="utf-8") as stream:
        for scenario in scenarios:
            stream.write(json.dumps(scenario_to_dict(scenario), sort_keys=True) + "\n")
    write_json(GENERATED / "scenario_metadata.json", {
        "count": len(scenarios),
        "seed": args.seed,
        "families": sorted({scenario.family for scenario in scenarios}),
        "label_distribution": pd.Series([s.ground_truth_action for s in scenarios]).value_counts().to_dict(),
        "topology_shape_distribution": pd.Series([s.topology_id for s in scenarios]).value_counts().to_dict(),
        "cause_depth_distribution": pd.Series(
            [s.cause_depth for s in scenarios if s.ground_truth_root_cause is not None]
        ).value_counts().sort_index().to_dict(),
        "resource_count_distribution": pd.Series(
            [len(s.resources) for s in scenarios]
        ).value_counts().sort_index().to_dict(),
    })

    rq3_seed = args.seed + 1_000_003
    holdout_scenarios = generate_scenarios(args.scenario_count, rq3_seed)
    with (SCENARIOS / f"rq3_holdout_seed_{rq3_seed}.jsonl").open("w", encoding="utf-8") as stream:
        for scenario in holdout_scenarios:
            stream.write(json.dumps(scenario_to_dict(scenario), sort_keys=True) + "\n")
    write_json(GENERATED / "rq3_holdout_metadata.json", {
        "count": len(holdout_scenarios),
        "seed": rq3_seed,
        "families": sorted({scenario.family for scenario in holdout_scenarios}),
        "topology_shape_distribution": pd.Series(
            [s.topology_id for s in holdout_scenarios]
        ).value_counts().to_dict(),
        "cause_depth_distribution": pd.Series(
            [s.cause_depth for s in holdout_scenarios if s.ground_truth_root_cause is not None]
        ).value_counts().sort_index().to_dict(),
    })

    tables = {
        "rq1": run_rq1(args.seed, args.scenario_count),
        "rq2": run_rq2(args.seed),
        "rq3": run_rq3(args.seed, args.scenario_count),
        "rq4": run_rq4(
            args.seed,
            repetitions=args.rq4_repetitions,
            warmups=args.rq4_warmups,
        ),
    }
    ablation_df, sensitivity_df, _ = run_rq5(args.seed, args.scenario_count)
    tables["ablation"] = ablation_df
    tables["sensitivity"] = sensitivity_df
    for name, frame in tables.items():
        frame.to_json(RESULTS / f"{name}.json", orient="records", indent=2)

    example = scenarios[0]
    from cloudguardian.pipeline import run_pipeline

    write_json(GENERATED / "example_pipeline_output.json", run_pipeline(example))
    elapsed = perf_counter() - started
    logging.info("Experiments completed in %.3f seconds", elapsed)
    _write_reports(
        tables,
        elapsed,
        test_summary,
        args.seed,
        args.scenario_count,
        args.rq4_repetitions,
        args.rq4_warmups,
    )

    print("CloudGuardian experiments completed.")
    print(f"Scenarios generated: {len(scenarios)} (seed {args.seed})")
    print(f"Runtime: {elapsed:.2f} s")
    for name, frame in tables.items():
        print(f"\n{name.upper()}\n{frame.to_string(index=False)}")
    print(f"\nArtifacts: {RESULTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
