"""Seeded synthetic scenarios with varied topologies, faults, and context."""

from __future__ import annotations

import random
from dataclasses import asdict
from typing import Any

from cloudguardian.models import Resource, Scenario
from evaluation.oracle import adjudicate_expected_action
from simulator.resource_generator import make_resource

FAMILIES = (
    "database_overload",
    "standby_unavailable",
    "low_criticality",
    "policy_restriction",
    "target_failure",
    "dependency_failure",
    "multiple_candidate_causes",
    "healthy",
)

RESOURCE_TYPES = (
    "DATABASE",
    "CACHE",
    "APPLICATION_SERVER",
    "QUEUE",
    "WEB_SERVER",
    "LOAD_BALANCER",
    "API_GATEWAY",
)
PROVIDERS = ("SIMULATED_A", "SIMULATED_B", "SIMULATED_C")
CRITICALITIES = ("LOW", "MEDIUM", "HIGH", "CRITICAL")


def _normal_resource(rng: random.Random, resource_id: str, resource_type: str) -> Resource:
    cpu_latent = rng.uniform(20.0, 58.0)
    memory_latent = rng.uniform(25.0, 62.0)
    latency_latent = rng.uniform(35.0, 150.0)
    error_latent = rng.uniform(0.02, 0.55)
    return make_resource(
        resource_id,
        resource_type,
        provider=rng.choice(PROVIDERS),
        cpu=min(100.0, max(0.0, rng.gauss(cpu_latent, 3.0))),
        memory=min(100.0, max(0.0, rng.gauss(memory_latent, 3.5))),
        latency_ms=max(0.0, rng.gauss(latency_latent, 12.0)),
        error_rate=max(0.0, rng.gauss(error_latent, 0.08)),
        request_rate=max(0.0, rng.gauss(rng.uniform(300.0, 4500.0), 100.0)),
        status="NORMAL",
        criticality=rng.choice(CRITICALITIES),
    )


def _set_incident(resource: Resource, rng: random.Random, *, exact: bool = False) -> Resource:
    cpu = rng.gauss(rng.uniform(92.0, 97.0), 1.5) if not exact else 95.0
    memory = rng.gauss(rng.uniform(83.0, 91.0), 2.0) if not exact else 88.0
    latency = rng.gauss(rng.uniform(240.0, 420.0), 20.0) if not exact else 300.0
    error = rng.gauss(rng.uniform(2.5, 6.0), 0.5) if not exact else 4.0
    cpu = min(100.0, max(0.0, cpu))
    memory = min(100.0, max(0.0, memory))
    latency = max(0.0, latency)
    error = max(0.0, error)
    status = "CRITICAL" if cpu >= 95.0 else "DEGRADED"
    return make_resource(
        resource.resource_id,
        resource.resource_type,
        provider=resource.provider,
        cpu=cpu,
        memory=memory,
        latency_ms=latency,
        error_rate=error,
        request_rate=resource.request_rate,
        status=status,
        criticality=resource.criticality,
    )


def _set_target_symptoms(target: Resource, rng: random.Random) -> Resource:
    return make_resource(
        target.resource_id,
        target.resource_type,
        provider=target.provider,
        cpu=min(100.0, max(0.0, rng.gauss(rng.uniform(42.0, 70.0), 3.0))),
        memory=min(100.0, max(0.0, rng.gauss(rng.uniform(45.0, 72.0), 3.0))),
        latency_ms=max(0.0, rng.gauss(rng.uniform(570.0, 900.0), 45.0)),
        error_rate=max(0.0, rng.gauss(rng.uniform(5.5, 8.2), 0.45)),
        request_rate=target.request_rate,
        status="NORMAL",
        criticality=target.criticality,
    )


def _build_topology(
    rng: random.Random, family: str
) -> tuple[dict[str, Resource], list[tuple[str, str, str]], str, int, str]:
    node_count = rng.randint(6, 14)
    shape = rng.choice(("chain", "branching", "fanout"))
    resources = {
        "target-000": _normal_resource(rng, "target-000", "API_GATEWAY")
    }
    edges: list[tuple[str, str, str]] = []

    if family == "multiple_candidate_causes":
        cause_depth = 1
    elif family == "target_failure":
        cause_depth = 0
    else:
        cause_depth = rng.randint(1, min(4, node_count - 2))
        if shape == "fanout":
            cause_depth = 1

    if cause_depth:
        previous = "target-000"
        for index in range(1, cause_depth + 1):
            resource_id = f"resource-{index:03d}"
            resource_type = rng.choice(RESOURCE_TYPES)
            resources[resource_id] = _normal_resource(rng, resource_id, resource_type)
            edges.append((previous, resource_id, "DEPENDS_ON"))
            previous = resource_id

    next_index = cause_depth + 1
    while len(resources) < node_count:
        resource_id = f"resource-{next_index:03d}"
        resource_type = rng.choice(RESOURCE_TYPES)
        resources[resource_id] = _normal_resource(rng, resource_id, resource_type)
        if shape == "chain":
            parent = max(
                (key for key in resources if key != resource_id),
                key=lambda key: int(key.split("-")[-1]),
                default="target-000",
            )
        elif shape == "fanout":
            parent = "target-000" if rng.random() < 0.7 else rng.choice(list(resources.keys())[:-1])
        else:
            parent = rng.choice(list(resources.keys())[:-1])
        edges.append((parent, resource_id, rng.choice(("DEPENDS_ON", "READS_FROM", "USES", "WRITES_TO"))))
        next_index += 1

    # Multiple-cause cases use same-depth siblings with identical stress so the
    # independent scenario rubric has an observable ambiguity to escalate.
    if family == "multiple_candidate_causes":
        primary_id = "resource-001"
        secondary_id = "resource-002"
        resources[secondary_id] = resources[primary_id].__class__(
            **{**resources[primary_id].to_dict(), "resource_id": secondary_id}
        )
        edges.append(("target-000", secondary_id, "DEPENDS_ON"))
        rng_for_faults = random.Random(19)
        resources[primary_id] = _set_incident(resources[primary_id], rng_for_faults, exact=True)
        resources[secondary_id] = _set_incident(resources[secondary_id], rng_for_faults, exact=True)
        cause_id = primary_id
        cause_depth = 1
    elif family == "target_failure":
        cause_id = "target-000"
    elif family == "healthy":
        cause_id = ""
    else:
        cause_id = f"resource-{cause_depth:03d}"

    return resources, edges, cause_id, cause_depth, shape


