# CloudGuardian Experiment Report

Simulation-based evidence only; these results do not establish production scalability or real-world safety.

- Seed: 42
- Main evaluation scenarios: 500
- RQ4 repetitions per graph size: 30
- RQ4 excluded warm-up calls per size: 5
- Total experiment runtime: 8.349 seconds

## RQ1

|   dependency_depth | stratum          |   scenario_count |   incident_scenarios |   top1_rca_accuracy |   top3_rca_accuracy |   false_attribution_rate |   healthy_false_attribution_rate |   mean_resources_examined |   mean_decision_latency_ms |   labeled_incident_scenarios |   top1_wilson_95_lower |   top1_wilson_95_upper |
|-------------------:|:-----------------|-----------------:|---------------------:|--------------------:|--------------------:|-------------------------:|---------------------------------:|--------------------------:|---------------------------:|-----------------------------:|-----------------------:|-----------------------:|
|                  0 | ALL              |              500 |                  438 |            0.141553 |            0.141553 |                 0.858447 |                                0 |                   1       |                   0.159501 |                          438 |            0.112016    |              0.177322  |
|                  0 | cause_distance_0 |               62 |                   62 |            1        |            1        |                 0        |                              nan |                   1       |                   0.167119 |                           62 |            0.941656    |              1         |
|                  0 | cause_distance_1 |              207 |                  207 |            0        |            0        |                 1        |                              nan |                   1       |                   0.161755 |                          207 |            0           |              0.0182197 |
|                  0 | cause_distance_2 |               56 |                   56 |            0        |            0        |                 1        |                              nan |                   1       |                   0.155305 |                           56 |            6.93889e-18 |              0.0641939 |
|                  0 | cause_distance_3 |               58 |                   58 |            0        |            0        |                 1        |                              nan |                   1       |                   0.160633 |                           58 |            0           |              0.0621179 |
|                  0 | cause_distance_4 |               55 |                   55 |            0        |            0        |                 1        |                              nan |                   1       |                   0.152185 |                           55 |            0           |              0.0652849 |
|                  1 | ALL              |              500 |                  438 |            0.614155 |            0.614155 |                 0.385845 |                                0 |                   4.492   |                   0.159458 |                          438 |            0.567762    |              0.658564  |
|                  1 | cause_distance_0 |               62 |                   62 |            1        |            1        |                 0        |                              nan |                   5.1129  |                   0.169777 |                           62 |            0.941656    |              1         |
|                  1 | cause_distance_1 |              207 |                  207 |            1        |            1        |                 0        |                              nan |                   5.93237 |                   0.170593 |                          207 |            0.98178     |              1         |
|                  1 | cause_distance_2 |               56 |                   56 |            0        |            0        |                 1        |                              nan |                   2.48214 |                   0.142914 |                           56 |            6.93889e-18 |              0.0641939 |
|                  1 | cause_distance_3 |               58 |                   58 |            0        |            0        |                 1        |                              nan |                   2.63793 |                   0.150195 |                           58 |            0           |              0.0621179 |
|                  1 | cause_distance_4 |               55 |                   55 |            0        |            0        |                 1        |                              nan |                   2.29091 |                   0.140136 |                           55 |            0           |              0.0652849 |
|                  2 | ALL              |              500 |                  438 |            0.742009 |            0.742009 |                 0.257991 |                                0 |                   6.282   |                   0.233959 |                          438 |            0.699054    |              0.780756  |
|                  2 | cause_distance_0 |               62 |                   62 |            1        |            1        |                 0        |                              nan |                   7.32258 |                   0.247589 |                           62 |            0.941656    |              1         |
|                  2 | cause_distance_1 |              207 |                  207 |            1        |            1        |                 0        |                              nan |                   7.78744 |                   0.244123 |                          207 |            0.98178     |              1         |
|                  2 | cause_distance_2 |               56 |                   56 |            1        |            1        |                 0        |                              nan |                   4.23214 |                   0.225989 |                           56 |            0.935806    |              1         |
|                  2 | cause_distance_3 |               58 |                   58 |            0        |            0        |                 1        |                              nan |                   4.36207 |                   0.222488 |                           58 |            0           |              0.0621179 |
|                  2 | cause_distance_4 |               55 |                   55 |            0        |            0        |                 1        |                              nan |                   3.72727 |                   0.207255 |                           55 |            0           |              0.0652849 |

