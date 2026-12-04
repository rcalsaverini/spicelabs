"""Structured simulation and planning outputs."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


class SimulationError(RuntimeError):
    """A solver failed to produce a complete result."""

    def __init__(
        self,
        message: str,
        diagnostics: tuple[str, ...] = (),
        *,
        converged: bool | None = False,
        metadata: dict | None = None,
    ) -> None:
        super().__init__(message)
        self.diagnostics = diagnostics
        self.converged = converged
        self.metadata = metadata if metadata is not None else {}


@dataclass
class SimulationResult:
    """Tabular waveforms plus metadata."""

    data: pd.DataFrame
    analysis: str
    metadata: dict = field(default_factory=dict)

    def __getitem__(self, signal: str) -> pd.Series:
        key = _resolve_column(self.data, signal)
        return self.data[key]

    def differential_voltage(self, positive: str, negative: str) -> pd.Series:
        """Return V(positive) − V(negative), with node "0" denoting ground."""

        def voltage(node: str) -> pd.Series:
            if node == "0":
                return pd.Series(0.0, index=self.data.index)
            key = _resolve_column(self.data, node)
            if key == self.metadata.get("axis") or self.metadata.get("units", {}).get(key) != "V":
                raise ValueError(f"Signal {node!r} is not a node voltage")
            return self.data[key]

        return voltage(positive) - voltage(negative)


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
