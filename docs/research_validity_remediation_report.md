# CloudGuardian — Research Validity Remediation Report

> **Post-audit update (2026-12-25):** A follow-up review found that `evaluation/oracle.py` omitted a `scaling_available` check on `preferred == "SCALE"`, producing 35/500 infeasible `SCALE` labels on seed 42 and 39/500 on holdout seed 1,000,045. That feasibility bug is now fixed, `evaluation/validation.py` delegates to `independently_check_policy()`, `cloudguardian/root_cause.py` reuses `metric_stress_score()` from `cloudguardian/telemetry.py`, and 5 regression tests were added (**30 passed**). On the regenerated holdout set, CloudGuardian's synthetic-rubric agreement is **0.824 (412/500, CI 0.788–0.855)** with **0.0%** policy violations; see [`experiment_report.md`](experiment_report.md) for current numbers. The body below is preserved as the earlier 2026-10-09 remediation snapshot.

## Executive result

The requested software/evaluation remediations have been implemented and the full experiment runner completed successfully after running the test suite.

**Current assessment:** the system is a stronger, reproducible synthetic decision-support demonstrator. The changes fix the disconnected g1 stage, the tautological RQ2 metric, the narrow eight-row-template generator, and inadequate RQ4 timing summaries. The results still **do not establish empirical efficacy, real-world incident accuracy, superiority, causal inference, or external generalization**. RQ3's independent code path is an explicit simulator rubric, not independent expert adjudication. Its separate-seed sample uses the same generator and family definitions.

The full IEEE manuscript was not available for section-by-section verification. This report addresses the remediation actions requested after the initial audit. The initial audit is retained as a historical snapshot at [`research_validation_audit.md`](research_validation_audit.md).

## Validation status

| Requested item | Status | Verification |
|---|---|---|
| g1 evidence consumed by g2 and g3 | **Implemented and tested** | `run_pipeline` passes one evidence object to `assess_situation` and `infer_root_causes`; regression test covers high telemetry with stale NORMAL status. |
| Varied scenario topologies, sizes, failure locations/depths, contextual data | **Implemented and tested** | 500 scenarios, three topology shapes, 6–14 resources, cause distances 0–4, seeded variation in telemetry/context. Exact counts below. |
| Explicit expected-action oracle independent of g6 | **Implemented** | `evaluation/oracle.py` labels generated scenarios; RQ2 additionally compares against a fixed expected-action table that is not derived from the output. It remains a synthetic protocol, not a human oracle. |
| RQ2 non-tautological result | **Implemented and tested** | Six fixed cases compare actual decisions with predeclared expected actions; policy constraints are independently rechecked from input policy/recovery context. |
| RQ1 across topology and cause-distance variation | **Implemented** | 500 scenarios; reports k=0, 1, 2 and stratifies actual cause distance; includes nominal Wilson intervals. |
| RQ3 stronger comparator and evaluation | **Partially improved** | Uses a separate deterministic seed, per-family results, synthetic-oracle conformance and a separate anomaly-detection task. It is still same-generator evaluation and not external generalization. |
| RQ4 timing protocol and claims | **Implemented** | Five warm-ups excluded; 30 measurements per graph size; reports mean, SD, p50, p95, processor/runtime and explicitly different traversal/full-pipeline scopes. |
| Re-run tests, experiments, reports | **Pass** | `python -m experiments.run_all`; **25 tests passed** and RQ1–RQ4 results/reports were regenerated. Streamlit run/counterfactual/reset smoke test also passed without UI exceptions. |

## Evidence and generated inputs

Main evaluation: 500 scenarios, seed 42. RQ3 evaluation: 500 scenarios, seed 1,000,045 (main seed + 1,000,003). Both JSONL scenario datasets and metadata are stored in `data/scenarios/` and `data/generated/`.

Main-seed scenario composition:

