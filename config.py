"""Central configuration for CloudGuardian's deterministic prototype."""

from dataclasses import dataclass, asdict


SEED = 42
MAIN_SCENARIO_COUNT = 500
DEFAULT_CONTEXT_DEPTH = 2

SITUATION_THRESHOLDS = {
    "cpu": {"warning": 70.0, "degraded": 85.0, "critical": 95.0},
    "memory": {"warning": 75.0, "degraded": 88.0, "critical": 96.0},
    "latency_ms": {"warning": 200.0, "degraded": 500.0, "critical": 1000.0},
    "error_rate": {"warning": 1.0, "degraded": 5.0, "critical": 10.0},
}

CRITICALITY_SCORES = {
    "LOW": 0.25,
    "MEDIUM": 0.50,
    "HIGH": 0.75,
    "CRITICAL": 1.00,
}

READINESS_WEIGHTS = {
    "standby_health": 0.35,
    "replication_health": 0.25,
    "migration_safety": 0.20,
    "policy_availability": 0.20,
}

ACTION_RISK = {
    "NO_ACTION": 0.00,
    "MONITOR": 0.05,
    "SCALE": 0.20,
    "RESTART": 0.35,
    "FAILOVER": 0.50,
    "ROLLBACK": 0.45,
    "ESCALATE": 0.10,
}

RESOURCE_TYPES = (
    "API_GATEWAY",
    "LOAD_BALANCER",
    "WEB_SERVER",
    "APPLICATION_SERVER",
    "DATABASE",
    "CACHE",
    "QUEUE",
)


@dataclass(frozen=True)
class DecisionWeights:
    """Weights used to rank eligible interventions."""

    severity: float = 0.40
    impact: float = 0.35
    readiness: float = 0.25


DECISION_WEIGHTS = DecisionWeights()


def reproducibility_config(
    seed: int = SEED,
    scenario_count: int = MAIN_SCENARIO_COUNT,
    dependency_depth: int = DEFAULT_CONTEXT_DEPTH,
) -> dict:
    return {
        "seed": seed,
        "main_scenario_count": scenario_count,
        "default_context_depth": dependency_depth,
        "situation_thresholds": SITUATION_THRESHOLDS,
        "criticality_scores": CRITICALITY_SCORES,
        "readiness_weights": READINESS_WEIGHTS,
        "decision_weights": asdict(DECISION_WEIGHTS),
        "action_risk": ACTION_RISK,
    }
