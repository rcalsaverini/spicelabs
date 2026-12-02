"""Structured simulation and planning outputs."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class SimulationResult:
    """Tabular waveforms plus metadata."""

    data: pd.DataFrame
    analysis: str
    metadata: dict = field(default_factory=dict)

    def __getitem__(self, signal: str) -> pd.Series:
        key = _resolve_column(self.data, signal)
        return self.data[key]


@dataclass
class BreadboardPlan:
    """Artifacts from breadboard auto-layout."""

    schematic_name: str
    svg: str = ""
    ascii_map: str = ""
    build_steps: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    layout_json: dict = field(default_factory=dict)


def _resolve_column(frame: pd.DataFrame, signal: str) -> str:
    lower = {c.lower(): c for c in frame.columns}
    key = signal.lower()
    if key in lower:
        return lower[key]
    if signal in frame.columns:
        return signal
    raise KeyError(f"Signal {signal!r} not in {list(frame.columns)}")
