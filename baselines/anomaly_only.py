"""Anomaly-only baseline: report an alert without choosing a remediation."""

from cloudguardian.models import Scenario
from cloudguardian.pipeline import run_pipeline


def predict(scenario: Scenario) -> str:
    situation = run_pipeline(scenario, dependency_depth=0)["situation"]["state"]
    return "ALERT" if situation != "NORMAL" else "NO_ALERT"
