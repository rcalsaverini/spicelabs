"""Matplotlib helpers (adapter layer)."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd


def time_plot(frame: pd.DataFrame, signals: list[str], *, title: str = "") -> plt.Figure:
    fig, ax = plt.subplots()
    xcol = next(
        (c for c in ("time", "sweep", "frequency") if c in frame.columns),
        frame.columns[0],
    )
    for sig in signals:
        key = sig.lower()
        if key not in frame.columns and sig in frame.columns:
            key = sig
        ax.plot(frame[xcol], frame[key], label=sig)
    ax.set_xlabel(xcol)
    ax.set_ylabel("V")
    ax.legend()
    ax.grid(True, alpha=0.3)
    if title:
        ax.set_title(title)
    fig.tight_layout()
    return fig


def bode_plot(frame: pd.DataFrame, node: str) -> plt.Figure:
    fig, ax = plt.subplots()
    freq = frame["frequency"] if "frequency" in frame.columns else frame.iloc[:, 0]
    mag = frame[node.lower()] if node.lower() in frame.columns else frame[node]
    ax.semilogx(freq, 20 * (mag.abs() if hasattr(mag, "abs") else mag))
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