Observed top-1 accuracy was highest at k=2 (0.742, Wilson 95% interval 0.699–0.781); results are specific to this synthetic generator.

## RQ2

| case                    | decision   | expected_decision   | oracle_match   | decision_changes_from_baseline   |   readiness_score |   impact_score | policy_violation   |
|:------------------------|:-----------|:--------------------|:---------------|:---------------------------------|------------------:|---------------:|:-------------------|
| A_baseline              | FAILOVER   | FAILOVER            | True           | False                            |              1    |         0.81   | False              |
| B_standby_unavailable   | SCALE      | SCALE               | True           | True                             |              0.65 |         0.81   | False              |
| C_low_business_impact   | MONITOR    | MONITOR             | True           | True                             |              1    |         0.2075 | False              |
| D_failover_forbidden    | SCALE      | SCALE               | True           | True                             |              0.8  |         0.81   | False              |
| E_replication_unhealthy | SCALE      | SCALE               | True           | True                             |              0.75 |         0.81   | False              |
| F_migration_active      | SCALE      | SCALE               | True           | True                             |              0.8  |         0.81   | False              |

Independent expected-decision oracle agreement was 1.000; policy violations observed: 0.

## RQ3

| method        |   oracle_conformance_rate |   wilson_95_lower |   wilson_95_upper |   independently_checked_policy_violation_rate |   scenario_count |   evaluation_seed | metric_interpretation                                                 |   detection_accuracy |   detection_wilson_95_lower |   detection_wilson_95_upper |   detection_precision |   detection_recall |   detection_specificity |
|:--------------|--------------------------:|------------------:|------------------:|----------------------------------------------:|-----------------:|------------------:|:----------------------------------------------------------------------|---------------------:|----------------------------:|----------------------------:|----------------------:|-------------------:|------------------------:|
| Fixed-rule    |                     0.098 |         0.0749239 |          0.127206 |                                         0.084 |              500 |           1000045 | agreement with synthetic scenario rubric; not external accuracy       |                  nan |                  nan        |                         nan |                   nan |                nan |                     nan |
| CloudGuardian |                     0.824 |         0.788186  |          0.854874 |                                         0     |              500 |           1000045 | agreement with synthetic scenario rubric; not external accuracy       |                  nan |                  nan        |                         nan |                   nan |                nan |                     nan |
| Anomaly-only  |                   nan     |       nan         |        nan        |                                       nan     |              500 |           1000045 | incident-presence detection against independent cause-existence label |                    1 |                    0.992376 |                           1 |                     1 |                  1 |                       1 |

CloudGuardian synthetic oracle-conformance was 0.824 (Wilson 95% interval 0.788–0.855); independently checked policy violation rate was 0.000.
Anomaly-only emits ALERT/NO_ALERT and does not select an action; its decision oracle-conformance is not applicable. Incident-detection metrics compare its alert with the independent cause-existence label. The generated test set uses a seed different from RQ1, but remains synthetic and family-rubric-labeled; this is not external validation or evidence of generalization.

## RQ4

