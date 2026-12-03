import matplotlib

matplotlib.use("Agg")

import pandas as pd

from spicelab.adapters.plots import stacked_time_plot, time_plot


def test_stacked_time_plot_uses_one_axis_per_signal():
    frame = pd.DataFrame(
        {
            "time": [0.0, 0.5e-3, 1e-3],
            "ina": [0.0, 5.0, 5.0],
            "inb": [5.0, 5.0, 0.0],
            "out": [5.0, 5.0, 5.0],
        }
    )
    fig = stacked_time_plot(frame, ["ina", "inb", "out"], title="logic")
    assert len(fig.axes) == 3
    fig.canvas.draw_idle()


def test_time_plot_auto_stacks_multiple_signals():
    frame = pd.DataFrame({"time": [0.0, 1e-3], "a": [0, 1], "b": [1, 0]})
    fig = time_plot(frame, ["a", "b"])
    assert len(fig.axes) == 2
