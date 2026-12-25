"""g1: deterministic evidence extraction from normalized resource state."""

from __future__ import annotations

from typing import Any

from cloudguardian.models import Resource
from cloudguardian.telemetry import classify_value


def extract_evidence(
    target: Resource,
    resources: dict[str, Resource],
    neighborhood_ids: list[str],
    recovery_context: dict[str, Any],
    distances: dict[str, int] | None = None,
    relationships: dict[tuple[str, str], str] | None = None,
) -> dict[str, Any]:
    distances = distances or {resource_id: 0 for resource_id in neighborhood_ids}
    relationships = relationships or {}

    def observe(resource_id: str) -> dict[str, Any]:
        resource = resources[resource_id]
        metrics = {
            metric: getattr(resource, metric)
            for metric in ("cpu", "memory", "latency_ms", "error_rate", "request_rate")
        }
        metric_states = {
            metric: classify_value(metric, metrics[metric])
            for metric in ("cpu", "memory", "latency_ms", "error_rate")
        }
        status_order = {"NORMAL": 0, "WARNING": 1, "DEGRADED": 2, "CRITICAL": 3}
        metric_state = max(metric_states.values(), key=status_order.__getitem__)
        declared_status = resource.status
        state = max(
            (metric_state, declared_status),
            key=lambda value: status_order.get(value, 0),
        )
        return {
            "resource_id": resource_id,
            "resource_type": resource.resource_type,
            "metrics": metrics,
            "metric_states": metric_states,
            "declared_status": declared_status,
            "state": state,
            "criticality": resource.criticality,
            "distance": distances.get(resource_id, 0),
            "relationships": [
                {
                    "source": source,
                    "target": destination,
                    "type": relation,
                }
                for (source, destination), relation in relationships.items()
                if source == resource_id or destination == resource_id
            ],
        }

    observations = [observe(resource_id) for resource_id in neighborhood_ids]
    target_observation = next(
        observation for observation in observations
        if observation["resource_id"] == target.resource_id
    )
    abnormal_dependencies = [
        observation["resource_id"]
        for observation in observations
        if observation["resource_id"] != target.resource_id
        and observation["state"] != "NORMAL"
    ]
    return {
        "target_id": target.resource_id,
        "target": target_observation,
        "observations": observations,
        "target_status": target_observation["state"],
        "metric_states": target_observation["metric_states"],
        "latency_abnormal": target_observation["metric_states"]["latency_ms"] != "NORMAL",
        "error_rate_abnormal": target_observation["metric_states"]["error_rate"] != "NORMAL",
        "cpu_abnormal": target_observation["metric_states"]["cpu"] != "NORMAL",
        "memory_abnormal": target_observation["metric_states"]["memory"] != "NORMAL",
        "dependency_degraded": bool(abnormal_dependencies),
        "abnormal_dependencies": abnormal_dependencies,
        "standby_available": bool(recovery_context.get("standby_available", False)),
        "replication_healthy": bool(recovery_context.get("replication_healthy", False)),
        "logs": list(target.logs),
        "events": list(target.events),
    }
