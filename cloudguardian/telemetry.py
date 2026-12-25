"""Telemetry helpers and threshold classification."""

from __future__ import annotations

from config import SITUATION_THRESHOLDS
from cloudguardian.models import Resource

SEVERITY_ORDER = {"NORMAL": 0, "WARNING": 1, "DEGRADED": 2, "CRITICAL": 3}


def classify_value(metric: str, value: float) -> str:
    if metric not in SITUATION_THRESHOLDS:
        raise ValueError(f"unknown metric: {metric}")
    thresholds = SITUATION_THRESHOLDS[metric]
    if value >= thresholds["critical"]:
        return "CRITICAL"
    if value >= thresholds["degraded"]:
        return "DEGRADED"
    if value >= thresholds["warning"]:
        return "WARNING"
    return "NORMAL"


def metric_stress_score(metrics: dict[str, float]) -> float:
    """Shared normalized intrinsic stress indicator used by telemetry and g3 RCA."""
    cpu_score = min(float(metrics["cpu"]) / 100.0, 1.0)
    memory_score = min(float(metrics["memory"]) / 100.0, 1.0)
    latency_score = min(float(metrics["latency_ms"]) / 1000.0, 1.0)
    error_score = min(float(metrics["error_rate"]) / 10.0, 1.0)
    # Utilization receives more weight so downstream symptoms do not dominate RCA.
    return 0.45 * cpu_score + 0.30 * memory_score + 0.15 * latency_score + 0.10 * error_score


def intrinsic_anomaly_score(resource: Resource) -> float:
    """Estimate intrinsic resource stress; request latency is treated as a symptom."""
    return metric_stress_score(
        {
            "cpu": resource.cpu,
            "memory": resource.memory,
            "latency_ms": resource.latency_ms,
            "error_rate": resource.error_rate,
        }
    )
