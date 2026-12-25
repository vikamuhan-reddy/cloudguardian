# CloudGuardian — Master Prototype & IEEE Paper Execution Specification

## 0. Purpose

This document is the **single source of truth for implementing, testing, and documenting the CloudGuardian research prototype**.

Give this entire file to a coding assistant. The coding assistant must build the prototype according to this specification, run the experiments, generate reproducible results/figures/tables, and return the complete project plus a concise implementation report.

After implementation, provide the generated results, tables, figures, logs, and important source files back to the research author for validation and integration into the IEEE conference paper.

---

# 1. Research Project

## Working Title

**CloudGuardian: A Vendor-Neutral Framework for Explainable Cloud Incident Decision Support**

## Research Direction

CloudGuardian is a **vendor-neutral operational reasoning framework for resource-centric cloud incident decision support**.

The system is not primarily an anomaly detector, RCA-only system, disaster-recovery system, or autonomous remediation platform.

Its central purpose is:

> Given an incident affecting a target cloud resource, combine technical evidence, bounded dependency context, root-cause information, recovery readiness, business impact, and organizational policy constraints to produce a consistent and explainable operational decision.

The prototype is intentionally simulation-based.

---

# 2. Important Scope Rules

## The prototype MUST implement

1. Resource-level incident simulation.
2. Target-resource telemetry.
3. Bounded dependency context.
4. Evidence extraction.
5. Situation assessment.
6. Root-cause inference.
7. Recovery-readiness evaluation.
8. Business-impact assessment.
9. Policy-constrained decision selection.
10. Recommendation/explanation generation.
11. Controlled experiments.
12. Baseline comparison.
13. Reproducible metrics.
14. Figures and tables suitable for an IEEE paper.

## The prototype MUST NOT claim

- Autonomous production remediation.
- Real production cloud failover.
- Full cloud-wide optimization.
- Full autonomous multi-cloud orchestration.
- Production-grade incident management.
- Real-world operational safety guarantees.
- A new anomaly-detection algorithm unless one is actually developed and evaluated.
- A new causal inference algorithm unless one is actually developed and evaluated.

## Important

The contribution is the **formalization and integration of operational reasoning factors into a modular, explainable decision-support pipeline**, not the invention of each individual component.

---

# 3. Current Research Formalism

The research framework contains seven functions:

### g1 — Evidence Extraction

```text
V_t = g1(S_t(R_i))
```

Extract and normalize useful evidence from telemetry, logs, events, configuration, and relevant context.

### g2 — Situation Assessment

```text
Σ_t(R_i) = g2(V_t, H_t(R_i))
```

Classify the current situation as:

```text
Normal
Warning
Degraded
Critical
```

### g3 — Root Cause Inference

```text
R_t = g3(Σ_t, S~_t, G)
```

Rank candidate contributing resources using bounded dependency context.

### g4 — Recovery Readiness

```text
Q_t = g4(R_t, S_t(R_i))
```

Produce a readiness score in:

```text
[0, 1]
```

### g5 — Business Impact

```text
B_t = g5(R_t, W)
```

Estimate business impact using business criticality and related contextual factors.

### g6 — Decision Intelligence

```text
D_t(R_i) = g6(R_t, Q_t, B_t, P)
```

Select an admissible operational action subject to policy constraints.

### g7 — Recommendation Generation

```text
Rec_t(R_i) = g7(D_t(R_i))
```

Generate a human-readable explanation of the already-selected decision.

## Critical architectural rule

The LLM, if used, MUST NOT select or override the final operational decision.

The deterministic decision engine selects the action.

The LLM may only explain/summarize that selected action.

---

# 4. Core Research Hypothesis

The prototype should experimentally investigate the following central hypothesis:

> Combining target-resource evidence with bounded dependency context, recovery readiness, business impact, and policy constraints enables more context-aware and policy-consistent incident decisions than approaches based only on anomaly detection, root-cause identification, or fixed recovery rules.

---

# 5. Research Questions

Implement experiments capable of answering:

## RQ1

Can bounded dependency context improve resource-level root-cause identification?

## RQ2

Can recovery readiness, business impact, and policy constraints produce context-aware operational decisions?

## RQ3

Does the integrated CloudGuardian pipeline reduce inappropriate actions compared with fixed-rule decision making?

## RQ4

What computational overhead is introduced by bounded contextual reasoning?

---

# 6. Recommended Technology Stack

