import matplotlib

matplotlib.use("Agg")

import pandas as pd
import pytest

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


@pytest.mark.parametrize("plot", [time_plot, stacked_time_plot])
@pytest.mark.parametrize("signal", ["i(v1)", "@r1[i]", "@r1[p]"])
def test_voltage_plots_reject_nonvoltage_quantities(plot, signal):
    frame = pd.DataFrame({"time": [0, 1], signal: [0.0, 0.01]})
    with pytest.raises(ValueError, match="Voltage plots do not support"):
        plot(frame, [signal])


@pytest.mark.parametrize("plot", [time_plot, stacked_time_plot])
def test_voltage_plots_require_explicit_ac_projection(plot):
    frame = pd.DataFrame({"frequency": [10, 100], "out": [1 - 2j, 3 - 4j]})
    with pytest.raises(ValueError, match="requires an explicit"):
        plot(frame, ["out"])
