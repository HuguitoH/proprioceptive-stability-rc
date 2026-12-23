"""The numbers of the study, one JSON file per analysis in results/.

The calculation scripts write them and everything else reads them: the figures,
the poster and the thesis. A number is therefore computed once and never copied
by hand. The files are small and committed, so every result can be traced to
the commit that produced it.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

RESULTS_DIR = Path("results")


def _clean(value):
    if isinstance(value, float) and math.isinf(value):
        return "inf"
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    return value


def write(topic: str, data: dict, directory: Path = RESULTS_DIR) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{topic}.json"
    path.write_text(json.dumps(_clean(data), indent=2) + "\n")
    return path


def read(topic: str, directory: Path = RESULTS_DIR) -> dict:
    return json.loads((directory / f"{topic}.json").read_text())


def budget_dict(budget) -> dict:
    """An uncertainty Budget as plain data."""
    return {
        "components": [{"name": c.name, "kind": c.kind, "u": c.u, "dof": c.dof} for c in budget.components],
        "u_c": budget.u_c, "dof_eff": budget.dof_eff, "k": budget.k, "U": budget.U,
    }