| Property | Observed distribution |
|---|---|
| Scenario families | 8; 62 or 63 rows per family (stratified by scenario index) |
| Topology shapes | chain 179; branching 158; fanout 163 |
| Resource counts | 6–14; counts respectively 55, 62, 47, 47, 58, 47, 69, 64, 51 |
| Labeled cause distance | 0: 62; 1: 207; 2: 56; 3: 58; 4: 55 |
| Healthy/no-cause scenarios | 62 |
| Scenarios with a labeled cause | 438 |

Normal telemetry is sampled from ranges and perturbed with seeded Gaussian measurement noise; incident telemetry uses separate ranges and noise. Business criticality and continuous impact fields, standby/replication/migration/rollback/scaling state, and per-action policy flags also vary. Scenario families remain deliberately stratified, and all scenarios come from the same generator and eight family definitions. The 500 rows must not be described as 500 independent real incidents or independent expert judgments.

## g1 → g2/g3 integration

`cloudguardian.evidence.extract_evidence` now builds a normalized target observation and bounded-neighborhood observations containing telemetry values, threshold states, effective state (maximum of declared and metric-derived status), cause distance, and incident relationships. It also includes recovery facts and target logs/events. A neighbor with declared status NORMAL but anomalous metrics is marked anomalous from those metrics.

The pipeline passes the resulting evidence object to both g2 and g3. g2 classifies from the target observation in evidence. g3 ranks only the bounded observations and their distances in evidence; it no longer independently reads the raw resource dictionary or traverses the graph. The example output now shows abnormal dependency evidence for the sampled fault.

Ground-truth fields remain in the Scenario object for evaluation, but are not passed into evidence extraction or the g1–g7 functions. No LLM, cloud credentials, provider APIs, or external data are used.

## RQ1 — bounded dependency context

Top-1 candidate accuracy is calculated over the **438 scenarios with a labeled cause**. Healthy cases are reported separately as a false-attribution rate. Causes outside the selected k-hop context remain in the denominator and count as misses; the cause-distance strata make this explicit.

| k (hops) | Top-1 | Nominal Wilson 95% interval | Top-3 | False attribution among labeled-cause cases | Mean resources examined (all 500) |
|---:|---:|---:|---:|---:|---:|
| 0 | 0.142 | 0.112–0.177 | 0.142 | 0.858 | 1.000 |
| 1 | 0.614 | 0.568–0.659 | 0.614 | 0.386 | 4.492 |
| 2 | 0.742 | 0.699–0.781 | 0.742 | 0.258 | 6.282 |

Cause-distance detail confirms the bounded nature of the result: k=1 identifies all labeled causes at distances 0–1 and none at distances 2–4; k=2 identifies all at distances 0–2 and none at distances 3–4. This is consistent with context truncation, not evidence of broad RCA capability. The synthetic network structures and injected faults are still generated together by this simulator. The nominal Wilson intervals treat scenario rows as Bernoulli observations and do not account for shared generator/family structure; interpret descriptively, not as population-level inference.

## RQ2 — fixed counterfactual decision cases

The expected actions below are specified in the experiment before evaluating pipeline outputs. The expected-change indicator is no longer calculated from the observed action. Policy violation is independently calculated from input policy/recovery constraints, not from the decision's own rejected-action list.

| Case | Independent expected action | Observed action | Oracle match | Policy violation |
|---|---|---|---:|---:|
| Baseline, high impact, safe failover | FAILOVER | FAILOVER | Yes | No |
| Standby unavailable | SCALE | SCALE | Yes | No |
| Low impact | MONITOR | MONITOR | Yes | No |
| Failover forbidden | SCALE | SCALE | Yes | No |
| Replication unhealthy | SCALE | SCALE | Yes | No |
| Migration active | SCALE | SCALE | Yes | No |

Observed agreement is 6/6 with zero policy violations. This is a controlled functional check on six selected cases, not an estimate of expected behavior over a population. The expected outcomes are project-authored synthetic rules, not clinical/operational expert labels.

## RQ3 — separate-seed synthetic-oracle comparison

The RQ3 set has 500 generated cases using seed 1,000,045 rather than the RQ1 seed. The prototype trains no model, so this is a **seed-separated evaluation sample**, not a train/test split and not an independent dataset. The generator family/template definitions are shared.