|   graph_size |   repetitions |   warmups_excluded |   resources_examined_mean |   graph_traversal_ms_mean |   graph_traversal_ms_sd |   graph_traversal_ms_p50 |   graph_traversal_ms_p95 |   pipeline_latency_ms_mean |   pipeline_latency_ms_sd |   pipeline_latency_ms_p50 |   pipeline_latency_ms_p95 |
|-------------:|--------------:|-------------------:|--------------------------:|--------------------------:|------------------------:|-------------------------:|-------------------------:|---------------------------:|-------------------------:|--------------------------:|--------------------------:|
|           10 |            30 |                  5 |                         3 |                0.00582333 |             0.000523708 |               0.00569999 |               0.00659999 |                   0.13441  |               0.00581059 |                   0.1321  |                  0.14488  |
|           25 |            30 |                  5 |                         3 |                0.00599332 |             0.000498922 |               0.00594999 |               0.00686499 |                   0.2455   |               0.0112828  |                   0.2411  |                  0.270275 |
|           50 |            30 |                  5 |                         3 |                0.00606001 |             0.000428786 |               0.00599999 |               0.00649999 |                   0.420803 |               0.0164055  |                   0.41455 |                  0.4508   |
|          100 |            30 |                  5 |                         3 |                0.00626    |             0.000847547 |               0.00600005 |               0.00791    |                   0.77872  |               0.0260246  |                   0.7685  |                  0.8192   |
|          250 |            30 |                  5 |                         3 |                0.00797667 |             0.00345899  |               0.0071     |               0.00987999 |                   1.87299  |               0.0493796  |                   1.8683  |                  1.98083  |
|          500 |            30 |                  5 |                         3 |                0.0101867  |             0.00323097  |               0.00865001 |               0.016      |                   4.16035  |               0.935792   |                   3.77465 |                  6.2438   |

At 500 resources, mean bounded pipeline latency was 4.160 ms (sample SD 0.936 ms; p50 3.775 ms; p95 6.244 ms).

## ABLATION

| variant                     | description                                  |   scenario_count |   oracle_matches |   oracle_conformance_rate |   wilson_95_lower |   wilson_95_upper |   policy_violations |   policy_violation_rate |   decisions_changed_vs_full |
|:----------------------------|:---------------------------------------------|-----------------:|-----------------:|--------------------------:|------------------:|------------------:|--------------------:|------------------------:|----------------------------:|
| Full CloudGuardian (g1–g7)  | Complete 7-stage pipeline (k = 2)            |              500 |              412 |                     0.824 |          0.788186 |          0.854874 |                   0 |                   0     |                           0 |
| w/o g3 dep. context (k = 0) | Target-only observations; no neighbor RCA    |              500 |              215 |                     0.43  |          0.387302 |          0.473766 |                   0 |                   0     |                         206 |
| w/o g4 readiness score      | Forces Q = 1.00 (keeps policy/prereq filter) |              500 |              412 |                     0.824 |          0.788186 |          0.854874 |                   0 |                   0     |                           0 |
| w/o g5 business impact      | Forces B = 0.75 (HIGH) for all scenarios     |              500 |              363 |                     0.726 |          0.685294 |          0.763259 |                   0 |                   0     |                         100 |
| w/o g6 admissibility filter | Skips policy & recovery gate filtering       |              500 |              341 |                     0.682 |          0.639925 |          0.7213   |                  74 |                   0.148 |                          74 |
| w/o g4 + g5 + g6 filter     | No readiness, impact, or admissibility gates |              500 |              205 |                     0.41  |          0.367735 |          0.453637 |                 185 |                   0.37  |                         254 |


## SENSITIVITY

