# Reproducibility

## Commands

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
python -m experiments.run_all --seed 42 --scenario-count 500 --rq4-repetitions 30 --rq4-warmups 5
streamlit run app.py
```

Run inside the project virtual environment (for example, `.\.venv\Scripts\python.exe` on Windows) or any active Python 3.10+ interpreter.
RQ3 evaluates a separate deterministic seed, not a train/test split over learned parameters (the prototype trains no model).
RQ4 excludes 5 warm-up calls and times the end-to-end simulation pipeline, including graph reconstruction; bounded traversal-only timing uses a prebuilt graph.
RQ3 evaluation seed: 1000045; this is seed-separated but still uses the same synthetic generator, not independent external validation.

## Recorded configuration

```json
{
  "action_risk": {
    "ESCALATE": 0.1,
    "FAILOVER": 0.5,
    "MONITOR": 0.05,
    "NO_ACTION": 0.0,
    "RESTART": 0.35,
    "ROLLBACK": 0.45,
    "SCALE": 0.2
  },
  "criticality_scores": {
    "CRITICAL": 1.0,
    "HIGH": 0.75,
    "LOW": 0.25,
    "MEDIUM": 0.5
  },
  "decision_weights": {
    "impact": 0.35,
    "readiness": 0.25,
    "severity": 0.4
  },
  "default_context_depth": 2,
  "main_scenario_count": 500,
  "readiness_weights": {
    "migration_safety": 0.2,
    "policy_availability": 0.2,
    "replication_health": 0.25,
    "standby_health": 0.35
  },
  "seed": 42,
  "situation_thresholds": {
    "cpu": {
      "critical": 95.0,
      "degraded": 85.0,
      "warning": 70.0
    },
    "error_rate": {
      "critical": 10.0,
      "degraded": 5.0,
      "warning": 1.0
    },
    "latency_ms": {
      "critical": 1000.0,
      "degraded": 500.0,
      "warning": 200.0
    },
    "memory": {
      "critical": 96.0,
      "degraded": 88.0,
      "warning": 75.0
    }
  }
}
```

## Software/runtime

```json
{
  "matplotlib": "3.11.2",
  "networkx": "3.7",
  "numpy": "2.5.3",
  "pandas": "3.0.6",
  "platform": "Windows-11-10.0.26300-SP0",
  "processor": "Intel64 Family 6 Model 186 Stepping 2, GenuineIntel",
  "python": "3.14.5"
}
```

Test result recorded during this run: 31 passed in 3.04s.
Each experiment uses seed 42 by default; APIs accept another seed and scenario count.
Timing values are local simulation measurements and should not be interpreted as production performance.