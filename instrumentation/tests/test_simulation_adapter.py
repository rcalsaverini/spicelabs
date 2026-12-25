import pytest

from dimensional import Hz, ms

simulation = pytest.importorskip("spicelab_simulation")
adapter = pytest.importorskip("spicelab_instrumentation.simulation")

EVIDENCE = simulation.RunEvidence("", None, "", "", None)


def test_transient_preserves_channel_order_time_samples_and_units():
    result = simulation.TransientResult(
        EVIDENCE,
        (0 * ms, ms, ms, 5 * ms),
        {"input": (0, 1, 1, 0), "out": (0, 0.1, 0.1, 0.5)},
        {"supply": (0, -1e-3, -1e-3, 0)},
    )
    capture = adapter.capture_from_transient(result)
    assert capture.source == "simulation"
    assert capture.times == result.times
    assert [(c.name, c.unit, c.samples) for c in capture.channels] == [
        ("input", "V", result.voltage("input")),
        ("out", "V", result.voltage("out")),
        ("supply", "A", result.current("supply")),
    ]


def test_ac_preserves_complex_samples_without_projection():
    result = simulation.AcResult(
        EVIDENCE,
        (25 * Hz, 1000 * Hz),
        {"out": (1 - 0.05j, 0.1 - 0.3j)},
        {"supply": (-0.002j, 0.004j)},
    )
    capture = adapter.capture_from_ac(result)
    assert capture.source == "simulation"
    assert capture.frequencies == result.frequencies
    assert capture.channels[0].samples == result.voltage("out")
    assert capture.channels[1].samples == result.current("supply")
    assert tuple(c.unit for c in capture.channels) == ("V", "A")