def generate_scenario(seed: int, index: int, family: str | None = None) -> Scenario:
    if index < 0:
        raise ValueError("scenario index cannot be negative")
    rng = random.Random(seed * 1_000_003 + index)
    selected_family = family or FAMILIES[index % len(FAMILIES)]
    if selected_family not in FAMILIES:
        raise ValueError(f"unsupported scenario family: {selected_family}")

    resources, dependencies, cause_id, cause_depth, topology_id = _build_topology(
        rng, selected_family
    )
    target_id = "target-000"

    # Latent normal/fault ranges are perturbed by seeded Gaussian measurement
    # noise in the resource constructors above.
    if selected_family in {"target_failure"}:
        resources[target_id] = _set_incident(resources[target_id], rng)
    elif selected_family != "healthy":
        resources[target_id] = _set_target_symptoms(resources[target_id], rng)
        if selected_family != "multiple_candidate_causes":
            resources[cause_id] = _set_incident(resources[cause_id], rng)

    criticality = rng.choice(CRITICALITIES)
    business = {
        "criticality": criticality,
        "affected_users_fraction": rng.uniform(0.05, 1.0),
        "transaction_importance": rng.uniform(0.05, 1.0),
        "sla_severity": rng.uniform(0.05, 1.0),
    }
    if selected_family == "low_criticality":
        business.update(
            criticality="LOW",
            affected_users_fraction=rng.uniform(0.05, 0.30),
            transaction_importance=rng.uniform(0.05, 0.30),
            sla_severity=rng.uniform(0.05, 0.30),
        )

    recovery = {
        "standby_available": rng.random() < 0.78,
        "replication_healthy": rng.random() < 0.82,
        "migration_in_progress": rng.random() < 0.08,
        "rollback_available": rng.random() < 0.75,
        "scaling_available": rng.random() < 0.85,
    }
    policy = {
        "failover_allowed": rng.random() < 0.82,
        "scale_allowed": rng.random() < 0.92,
        "restart_allowed": rng.random() < 0.92,
        "rollback_allowed": rng.random() < 0.82,
        "allowed_actions": None,
    }
    if selected_family == "standby_unavailable":
        recovery["standby_available"] = False
        recovery["replication_healthy"] = False
    elif selected_family == "policy_restriction":
        policy["failover_allowed"] = False

    ground_truth_root_cause = cause_id or None
    ground_truth_action = adjudicate_expected_action(
        selected_family, business, recovery, policy
    )
    return Scenario(
        scenario_id=f"scenario-{seed}-{index:06d}",
        seed=seed,
        target_resource=target_id,
        resources=resources,
        dependencies=dependencies,
        business_context=business,
        recovery_context=recovery,
        policy=policy,
        ground_truth_root_cause=ground_truth_root_cause,
        ground_truth_action=ground_truth_action,
        family=selected_family,
        cause_depth=cause_depth,
        topology_id=topology_id,
    )


def generate_scenarios(count: int = 500, seed: int = 42) -> list[Scenario]:
    if count < 1:
        raise ValueError("scenario count must be positive")
    return [generate_scenario(seed, index) for index in range(count)]


def scenario_to_dict(scenario: Scenario) -> dict[str, Any]:
    return {
        "scenario_id": scenario.scenario_id,
        "seed": scenario.seed,
        "target_resource": scenario.target_resource,
        "resource_states": {key: asdict(value) for key, value in scenario.resources.items()},
        "dependency_graph": [
            {"source": source, "target": target, "relationship": relation}
            for source, target, relation in scenario.dependencies
        ],
        "business_context": scenario.business_context,
        "recovery_context": scenario.recovery_context,
        "policy": scenario.policy,
        "ground_truth_root_cause": scenario.ground_truth_root_cause,
        "ground_truth_action": scenario.ground_truth_action,
        "family": scenario.family,
        "cause_depth": scenario.cause_depth,
        "topology_id": scenario.topology_id,
    }


def scenario_from_dict(data: dict[str, Any]) -> Scenario:
    resources = {key: Resource(**value) for key, value in data["resource_states"].items()}
    edges = [
        (edge["source"], edge["target"], edge["relationship"])
        for edge in data["dependency_graph"]
    ]
    return Scenario(
        scenario_id=data["scenario_id"],
        seed=data["seed"],
        target_resource=data["target_resource"],
        resources=resources,
        dependencies=edges,
        business_context=data["business_context"],
        recovery_context=data["recovery_context"],
        policy=data["policy"],
        ground_truth_root_cause=data["ground_truth_root_cause"],
        ground_truth_action=data["ground_truth_action"],
        family=data["family"],
        cause_depth=data.get("cause_depth", 0),
        topology_id=data.get("topology_id", "unspecified"),
    )
