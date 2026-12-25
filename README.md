# CloudGuardian

CloudGuardian is a vendor-neutral, simulation-based framework for explainable, resource-centric cloud incident decision support. It combines observed target telemetry, bounded dependency context, recovery readiness, business impact, and policy constraints. It does not connect to cloud APIs or perform remediation.

## Research objective

The prototype investigates whether dependency-aware root-cause candidate ranking and context-aware policy-constrained recommendations behave more consistently than target-only, anomaly-only, and fixed-rule baselines in generated scenarios.

## Architecture

```text
Synthetic scenario -> g1 evidence -> g2 situation
                   -> bounded dependency graph -> g3 candidate ranking
                   -> g4 readiness -> g5 business impact
                   -> g6 deterministic policy-constrained decision
                   -> g7 explanation of the already-selected action
```

The optional LLM described in the research spec is intentionally omitted. Recommendation generation is deterministic, and the decision engine is the only component selecting actions.

## Installation

Use Python 3.10 or newer:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Running the simulator

Run the integrated pipeline or generate the labeled scenario collection:

```powershell
python -c "from simulator.scenario_generator import generate_scenario; from cloudguardian.pipeline import run_pipeline; print(run_pipeline(generate_scenario(42, 0)))"
python -m experiments.run_all
```

The experiment runner writes 500 seeded synthetic scenarios with varied directed topologies, resource counts, cause depths, telemetry noise, business contexts, and recovery/policy settings. It also writes a separate-seed RQ3 evaluation set, four experiment tables in CSV and JSON, per-family results, figures, logs, and reports. It remains a synthetic scenario generator, not an external dataset or independent expert annotation. It is deterministic by default (seed 42); the experiment functions accept explicit seed/count parameters.

## Running experiments

```powershell
python -m pytest -q
python -m experiments.run_all
```

RQ1 compares dependency depths 0, 1, and 2 over varied generated contexts and reports cause-distance strata. RQ2 uses a separately specified expected-action table and independent policy checks. RQ3 compares synthetic-oracle conformance for action-producing methods, and separately evaluates anomaly incident detection; it is not external accuracy. RQ4 measures local simulation timings after warm-ups across graph sizes from 10 to 500 resources.

The experiment runner accepts reproducibility controls, for example:

```powershell
python -m experiments.run_all --seed 2025 --scenario-count 700 --rq4-repetitions 20
```

It runs the unit tests before producing results and stops if validation fails.

## Running the visual dashboard (Streamlit)

**Live Demo:** https://cloudguardian-ai.streamlit.app/ (hosted on Streamlit Community Cloud from `main` → `app.py`)

```powershell
streamlit run app.py
```

The upgraded 5-view dashboard (`app.py`, `dashboard/`, `.streamlit/config.toml`) is built to visually explain CloudGuardian to both non-technical audiences and researchers:

- **Start Here**: plain-English analogy, headline KPIs loaded from `results/rq*.json`, 7-stage pipeline ribbon, baseline comparison strip, and 6 one-click story presets.
- **Live Walkthrough**: interactive SVG dependency map with bounded `k`-hop search boundary, threshold-annotated target telemetry bars (`g1`/`g2`), ranked root-cause chart (`g3`), recovery readiness checklist (`g4`), business impact breakdown (`g5`), 7-action policy gatekeeper board (`g6`), live baseline comparison, `g7` summary, and raw JSON inspector.
- **What-If Lab**: side-by-side Scenario A vs Scenario B counterfactual comparison with 1-click toggles and graph diffs.
- **Research Results (`RQ1`–`RQ4`)**: interactive Altair charts loaded directly from the generated experiment outputs.
- **How It Works**: plain-English explanations, formulas/weights read live from `config.py`, action glossary, and limitations.

All outputs are simulation recommendations only.

## Project cleanup & archive

- `archive/paper_long_draft.tex` retains the older long-form LaTeX draft; [CloudGuardian_IEEE_6Page.tex](./CloudGuardian_IEEE_6Page.tex) is the active audited IEEE manuscript.
- `archive/unused_templates/` retains earlier unused simulator templates (`dependency_generator.py`, `incident_generator.py`).
- `evaluation/oracle.py` was fixed (2026-12-25) so `adjudicate_expected_action()` checks `scaling_available` consistently with `independently_check_policy()`, removing 35 infeasible `SCALE` labels in `main_seed_42` and 39 in `rq3_holdout_seed_1000045` (all 30 tests pass).

## Configuration

Thresholds, criticality scores, readiness weights, action risks, and default seed/count are in [`config.py`](./config.py). RCA candidate score combines normalized resource stress, status evidence, dependency distance, and suppression of a low-utilization target when a stressed downstream dependency is visible. Exact formulas are in [`docs/implementation_report.md`](./docs/implementation_report.md).

## Example output

The generated output is saved to `data/generated/example_pipeline_output.json`; labeled scenarios are in `data/scenarios/main_seed_42.jsonl`.

## Results

Tables are emitted under `results/tables/` and `results/*.json`; figures are under `results/figures/`. The experiment report records measured outputs and does not make claims beyond the simulation.

## Reproducibility

See [`docs/reproducibility.md`](./docs/reproducibility.md) for commands, default parameters, and package/runtime metadata.

## Limitations

All resources, incidents, ground truth, and measurements are simulated. Metrics are simple transparent heuristics, not validated causal inference. Results are specific to the generated scenario families and rules; they do not demonstrate production readiness, cloud-wide scalability, or operational safety.

## Citation

If using this prototype in a paper, cite the CloudGuardian research work in progress and identify the reported results as simulation-based. Add the final paper citation here when available.
