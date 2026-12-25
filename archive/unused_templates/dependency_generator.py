"""Dependency graph templates for incident scenarios."""

from __future__ import annotations

from cloudguardian.models import Resource


def standard_service_topology() -> tuple[dict[str, Resource], list[tuple[str, str, str]]]:
    from simulator.resource_generator import make_resource

    resources = {
        "api-03": make_resource("api-03", "API_GATEWAY", cpu=58, memory=61, latency_ms=940, error_rate=6.2),
        "orders-service": make_resource("orders-service", "APPLICATION_SERVER", cpu=62, memory=67, latency_ms=310, error_rate=1.8),
        "orders-db-primary": make_resource("orders-db-primary", "DATABASE", cpu=96, memory=82, latency_ms=210, error_rate=0.8),
        "redis-01": make_resource("redis-01", "CACHE", cpu=35, memory=48, latency_ms=35, error_rate=0.1),
        "lb-01": make_resource("lb-01", "LOAD_BALANCER", cpu=30, memory=35, latency_ms=45, error_rate=0.1),
        "orders-queue": make_resource("orders-queue", "QUEUE", cpu=42, memory=55, latency_ms=90, error_rate=0.2),
    }
    dependencies = [
        ("lb-01", "api-03", "DEPENDS_ON"),
        ("api-03", "orders-service", "DEPENDS_ON"),
        ("orders-service", "orders-db-primary", "READS_FROM"),
        ("orders-service", "redis-01", "USES"),
        ("orders-service", "orders-queue", "WRITES_TO"),
    ]
    return resources, dependencies
