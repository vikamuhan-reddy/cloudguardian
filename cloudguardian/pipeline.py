"""End-to-end g1-g7 CloudGuardian reasoning pipeline."""

from __future__ import annotations

from time import perf_counter

import networkx as nx

from cloudguardian.business_impact import assess_business_impact
from cloudguardian.decision import choose_decision
from cloudguardian.dependency import bounded_neighborhood, graph_for_scenario
from cloudguardian.evidence import extract_evidence
from cloudguardian.models import Scenario
from cloudguardian.readiness import evaluate_readiness
from cloudguardian.recommendation import generate_recommendation
from cloudguardian.root_cause import infer_root_causes
from cloudguardian.situation import assess_situation


def run_pipeline(scenario: Scenario, dependency_depth: int = 2) -> dict:
    started = perf_counter()
    if scenario.target_resource not in scenario.resources:
        raise ValueError(f"target not found: {scenario.target_resource}")
    graph = graph_for_scenario(scenario)
    context_ids = bounded_neighborhood(graph, scenario.target_resource, dependency_depth)
    distances = dict(
        nx.single_source_shortest_path_length(
            graph, scenario.target_resource, cutoff=dependency_depth
        )
    )
    relationships = {
        (source, destination): attributes.get("relationship", "DEPENDS_ON")
        for source, destination, attributes in graph.edges(data=True)
    }
    target = scenario.resources[scenario.target_resource]
    evidence = extract_evidence(
        target,
        scenario.resources,
        context_ids,
        scenario.recovery_context,
        distances=distances,
        relationships=relationships,
    )
    situation = assess_situation(evidence)
    root_cause = infer_root_causes(evidence)
    readiness = evaluate_readiness(scenario.recovery_context, scenario.policy)
    impact = assess_business_impact(scenario.business_context)
    decision = choose_decision(
        situation,
        readiness,
        impact,
        scenario.recovery_context,
        scenario.policy,
        root_cause=root_cause,
        target_resource_id=scenario.target_resource,
    )
    recommendation = generate_recommendation(decision, root_cause, situation, readiness, impact)
    return {
        "scenario_id": scenario.scenario_id,
        "target": scenario.target_resource,
        "dependency_depth": dependency_depth,
        "evidence": evidence,
        "situation": situation,
        "root_cause": root_cause,
        "readiness": readiness,
        "business_impact": impact,
        "decision": decision,
        "recommendation": recommendation,
        "number_of_resources_examined": root_cause["number_of_resources_examined"],
        "latency_ms": (perf_counter() - started) * 1000.0,
    }
