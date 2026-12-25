# CloudGuardian Implementation Report

## 1. What was implemented

- **g1 Evidence extraction:** normalizes target and bounded-neighbor metric states, declared status, telemetry, edge relationships, logs/events, and recovery facts. Metric-derived state is used even when declared status is stale.
- **g2 Situation assessment:** consumes g1's target evidence and deterministically classifies CPU, memory, latency, and error rate; the highest metric severity is the overall state, with explicit resource-status overrides.
- **g3 Root-cause candidate inference:** consumes g1's bounded resource observations and distances, ranking only stressed resources. This is a contribution heuristic, not formal causal inference.
- **g4 Recovery readiness:** weighted score for standby health, replication health, migration safety, and policy availability.
- **g5 Business impact:** weighted score from business criticality, affected-user fraction, transaction importance, and SLA severity.
- **g6 Decision intelligence:** filters actions using policy and recovery preconditions, then applies deterministic rules for healthy/warning/low-impact cases, ambiguous causes, target failure, and safe failover. It never selects a prohibited or unsafe failover.
- **g7 Recommendation:** produces a deterministic human-readable explanation of the selected action without changing it.
- **Simulation/UI/evaluation:** generated vendor-neutral resources, directed dependencies, eight scenario families, three transparent baselines, reproducible RQ1–RQ4 experiments, and a Streamlit interactive demo.

The project is a local simulation. It makes no cloud API calls and does not execute remediation. No LLM is used. g1 directly supplies the observations used by g2 and g3.

## 2. Important files

- `config.py`: thresholds, scoring weights, action risks, and defaults.
- `cloudguardian/`: models, telemetry, evidence, situation, dependency traversal, RCA, readiness, impact, decision, recommendation, and integrated pipeline.
- `simulator/`: resource/topology/scenario generation and JSON serialization.
- `baselines/`: anomaly-only, fixed-rule, and target-only comparators.
- `evaluation/`: metrics and policy/situation validation.
- `experiments/`: RQ1–RQ4 runners and `run_all.py`.
- `app.py`: Streamlit judge/demo interface.
- `tests/test_pipeline.py`: unit and integration checks.
- `results/`, `data/`, and `docs/`: generated experiment evidence and reports.

## 3. Algorithms and exact formulas

### Situation thresholds

| Metric | Warning | Degraded | Critical |
|---|---:|---:|---:|
| CPU (%) | 70 | 85 | 95 |
| Memory (%) | 75 | 88 | 96 |
| Latency (ms) | 200 | 500 | 1000 |
| Error rate (%) | 1 | 5 | 10 |

Overall state is the maximum of the four metric states and declared resource status. g2 receives the target observation from g1.

### RCA candidate score

For resource `r`, normalized intrinsic stress is:

```text
stress(r) =
  0.45 * min(cpu / 100, 1)
+ 0.30 * min(memory / 100, 1)
+ 0.15 * min(latency_ms / 1000, 1)
+ 0.10 * min(error_rate / 10, 1)
```

Status bonus is NORMAL `0`, WARNING `0.05`, DEGRADED `0.15`, CRITICAL `0.25`. For directed dependency distance `d`:

```text
score(r) = clip((stress(r) + status_bonus(r))
                * 1 / (1 + 0.05*d)
                * symptom_discount(r), 0, 1)
```

`symptom_discount` is `0.65` only for the target when a downstream resource is stressed and target CPU <85% and memory <88%; otherwise it is `1.0`. Only resources with non-NORMAL status or raw stress >=0.55 are returned. Candidates sort by descending score, then resource ID. This transparent heuristic does not establish causal relationships.

### Recovery readiness

Factors are binary in this simulator (1 when available/safe, otherwise 0):

```text
Q = 0.35*standby_health + 0.25*replication_health
  + 0.20*migration_safety + 0.20*policy_availability
```

### Business impact

Criticality maps LOW/MEDIUM/HIGH/CRITICAL to `0.25/0.50/0.75/1.00`. Other normalized inputs are clipped to `[0,1]`.

