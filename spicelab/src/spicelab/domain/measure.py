"""Waveform measurements on :class:`~spicelab.domain.results.SimulationResult`."""

from __future__ import annotations

import numpy as np
from scipy import signal as sig

from spicelab.domain.analysis import AcSweep
from spicelab.domain.results import SimulationResult


def _x_column(result: SimulationResult) -> str:
    for candidate in ("time", "frequency", "sweep", "x"):
        if candidate in result.data.columns:
            return candidate
    return result.data.columns[0]


def crossing(result: SimulationResult, node: str, *, level: float) -> float:
    """Return the independent variable where *node* crosses *level* (rising)."""
    series = result[node].to_numpy(dtype=float)
    x = result.data[_x_column(result)].to_numpy(dtype=float)
    if len(series) < 2:
        raise ValueError("Not enough points for crossing")
    for i in range(1, len(series)):
        if series[i - 1] < level <= series[i]:
            dx = x[i] - x[i - 1]
            dy = series[i] - series[i - 1]
            if dy == 0:
                return float(x[i])
            return float(x[i - 1] + (level - series[i - 1]) * dx / dy)
    raise ValueError(f"No rising crossing of {level} on {node}")


def rise_time(result: SimulationResult, node: str, *, low: float, high: float) -> float:
    t_low = crossing(result, node, level=low)
    t_high = crossing(result, node, level=high)
    return float(t_high - t_low)


def time_constant(
    result: SimulationResult, node: str, *, final: float, threshold_frac: float = 0.632
) -> float:
    target = final * threshold_frac
    return crossing(result, node, level=target)


def period(result: SimulationResult, node: str, *, level: float) -> float:
    series = result[node].to_numpy(dtype=float)
    x = result.data[_x_column(result)].to_numpy(dtype=float)
    peaks, _ = sig.find_peaks(series, height=level * 0.9)
    if len(peaks) < 2:
        raise ValueError("Could not find two peaks for period")
    return float(x[peaks[1]] - x[peaks[0]])


def duty_cycle(result: SimulationResult, node: str, *, high: float, low: float) -> float:
    series = result[node].to_numpy(dtype=float)
    x = result.data[_x_column(result)].to_numpy(dtype=float)
    mid = (high + low) / 2
    above = series > mid
    if len(x) < 2:
        raise ValueError("Not enough points")
    total = x[-1] - x[0]
    high_time = 0.0
    for i in range(1, len(x)):
        if above[i - 1]:
            high_time += x[i] - x[i - 1]
    return float(high_time / total) if total else 0.0


def frequency(result: SimulationResult, node: str, *, level: float) -> float:
    return 1.0 / period(result, node, level=level)


def db_cutoff_3(result: SimulationResult, node: str) -> float:
    """-3 dB cutoff from an AC sweep (magnitude vs frequency)."""
    if not isinstance(result.metadata.get("analysis"), AcSweep):
        raise ValueError("db_cutoff_3 requires AcSweep metadata")
    mag = np.abs(result[node].to_numpy(dtype=complex))
    freq = result.data[_x_column(result)].to_numpy(dtype=float)
    if len(mag) == 0:
        raise ValueError("Empty AC result")
    target = mag[0] / np.sqrt(2)
    for i in range(1, len(mag)):
        if mag[i] <= target:
            return float(freq[i])
    raise ValueError("No -3 dB point found")
