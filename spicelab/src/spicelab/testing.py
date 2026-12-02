"""Pytest helpers for regression baselines."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def assert_matches_baseline(
    metrics: dict[str, float],
    baseline_path: Path,
    *,
    rel_tol: float = 0.02,
) -> None:
    if not baseline_path.is_file():
        baseline_path.parent.mkdir(parents=True, exist_ok=True)
        baseline_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
        return
    stored = json.loads(baseline_path.read_text(encoding="utf-8"))
    for key, expected in stored.items():
        if key not in metrics:
            raise AssertionError(f"Missing metric {key}")
        got = metrics[key]
        if expected == 0:
            if abs(got) > rel_tol:
                raise AssertionError(f"{key}: expected ~0 got {got}")
        else:
            err = abs(got - expected) / abs(expected)
            if err > rel_tol:
                raise AssertionError(f"{key}: expected {expected} got {got} (rel {err:.3f})")


def update_baseline(metrics: dict[str, Any], baseline_path: Path) -> None:
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
