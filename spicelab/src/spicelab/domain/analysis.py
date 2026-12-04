"""Simulation analysis specifications (pure domain types)."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class OperatingPoint:
    """Request a DC operating-point analysis."""


@dataclass(frozen=True)
class DcSweep:
    """Sweep an independent source (element ref, e.g. ``V1``)."""

    source: str
    start: float
    stop: float
    step: float


@dataclass(frozen=True)
class AcSweep:
    """Small-signal AC analysis."""

    variation: str = "dec"
    points: int = 10
    start_hz: float = 10.0
    stop_hz: float = 1e6


@dataclass(frozen=True)
class Transient:
    """Transient analysis."""

    step_s: float
    stop_s: float
    start_s: float = 0.0
    max_step_s: float | None = None

    def __post_init__(self) -> None:
        if self.max_step_s is not None and (not isfinite(self.max_step_s) or self.max_step_s <= 0):
            raise ValueError("Maximum timestep must be finite and positive")


@dataclass(frozen=True)
class SolverOptions:
    """Optional convergence tolerances (relative, amperes, and volts)."""

    relative_tolerance: float | None = None
    current_tolerance_a: float | None = None
    voltage_tolerance_v: float | None = None

    def __post_init__(self) -> None:
        for value in (self.relative_tolerance, self.current_tolerance_a, self.voltage_tolerance_v):
            if value is not None and (not isfinite(value) or value <= 0):
                raise ValueError("Solver tolerances must be finite and positive")