Use:

```text
Python 3.10+
NumPy
Pandas
NetworkX
scikit-learn
Matplotlib
Streamlit
```

Optional:

```text
Ollama
```

The LLM is optional and only belongs to g7.

Do not add unnecessary frameworks.

The prototype must remain easy to run locally.

---

# 7. Required Project Structure

Create:

```text
cloudguardian/
│
├── README.md
├── requirements.txt
├── app.py
├── config.py
│
├── cloudguardian/
│   ├── __init__.py
│   ├── models.py
│   ├── telemetry.py
│   ├── evidence.py
│   ├── situation.py
│   ├── dependency.py
│   ├── root_cause.py
│   ├── readiness.py
│   ├── business_impact.py
│   ├── decision.py
│   ├── recommendation.py
│   └── pipeline.py
│
├── simulator/
│   ├── __init__.py
│   ├── resource_generator.py
│   ├── dependency_generator.py
│   ├── incident_generator.py
│   └── scenario_generator.py
│
├── baselines/
│   ├── anomaly_only.py
│   ├── fixed_rule.py
│   └── target_only.py
│
├── experiments/
│   ├── run_all.py
│   ├── experiment_rq1_dependency.py
│   ├── experiment_rq2_context.py
│   ├── experiment_rq3_baseline.py
│   └── experiment_rq4_overhead.py
│
├── evaluation/
│   ├── metrics.py
│   ├── evaluator.py
│   └── validation.py
│
├── data/
│   ├── scenarios/
│   ├── generated/
│   └── results/
│
├── results/
│   ├── figures/
│   ├── tables/
│   └── logs/
│
└── docs/
    ├── implementation_report.md
    ├── experiment_report.md
    └── reproducibility.md
```

The coding assistant may improve the structure if necessary, but MUST preserve the logical separation.

---

# 8. Vendor-Neutral Resource Model

All resources must use a common internal schema.

Minimum resource fields:

```json
{
  "resource_id": "api-03",
  "provider": "AWS",
  "resource_type": "API_GATEWAY",
  "cpu": 71,
  "memory": 62,
  "latency_ms": 940,
  "error_rate": 6.2,
  "request_rate": 1200,
  "status": "DEGRADED",
  "criticality": "HIGH"
}
```

The exact schema may be implemented using Python dataclasses or Pydantic, but avoid unnecessary dependencies.

---

# 9. Supported Resource Types

At minimum:

```text
API_GATEWAY
LOAD_BALANCER
WEB_SERVER
APPLICATION_SERVER
DATABASE
CACHE
QUEUE
```

Additional types are allowed only if useful.

---

# 10. Dependency Model

Represent dependencies as a directed graph.

Example:

```text
LOAD_BALANCER
      |
      v
   API-03
      |
      v
 ORDERS-SERVICE
      |
      v
ORDERS-DB-PRIMARY
```

Optional cache:

```text
ORDERS-SERVICE
      |
      v
   REDIS-01
```

Use NetworkX.

Each edge should contain a relationship type, for example:

```text
DEPENDS_ON
READS_FROM
WRITES_TO
USES
```

---

# 11. Bounded Context

The system MUST support a configurable dependency depth:

```text
k = 0
k = 1
k = 2
```

For:

```text
N_k(R_i)
```

only inspect resources within the selected k-hop neighborhood.

Do not inspect the entire simulated cloud by default.

The system should record:

```text
number_of_resources_examined
```

for every run.

---

# 12. Simulation Environment

The simulator should create cloud resource environments with:

- normal states;
- warning states;
- degraded states;
- critical states;
- dependency relationships;
- business metadata;
- recovery metadata;
- policy metadata.

Each generated scenario must contain a hidden/known ground truth so that evaluation is possible.

Example ground truth:

```json
{
  "root_cause": "orders-db-primary",
  "expected_action": "FAILOVER"
}
```

---

# 13. Incident Scenarios

Implement at least the following scenario families.

## Scenario A — Database Overload

Example:

```text
API latency = 940 ms
API error rate = 6.2%
Database CPU = 96%
Database latency = 210 ms
Replication = HEALTHY
Standby = AVAILABLE
```

Expected reasoning:

```text
Situation = DEGRADED
Root cause = database
Readiness = high
Business impact = high
Decision = FAILOVER
```

The exact expected output should be determined from configured thresholds/rules and recorded as ground truth.

---

