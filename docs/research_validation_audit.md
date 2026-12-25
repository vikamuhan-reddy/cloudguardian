# CloudGuardian — IEEE Research Validation & Audit

> **Historical snapshot:** this report records the pre-remediation audit state. The follow-up implementation and current measured results are documented in [`research_validity_remediation_report.md`](research_validity_remediation_report.md). Findings below describe the original version and should not be read as current behavior where that follow-up explicitly supersedes them.

## Audit scope and verdict

This is an audit of the source and generated artifacts present in this workspace, using the supplied research-validation prompt through the visible portion of Section 7. The supplied prompt ends mid-example in Section 7; requirements after that point are **NOT VERIFIED / NOT AUDITED**. The full IEEE manuscript is not present in the inspected project files, so consistency with the actual paper text, claims, citations, and experimental section is **NOT VERIFIED**. The stated project specification is available as [`CloudGuardian_Master_Prototype_IEEE_Spec.md`](../CloudGuardian_Master_Prototype_IEEE_Spec.md).

**Verdict: NOT READY to support empirical efficacy, superiority, or generalization claims in an IEEE paper.** The code is a functioning, test-passing simulation demonstrator and may support carefully delimited implementation/feasibility claims. The present experimental scores do not establish that CloudGuardian improves real or independently generated incident reasoning: scenarios are eight repeated templates with small variation; the RQ2 consistency score is calculated from the observed decision itself; RQ3 uses hand-authored family-to-action labels that closely encode the decision rules; and anomaly-detection accuracy is computed against the very same situation classifier used by the anomaly-only baseline. RQ1's perfect k=2 score is specific to one fixed topology and constructed causes. RQ4 is a small local timing demonstration, not a scalability evaluation.

The test suite was run during this audit: **20 passed** (`c:/python314/python.exe -m pytest -q`). Passing tests establish selected implementation properties only; they do not validate the research hypotheses.

## PROJECT INVENTORY

“Verified” here means the named artifact was inspected or its existence/output was checked in this workspace. It does not mean the scientific claims inside that artifact were validated.

| Component | Exists | Verified | File(s) | Notes |
|---|---|---|---|---|
| Project/specification | Yes | Yes | [`README.md`](../README.md), [`CloudGuardian_Master_Prototype_IEEE_Spec.md`](../CloudGuardian_Master_Prototype_IEEE_Spec.md) | README and specification are present. The actual IEEE manuscript is not present. |
| Main executable entry points | Yes | Yes | [`app.py`](../app.py), [`experiments/run_all.py`](../experiments/run_all.py) | Streamlit app and experiment runner are present; experiment runner executes pytest before its experiment runs. |
| Core CloudGuardian modules | Yes | Yes | [`cloudguardian/`](../cloudguardian) | Models, telemetry, evidence, situation, dependency, RCA, readiness, impact, decision, recommendation, pipeline modules inspected. |
| Simulation modules | Yes | Yes | [`simulator/`](../simulator) | Resource, topology, incident and scenario generation exist. One standard topology is used by the main scenarios. |
| Baselines | Yes | Yes | [`baselines/`](../baselines) | Anomaly-only, fixed-rule, and target-only files exist. RQ1 does not call the target-only module; it compares pipeline depth settings. |
| Experiment scripts | Yes | Yes | [`experiments/experiment_rq1_dependency.py`](../experiments/experiment_rq1_dependency.py), [`experiments/experiment_rq2_context.py`](../experiments/experiment_rq2_context.py), [`experiments/experiment_rq3_baseline.py`](../experiments/experiment_rq3_baseline.py), [`experiments/experiment_rq4_overhead.py`](../experiments/experiment_rq4_overhead.py), [`experiments/run_all.py`](../experiments/run_all.py) | Each RQ script exists and writes its table/figure. Methodological limitations are detailed below. |
| Evaluation scripts | Yes | Yes | [`evaluation/metrics.py`](../evaluation/metrics.py), [`evaluation/validation.py`](../evaluation/validation.py) | Metric helpers and policy checks exist. The bulk `validate_scenario` helper is not called by the experiment runner. |
| Tests | Yes | Yes | [`tests/test_pipeline.py`](../tests/test_pipeline.py) | 20 tests passed when run for this audit. Tests largely cover selected hand-built examples and invariants, not statistical validity. |
| Generated dataset | Yes | Yes | [`data/scenarios/main_seed_42.jsonl`](../data/scenarios/main_seed_42.jsonl), [`data/generated/scenario_metadata.json`](../data/generated/scenario_metadata.json) | JSONL contains 500 rows; metadata reports 8 families and action-label counts. Rows are repeated family templates, not 500 independent incident designs. |
| Generated example | Yes | Yes | [`data/generated/example_pipeline_output.json`](../data/generated/example_pipeline_output.json) | Inspected. It demonstrates a g1 evidence inconsistency described below. |
| Results tables | Yes | Yes | [`results/tables/rq1.csv`](../results/tables/rq1.csv), [`results/tables/rq2.csv`](../results/tables/rq2.csv), [`results/tables/rq3.csv`](../results/tables/rq3.csv), [`results/tables/rq4.csv`](../results/tables/rq4.csv) | All four tables exist and their reported contents were inspected. |
| Result JSON | Yes | Yes | [`results/rq1.json`](../results/rq1.json), [`results/rq2.json`](../results/rq2.json), [`results/rq3.json`](../results/rq3.json), [`results/rq4.json`](../results/rq4.json) | Machine-readable result copies exist. |
| Figures | Yes | Yes | [`results/figures/`](../results/figures) | Five PNGs exist: two for RQ1 and one each for RQ2, RQ3, and RQ4. |
| Logs | Yes | Yes | [`results/logs/experiment.log`](../results/logs/experiment.log) | Log file exists. A persistent command transcript, machine/hardware specification, and revision identifier are not established by the supplied files. |
| Documentation/reports | Yes | Yes | [`docs/implementation_report.md`](implementation_report.md), [`docs/experiment_report.md`](experiment_report.md), [`docs/reproducibility.md`](reproducibility.md) | All three exist. This audit is a separate report. |
| Dependencies | Yes | Yes | [`requirements.txt`](../requirements.txt) | Declares numerical, graph, plotting, UI, test, and table packages. No external cloud SDK is declared. |

