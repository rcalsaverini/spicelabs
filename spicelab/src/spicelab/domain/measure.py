"""Electrical measurements on physical coordinates in a SimulationResult."""

from __future__ import annotations

from operator import index
from typing import Literal

import numpy as np
import pandas as pd
from scipy.integrate import trapezoid

from spicelab.domain.results import SimulationResult

Window = tuple[float, float]
Direction = Literal["rising", "falling"]


def _values(series: pd.Series, *, complex_ok: bool = False) -> np.ndarray:
    values = series.to_numpy()
    if np.iscomplexobj(values) and not complex_ok:
        raise ValueError(f"{series.name!r} must be real")
    values = np.asarray(values, dtype=complex if complex_ok else float)
    if not values.size or not np.isfinite(values).all():
        raise ValueError(f"{series.name!r} must have finite samples")
    return values


def _axis_name(result: SimulationResult) -> str | None:
    expected = {"transient": "time", "dc": "sweep", "ac": "frequency"}.get(result.analysis)
    name = result.metadata.get("axis", expected)
    if "axis" not in result.metadata and name not in result.data and "x" in result.data:
        name = "x"  # Explicit legacy coordinate, never a row index or arbitrary first column.
    return name


def _axis(result: SimulationResult, *, kind: str | None = None) -> tuple[str, np.ndarray]:
    if kind is not None and result.analysis != kind:
        raise ValueError(f"Measurement requires {kind} analysis")
    name = _axis_name(result)
    if name is None or name not in result.data:
        raise ValueError("Measurement requires a physical coordinate")
    x = _values(result.data[name])
    dx = np.diff(x)
    if not (np.all(dx > 0) or (result.analysis == "dc" and np.all(dx < 0))):
        raise ValueError("Measurement coordinate must be strictly monotonic without duplicates")
    expected_unit = {"transient": "s", "ac": "Hz"}.get(result.analysis)
    unit = result.metadata.get("units", {}).get(name)
    if expected_unit is not None and unit not in (None, expected_unit):
        raise ValueError(f"Expected {expected_unit} for coordinate {name!r}")
    if result.analysis == "ac" and np.any(x <= 0):
        raise ValueError("AC frequencies must be positive")
    return name, x


def _signal(result: SimulationResult, node: str, axis: str, *, ac: bool = False) -> np.ndarray:
    series = result[node]
    if series.name == axis:
        raise ValueError(f"{node!r} is a coordinate, not a signal")
    return _values(series, complex_ok=ac)


def _bounds(x: np.ndarray, window: Window | None) -> Window:
    lower, upper = sorted((x[0], x[-1]))
    start, stop = (lower, upper) if window is None else window
    if not lower <= start < stop <= upper:
        raise ValueError("Measurement window must have positive span within the captured axis")
    return start, stop


def _clip(x: np.ndarray, window: Window | None, *signals: np.ndarray):
    start, stop = _bounds(x, window)
    grid = np.concatenate(([start], x[(x > start) & (x < stop)], [stop]))
    return grid, *(np.interp(grid, x, signal) for signal in signals)


def _direction(direction: Direction) -> int:
    if direction not in ("rising", "falling"):
        raise ValueError("Direction must be rising or falling")
    return 1 if direction == "rising" else -1


def _events(
    x: np.ndarray, y: np.ndarray, level: float, hysteresis: float, window: Window | None
) -> tuple[np.ndarray, np.ndarray]:
    start, stop = _bounds(x, window)
    if not np.isfinite(level) or not np.isfinite(hysteresis) or hysteresis < 0:
        raise ValueError("Threshold must be finite and hysteresis finite and nonnegative")
    delta = y - level
    off_level = np.flatnonzero(delta)
    left, right = off_level[:-1], off_level[1:]
    change = np.sign(delta[left]) != np.sign(delta[right])
    left, right = left[change], right[change]
    directions = np.sign(delta[right])

    # For an exact-level run bracketed by opposite signs, timestamp the first contact.
    adjacent = right == left + 1
    left_adj, right_adj = left[adjacent], right[adjacent]
    coordinates = x[left + 1].copy()
    coordinates[adjacent] = x[left_adj] + (x[right_adj] - x[left_adj]) * (
        -delta[left_adj] / (delta[right_adj] - delta[left_adj])
    )

    if hysteresis:
        # Each change of confirmed side contains an odd number of nominal crossings.
        # Keep the last one, so a failed excursion cannot timestamp the confirmed edge.
        stable = np.flatnonzero(np.abs(delta) >= hysteresis)
        changes = np.sign(delta[stable[:-1]]) != np.sign(delta[stable[1:]])
        confirmed = stable[1:][changes]
        events = np.searchsorted(right, confirmed, side="right") - 1
        coordinates, directions = coordinates[events], directions[events]

    inside = (coordinates >= start) & (coordinates <= stop)
    return coordinates[inside], directions[inside]


