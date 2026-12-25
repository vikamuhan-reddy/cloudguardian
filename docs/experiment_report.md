# CloudGuardian Experiment Report

Simulation-based evidence only; these results do not establish production scalability or real-world safety.

- Seed: 42
- Main evaluation scenarios: 500
- RQ4 repetitions per graph size: 30
- RQ4 excluded warm-up calls per size: 5
- Total experiment runtime: 5.643 seconds

## RQ1

|   dependency_depth | stratum          |   scenario_count |   incident_scenarios |   top1_rca_accuracy |   top3_rca_accuracy |   false_attribution_rate |   healthy_false_attribution_rate |   mean_resources_examined |   mean_decision_latency_ms |   labeled_incident_scenarios |   top1_wilson_95_lower |   top1_wilson_95_upper |
|-------------------:|:-----------------|-----------------:|---------------------:|--------------------:|--------------------:|-------------------------:|---------------------------------:|--------------------------:|---------------------------:|-----------------------------:|-----------------------:|-----------------------:|
|                  0 | ALL              |              500 |                  438 |            0.141553 |            0.141553 |                 0.858447 |                                0 |                   1       |                   0.127096 |                          438 |            0.112016    |              0.177322  |
|                  0 | cause_distance_0 |               62 |                   62 |            1        |            1        |                 0        |                              nan |                   1       |                   0.129961 |                           62 |            0.941656    |              1         |
|                  0 | cause_distance_1 |              207 |                  207 |            0        |            0        |                 1        |                              nan |                   1       |                   0.129151 |                          207 |            0           |              0.0182197 |
|                  0 | cause_distance_2 |               56 |                   56 |            0        |            0        |                 1        |                              nan |                   1       |                   0.119668 |                           56 |            6.93889e-18 |              0.0641939 |
|                  0 | cause_distance_3 |               58 |                   58 |            0        |            0        |                 1        |                              nan |                   1       |                   0.129131 |                           58 |            0           |              0.0621179 |
|                  0 | cause_distance_4 |               55 |                   55 |            0        |            0        |                 1        |                              nan |                   1       |                   0.123278 |                           55 |            0           |              0.0652849 |
|                  1 | ALL              |              500 |                  438 |            0.614155 |            0.614155 |                 0.385845 |                                0 |                   4.492   |                   0.147881 |                          438 |            0.567762    |              0.658564  |
|                  1 | cause_distance_0 |               62 |                   62 |            1        |            1        |                 0        |                              nan |                   5.1129  |                   0.153447 |                           62 |            0.941656    |              1         |
|                  1 | cause_distance_1 |              207 |                  207 |            1        |            1        |                 0        |                              nan |                   5.93237 |                   0.156238 |                          207 |            0.98178     |              1         |
|                  1 | cause_distance_2 |               56 |                   56 |            0        |            0        |                 1        |                              nan |                   2.48214 |                   0.132777 |                           56 |            6.93889e-18 |              0.0641939 |
|                  1 | cause_distance_3 |               58 |                   58 |            0        |            0        |                 1        |                              nan |                   2.63793 |                   0.139728 |                           58 |            0           |              0.0621179 |
|                  1 | cause_distance_4 |               55 |                   55 |            0        |            0        |                 1        |                              nan |                   2.29091 |                   0.135324 |                           55 |            0           |              0.0652849 |
|                  2 | ALL              |              500 |                  438 |            0.742009 |            0.742009 |                 0.257991 |                                0 |                   6.282   |                   0.158075 |                          438 |            0.699054    |              0.780756  |
|                  2 | cause_distance_0 |               62 |                   62 |            1        |            1        |                 0        |                              nan |                   7.32258 |                   0.175458 |                           62 |            0.941656    |              1         |
|                  2 | cause_distance_1 |              207 |                  207 |            1        |            1        |                 0        |                              nan |                   7.78744 |                   0.16591  |                          207 |            0.98178     |              1         |
|                  2 | cause_distance_2 |               56 |                   56 |            1        |            1        |                 0        |                              nan |                   4.23214 |                   0.145598 |                           56 |            0.935806    |              1         |
|                  2 | cause_distance_3 |               58 |                   58 |            0        |            0        |                 1        |                              nan |                   4.36207 |                   0.149619 |                           58 |            0           |              0.0621179 |
|                  2 | cause_distance_4 |               55 |                   55 |            0        |            0        |                 1        |                              nan |                   3.72727 |                   0.139858 |                           55 |            0           |              0.0652849 |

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
|           10 |            30 |                  5 |                         3 |                0.00571    |             0.000335643 |               0.00569999 |               0.00609999 |                   0.132423 |               0.00457245 |                   0.13105 |                  0.139515 |
|           25 |            30 |                  5 |                         3 |                0.00586333 |             0.000641379 |               0.00569999 |               0.00701    |                   0.244953 |               0.0269843  |                   0.2374  |                  0.26235  |
|           50 |            30 |                  5 |                         3 |                0.00815667 |             0.012274    |               0.00579999 |               0.007185   |                   0.426453 |               0.0292239  |                   0.41445 |                  0.48801  |
|          100 |            30 |                  5 |                         3 |                0.00705333 |             0.00109063  |               0.00660002 |               0.00885001 |                   0.856663 |               0.0806969  |                   0.8373  |                  1.01792  |
|          250 |            30 |                  5 |                         3 |                0.00852    |             0.00228328  |               0.00785    |               0.012805   |                   1.99333  |               0.291715   |                   1.89705 |                  2.42886  |
|          500 |            30 |                  5 |                         3 |                0.0111667  |             0.00250356  |               0.0107     |               0.016065   |                   4.00322  |               0.390059   |                   3.8893  |                  4.88972  |

At 500 resources, mean bounded pipeline latency was 4.003 ms (sample SD 0.390 ms; p50 3.889 ms; p95 4.890 ms).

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