## MAP IMPLEMENTATION TO RESEARCH FORMALISM

“Paper Consistent?” is assessed only against the stated project direction/specification; the actual paper was not supplied, so manuscript consistency remains **NOT VERIFIED**.

| Module | Intended Role | Actual Implementation | File | Connected? | Paper Consistent? |
|---|---|---|---|---|---|
| g1 Evidence Extraction | Normalize target observations and relevant evidence/context | Deterministic metric threshold states, selected target status/logs/events, recovery flags, and a list of nearby resources whose `status` is not NORMAL | [`cloudguardian/evidence.py`](../cloudguardian/evidence.py), [`cloudguardian/telemetry.py`](../cloudguardian/telemetry.py) | Called and returned in result, but **not consumed by g2–g7** | Partial at best: the module exists, but the formal pipeline’s evidence-to-assessment handoff is not implemented. Paper itself NOT VERIFIED. |
| g2 Situation Assessment | Classify target state and explain evidence | Threshold-classifies CPU, memory, latency, and error rate; takes the maximum severity and may raise it based on `target.status` | [`cloudguardian/situation.py`](../cloudguardian/situation.py), [`cloudguardian/telemetry.py`](../cloudguardian/telemetry.py) | Called directly on the target `Resource`, not on g1 output | Partial: states match Normal/Warning/Degraded/Critical, but `g2(V_t,H_t)` is not the implemented interface. |
| g3 Root-Cause Candidate Inference | Rank likely contributors using bounded dependency context | Scores resources in target’s directed outgoing k-hop neighborhood using utilization/latency/error stress, status bonus, distance attenuation, and a target symptom discount | [`cloudguardian/root_cause.py`](../cloudguardian/root_cause.py), [`cloudguardian/dependency.py`](../cloudguardian/dependency.py) | Yes; feeds g6/g7 | Conceptually consistent with candidate ranking, not formal causal inference. Exact paper consistency NOT VERIFIED. |
| g4 Recovery Readiness | Estimate action/recovery feasibility | Weighted binary factors: standby 0.35, replication 0.25, migration safety 0.20, failover policy availability 0.20 | [`cloudguardian/readiness.py`](../cloudguardian/readiness.py), [`config.py`](../config.py) | Yes; feeds g6/g7 | Partial: one generic score is used for multiple candidate actions; primarily models failover readiness. |
| g5 Business Impact | Estimate service/business consequence | Weighted criticality, affected-user fraction, transaction importance, and SLA severity, clipped inputs | [`cloudguardian/business_impact.py`](../cloudguardian/business_impact.py), [`config.py`](../config.py) | Yes; feeds g6/g7 | Conceptually aligned; input variables are synthetic scenario fields. |
| g6 Decision Intelligence | Select policy-admissible action from context | Deterministic ordered rules/guards; returns admissible/rejected actions, reason codes, and a score | [`cloudguardian/decision.py`](../cloudguardian/decision.py) | Yes; its output is passed to g7 | Policy filtering is implemented for selected constraints. Decision selection is priority rules, not the documented weighted score optimizer; exact paper consistency NOT VERIFIED. |
| g7 Recommendation Generation | Explain selected decision, without overriding it | Deterministic template using selected action, situation, top candidate, readiness, impact, and rejected actions | [`cloudguardian/recommendation.py`](../cloudguardian/recommendation.py) | Yes; final pipeline output | Aligned with allowed template-based explanation. No LLM or external data is used. |