```text
B = 0.40*criticality + 0.25*affected_users
  + 0.20*transaction_importance + 0.15*sla_severity
```

Impact level is LOW for `<0.35`, MEDIUM for `<0.60`, otherwise HIGH.

### Decision and policy

Failover is rejected unless it is allowed, a standby is available, replication is healthy, and no migration is in progress. Per-action policy flags and optional `allowed_actions` are also enforced. Decision priority is: NORMAL → NO_ACTION; WARNING → MONITOR; impact `<0.35` → MONITOR; close top-two degraded/critical RCA scores (margin `<=0.04`) → ESCALATE; target as top cause → RESTART; otherwise eligible high-impact failover (impact `>=0.60`, readiness `>=0.65`) → FAILOVER; then SCALE, ROLLBACK, RESTART, ESCALATE, or MONITOR in that order.

The returned diagnostic decision score is:

```text
clip(0.40*severity + 0.35*impact + 0.25*readiness
     - action_risk*(1-severity), 0, 1)
```

Action risks are in `config.py`: NO_ACTION `0`, MONITOR `0.05`, SCALE `0.20`, RESTART `0.35`, FAILOVER `0.50`, ROLLBACK `0.45`, ESCALATE `0.10`. The score describes the selected rule-based decision; action choice itself follows the explicit guards/priority above, rather than optimizing this scalar over an unmodeled utility function.

## 4. Configuration

Defaults: seed `42`, main count `500`, context depth `2`, readiness weights and thresholds listed above. The runner accepts `--seed`, `--scenario-count`, and `--rq4-repetitions`; individual experiment functions also accept seed/count arguments.

## 5. Scenarios

Eight incident families are sampled over randomized chain, branching, and fanout directed topologies. Resource count (6–14), cause location/depth, background telemetry, measurement variation, criticality, business factors, recovery state, policy flags, and simulated provider vary deterministically by seed and index. RQ3 uses another deterministic seed and is written as a separate evaluation dataset. These remain scenarios from the same generator and are not external incidents, expert annotations, or an independent dataset. Metadata is written to `data/generated/scenario_metadata.json` and `data/generated/rq3_holdout_metadata.json`.

Expected action labels are assigned by `evaluation.oracle.adjudicate_expected_action`, separate from the g6 implementation. This is an explicit synthetic rubric; because the rubric is encoded by software and derived from scenario design, conformance is not real-world action accuracy.

## 6. Experiments and results

Run `python -m experiments.run_all`. The runner first runs tests and aborts on failure, then executes all experiments and writes CSV/JSON tables, figures, scenario data, logs, and reports. RQ1 reports top-k candidate rates by context depth and cause-distance strata with Wilson intervals. RQ2 compares against an independently specified expected-decision table and checks policy constraints with a separate evaluator. RQ3 reports synthetic-oracle conformance with per-family rates and Wilson intervals, plus anomaly detection against cause-existence labels; its separate seed is not external validation. RQ4 excludes warm-ups and reports mean, standard deviation, p50, p95, and resource counts. Actual measurements are in `docs/experiment_report.md` and result tables.

## 7. Figures

RQ1 RCA accuracy/resources examined, RQ2 contextual decisions, RQ3 distinct detection/action baseline metrics, and RQ4 simulated latency are written under `results/figures/`.

## 8. Tests

The final experiment run records the pytest summary in `docs/reproducibility.md`; the test suite covers models, scenario generation, situation, bounded traversal, RCA, readiness, impact, policy filtering, decisions, counterfactual behavior, and integration.

## 9. Limitations and deviations

- Labels are explicit synthetic oracle judgments, not independent expert annotation; RQ3 conformance measures agreement with the simulator rubric, not generalization or comparative superiority on external incidents.
- RQ1 cause-distance strata with depth beyond k=2 are outside the selected context and count as failures to identify the labeled resource; rates remain specific to this simulator.
- RQ4 times are local simulation measurements; they do not establish production scalability.
- RCA is a heuristic ranking, not formal causal inference.
- LLM recommendation support is omitted in favor of the permitted deterministic explanation.
- No real cloud resources, credentials, provider SDKs, or remediation actions are used.