## Scenario B — Standby Unavailable

Use the same technical incident as Scenario A.

Change:

```text
standby_available = false
```

Expected behavior:

```text
Root cause remains database
Readiness decreases
FAILOVER becomes inadmissible or inappropriate
Alternative action is selected
```

This is a key counterfactual experiment.

---

## Scenario C — Low Business Criticality

Keep the technical evidence constant.

Change:

```text
business_criticality = LOW
```

Expected decision should be allowed to differ from a HIGH-criticality service if the configured decision policy makes that distinction relevant.

---

## Scenario D — Policy Restriction

Keep the technical incident constant.

Change:

```text
failover_allowed = false
```

Expected:

```text
FAILOVER must never be selected.
```

This scenario is essential for evaluating policy consistency.

---

## Scenario E — Target Resource Failure

The target resource itself becomes abnormal while dependencies remain healthy.

This tests whether the system avoids incorrectly blaming a healthy dependency.

---

## Scenario F — Dependency Failure

Target telemetry becomes abnormal because a downstream dependency is unhealthy.

This tests bounded dependency reasoning.

---

## Scenario G — Multiple Candidate Causes

At least two dependencies show abnormal metrics.

The system must return ranked candidates rather than pretending certainty.

---

## Scenario H — Healthy System

No abnormal condition.

Expected:

```text
Situation = NORMAL
Decision = MONITOR / NO_ACTION
```

---

# 14. Scenario Generation

Generate at least:

```text
500 scenarios
```

for the main evaluation.

Use deterministic random seeds.

Example:

```python
SEED = 42
```

The system MUST support changing the seed.

Each scenario must store:

```text
scenario_id
seed
target_resource
resource_states
dependency_graph
technical_evidence
business_context
recovery_context
policy
ground_truth_root_cause
ground_truth_action
```

---

# 15. g1 — Evidence Extraction

Input:

```text
raw resource state
logs
events
configuration
dependency context
```

Output normalized evidence.

Example:

```json
{
  "latency_abnormal": true,
  "error_rate_abnormal": true,
  "cpu_abnormal": true,
  "dependency_degraded": true,
  "standby_available": true,
  "replication_healthy": true
}
```

Implementation should be deterministic and inspectable.

Do not use an LLM.

---

# 16. g2 — Situation Assessment

Implement deterministic/statistical classification.

Suggested baseline thresholds:

### CPU

```text
<70       NORMAL
70–85     WARNING
85–95     DEGRADED
>95       CRITICAL
```

### Latency

```text
<200 ms       NORMAL
200–500 ms    WARNING
500–1000 ms   DEGRADED
>1000 ms      CRITICAL
```

### Error rate

Use reasonable configurable thresholds.

All thresholds MUST be stored in configuration rather than hard-coded throughout the project.

Combine multiple signals into an overall situation:

```text
NORMAL
WARNING
DEGRADED
CRITICAL
```

The implementation should return both:

```text
state
evidence/reasons
```

Example:

```json
{
  "state": "DEGRADED",
  "reasons": [
    "API latency exceeded degraded threshold",
    "Error rate elevated"
  ]
}
```

---

# 17. g3 — Root Cause Inference

Implement a transparent dependency-aware scoring mechanism.

A suggested score:

```text
candidate_score =
    anomaly_score
    × dependency_weight
    × temporal_correlation
```

This formula is a starting point, not a mandatory final formula.

The coding assistant must document the final implementation.

Return ranked candidates:

```json
[
  {
    "resource_id": "orders-db-primary",
    "score": 0.87
  },
  {
    "resource_id": "orders-service",
    "score": 0.21
  }
]
```

The system must support:

```text
Top-1
Top-3
```

evaluation.

Do not claim formal causal inference unless actually implemented.

Use terminology such as:

```text
root-cause candidate
contribution score
dependency-aware inference
```

rather than overstating causal certainty.

---

# 18. g4 — Recovery Readiness

Readiness should be deterministic and explainable.

Potential components:

```text
standby health
replication health
migration status
policy availability
resource health
```

Example:

```text
Q =
0.35 * standby_health
+ 0.25 * replication_health
+ 0.20 * migration_safety
+ 0.20 * policy_availability
```

The exact weights must be configurable and documented.

Output:

```json
{
  "readiness_score": 0.81,
  "factors": {
    "standby_health": 1.0,
    "replication_health": 1.0,
    "migration_safety": 0.7,
    "policy_availability": 1.0
  }
}
```

