"""Incident mutations applied to generated resource environments."""

from __future__ import annotations

from dataclasses import replace

from cloudguardian.models import Resource


def set_resource_state(
    resources: dict[str, Resource],
    resource_id: str,
    *,
    cpu: float,
    memory: float,
    latency_ms: float,
    error_rate: float,
    status: str,
) -> None:
    if resource_id not in resources:
        raise ValueError(f"resource not found: {resource_id}")
    current = resources[resource_id]
    resources[resource_id] = replace(
        current,
        cpu=cpu,
        memory=memory,
        latency_ms=latency_ms,
        error_rate=error_rate,
        status=status,
    )
