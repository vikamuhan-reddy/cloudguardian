"""RCA baseline that is intentionally restricted to target-resource telemetry."""

from cloudguardian.models import Scenario
from cloudguardian.pipeline import run_pipeline


def predict(scenario: Scenario) -> dict:
    return run_pipeline(scenario, dependency_depth=0)["root_cause"]