def crossings(
    result: SimulationResult,
    node: str,
    *,
    level: float,
    direction: Direction = "rising",
    window: Window | None = None,
    hysteresis: float = 0.0,
) -> np.ndarray:
    """Return all interpolated crossings in acquisition order (empty if absent)."""
    if result.analysis not in ("transient", "dc"):
        raise ValueError("Crossings require a transient or DC sweep")
    axis, x = _axis(result)
    edges, directions = _events(x, _signal(result, node, axis), level, hysteresis, window)
    return edges[directions == _direction(direction)]


def _nth(values: np.ndarray, occurrence: int, description: str) -> float:
    try:
        occurrence = index(occurrence)
    except TypeError as exc:
        raise ValueError("Occurrence must be an integer") from exc
    if occurrence < 1:
        raise ValueError("Occurrence is one-based")
    if len(values) < occurrence:
        raise ValueError(f"No {description} at occurrence {occurrence}")
    return float(values[occurrence - 1])


def crossing(
    result: SimulationResult,
    node: str,
    *,
    level: float,
    direction: Direction = "rising",
    window: Window | None = None,
    hysteresis: float = 0.0,
    occurrence: int = 1,
) -> float:
    """Return the requested interpolated crossing coordinate."""
    edges = crossings(
        result, node, level=level, direction=direction, window=window, hysteresis=hysteresis
    )
    return _nth(edges, occurrence, f"{direction} crossing of {level} on {node}")


def propagation_delay(
    result: SimulationResult,
    trigger: str,
    target: str,
    *,
    trigger_level: float,
    target_level: float,
    trigger_direction: Direction = "rising",
    target_direction: Direction = "rising",
    window: Window | None = None,
    trigger_hysteresis: float = 0.0,
    target_hysteresis: float = 0.0,
    occurrence: int = 1,
) -> float:
    """Measure from the selected trigger to the first target before the next trigger."""
    _axis(result, kind="transient")
    triggers = crossings(
        result,
        trigger,
        level=trigger_level,
        direction=trigger_direction,
        window=window,
        hysteresis=trigger_hysteresis,
    )
    start = _nth(triggers, occurrence, "trigger")
    targets = crossings(
        result,
        target,
        level=target_level,
        direction=target_direction,
        window=window,
        hysteresis=target_hysteresis,
    )
    candidates = targets[targets >= start]
    if occurrence < len(triggers):
        candidates = candidates[candidates < triggers[occurrence]]
    return _nth(candidates, 1, "target crossing following trigger") - start


def _edge_time(
    result: SimulationResult,
    node: str,
    low: float,
    high: float,
    direction: Direction,
    window: Window | None,
    hysteresis: float,
    occurrence: int,
) -> float:
    if not low < high:
        raise ValueError("Expected low < high")
    axis, x = _axis(result, kind="transient")
    y = _signal(result, node, axis)
    sign = _direction(direction)
    start_level, stop_level = (low, high) if sign == 1 else (high, low)
    starts, directions = _events(x, y, start_level, hysteresis, window)
    stops, stop_directions = _events(x, y, stop_level, hysteresis, window)
    end = stops[stop_directions == sign]
    first = starts[directions == sign]
    reversals = starts[directions != sign]
    end_indices = np.searchsorted(end, first, side="right")
    reversal_indices = np.searchsorted(reversals, first, side="right")
    next_end = np.append(end, np.inf)[end_indices]
    next_reversal = np.append(reversals, np.inf)[reversal_indices]
    valid = next_end < next_reversal
    return _nth(next_end[valid] - first[valid], occurrence, f"complete {direction} transition")


