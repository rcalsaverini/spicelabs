"""Matplotlib live scope window for transient simulations."""

from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.axes import Axes

from spicelab.adapters.plots import _TRACE_COLORS
from spicelab.domain.live import LiveOptions, LiveTrace

_SCOPE_COLORS = _TRACE_COLORS


def _time_unit(stop_s: float) -> tuple[float, str]:
    if stop_s < 1e-3:
        return 1e6, "µs"
    if stop_s < 1.0:
        return 1e3, "ms"
    return 1.0, "s"


def _signal_order(options: LiveOptions, signals: dict[str, list[float]]) -> list[str]:
    if options.signals:
        order = [name.lower() for name in options.signals]
        return [name for name in order if name in signals] or order
    return sorted(signals.keys())


class MatplotlibScope:
    """Blocking scope UI driven from a :class:`LiveTrace` snapshot."""

    def __init__(self, options: LiveOptions) -> None:
        self.options = options

    def watch(self, trace: LiveTrace) -> None:
        scale, unit = _time_unit(trace.stop_s)
        fig: plt.Figure | None = None
        axes: dict[str, Axes] = {}
        lines: dict[str, object] = {}
        layout: list[str] = []
        info = None
        closed = False
        close_hooked = False

        def ensure_layout(names: list[str]) -> None:
            nonlocal close_hooked
            nonlocal fig, layout, info, axes, lines
            if fig is not None and layout == names:
                return
            if fig is not None:
                plt.close(fig)
            layout = list(names)
            n = max(1, len(layout))
            height = max(3.0, 1.35 * n + 1.0)
            fig, ax_stack = plt.subplots(n, 1, sharex=True, figsize=(10, height))
            if n == 1:
                ax_stack = [ax_stack]
            fig.subplots_adjust(right=0.76, hspace=0.08, top=0.93)
            fig.suptitle("spicelab live scope")
            axes = {}
            lines = {}
            for index, name in enumerate(layout):
                ax = ax_stack[index]
                axes[name] = ax
                color = _SCOPE_COLORS[index % len(_SCOPE_COLORS)]
                (line,) = ax.plot([], [], color=color, linewidth=1.4)
                lines[name] = line
                ax.set_ylabel(f"{name} (V)", fontsize=9)
                ax.set_xlim(0, trace.stop_s * scale)
                ax.grid(True, alpha=0.3)
                ylim = _digital_ylim_from_values([])
                if ylim is not None:
                    ax.set_ylim(*ylim)
            ax_stack[-1].set_xlabel(f"Time ({unit})")
            info = fig.text(
                0.99,
                0.97,
                "",
                transform=fig.transFigure,
                va="top",
                ha="right",
                family="monospace",
                fontsize=9,
            )
            if not close_hooked:
                fig.canvas.mpl_connect("close_event", on_close)
                close_hooked = True

        def on_close(_event) -> None:
            nonlocal closed
            closed = True
            _, _, finished, _, _ = trace.snapshot()
            if not finished:
                trace.request_skip()

        while not closed:
            if fig is None:
                preset = [s.lower() for s in self.options.signals] if self.options.signals else []
                if preset:
                    ensure_layout(preset)
            if fig is not None and not plt.fignum_exists(fig.number):
                break
            times, signals, finished, skip, error = trace.snapshot()
            if signals:
                names = _signal_order(self.options, signals)
                ensure_layout(names)
            elif self.options.signals:
                ensure_layout([s.lower() for s in self.options.signals])
            if fig is None:
                plt.pause(0.05)
                continue
            if error:
                if info is not None:
                    info.set_text(error)
            else:
                for name, ax in axes.items():
                    values = signals.get(name, [])
                    line = lines[name]
                    n = min(len(times), len(values))
                    if n:
                        line.set_data([t * scale for t in times[:n]], values[:n])
                        ylim = _digital_ylim_from_values(values[:n])
                        if ylim is not None:
                            ax.set_ylim(*ylim)
                t_last = times[-1] if times else 0.0
                pct = 100.0 * t_last / trace.stop_s if trace.stop_s else 0.0
                speed = (
                    f"{trace.stop_s / self.options.duration_s:.2f}x real time"
                    if self.options.duration_s > 0
                    else "full speed"
                )
                state = "done" if finished else ("skip" if skip else "running")
                if info is not None:
                    info.set_text(
                        f"State: {state}\n"
                        f"t:     {t_last * scale:8.4g} {unit}\n"
                        f"Prog:  {pct:7.1f}%\n"
                        f"Pts:   {len(times):8d}\n"
                        f"Play:  {speed}"
                    )
            fig.canvas.draw_idle()
            fig.canvas.flush_events()
            plt.pause(0.05)

        if fig is not None:
            plt.close(fig)


def _digital_ylim_from_values(values: list[float]) -> tuple[float, float] | None:
    if not values:
        return (-0.25, 5.75)
    lo = min(values)
    hi = max(values)
    if lo >= -0.5 and hi <= 6.5:
        return (-0.25, max(5.75, hi + 0.35))
    margin = max(0.05 * (hi - lo), 0.05)
    return lo - margin, hi + margin