---

# 19. g5 — Business Impact

Use a transparent scoring model.

Possible inputs:

```text
service criticality
affected users
transaction importance
SLA severity
```

Normalize into:

```text
[0,1]
```

Suggested criticality mapping:

```text
LOW       = 0.25
MEDIUM    = 0.50
HIGH      = 0.75
CRITICAL  = 1.00
```

The exact formula must be documented.

Return:

```json
{
  "impact_score": 0.91,
  "impact_level": "HIGH",
  "factors": {}
}
```

---

# 20. g6 — Decision Intelligence

This is the central decision engine.

Candidate actions:

```text
NO_ACTION
MONITOR
SCALE
RESTART
FAILOVER
ROLLBACK
ESCALATE
```

The action list may be extended.

First determine admissible actions:

```text
A_P = {
    a in A | policy_allows(a)
}
```

No prohibited action may be selected.

Then rank admissible actions using:

```text
readiness
business impact
action risk
incident severity
```

A suggested objective is:

```text
score(action) =
    λ1 * (1 - readiness)
    + λ2 * business_impact
    + λ3 * action_risk
```

However, the coding assistant must make the action-scoring semantics internally consistent. If minimizing a cost function, document whether high-impact situations increase or decrease the desirability of intervention.

The final implementation MUST include:

```text
decision
decision_score
admissible_actions
rejected_actions
decision_factors
```

Example:

```json
{
  "decision": "FAILOVER",
  "admissible_actions": [
    "FAILOVER",
    "ESCALATE",
    "MONITOR"
  ],
  "rejected_actions": [],
  "reason_codes": [
    "HIGH_BUSINESS_IMPACT",
    "STANDBY_AVAILABLE",
    "REPLICATION_HEALTHY"
  ]
}
```

---

# 21. g7 — Recommendation Generation

The recommendation layer must explain the already-selected decision.

It must NOT change it.

Input:

```text
decision
root cause
readiness
business impact
policy
evidence
```

Output:

```text
Recommended Action: FAILOVER

Reason:
The target API is degraded primarily due to elevated
resource utilization in the orders database. Failover
is operationally feasible because the standby is healthy
and replication is synchronized. The high business
criticality increases the cost of continued degradation.
```

If an LLM is used:

- Use Ollama or another local model if practical.
- Provide structured facts to the LLM.
- Instruct it not to invent metrics.
- Instruct it not to change the selected decision.
- Store the structured decision separately from the generated explanation.

A deterministic template-based explanation is acceptable if LLM integration becomes unreliable.

---

# 22. Full Pipeline

Implement:

```text
scenario
  ↓
g1 Evidence Extraction
  ↓
g2 Situation Assessment
  ↓
bounded dependency graph
  ↓
g3 Root Cause Inference
  ↓
g4 Recovery Readiness
  ↓
g5 Business Impact
  ↓
g6 Decision Intelligence
  ↓
g7 Recommendation
```

The pipeline must return a complete structured result.

Example:

```json
{
  "scenario_id": "001",
  "target": "api-03",
  "situation": {},
  "root_cause": {},
  "readiness": {},
  "business_impact": {},
  "decision": {},
  "recommendation": {}
}
```

---

# 23. Baseline Systems

Implement simple transparent baselines.

## Baseline 1 — Anomaly Only

Detect abnormal telemetry.

Output:

```text
ALERT
```

No context-aware decision.

---

## Baseline 2 — Fixed Rule

Example:

```text
if database_cpu > 90:
    FAILOVER
```

This baseline is intentionally simplistic.

---

## Baseline 3 — Target Only

Use only target-resource evidence.

Do not inspect dependencies.

This baseline is used for RQ1.

---

# 24. Experiment 1 — RQ1 Dependency Context

Compare:

```text
k = 0
k = 1
k = 2
```

Measure:

```text
Top-1 RCA accuracy
Top-3 RCA accuracy
false attribution rate
resources examined
decision latency
```

Expected research interpretation:

- k=0 may miss dependency-originated failures.
- k=1 should improve contextual attribution.
- k=2 may provide more context but potentially increase computation.
- Do not assume this pattern in the paper; report actual results.

Generate:

```text
results/tables/rq1.csv
results/figures/rq1_rca_accuracy.png
results/figures/rq1_resources_examined.png
```

---

