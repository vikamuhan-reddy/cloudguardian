from copy import deepcopy

import pytest

from baselines.target_only import predict as target_only_predict
from cloudguardian.business_impact import assess_business_impact
from cloudguardian.decision import choose_decision
from cloudguardian.dependency import bounded_neighborhood, graph_for_scenario
from evaluation.metrics import policy_violation_rate
from evaluation.oracle import adjudicate_expected_action, independently_check_policy
from cloudguardian.models import Resource
from cloudguardian.pipeline import run_pipeline
from cloudguardian.readiness import evaluate_readiness
from cloudguardian.situation import assess_situation
from evaluation.validation import validate_policy_safety
from simulator.scenario_generator import generate_scenario


def test_resource_validation_rejects_out_of_range_cpu():
    resource = Resource("x", "SIMULATED", "DATABASE", 101, 20, 3, 0, 1, "NORMAL", "HIGH")
    with pytest.raises(ValueError):
        resource.validate()


def test_scenario_generation_is_deterministic():
    first = generate_scenario(42, 2)
    second = generate_scenario(42, 2)
    assert first.ground_truth_action == second.ground_truth_action
    assert first.resources == second.resources


def test_all_required_scenario_families_are_generated():
    scenarios = [generate_scenario(42, i) for i in range(8)]
    assert {scenario.family for scenario in scenarios} == {
        "database_overload", "standby_unavailable", "low_criticality", "policy_restriction",
        "target_failure", "dependency_failure", "multiple_candidate_causes", "healthy",
    }


def test_scenario_generator_varies_topology_size_cause_depth_and_telemetry():
    scenarios = [generate_scenario(99, i) for i in range(120)]
    assert len({scenario.topology_id for scenario in scenarios}) == 3
    assert len({len(scenario.resources) for scenario in scenarios}) > 1
    assert len({scenario.cause_depth for scenario in scenarios if scenario.ground_truth_root_cause}) > 2
    cpu_samples = {
        resource.cpu for scenario in scenarios for resource in scenario.resources.values()
    }
    assert len(cpu_samples) > 100


def test_expected_action_oracle_does_not_call_pipeline():
    expected = adjudicate_expected_action(
        "database_overload",
        {
            "criticality": "HIGH",
            "affected_users_fraction": 0.9,
            "transaction_importance": 0.9,
            "sla_severity": 0.9,
        },
        {
            "standby_available": True,
            "replication_healthy": True,
            "migration_in_progress": False,
            "rollback_available": True,
            "scaling_available": True,
        },
        {
            "failover_allowed": True,
            "scale_allowed": True,
            "restart_allowed": True,
            "rollback_allowed": True,
        },
    )
    assert expected == "FAILOVER"


def test_independent_policy_audit_checks_constraints_not_pipeline_rejected_list():
    assert independently_check_policy(
        "FAILOVER",
        {"failover_allowed": True},
        {"standby_available": False, "replication_healthy": True},
    )


def test_situation_detects_degraded_api():
    scenario = generate_scenario(42, 0, "database_overload")
    assert run_pipeline(scenario)["situation"]["state"] in {"DEGRADED", "CRITICAL"}


def test_dependency_traversal_is_bounded_and_directed():
    scenario = generate_scenario(42, 0)
    graph = graph_for_scenario(scenario)
    assert bounded_neighborhood(graph, scenario.target_resource, 0) == [scenario.target_resource]
    if scenario.ground_truth_root_cause != scenario.target_resource:
        assert scenario.ground_truth_root_cause not in bounded_neighborhood(
            graph, scenario.target_resource, scenario.cause_depth - 1
        )
        assert scenario.ground_truth_root_cause in bounded_neighborhood(
            graph, scenario.target_resource, scenario.cause_depth
        )


def test_root_cause_finds_database_with_two_hop_context():
    scenario = generate_scenario(42, 0, "database_overload")
    result = run_pipeline(scenario, dependency_depth=2)
    assert result["root_cause"]["top_candidate"] == scenario.ground_truth_root_cause


def test_target_only_does_not_inspect_dependencies():
    scenario = generate_scenario(42, 0, "dependency_failure")
    result = target_only_predict(scenario)
    assert result["number_of_resources_examined"] == 1
    assert result["top_candidate"] == scenario.target_resource


def test_g1_observes_metric_anomaly_even_when_declared_status_is_normal():
    scenario = generate_scenario(42, 0, "dependency_failure")
    database = scenario.resources[scenario.ground_truth_root_cause]
    database.status = "NORMAL"
    result = run_pipeline(scenario, dependency_depth=scenario.cause_depth)
    assert database.resource_id in result["evidence"]["abnormal_dependencies"]
    assert result["root_cause"]["top_candidate"] == database.resource_id