## g1 — EVIDENCE EXTRACTION AUDIT

**Rating: PASS WITH CONCERN.** The code is deterministic and does not receive a ground-truth field, but g1 is not a functional evidence stage in the reasoning chain: its output is produced and reported, then ignored by all subsequent stages.

1. **Telemetry consumed:** target CPU, memory, latency, error rate, and declared status. `request_rate` is in the resource model but not used by g1/g2. Threshold classifications use the configured global metric thresholds.
2. **Logs/events consumed:** target logs and events are copied into output; generated scenarios leave these lists empty. Nearby resources’ logs/events are not examined. No parsing, correlation, or extraction from log/event content occurs.
3. **Configuration consumed:** no resource configuration fields are modeled/extracted. Recovery flags are included; business context and policy are not included in the g1 output except standby/replication. Threshold configuration is read indirectly by `classify_value`.
4. **Dependency information consumed:** pipeline constructs a directed graph and supplies the bounded neighborhood IDs. g1 does not inspect edge relationship labels or dependency telemetry values; it flags a contextual resource as abnormal only when its declared status is not `"NORMAL"`.
5. **Raw inputs normalized:** numeric target metrics are translated into threshold labels. There is no general raw log/event/configuration normalization or schema validation at pipeline entry. `Resource.validate()` exists but is not called by `run_pipeline`.
6. **Thresholds:** centralized in [`config.py`](../config.py), rather than repeated inline. They are editable code constants, not runtime/UI parameters.
7. **Ground truth passed to g1:** **No direct leak observed.** `extract_evidence` receives target/resource objects, neighborhood IDs, and recovery context. It is not passed `ground_truth_root_cause`, `ground_truth_action`, or `family`.
8. **Target distinguished from context:** **Yes.** Target metrics/status/logs/events are separately named; neighbors are listed separately as `abnormal_dependencies`.
9. **Future/label visibility:** no temporal/future telemetry exists in the generator, and no explicit labels are passed to g1. The scenario object contains truth fields, but the pipeline passes the resource/context subobjects to g1 rather than the Scenario itself.
10. **Separation and downstream use:** g1 is a separate function and module, but its output is not used downstream. The pipeline independently calls `assess_situation(target)` and `infer_root_causes(resources, graph, ...)` on the original resource data. Therefore the implemented end-to-end computation does **not** implement the stated `g2(V_t, H_t)` flow.

**Observed concrete inconsistency:** the generated example has `orders-db-primary` CPU 96% while its declared status is `"NORMAL"`. g1 reports `abnormal_dependencies: []` and `dependency_degraded: false`; g3 nevertheless ranks that database as the leading candidate from its raw metrics. This is visible in [`data/generated/example_pipeline_output.json`](../data/generated/example_pipeline_output.json). It means the reported evidence object fails to surface the dependency stress that drives the RCA result.

## g2 — SITUATION ASSESSMENT AUDIT

**Rating: PASS WITH CONCERN.** The implementation is deterministic and thresholds are explicit; independent label validation, threshold pre-registration, and full paper alignment are not established.

1. **Exact thresholds:** from [`config.py`](../config.py):

   | Metric | NORMAL below | WARNING from | DEGRADED from | CRITICAL from |
   |---|---:|---:|---:|---:|
   | CPU (%) | 70 | 70 | 85 | 95 |
   | Memory (%) | 75 | 75 | 88 | 96 |
   | Latency (ms) | 200 | 200 | 500 | 1000 |
   | Error rate (%) | 1 | 1 | 5 | 10 |

   Boundary values enter the higher state because classification uses `>=`. The exact rates’ unit conventions are not separately encoded or validated in the model.

