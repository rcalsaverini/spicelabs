"""Render complete captures with Matplotlib's headless object API."""

from __future__ import annotations

from cmath import phase
from collections.abc import Sequence
from math import degrees, nan
from typing import TYPE_CHECKING

from ..capture import Channel, ChannelUnit, FrequencyCapture, TimeCapture

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure


class PlottingUnavailable(ImportError):
    """Matplotlib is unavailable in the current environment."""


def _figure(rows: int, title: str | None) -> Figure:
    try:
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure
    except ModuleNotFoundError as error:
        if error.name != "matplotlib":
            raise
        raise PlottingUnavailable(
            "Install spicelab-instrumentation[plot] to render plots"
        ) from error

    figure = Figure(figsize=(8, 2.8 + 1.8 * (rows - 1)), layout="constrained")
    FigureCanvasAgg(figure)
    if title is not None:
        figure.suptitle(title)
    return figure


def _select[T: (float, complex)](
    available: tuple[Channel[T], ...], names: Sequence[str] | None
) -> tuple[Channel[T], ...]:
    if names is None:
        return available
    if isinstance(names, str) or not names or len(set(names)) != len(names):
        raise ValueError("Select a nonempty sequence of distinct channel names")
    by_name = {channel.name: channel for channel in available}
    return tuple(by_name[name] for name in names)


def _units[T: (float, complex)](channels: tuple[Channel[T], ...]) -> tuple[ChannelUnit, ...]:
    return tuple(dict.fromkeys(channel.unit for channel in channels))


def _panels(figure: Figure, rows: int) -> tuple[Axes, ...]:
    axes: list[Axes] = []
    for index in range(rows):
        axis = figure.add_subplot(rows, 1, index + 1, sharex=axes[0] if axes else None)
        axis.grid(visible=True, alpha=0.3)
        axis.label_outer()
        axes.append(axis)
    return tuple(axes)


def _legend(axis: Axes) -> None:
    axis.legend(loc="best")


def _time_scale(span: float) -> tuple[str, float]:
    if span >= 1 or span == 0:
        return "s", 1
    if span >= 1e-3:
        return "ms", 1e-3
    if span >= 1e-6:
        return "µs", 1e-6
    return "ns", 1e-9


def plot_time(
    capture: TimeCapture, *, channels: Sequence[str] | None = None, title: str | None = None
) -> Figure:
    """Plot real signals at their recorded time coordinates."""
    selected = _select(capture.channels, channels)
    units = _units(selected)
    unit, scale = _time_scale(capture.times[-1].value - capture.times[0].value)
    time = tuple(sample.value / scale for sample in capture.times)
    figure = _figure(len(units), title)
    axes = _panels(figure, len(units))
    for axis, quantity in zip(axes, units, strict=True):
        for channel in selected:
            if channel.unit == quantity:
                axis.plot(time, channel.samples, label=channel.name)
        axis.set_ylabel("Voltage (V)" if quantity == "V" else "Current (A)")
        _legend(axis)
    axes[-1].set_xlabel(f"Time ({unit})")
    return figure


def plot_xy(capture: TimeCapture, *, x: str, y: str, title: str | None = None) -> Figure:
    """Pair channels sample by sample in acquisition order."""
    by_name = {channel.name: channel for channel in capture.channels}
    first, second = by_name[x], by_name[y]
    figure = _figure(1, title)
    (axis,) = _panels(figure, 1)
    axis.plot(first.samples, second.samples)
    axis.set_xlabel(f"{first.name} ({first.unit})")
    axis.set_ylabel(f"{second.name} ({second.unit})")
    return figure


def plot_ac(
    capture: FrequencyCapture, *, channels: Sequence[str] | None = None, title: str | None = None
) -> Figure:
    """Plot absolute magnitude and wrapped phase at the original frequencies."""
    selected = _select(capture.channels, channels)
    units = _units(selected)
    frequencies = tuple(frequency.value for frequency in capture.frequencies)
    figure = _figure(len(units) + 1, title)
    *magnitude_axes, phase_axis = _panels(figure, len(units) + 1)
    phase_axis.set_xscale("log")
    magnitude_by_unit = dict(zip(units, magnitude_axes, strict=True))
    for index, channel in enumerate(selected):
        axis = magnitude_by_unit[channel.unit]
        color = f"C{index % 10}"
        axis.plot(frequencies, tuple(map(abs, channel.samples)), label=channel.name, color=color)
        phase_axis.plot(
            frequencies,
            tuple(degrees(phase(sample)) if sample else nan for sample in channel.samples),
            label=channel.name,
            color=color,
        )
    for unit, axis in magnitude_by_unit.items():
        axis.set_ylabel(f"Magnitude ({unit})")
        _legend(axis)
    phase_axis.set_ylabel("Phase (°)")
    phase_axis.set_xlabel("Frequency (Hz)")
    _legend(phase_axis)
    return figure
