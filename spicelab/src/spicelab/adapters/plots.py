"""Matplotlib helpers (adapter layer)."""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

_TRACE_COLORS = ("#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b")


def _resolve_column(frame: pd.DataFrame, sig: str) -> str:
    lower = {c.lower(): c for c in frame.columns}
    if sig.lower() in lower:
        return lower[sig.lower()]
    if sig in frame.columns:
        return sig
    raise KeyError(f"Signal {sig!r} not in {list(frame.columns)}")


def _voltage_traces(frame: pd.DataFrame, signals: list[str]) -> list[pd.Series]:
    traces = []
    for signal in signals:
        key = _resolve_column(frame, signal)
        series = frame[key]
        if np.iscomplexobj(series.to_numpy()):
            raise ValueError(
                f"Complex signal {signal!r} requires an explicit real, imaginary, "
                "magnitude or phase projection before plotting"
            )
        if key.lower().startswith(("i(", "@")) or key in ("time", "sweep", "frequency"):
            raise ValueError(f"Voltage plots do not support signal {signal!r}")
        traces.append(series)
    return traces


def _time_axis(frame: pd.DataFrame) -> tuple[str, float, str]:
    xcol = next(
        (c for c in ("time", "sweep", "frequency") if c in frame.columns),
        frame.columns[0],
    )
    if xcol != "time":
        return xcol, 1.0, xcol
    stop = float(frame[xcol].max()) if len(frame) else 1.0
    if stop < 1e-3:
        return xcol, 1e6, "time (µs)"
    if stop < 1.0:
        return xcol, 1e3, "time (ms)"
    return xcol, 1.0, "time (s)"


def _digital_ylim(values: pd.Series) -> tuple[float, float] | None:
    if values.empty:
        return None
    lo = float(values.min())
    hi = float(values.max())
    if lo >= -0.5 and hi <= 6.5:
        return (-0.25, max(5.5, hi + 0.35))
    return None


def stacked_time_plot(
    frame: pd.DataFrame,
    signals: list[str],
    *,
    title: str = "",
) -> plt.Figure:
    """One subplot per signal, shared time axis (logic-analyzer style)."""
    xcol, scale, xlabel = _time_axis(frame)
    x = frame[xcol] * scale
    traces = _voltage_traces(frame, signals)
    n = len(traces)
    height = max(2.5, 1.35 * n + 0.8)
    fig, axes = plt.subplots(n, 1, sharex=True, figsize=(10, height))
    if n == 1:
        axes = [axes]
    for index, (ax, sig, series) in enumerate(zip(axes, signals, traces, strict=True)):
        ax.plot(x, series, color=_TRACE_COLORS[index % len(_TRACE_COLORS)], linewidth=1.4)
        ax.set_ylabel(f"{sig} (V)", fontsize=9)
        ax.grid(True, alpha=0.3)
        ylim = _digital_ylim(series)
        if ylim is not None:
            ax.set_ylim(*ylim)
    axes[-1].set_xlabel(xlabel)
    if title:
        fig.suptitle(title)
    fig.subplots_adjust(hspace=0.08, top=0.92 if title else 0.98)
    return fig


def time_plot(
    frame: pd.DataFrame,
    signals: list[str],
    *,
    title: str = "",
    stacked: bool | None = None,
) -> plt.Figure:
    use_stacked = stacked if stacked is not None else len(signals) > 1
    if use_stacked:
        return stacked_time_plot(frame, signals, title=title)

    traces = _voltage_traces(frame, signals)
    fig, ax = plt.subplots()
    xcol, scale, xlabel = _time_axis(frame)
    x = frame[xcol] * scale
    for sig, series in zip(signals, traces, strict=True):
        ax.plot(x, series, label=sig)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("V")
    ax.legend()
    ax.grid(True, alpha=0.3)
    if title:
        ax.set_title(title)
    fig.tight_layout()
    return fig


def bode_plot(frame: pd.DataFrame, node: str) -> plt.Figure:
    freq = frame["frequency"]
    magnitude = np.abs(frame[_resolve_column(frame, node)].to_numpy())
    with np.errstate(divide="ignore"):
        decibels = 20 * np.log10(magnitude)
    fig, ax = plt.subplots()
    ax.semilogx(freq, decibels)
    ax.set_xlabel("Hz")
    ax.set_ylabel("dB")
    ax.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    return fig


def histogram(series: pd.Series, *, title: str = "") -> plt.Figure:
    fig, ax = plt.subplots()
    ax.hist(series, bins=20, edgecolor="black", alpha=0.75)
    ax.set_xlabel(series.name or "value")
    if title:
        ax.set_title(title)
    fig.tight_layout()
    return fig