2. **Metrics used:** CPU, memory, latency, and error rate, plus the resource’s supplied status. Request rate is not used.
3. **Combination rule:** classify each metric independently, choose the maximum severity using `NORMAL < WARNING < DEGRADED < CRITICAL`, then raise the result to CRITICAL/DEGRADED from a matching resource status; a WARNING status raises a NORMAL result to WARNING. A more severe metric classification is not downgraded by a weaker status.
4. **Ground-truth dependence:** `assess_situation` does not receive scenario family or ground-truth fields. It does use `Resource.status`, which the simulator sets as part of the observable synthetic resource state. No independently labeled situation-state field exists for checking this assessment.
5. **Thresholds selected before experiments:** **NOT VERIFIED.** Constants and results are present, but no dated preregistration, version history, or experimental protocol proves when or why thresholds were selected relative to results.
6. **Same rules for scenario labels and predictions:** the generator does not calculate a hidden ground-truth situation label using a separate rule. However, RQ3’s anomaly baseline calls `assess_situation`, and its “anomaly_detection_accuracy” reference condition calls the same pipeline situation assessment on the same scenario. The reported 1.0 is therefore a self-comparison/identity check, not independently measured anomaly detection accuracy. Action labels are separately hand-authored by family, but are closely aligned to the decision behavior and not independently adjudicated.
7. **Four-state match:** the four named states are implemented. Resource status can also influence the overall state, and target-only assessment ignores bounded contextual evidence. The latter is a deviation from the formal g2 evidence/context formulation.

## Methodological findings relevant to paper claims

These findings are based on the inspected generator and experiment implementations; do not interpret the reported percentages as externally validated performance.

### Critical: RQ2 counterfactual-consistency value is tautological

In [`experiments/experiment_rq2_context.py`](../experiments/experiment_rq2_context.py), the tested `action` is used to construct `expected_change` (`action != "FAILOVER"` for every changed-context case), then that boolean is written as the expected condition and as `counterfactual_consistent`. This guarantees a true consistency value for each changed context that did not select FAILOVER; it does not compare the outcome against an independently specified per-case expected action. The reported 1.000 must not be presented as an independently measured consistency metric. The `policy_violation` calculation in that experiment also checks whether the chosen action is among actions listed as rejected by the same decision output; it is not an independent audit of policy compliance.

### Critical: RQ3 does not establish decision superiority

`ground_truth_action` is manually assigned by scenario family in [`simulator/scenario_generator.py`](../simulator/scenario_generator.py). The eight families are also deliberately designed around those outcomes. CloudGuardian’s 1.000 exact action match consequently establishes conformance to the prototype’s own hand-authored scenario oracle, not generalization to independent cases or superiority over AIOps/incident baselines. No expert labels, held-out scenarios, independent annotators, or external incident dataset are present. The fixed-rule baseline is intentionally simplistic and scans all database resources for CPU >90; it is not a strong or matched baseline. The anomaly-only baseline outputs ALERT/NO_ALERT, not an operational action, so its decision accuracy is correctly not comparable.

### Critical: “500 scenarios” overstates variation/independence

The generator cycles deterministically through eight families (`index % 8`) on the same six-resource topology. Most telemetry/context values are constants; the main database-overload family adds only a small deterministic ±2 CPU jitter to the database. Thus 500 rows are repeated instances of eight templates rather than 500 independently designed scenario structures. The per-family label counts in [`data/generated/scenario_metadata.json`](../data/generated/scenario_metadata.json) are 62 or 63. Random row-level splitting would leak family templates across splits; no train/test split is present in the current experiments.

### High: RQ1 perfect k=2 is topology- and oracle-specific

At k=0/1, the target failure family is the only labeled cause visible at the target; at k=2 the fixed orders-service → database path exposes the deliberately stressed database. The main generator uses a single service topology and `ground_truth_root_cause` is assigned directly by family. The observed 100% at k=2 is therefore a result on constructed templates, not evidence of broad dependency-aware RCA accuracy. RQ1 does not report confidence intervals or per-family metrics, and its false-attribution function does not count an empty candidate list as a false attribution (misses are represented only through accuracy).

### High: RQ4 measures a narrow and partly mismatched timing scope

RQ4 uses a single chain topology at each size, places the labeled cause at depth 2, runs 10 timings, and reports means/standard deviations. It measures bounded traversal on a prebuilt graph separately, while `run_pipeline` rebuilds the full graph inside its timing; these timing scopes are not directly comparable. Only local simulation timing is measured; no hardware specification, warm-up protocol, confidence interval, or production workload is established. The reported resource examination count is 3 for each size at k=2 by construction. No production scalability claim is supportable.

### High: g1 evidence output and stage formalism diverge

