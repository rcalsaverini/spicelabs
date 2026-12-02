"""Simulation analysis specifications (pure domain types)."""

from __future__ import annotations

from dataclasses import dataclass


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
