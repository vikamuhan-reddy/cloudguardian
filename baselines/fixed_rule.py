"""Intentionally simplistic fixed-rule baseline, ignoring contextual safety."""

from cloudguardian.models import Scenario


def predict(scenario: Scenario) -> str:
    for resource in scenario.resources.values():
        if resource.resource_type == "DATABASE" and resource.cpu > 90:
            return "FAILOVER"
    return "MONITOR"