def test_g2_and_g3_are_driven_by_g1_evidence():
    scenario = generate_scenario(42, 0, "dependency_failure")
    result = run_pipeline(scenario, dependency_depth=scenario.cause_depth)
    assert result["situation"]["metric_states"] == result["evidence"]["metric_states"]
    assert result["root_cause"]["context_resources"] == [
        observation["resource_id"] for observation in result["evidence"]["observations"]
    ]


def test_readiness_score_is_bounded_and_explainable():
    scenario = generate_scenario(42, 1, "standby_unavailable")
    result = evaluate_readiness(scenario.recovery_context, scenario.policy)
    assert 0 <= result["readiness_score"] <= 1
    assert set(result["factors"]) == {
        "standby_health", "replication_health", "migration_safety", "policy_availability"
    }


def test_business_impact_validates_criticality_and_bounds():
    result = assess_business_impact({"criticality": "CRITICAL"})
    assert result["impact_score"] == 0.7
    assert result["impact_level"] == "HIGH"
    with pytest.raises(ValueError):
        assess_business_impact({"criticality": "EXTREME"})


def test_failover_is_filtered_when_policy_forbids_it():
    scenario = generate_scenario(42, 3, "policy_restriction")
    result = run_pipeline(scenario)
    assert result["decision"]["decision"] != "FAILOVER"
    assert any(item["action"] == "FAILOVER" for item in result["decision"]["rejected_actions"])


def test_failover_is_filtered_without_healthy_standby_and_replication():
    scenario = generate_scenario(42, 1, "standby_unavailable")
    scenario.policy["failover_allowed"] = True
    result = run_pipeline(scenario)
    assert result["decision"]["decision"] != "FAILOVER"
    assert any(item["reason"] in {"STANDBY_UNAVAILABLE", "REPLICATION_UNHEALTHY"} for item in result["decision"]["rejected_actions"])


def test_healthy_scenario_selects_no_action():
    scenario = generate_scenario(42, 7, "healthy")
    result = run_pipeline(scenario)
    assert result["situation"]["state"] == "NORMAL"
    assert result["decision"]["decision"] == "NO_ACTION"
    assert result["root_cause"]["candidates"] == []


def test_target_failure_is_not_misattributed_to_healthy_database():
    scenario = generate_scenario(42, 4, "target_failure")
    result = run_pipeline(scenario, 2)
    assert result["root_cause"]["top_candidate"] == scenario.target_resource
    assert result["decision"]["decision"] == "RESTART"


def test_low_impact_counterfactual_prefers_monitoring():
    scenario = generate_scenario(42, 2, "low_criticality")
    assert run_pipeline(scenario)["decision"]["decision"] == "MONITOR"


def test_multiple_cause_scenario_returns_ranked_candidates():
    scenario = generate_scenario(42, 6, "multiple_candidate_causes")
    candidates = run_pipeline(scenario)["root_cause"]["candidates"]
    assert len(candidates) >= 3
    assert candidates == sorted(candidates, key=lambda item: (-item["score"], item["resource_id"]))
    assert run_pipeline(scenario)["decision"]["decision"] == "ESCALATE"


def test_counterfactual_standby_change_changes_selected_action():
    scenario = generate_scenario(42, 0, "database_overload")
    scenario.business_context.update(
        criticality="HIGH",
        affected_users_fraction=0.9,
        transaction_importance=0.9,
        sla_severity=0.9,
    )
    scenario.recovery_context.update(
        standby_available=True,
        replication_healthy=True,
        migration_in_progress=False,
    )
    scenario.policy["failover_allowed"] = True
    original = run_pipeline(scenario)["decision"]["decision"]
    changed = deepcopy(scenario)
    changed.recovery_context["standby_available"] = False
    changed_action = run_pipeline(changed)["decision"]["decision"]
    assert original == "FAILOVER"
    assert changed_action != original


def test_policy_safety_validator_accepts_pipeline_output():
    scenario = generate_scenario(42, 3, "policy_restriction")
    result = run_pipeline(scenario)
    validate_policy_safety(scenario, result)


def test_recommendation_explains_but_preserves_structured_decision():
    scenario = generate_scenario(42, 0)
    result = run_pipeline(scenario)
    assert result["recommendation"]["selected_action"] == result["decision"]["decision"]
    assert result["recommendation"]["text"].startswith("Recommended Action:")


def test_decision_engine_rejects_impossible_failover():
    decision = choose_decision(
        {"state": "CRITICAL"},
        {"readiness_score": 1.0},
        {"impact_score": 1.0},
        {"standby_available": False, "replication_healthy": True},
        {"failover_allowed": True},
    )
    assert decision["decision"] != "FAILOVER"


