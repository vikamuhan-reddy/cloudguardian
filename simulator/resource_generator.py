"""Creation of vendor-neutral simulated cloud resources."""

from __future__ import annotations

from cloudguardian.models import Resource


def make_resource(
    resource_id: str,
    resource_type: str,
    *,
    cpu: float = 35.0,
    memory: float = 45.0,
    latency_ms: float = 80.0,
    error_rate: float = 0.1,
    request_rate: float = 500.0,
    status: str = "NORMAL",
    criticality: str = "HIGH",
    provider: str = "SIMULATED",
) -> Resource:
    resource = Resource(
        resource_id=resource_id,
        provider=provider,
        resource_type=resource_type,
        cpu=cpu,
        memory=memory,
        latency_ms=latency_ms,
        error_rate=error_rate,
        request_rate=request_rate,
        status=status,
        criticality=criticality,
    )
    resource.validate()
    return resource
