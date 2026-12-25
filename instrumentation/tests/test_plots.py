from math import isnan
from xml.etree import ElementTree

import pytest
from spicelab_instrumentation import (
    Channel,
    FrequencyCapture,
    TimeCapture,
    plot_ac,
    plot_time,
    plot_xy,
)

from dimensional import Hz, ms

pytest.importorskip("matplotlib")


@pytest.fixture
def capture():
    return TimeCapture(
        (0 * ms, ms, ms, 5 * ms),
        (
            Channel("input", "V", (0, 2, 1, 0)),
            Channel("out", "V", (0, 1, 2, 1)),
            Channel("supply", "A", (0, -1e-3, -1e-3, 0)),
        ),
    )


def test_time_preserves_actual_times_and_groups_units(capture):
    figure = plot_time(capture, channels=("supply", "out", "input"), title="Recorded")
    current, voltage = figure.axes
    assert current.get_ylabel() == "Current (A)"
    assert voltage.get_ylabel() == "Voltage (V)"
    assert voltage.get_xlabel() == "Time (ms)"
    assert [line.get_label() for line in voltage.lines] == ["out", "input"]
    assert list(voltage.lines[0].get_xdata()) == [0, 1, 1, 5]
    assert list(voltage.lines[0].get_ydata()) == [0, 1, 2, 1]
    assert list(current.lines[0].get_ydata()) == [0, -1e-3, -1e-3, 0]
    assert voltage.get_shared_x_axes().joined(current, voltage)
    assert [t.get_text() for t in figure.texts] == ["Recorded"]


def test_xy_preserves_order_and_exports_svg_and_png(capture, tmp_path):
    figure = plot_xy(capture, x="input", y="supply")
    (axis,) = figure.axes
    (line,) = axis.lines
    assert list(line.get_xdata()) == [0, 2, 1, 0]
    assert list(line.get_ydata()) == [0, -0.001, -0.001, 0]
    assert axis.get_xlabel() == "input (V)"
    assert axis.get_ylabel() == "supply (A)"
    svg, png = tmp_path / "xy.svg", tmp_path / "xy.png"
    figure.savefig(svg)
    figure.savefig(png)
    assert ElementTree.parse(svg).getroot().tag.endswith("}svg")
    assert png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_ac_separate_magnitudes_wrapped_phase_and_zero_gaps():
    capture = FrequencyCapture(
        (10 * Hz, 200 * Hz, 201 * Hz),
        (Channel("out", "V", (1 - 1j, 0j, -1j)), Channel("supply", "A", (1j, -2j, 2 + 0j))),
    )
    figure = plot_ac(capture)
    volts, amperes, phase = figure.axes
    assert all(axis.get_xscale() == "log" for axis in figure.axes)
    assert volts.get_ylabel() == "Magnitude (V)"
    assert amperes.get_ylabel() == "Magnitude (A)"
    assert phase.get_ylabel() == "Phase (°)"
    assert phase.get_xlabel() == "Frequency (Hz)"
    assert list(volts.lines[0].get_xdata()) == [10, 200, 201]
    assert list(volts.lines[0].get_ydata()) == pytest.approx([2**0.5, 0, 1])
    assert list(amperes.lines[0].get_ydata()) == [1, 2, 2]
    assert list(phase.lines[1].get_ydata()) == [90, -90, 0]
    first, missing, last = phase.lines[0].get_ydata()
    assert first == -45 and isnan(missing) and last == -90


def test_invalid_selection(capture):
    for channels in ((), ("input", "input"), "input"):
        with pytest.raises(ValueError):
            plot_time(capture, channels=channels)
    with pytest.raises(KeyError):
        plot_time(capture, channels=("unknown",))
    with pytest.raises(KeyError):
        plot_xy(capture, x="input", y="unknown")