# 25. Experiment 2 — RQ2 Context-Aware Decision

This is the flagship experiment.

Keep technical evidence constant.

Vary:

```text
standby availability
business criticality
policy
replication state
migration state
```

Example:

| Case | Technical Evidence | Standby | Impact | Policy | Expected Decision |
|---|---|---|---|---|---|
| A | Same | Available | High | Allowed | Failover |
| B | Same | Unavailable | High | Allowed | Alternative |
| C | Same | Available | Low | Allowed | Context-dependent |
| D | Same | Available | High | Forbidden | Alternative |

Measure:

```text
decision consistency
policy violation rate
context sensitivity
```

A useful metric:

```text
counterfactual consistency =
number of context changes producing the expected
decision change / total tested counterfactuals
```

Do not call this a standard metric unless defined by the paper.

Clearly label it as a study-specific metric.

---

# 26. Experiment 3 — RQ3 Baseline Comparison

Compare:

```text
Anomaly-only
Fixed-rule
CloudGuardian
```

Measure:

```text
decision accuracy
policy violation rate
unsafe/inappropriate recommendation rate
root-cause accuracy
```

Do not invent an "unsafe" label without defining it.

Define inappropriate action based on scenario ground truth and configured policy constraints.

---

# 27. Experiment 4 — RQ4 Computational Overhead

Measure:

```text
number of resources examined
graph traversal time
reasoning pipeline time
total decision latency
```

Run scenarios with increasing graph sizes.

Example:

```text
10 resources
25 resources
50 resources
100 resources
250 resources
500 resources
```

Measure multiple repetitions per size.

Report:

```text
mean
standard deviation
```

If appropriate, also report:

```text
p50
p95
```

Do not make claims about production scalability from a simulation.

---

# 28. Reproducibility

Every experiment MUST record:

```text
random seed
scenario count
configuration
thresholds
weights
dependency depth
software versions
execution time
```

Create:

```text
docs/reproducibility.md
```

with exact commands.

Example:

```bash
pip install -r requirements.txt

python experiments/run_all.py

streamlit run app.py
```

---

# 29. Results Format

Every experiment must generate machine-readable output.

Preferred:

```text
CSV
JSON
```

Example:

```text
results/
├── tables/
│   ├── rq1.csv
│   ├── rq2.csv
│   ├── rq3.csv
│   └── rq4.csv
│
├── figures/
│   ├── rq1_rca_accuracy.png
│   ├── rq1_resource_count.png
│   ├── rq2_context_decisions.png
│   ├── rq3_baseline_comparison.png
│   └── rq4_latency.png
│
└── logs/
    └── experiment.log
```

---

# 30. Figure Requirements

Generate publication-quality figures.

Use:

- readable labels;
- large enough fonts;
- no unnecessary decorative elements;
- consistent terminology;
- units on axes;
- legends where necessary;
- captions written separately in the paper.

Do not use screenshots as primary quantitative evidence.

The Streamlit UI screenshot may be included as a system/demo figure if useful.

---

# 31. IEEE Paper Integration

The paper currently contains the conceptual framework, formal problem formulation, system model, proposed ORF, and prototype implementation.

The prototype must provide evidence for the currently unfinished sections:

```text
Experimental Design
Results and Discussion
Limitations
Future Work
Conclusion
```

Do not rewrite earlier sections merely because the prototype produces new numbers.

Instead, report what the implementation actually supports.

---

# 32. Experimental Design Section

After implementation, provide the author with:

1. Dataset/scenario generation process.
2. Number of scenarios.
3. Scenario families.
4. Ground-truth generation rules.
5. Baselines.
6. Metrics.
7. Hardware/software environment.
8. Random seed.
9. Parameter configuration.
10. Experimental procedure.

The paper must not claim an experiment that was not actually run.

---

# 33. Results and Discussion Section

Organize by RQ:

```text
RQ1 — Dependency-aware root-cause inference
RQ2 — Context-aware operational decisions
RQ3 — Comparison with baselines
RQ4 — Computational overhead
```

For each RQ:

```text
method
result
interpretation
limitations
```

Avoid statements such as:

> CloudGuardian is superior to all existing AIOps systems.

The experiments do not support that claim.

Prefer:

> In the simulated evaluation, CloudGuardian achieved X under the defined scenarios and configuration.

---

# 34. Novelty Interpretation

The prototype does NOT "prove novelty."

It demonstrates:

```text
feasibility
behavior
experimental evidence
```

The paper's novelty claim should focus on:

1. Resource-centric operational reasoning.
2. Explicit separation between incident location and likely origin.
3. Explicit separation between root cause and action readiness.
4. Bounded dependency context.
5. Integration of technical state, recovery readiness, business impact, and policy into decision selection.
6. Explainable decision output.
7. Vendor-neutral internal representation.

Avoid claiming that any single component is individually novel unless supported by literature.

---

# 35. Counterfactual Demonstration

The prototype MUST include a reproducible counterfactual demonstration.

Example:

## Run A

```text
API latency = 940 ms
DB CPU = 96%
Standby = AVAILABLE
Replication = HEALTHY
Business criticality = HIGH
Failover policy = ALLOWED
```

Decision:

```text
FAILOVER
```

## Run B

Same technical evidence.

Change:

```text
Standby = UNAVAILABLE
```

Decision should change if the decision policy defines failover as requiring standby availability.

This demonstration is central to showing context-sensitive reasoning.

---

# 36. Streamlit Demo Requirements

The UI should show:

## Inputs

```text
Target resource
Incident/scenario
Dependency depth
Business criticality
Standby availability
Replication status
Policy settings
```

## Outputs

```text
Situation
Root-cause candidates
Readiness score
Business-impact score
Admissible actions
Rejected actions
Final decision
Explanation
```

Also provide:

```text
Run Scenario
Reset
Counterfactual Change
```

The UI should allow a judge to reproduce the key demonstration quickly.

---

# 37. Validation Rules

Create automated validation tests.

At minimum:

## Policy safety

If:

```text
failover_allowed = false
```

then:

```text
decision != FAILOVER
```

## Standby dependency

If failover requires standby and:

```text
standby_available = false
```

then:

```text
decision != FAILOVER
```

## Healthy system

If all monitored metrics are normal:

```text
decision should be NO_ACTION or MONITOR
```

according to configuration.

## Dependency RCA

When a dependency is the generated ground-truth cause:

```text
dependency-aware RCA should be able to identify it
```

Do not hard-code the expected answer directly into the RCA implementation.

---

# 38. Unit Tests

Write tests for:

```text
models
evidence
situation
dependency traversal
RCA
readiness
business impact
policy filtering
decision engine
pipeline
```

At least:

```text
10–20 meaningful unit/integration tests
```

More are welcome.

---

# 39. Code Quality Requirements

The coding assistant must:

- avoid hard-coded paths;
- avoid secrets;
- avoid vendor credentials;
- avoid real cloud API calls unless explicitly added later;
- use configuration files/constants;
- add type hints where practical;
- handle invalid inputs;
- produce deterministic outputs where possible;
- document non-obvious formulas;
- keep modules small;
- avoid unnecessary dependencies.

---

# 40. README Requirements

README must contain:

```text
Project Overview
Research Objective
Architecture
Installation
Running the simulator
Running experiments
Running Streamlit
Configuration
Example Output
Results
Reproducibility
Limitations
Citation
```

---

# 41. Implementation Report

After implementation, generate:

```text
docs/implementation_report.md
```

It MUST contain:

## 1. What was implemented

List g1–g7.

## 2. Files created

List important source files.

## 3. Algorithms/formulas

Explain actual implementation.

## 4. Configuration

Thresholds and weights.

## 5. Dataset/scenarios

Number and categories.

## 6. Experiments

Commands executed.

## 7. Results

Actual values.

## 8. Figures

List generated figures.

## 9. Tests

Number passed/failed.

## 10. Known issues

Be explicit.

## 11. Deviations from this specification

Anything not implemented exactly as requested must be listed.

---

# 42. Experiment Report

Generate:

```text
docs/experiment_report.md
```

For every experiment include:

```text
RQ
Hypothesis
Configuration
Scenario count
Baseline
Metrics
Results
Interpretation
Failure cases
```

---

# 43. Final Deliverables

The coding assistant must return:

```text
1. Complete source code
2. requirements.txt
3. README.md
4. Streamlit application
5. Generated scenario dataset
6. Experiment scripts
7. Raw result CSV/JSON files
8. Generated figures
9. Result tables
10. Unit tests
11. Implementation report
12. Experiment report
13. Reproducibility document
14. Example terminal output
15. Example UI screenshot if possible
```

---

# 44. Final Response Expected From Coding Assistant

