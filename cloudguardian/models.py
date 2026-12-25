"""Typed, vendor-neutral data models used across the prototype."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Resource:
    resource_id: str
    provider: str
    resource_type: str
    cpu: float
    memory: float
    latency_ms: float
    error_rate: float
    request_rate: float
    status: str
    criticality: str
    logs: list[str] = field(default_factory=list)
    events: list[str] = field(default_factory=list)

    def validate(self) -> None:
        if not self.resource_id.strip():
            raise ValueError("resource_id must not be empty")
        if not 0 <= self.cpu <= 100 or not 0 <= self.memory <= 100:
            raise ValueError("cpu and memory must be between 0 and 100")
        if self.latency_ms < 0 or self.error_rate < 0 or self.request_rate < 0:
            raise ValueError("latency, error rate, and request rate cannot be negative")
        if self.criticality not in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}:
            raise ValueError(f"unsupported criticality: {self.criticality}")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Scenario:
    scenario_id: str
    seed: int
    target_resource: str
    resources: dict[str, Resource]
    dependencies: list[tuple[str, str, str]]
    business_context: dict[str, Any]
    recovery_context: dict[str, Any]
    policy: dict[str, Any]
    ground_truth_root_cause: str | None
    ground_truth_action: str
    family: str
    cause_depth: int = 0
    topology_id: str = "unspecified"


def resource_from_dict(data: dict[str, Any]) -> Resource:
    return Resource(**data)