The sample’s g1 evidence says there is no degraded dependency even as g3 attributes the incident to a high-CPU database. g1 is not consumed by g2 or g3. This undermines any claim that the current experiment evaluates the full integrated pipeline “combining evidence” as formalized.

## Answers to Section 7 checks

| Check | Result | Evidence/qualification |
|---|---|---|
| What telemetry is consumed? | **Verified:** target CPU, memory, latency, error rate, and status. | `evidence.py`, `situation.py`, `telemetry.py`. Resource request rate is unused. |
| What logs/events are consumed? | **Limited:** copied from target only; generated values are empty. | `evidence.py`; scenario defaults in `models.py`. No log/event reasoning is evaluated. |
| What configuration is consumed? | **Limited:** thresholds are global config; g1 includes standby/replication. | `config.py`, `evidence.py`; no resource config object or contextual business/policy extraction in g1. |
| What dependency information is consumed? | **Limited:** outgoing directed k-hop IDs; g1 checks neighbor status only. | `dependency.py`, `evidence.py`, `root_cause.py`. Edge relationship labels and neighbor metrics are not used by g1. |
| Are raw inputs normalized? | **Partially.** Metrics become threshold classes; log/event text is not normalized. | `telemetry.py`, `evidence.py`. Pipeline does not call `Resource.validate()`. |
| Are thresholds hard-coded or configurable? | **Centralized constants, editable in code.** Not runtime configurable. | `config.py`. |
| Does g1 receive ground truth? | **No direct transfer found.** | Pipeline passes resource/context values, not the scenario truth fields. |
| Is the target distinguishable? | **Yes.** | Target output fields are distinct from `abnormal_dependencies`. |
| Can it see future/label information? | **No explicit future or label data passed.** Temporal/future inputs do not exist. | `pipeline.py`, `evidence.py`, `models.py`. Lack of temporal simulation also means temporal-correlation claims cannot be evaluated. |
| Is evidence extraction separate? | **Separate function, not integrated as an input to subsequent stages.** | `pipeline.py` computes `evidence` but then calls g2/RCA on raw resource data. |
| Exact g2 thresholds/states? | **Verified** as tabulated above. | `config.py`, `telemetry.py`, `situation.py`. |
| Does g2 use ground truth? | **No direct label field.** It uses input resource status, which is synthetically assigned. | `situation.py`, `scenario_generator.py`. |
| Were thresholds preselected? | **NOT VERIFIED.** | No preregistration or chronology available. |
| Are state-label rules independent? | **No independent state labels were found.** RQ3 anomaly accuracy explicitly compares the same assessment function with itself. | `experiment_rq3_baseline.py`, `anomaly_only.py`, `pipeline.py`. |
| Do four states match the intended vocabulary? | **Yes**, as categories; evidence flow is incomplete. | `situation.py`; stated formalism in supplied specification. |

## Claim guidance

Supportable, with clear qualification: *“We implemented a deterministic simulation prototype that composes target metric thresholding, bounded directed-neighborhood candidate ranking, readiness/impact scoring, policy guards, and template explanations; on the specified synthetic templates it produced the recorded outputs.”*

Not supported by this evidence: claims of independent RCA accuracy, superior decision quality, validated counterfactual consistency, reduction of inappropriate actions in realistic settings, causality, external generalization, production scalability, or real operational safety.

To support stronger empirical claims, the evaluation needs independently authored/annotated scenarios (including varied topologies and measurement noise), held-out scenario generation, predeclared per-case expected outcomes and thresholds, decision-capable baselines, independent policy checks, a non-circular RQ2 metric, uncertainty intervals/per-family results, and explicit timing scope/hardware details. These are audit recommendations, not changes made by this report.

## Follow-up after research-validity remediation

The implementation and measured outcomes above describe the original audit snapshot. Subsequent changes now connect g1 evidence to g2/g3; generate variable seeded topologies, sizes, cause distances and noisy telemetry; compare RQ2 decisions with a fixed expected-action table and an independent policy checker; report RQ1 by cause distance with Wilson intervals; evaluate RQ3 on a separate-seed synthetic set with per-family results; and add RQ4 warm-ups, p50/p95, and explicit timing scope.

The remediation **does not remove the scientific limitations**: RQ3 labels are simulator-oracle rules, the separate-seed sample shares the same generator, and the full IEEE manuscript/external validation data remain unavailable. See [`research_validity_remediation_report.md`](research_validity_remediation_report.md) for the current inventory, exact results, verification evidence, and claim limitations.
