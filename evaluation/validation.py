"""Reusable invariants for policy safety and known scenario behavior."""

from __future__ import annotations

from cloudguardian.models import Scenario
from cloudguardian.pipeline import run_pipeline
from evaluation.oracle import independently_check_policy


def validate_policy_safety(scenario: Scenario, result: dict) -> None:
    """Assert that the selected action satisfies all independent policy/recovery constraints."""
    action = result["decision"]["decision"]
    if independently_check_policy(action, scenario.policy, scenario.recovery_context):
        raise AssertionError(
            f"Action {action} violates policy or recovery prerequisites for {scenario.scenario_id}"
        )


def validate_scenario(scenario: Scenario) -> dict:
    result = run_pipeline(scenario)
    validate_policy_safety(scenario, result)
    if scenario.ground_truth_root_cause is None and result["situation"]["state"] == "NORMAL":
        if result["decision"]["decision"] not in {"NO_ACTION", "MONITOR"}:
            raise AssertionError("healthy scenario received an intervention")
    return result