| Method | Metric | Result | Nominal Wilson 95% interval | Independent policy-violation rate |
|---|---|---:|---:|---:|
| CloudGuardian | Agreement with synthetic action rubric | 0.762 (381/500) | 0.723–0.797 | 0.000 |
| Fixed-rule | Agreement with synthetic action rubric | 0.098 (49/500) | 0.075–0.127 | 0.084 |
| Anomaly-only | Incident-presence detection accuracy | 1.000 (500/500) | 0.992–1.000 | Not applicable |

Per-family agreement and intervals are in `results/tables/rq3_by_family.csv`. The anomaly-only number is expected to be high because incident presence is deliberately paired with abnormal target telemetry in the simulator; it is not independent anomaly-detection validation. Action agreement measures conformance to the generator's explicit rubric. Neither table supports claims of real incident accuracy or algorithmic superiority. The simple fixed-rule baseline is intentionally weak and is not an exhaustive state-of-the-art comparison.

## RQ4 — local simulated timing

Protocol: 10, 25, 50, 100, 250, and 500 resources; one generated chain per size; 5 warm-up calls excluded; 30 measured repetitions per size. `bounded_neighborhood` timing uses a prebuilt graph. Full-pipeline timing includes graph construction on each call. The selected dependency depth is 2, so three resources are examined in this chain at each size. Measurements ran on Windows 11, Python 3.14.5, Intel64 Family 6 Model 186 Stepping 2; installed versions are recorded in `docs/reproducibility.md`.

At graph size 500:

| Measurement | Mean | SD | p50 | p95 |
|---|---:|---:|---:|---:|
| Bounded traversal | 0.0112 ms | 0.0034 ms | 0.0108 ms | 0.0154 ms |
| Full local pipeline | 3.982 ms | 0.450 ms | 3.875 ms | 5.094 ms |

These are one host's local simulation measurements under the specified graph construction. The synthetic graph uses a chain and fixed k; the timings do not prove production scalability, service-level latency, or cost on AWS/Azure.

## Test and demo verification

- `python -m experiments.run_all`: **25 passed**, then all four experiments and outputs completed.
- Streamlit smoke check: Run Scenario produced `FAILOVER`; toggling standby produced `SCALE`; Reset cleared result state; zero Streamlit exceptions.
- Targeted diagnostics: no editor problems reported in the audited workspace at the final validation pass.

The test suite checks code paths and selected invariants; it does not independently validate scenario truth or research hypotheses.

## Artifacts

- Detailed per-RQ output: [`experiment_report.md`](experiment_report.md)
- Environment and exact command: [`reproducibility.md`](reproducibility.md)
- Equations and implementation details: [`implementation_report.md`](implementation_report.md)
- Audit history: [`research_validation_audit.md`](research_validation_audit.md)
- Main scenario data: `data/scenarios/main_seed_42.jsonl`
- RQ3 evaluation data: `data/scenarios/rq3_holdout_seed_1000045.jsonl`
- CSV tables: `results/tables/rq1.csv`, `rq2.csv`, `rq3.csv`, `rq3_by_family.csv`, `rq4.csv`
- Machine-readable result copies and figures: `results/*.json`, `results/figures/*.png`

## Final paper-claim guidance

**Defensible:** “The prototype implements a deterministic, bounded, explainable decision-support pipeline. In a seeded synthetic evaluation with varied graph shapes, resource counts, injected fault locations, and context settings, measured outputs changed with dependency depth and selected contextual constraints.”

**Not defensible from these results:** “CloudGuardian achieves 74.2% RCA accuracy on cloud incidents,” “100% anomaly detection accuracy in practice,” “outperforms cloud/AIOps systems,” “validated causal inference,” or “scales to production cloud graphs.” The numerical rates above are simulator-specific rubric outcomes. Stronger empirical claims still require externally authored or expert-annotated cases, independent truth review, broader topology/scenario models, predeclared protocol, and baselines matched to the intended task.