def rise_time(
    result: SimulationResult,
    node: str,
    *,
    low: float,
    high: float,
    window: Window | None = None,
    hysteresis: float = 0.0,
    occurrence: int = 1,
) -> float:
    """Elapsed time from low to high on a completed rising transition."""
    return _edge_time(result, node, low, high, "rising", window, hysteresis, occurrence)


def fall_time(
    result: SimulationResult,
    node: str,
    *,
    low: float,
    high: float,
    window: Window | None = None,
    hysteresis: float = 0.0,
    occurrence: int = 1,
) -> float:
    """Elapsed time from high to low on a completed falling transition."""
    return _edge_time(result, node, low, high, "falling", window, hysteresis, occurrence)


def pulse_width(
    result: SimulationResult,
    node: str,
    *,
    level: float,
    direction: Direction = "rising",
    window: Window | None = None,
    hysteresis: float = 0.0,
    occurrence: int = 1,
) -> float:
    """Width of a complete high pulse (rising) or low pulse (falling)."""
    axis, x = _axis(result, kind="transient")
    edges, directions = _events(x, _signal(result, node, axis), level, hysteresis, window)
    sign = _direction(direction)
    complete = (directions[:-1] == sign) & (directions[1:] == -sign)
    return _nth(np.diff(edges)[complete], occurrence, "complete pulse")


def period(
    result: SimulationResult,
    node: str,
    *,
    level: float,
    direction: Direction = "rising",
    window: Window | None = None,
    hysteresis: float = 0.0,
) -> float:
    """Mean spacing of consecutive same-direction crossings, in seconds."""
    _axis(result, kind="transient")
    edges = crossings(
        result, node, level=level, direction=direction, window=window, hysteresis=hysteresis
    )
    if len(edges) < 2:
        raise ValueError("Period requires at least one complete cycle")
    return float(np.diff(edges).mean())


def frequency(
    result: SimulationResult,
    node: str,
    *,
    level: float,
    direction: Direction = "rising",
    window: Window | None = None,
    hysteresis: float = 0.0,
) -> float:
    """Reciprocal of the mean period, in Hz."""
    return 1 / period(
        result, node, level=level, direction=direction, window=window, hysteresis=hysteresis
    )


def duty_cycle(
    result: SimulationResult,
    node: str,
    *,
    high: float,
    low: float,
    window: Window | None = None,
    hysteresis: float = 0.0,
) -> float:
    """High duration divided by total duration over complete rising-to-rising cycles."""
    if not low < high:
        raise ValueError("Expected low < high")
    axis, x = _axis(result, kind="transient")
    edges, directions = _events(
        x, _signal(result, node, axis), (high + low) / 2, hysteresis, window
    )
    complete = (directions[:-2] == 1) & (directions[1:-1] == -1) & (directions[2:] == 1)
    if not np.any(complete):
        raise ValueError("Duty cycle requires at least one complete cycle")
    high_times = edges[1:-1][complete] - edges[:-2][complete]
    periods = edges[2:][complete] - edges[:-2][complete]
    return float(high_times.sum() / periods.sum())


def time_constant(
    result: SimulationResult,
    node: str,
    *,
    final: float,
    initial: float = 0.0,
    start: float = 0.0,
    threshold_frac: float = -np.expm1(-1),
    window: Window | None = None,
    hysteresis: float = 0.0,
) -> float:
    """Elapsed time from the step to the specified fraction of a first-order response."""
    axis, x = _axis(result, kind="transient")
    lower, upper = _bounds(x, window)
    if not lower <= start < upper:
        raise ValueError("Step time must be inside the measurement window")
    if not np.isfinite([initial, final]).all() or initial == final or not 0 < threshold_frac < 1:
        raise ValueError("Expected distinct finite endpoints and a fraction between zero and one")
    target = initial + (final - initial) * threshold_frac
    direction = "rising" if final > initial else "falling"
    # Use the original samples for bracketing; the step time limits event selection.
    edges, directions = _events(x, _signal(result, node, axis), target, hysteresis, (start, upper))
    after_step = (directions == _direction(direction)) & (edges > start)
    return _nth(edges[after_step], 1, "RC threshold crossing after step") - start