| variant               | description                                  |   scenario_count |   oracle_matches |   oracle_conformance_rate |   wilson_95_lower |   wilson_95_upper |   policy_violations |   policy_violation_rate |   decisions_changed_vs_full |
|:----------------------|:---------------------------------------------|-----------------:|-----------------:|--------------------------:|------------------:|------------------:|--------------------:|------------------------:|----------------------------:|
| Default cutoffs       | low=0.35, high=0.60, ready=0.65, margin=0.04 |              500 |              412 |                     0.824 |          0.788186 |          0.854874 |                   0 |                       0 |                           0 |
| Low-impact -10%       | low_impact = 0.315                           |              500 |              424 |                     0.848 |          0.813886 |          0.876808 |                   0 |                       0 |                          12 |
| Low-impact +10%       | low_impact = 0.385                           |              500 |              396 |                     0.792 |          0.754264 |          0.825284 |                   0 |                       0 |                          20 |
| Failover-impact -10%  | failover_impact = 0.540                      |              500 |              412 |                     0.824 |          0.788186 |          0.854874 |                   0 |                       0 |                           2 |
| Failover-impact +10%  | failover_impact = 0.660                      |              500 |              412 |                     0.824 |          0.788186 |          0.854874 |                   0 |                       0 |                           4 |
| Readiness -10%        | failover_readiness = 0.585                   |              500 |              412 |                     0.824 |          0.788186 |          0.854874 |                   0 |                       0 |                           0 |
| Readiness +10%        | failover_readiness = 0.715                   |              500 |              412 |                     0.824 |          0.788186 |          0.854874 |                   0 |                       0 |                           0 |
| Ambiguity margin -10% | margin = 0.036                               |              500 |              412 |                     0.824 |          0.788186 |          0.854874 |                   0 |                       0 |                           0 |
| Ambiguity margin +10% | margin = 0.044                               |              500 |              412 |                     0.824 |          0.788186 |          0.854874 |                   0 |                       0 |                           0 |
| All cutoffs -10%      | 0.315 / 0.540 / 0.585 / 0.036                |              500 |              424 |                     0.848 |          0.813886 |          0.876808 |                   0 |                       0 |                          14 |
| All cutoffs +10%      | 0.385 / 0.660 / 0.715 / 0.044                |              500 |              396 |                     0.792 |          0.754264 |          0.825284 |                   0 |                       0 |                          24 |


## RQ3 Per-family detail

| method        | family                    |   scenario_count |   oracle_conformance_rate |   wilson_95_lower |   wilson_95_upper |   policy_violation_rate |
|:--------------|:--------------------------|-----------------:|--------------------------:|------------------:|------------------:|------------------------:|
| Fixed-rule    | database_overload         |               63 |                 0.015873  |       0.00280749  |         0.0845853 |               0.0634921 |
| Fixed-rule    | dependency_failure        |               62 |                 0.0322581 |       0.00889137  |         0.110205  |               0.0483871 |
| Fixed-rule    | healthy                   |               62 |                 0         |       0           |         0.0583441 |               0         |
| Fixed-rule    | low_criticality           |               63 |                 0.730159  |       0.609701    |         0.824162  |               0.142857  |
| Fixed-rule    | multiple_candidate_causes |               62 |                 0         |       0           |         0.0583441 |               0.0322581 |
| Fixed-rule    | policy_restriction        |               63 |                 0         |       3.46945e-18 |         0.0574712 |               0.111111  |
| Fixed-rule    | standby_unavailable       |               63 |                 0         |       3.46945e-18 |         0.0574712 |               0.269841  |
| Fixed-rule    | target_failure            |               62 |                 0         |       0           |         0.0583441 |               0         |
| CloudGuardian | database_overload         |               63 |                 0.666667  |       0.543672    |         0.770504  |               0         |
| CloudGuardian | dependency_failure        |               62 |                 0.532258  |       0.40984     |         0.650912  |               0         |
| CloudGuardian | healthy                   |               62 |                 1         |       0.941656    |         1         |               0         |
| CloudGuardian | low_criticality           |               63 |                 1         |       0.942529    |         1         |               0         |
| CloudGuardian | multiple_candidate_causes |               62 |                 0.967742  |       0.889795    |         0.991109  |               0         |
| CloudGuardian | policy_restriction        |               63 |                 0.777778  |       0.660877    |         0.86275   |               0         |
| CloudGuardian | standby_unavailable       |               63 |                 0.777778  |       0.660877    |         0.86275   |               0         |
| CloudGuardian | target_failure            |               62 |                 0.870968  |       0.765507    |         0.933141  |               0         |