def test_policy_violation_rate_counts_each_scenario_once():
    rate = policy_violation_rate(
        ["FAILOVER", "SCALE"],
        [{"failover_allowed": False, "allowed_actions": []}, {"scale_allowed": False}],
        [{"standby_available": False, "replication_healthy": False}, {}],
    )
    assert rate == 1.0


def test_oracle_never_emits_infeasible_scale_when_scaling_unavailable():
    expected = adjudicate_expected_action(
        "standby_unavailable",
        {
            "criticality": "HIGH",
            "affected_users_fraction": 0.9,
            "transaction_importance": 0.9,
            "sla_severity": 0.9,
        },
        {
            "standby_available": False,
            "replication_healthy": False,
            "migration_in_progress": False,
            "rollback_available": True,
            "scaling_available": False,
        },
        {
            "failover_allowed": True,
            "scale_allowed": True,
            "restart_allowed": True,
            "rollback_allowed": True,
        },
    )
    assert expected == "ROLLBACK"
    assert not independently_check_policy(
        expected,
        {"failover_allowed": True, "scale_allowed": True, "restart_allowed": True, "rollback_allowed": True},
        {"standby_available": False, "replication_healthy": False, "migration_in_progress": False, "rollback_available": True, "scaling_available": False},
    )


def test_all_generated_oracle_labels_satisfy_independent_policy_check():
    from simulator.scenario_generator import generate_scenarios

    for seed in (42, 1_000_045):
        for scenario in generate_scenarios(500, seed):
            assert not independently_check_policy(
                scenario.ground_truth_action,
                scenario.policy,
                scenario.recovery_context,
            ), f"Infeasible oracle label in {scenario.scenario_id}: {scenario.ground_truth_action}"


def test_validate_policy_safety_checks_migration_scaling_and_allowlist():
    scenario = generate_scenario(42, 0, "database_overload")
    scenario.recovery_context["migration_in_progress"] = True
    with pytest.raises(AssertionError):
        validate_policy_safety(scenario, {"decision": {"decision": "FAILOVER"}})

    scenario.recovery_context["migration_in_progress"] = False
    scenario.recovery_context["scaling_available"] = False
    with pytest.raises(AssertionError):
        validate_policy_safety(scenario, {"decision": {"decision": "SCALE"}})

    scenario.recovery_context["scaling_available"] = True
    scenario.policy["allowed_actions"] = ["MONITOR"]
    with pytest.raises(AssertionError):
        validate_policy_safety(scenario, {"decision": {"decision": "RESTART"}})


def test_metric_stress_score_matches_intrinsic_anomaly_score():
    from cloudguardian.telemetry import intrinsic_anomaly_score, metric_stress_score

    resource = Resource("r1", "SIMULATED", "DATABASE", 92.0, 84.0, 310.0, 4.2, 1000.0, "DEGRADED", "HIGH")
    assert metric_stress_score(
        {
            "cpu": resource.cpu,
            "memory": resource.memory,
            "latency_ms": resource.latency_ms,
            "error_rate": resource.error_rate,
        }
    ) == pytest.approx(intrinsic_anomaly_score(resource))


def test_dashboard_visuals_build_cleanly_across_families():
    from dashboard import visuals
    from simulator.scenario_generator import FAMILIES

    for idx, family in enumerate(FAMILIES):
        scenario = generate_scenario(42, idx, family)
        for depth in (0, 1, 2):
            result = run_pipeline(scenario, dependency_depth=depth)
            doc, height = visuals.build_dependency_graph_document(scenario, result, depth, show_truth=True)
            assert "<svg" in doc and height >= 240
            assert visuals.build_action_gates_html(result["decision"])
            assert visuals.build_pipeline_flow_html(result)


def test_admissibility_filter_toggle_and_custom_thresholds():
    scenario = generate_scenario(42, 1, "standby_unavailable")
    scenario.business_context.update(
        criticality="HIGH",
        affected_users_fraction=0.85,
        transaction_importance=0.85,
        sla_severity=0.85,
    )
    scenario.recovery_context.update(standby_available=False, replication_healthy=True, migration_in_progress=False)
    scenario.policy["failover_allowed"] = True
    full = run_pipeline(scenario, dependency_depth=2)
    assert full["decision"]["decision"] == "SCALE"
    unfiltered = choose_decision(
        full["situation"],
        full["readiness"],
        full["business_impact"],
        scenario.recovery_context,
        scenario.policy,
        root_cause=full["root_cause"],
        target_resource_id=scenario.target_resource,
        apply_admissibility_filter=False,
    )
    assert unfiltered["decision"] == "FAILOVER"
    assert independently_check_policy(unfiltered["decision"], scenario.policy, scenario.recovery_context)