def _transient_signal(result: SimulationResult, node: str, window: Window | None):
    axis, time = _axis(result, kind="transient")
    return _clip(time, window, _signal(result, node, axis))


def mean(result: SimulationResult, node: str, *, window: Window | None = None) -> float:
    """Time-weighted arithmetic mean of a transient signal."""
    time, values = _transient_signal(result, node, window)
    return float(trapezoid(values, x=time) / (time[-1] - time[0]))


def rms(result: SimulationResult, node: str, *, window: Window | None = None) -> float:
    """Time-weighted RMS including DC, with exact integration of linear segments."""
    time, values = _transient_signal(result, node, window)
    left, right = values[:-1], values[1:]
    square_mean = ((left + right) ** 2 + left**2 + right**2) / 6
    return float(np.sqrt(np.average(square_mean, weights=np.diff(time))))


dc_offset = mean


def minimum(result: SimulationResult, node: str, *, window: Window | None = None) -> float:
    """Minimum of the interpolated transient signal within the window."""
    _, values = _transient_signal(result, node, window)
    return float(values.min())


def maximum(result: SimulationResult, node: str, *, window: Window | None = None) -> float:
    """Maximum of the interpolated transient signal within the window."""
    _, values = _transient_signal(result, node, window)
    return float(values.max())


def peak_to_peak(result: SimulationResult, node: str, *, window: Window | None = None) -> float:
    """Maximum minus minimum within the transient window."""
    _, values = _transient_signal(result, node, window)
    return float(np.ptp(values))


def _response(result: SimulationResult, output: str, reference: str | None):
    axis, freq = _axis(result, kind="ac")
    response = _signal(result, output, axis, ac=True)
    if reference is not None:
        denominator = _signal(result, reference, axis, ac=True)
        if np.any(denominator == 0):
            raise ValueError("AC transfer is undefined at zero reference magnitude")
        response = response / denominator
        if not np.isfinite(response).all():
            raise ValueError("AC transfer must be finite")
    return freq, response


def _at_frequency(frequencies: np.ndarray, response: np.ndarray, frequency_hz: float | None):
    if frequency_hz is None:
        return response
    if not frequencies[0] <= frequency_hz <= frequencies[-1]:
        raise ValueError("Requested frequency is outside the AC sweep")
    return np.interp(np.log(frequency_hz), np.log(frequencies), response)


def gain(
    result: SimulationResult,
    output: str,
    reference: str,
    *,
    frequency_hz: float | None = None,
    db: bool = False,
) -> float | np.ndarray:
    """Magnitude of output/reference, or its amplitude ratio in dB."""
    magnitude = np.abs(_at_frequency(*_response(result, output, reference), frequency_hz))
    if db:
        units = result.metadata.get("units", {})
        output_unit = units.get(result[output].name)
        reference_unit = units.get(result[reference].name)
        if output_unit is not None and reference_unit is not None and output_unit != reference_unit:
            raise ValueError(
                f"dB gain requires matching units, got {output_unit!r} and {reference_unit!r}"
            )
        with np.errstate(divide="ignore"):
            magnitude = 20 * np.log10(magnitude)
    return magnitude if frequency_hz is None else float(magnitude)


def phase(
    result: SimulationResult,
    output: str,
    reference: str | None = None,
    *,
    frequency_hz: float | None = None,
    degrees: bool = False,
) -> float | np.ndarray:
    """Principal phase of a phasor or transfer ratio, in radians by default."""
    response = _at_frequency(*_response(result, output, reference), frequency_hz)
    if np.any(response == 0):
        raise ValueError("Phase is undefined at zero magnitude")
    angles = np.angle(response, deg=degrees)
    return angles if frequency_hz is None else float(angles)


