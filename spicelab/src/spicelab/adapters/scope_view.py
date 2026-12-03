"""Matplotlib live scope window for transient simulations."""

from __future__ import annotations

import matplotlib.pyplot as plt

from spicelab.domain.live import LiveOptions, LiveTrace


def _time_unit(stop_s: float) -> tuple[float, str]:
    if stop_s < 1e-3:
        return 1e6, "µs"
    if stop_s < 1.0:
        return 1e3, "ms"
    return 1.0, "s"


class MatplotlibScope:
    """Blocking scope UI driven from a :class:`LiveTrace` snapshot."""

    def __init__(self, options: LiveOptions) -> None:
        self.options = options

    def watch(self, trace: LiveTrace) -> None:
        scale, unit = _time_unit(trace.stop_s)
        fig, ax = plt.subplots(figsize=(10, 5))
        fig.subplots_adjust(right=0.78)
        fig.suptitle("spicelab live scope")
        ax.set_xlabel(f"Time ({unit})")
        ax.set_ylabel("Voltage (V)")
        ax.set_xlim(0, trace.stop_s * scale)
        ax.grid(True, alpha=0.3)
        info = ax.text(
            1.02,
            0.98,
            "",
            transform=ax.transAxes,
            va="top",
            ha="left",
            family="monospace",
            fontsize=9,
        )
        lines: dict[str, object] = {}
        closed = False

        def on_close(_event) -> None:
            nonlocal closed
            closed = True
            _, _, finished, _, _ = trace.snapshot()
            if not finished:
                trace.request_skip()

        fig.canvas.mpl_connect("close_event", on_close)

        while not closed:
            if not plt.fignum_exists(fig.number):
                break
            times, signals, finished, skip, error = trace.snapshot()
            if error:
                info.set_text(error)
            else:
                for name, values in signals.items():
                    if name not in lines:
                        (line,) = ax.plot([], [], label=name)
                        lines[name] = line
                    line = lines[name]
                    n = min(len(times), len(values))
                    if n:
                        line.set_data([t * scale for t in times[:n]], values[:n])
                if lines:
                    ax.relim()
                    ax.autoscale_view(scalex=False)
                    ax.legend(loc="upper left")
                t_last = times[-1] if times else 0.0
                pct = 100.0 * t_last / trace.stop_s if trace.stop_s else 0.0
                speed = (
                    f"{trace.stop_s / self.options.duration_s:.2f}x real time"
                    if self.options.duration_s > 0
                    else "full speed"
                )
                state = "done" if finished else ("skip" if skip else "running")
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

        plt.close(fig)