After completing the work, provide:

```text
PROJECT STATUS
--------------

Implementation:
[COMPLETE / PARTIAL]

g1 Evidence:
[PASS/FAIL]

g2 Situation:
[PASS/FAIL]

g3 RCA:
[PASS/FAIL]

g4 Readiness:
[PASS/FAIL]

g5 Business Impact:
[PASS/FAIL]

g6 Decision:
[PASS/FAIL]

g7 Recommendation:
[PASS/FAIL]

Tests:
X passed / Y failed

Scenarios:
X generated

Experiments:
RQ1 [PASS]
RQ2 [PASS]
RQ3 [PASS]
RQ4 [PASS]

Key Results:
...

Important Deviations:
...

Known Issues:
...

Files:
...
```

Do not claim completion if experiments were not actually executed.

---

# 45. What Must Be Sent Back for Paper Validation

The research author will validate the implementation and use it to update the IEEE paper.

Send back:

```text
results/tables/*.csv
results/figures/*
docs/implementation_report.md
docs/experiment_report.md
docs/reproducibility.md
README.md
```

Also provide the exact final formulas for:

```text
RCA scoring
readiness
business impact
decision scoring
```

and the exact thresholds.

---

# 46. Paper Claim Discipline

The coding assistant MUST NOT introduce unsupported claims into the documentation.

Avoid:

```text
novel AI algorithm
production-ready
industry validated
causal proof
real-world deployment
superior to existing cloud platforms
```

unless independently demonstrated.

Use:

```text
simulation-based evaluation
prototype
decision-support framework
dependency-aware reasoning
context-aware decision
policy-constrained selection
explainable recommendation
```

---

# 47. Important Research Distinction

CloudGuardian separates:

## Where is the incident observed?

Target resource.

from:

## Where is the likely source?

Root-cause candidate.

And separately:

## Is it safe/appropriate to act?

Recovery readiness + business impact + policy.

This separation must remain visible in the implementation.

---

# 48. Minimum Successful Prototype

If time becomes extremely limited, the absolute minimum implementation is:

```text
1. Resource schema
2. Dependency graph
3. Scenario generator
4. g1
5. g2
6. g3
7. g4
8. g5
9. g6
10. g7
11. Streamlit demo
12. 500 scenarios
13. RQ1 experiment
14. RQ2 experiment
15. Baseline comparison
16. Figures
17. Results tables
```

Do not sacrifice experiments merely to add more UI.

---

# 49. Recommended Development Order

Follow this order exactly:

```text
STEP 1
Create repository structure
        ↓
STEP 2
Create models.py
        ↓
STEP 3
Create resource simulator
        ↓
STEP 4
Create dependency generator
        ↓
STEP 5
Create incident/scenario generator
        ↓
STEP 6
Implement g1
        ↓
STEP 7
Implement g2
        ↓
STEP 8
Implement g3
        ↓
STEP 9
Implement g4
        ↓
STEP 10
Implement g5
        ↓
STEP 11
Implement g6
        ↓
STEP 12
Implement g7
        ↓
STEP 13
Integrate pipeline
        ↓
STEP 14
Write unit tests
        ↓
STEP 15
Build Streamlit
        ↓
STEP 16
Generate 500 scenarios
        ↓
STEP 17
Run RQ1
        ↓
STEP 18
Run RQ2
        ↓
STEP 19
Run RQ3
        ↓
STEP 20
Run RQ4
        ↓
STEP 21
Generate figures/tables
        ↓
STEP 22
Generate reports
        ↓
STEP 23
Return everything for research validation
```

---

# 50. Final Instruction to Coding Assistant

You are implementing a **research prototype**, not a production cloud platform.

Prioritize:

```text
correctness
reproducibility
transparency
experimental evidence
modularity
explainability
```

over:

```text
UI complexity
cloud deployment
feature count
LLM sophistication
```

Every important output must be traceable to the input evidence and configuration.

Every numerical claim must be generated by the actual implementation.

Every experimental result must be reproducible.

If a requirement is ambiguous, choose the simplest transparent implementation and document the choice in `implementation_report.md`.

If an implementation decision materially changes the research claim, explicitly flag it rather than silently changing the research direction.

**End goal: a runnable CloudGuardian prototype whose actual experimental outputs can be used to complete the IEEE conference paper's Experimental Design, Results and Discussion, Limitations, Future Work, and Conclusion sections.**