def db_cutoff_3(
    result: SimulationResult,
    node: str,
    *,
    reference: str | None = None,
    passband: float | None = None,
    direction: Direction = "falling",
    window: Window | None = None,
    occurrence: int = 1,
) -> float:
    """First or selected half-power crossing relative to a passband magnitude."""
    freq, response = _response(result, node, reference)
    log_freq = np.log(freq)
    log_window = None
    if window is not None:
        log_window = tuple(np.log(_bounds(freq, window)))
    sign = _direction(direction)
    magnitude = np.abs(response)
    start, stop = _bounds(log_freq, log_window)
    if passband is None:
        passband = np.interp(start if sign == -1 else stop, log_freq, magnitude)
    if not np.isfinite(passband) or passband <= 0:
        raise ValueError("Passband magnitude must be positive and finite")
    edges, directions = _events(log_freq, magnitude, passband / np.sqrt(2), 0, log_window)
    return float(np.exp(_nth(edges[directions == sign], occurrence, "half-power crossing")))


def _power_signals(
    result: SimulationResult,
    positive: str | None,
    negative: str,
    current: str | None,
    power_signal: str | None,
) -> tuple[pd.Series, ...]:
    if result.analysis not in ("transient", "dc", "operating_point"):
        raise ValueError("Instantaneous power requires real transient, DC, or operating-point data")
    units = result.metadata.get("units", {})
    if power_signal is not None:
        if positive is not None or current is not None or negative != "0":
            raise ValueError("Supply a saved power signal or voltage terminals and current")
        power = result[power_signal]
        if units.get(power.name) != "W":
            raise ValueError(f"Expected watts for {power_signal!r}")
        return (power,)
    if positive is None or current is None:
        raise ValueError("Power requires voltage terminals and a signed current signal")
    branch = result[current]
    if branch.name == _axis_name(result) or units.get(branch.name) != "A":
        raise ValueError(f"Expected amperes for {current!r}")
    return result.differential_voltage(positive, negative), branch


def instantaneous_power(
    result: SimulationResult,
    positive: str | None = None,
    negative: str = "0",
    *,
    current: str | None = None,
    power_signal: str | None = None,
) -> pd.Series:
    """Power in watts at captured samples, positive for absorption."""
    first, *rest = _power_signals(result, positive, negative, current, power_signal)
    values = _values(first)
    if rest:
        values = values * _values(rest[0])
    return pd.Series(values, index=result.data.index, name="power")


def _power_integral(
    result: SimulationResult,
    positive: str | None,
    negative: str,
    current: str | None,
    power_signal: str | None,
    window: Window | None,
) -> tuple[float, float]:
    _, time = _axis(result, kind="transient")
    signals = _power_signals(result, positive, negative, current, power_signal)
    time, first, *rest = _clip(time, window, *(_values(signal) for signal in signals))
    if rest:
        # Simpson's rule on each segment is exact for the product of two linear signals.
        second = rest[0]
        endpoint_products = first * second
        midpoint_products = (first[:-1] + first[1:]) * (second[:-1] + second[1:]) / 4
        integral = np.dot(
            np.diff(time),
            (endpoint_products[:-1] + 4 * midpoint_products + endpoint_products[1:]) / 6,
        )
    else:
        integral = trapezoid(first, x=time)
    return float(integral), float(time[-1] - time[0])


def energy(
    result: SimulationResult,
    positive: str | None = None,
    negative: str = "0",
    *,
    current: str | None = None,
    power_signal: str | None = None,
    window: Window | None = None,
) -> float:
    """Signed energy absorbed over a transient window, in joules."""
    integral, _ = _power_integral(result, positive, negative, current, power_signal, window)
    return integral


def average_power(
    result: SimulationResult,
    positive: str | None = None,
    negative: str = "0",
    *,
    current: str | None = None,
    power_signal: str | None = None,
    window: Window | None = None,
) -> float:
    """Signed energy divided by the transient window duration, in watts."""
    integral, duration = _power_integral(result, positive, negative, current, power_signal, window)
    return integral / duration
