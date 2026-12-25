"""Shared paths, plotting setup, and runtime metadata for experiments."""

from __future__ import annotations

import json
import platform
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
TABLES = RESULTS / "tables"
FIGURES = RESULTS / "figures"
LOGS = RESULTS / "logs"
SCENARIOS = ROOT / "data" / "scenarios"
GENERATED = ROOT / "data" / "generated"


def ensure_output_dirs() -> None:
    for path in (TABLES, FIGURES, LOGS, SCENARIOS, GENERATED):
        path.mkdir(parents=True, exist_ok=True)


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def software_versions() -> dict:
    import matplotlib
    import networkx
    import numpy
    import pandas

    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "processor": platform.processor() or "NOT_REPORTED_BY_PLATFORM",
        "numpy": numpy.__version__,
        "pandas": pandas.__version__,
        "networkx": networkx.__version__,
        "matplotlib": matplotlib.__version__,
    }
