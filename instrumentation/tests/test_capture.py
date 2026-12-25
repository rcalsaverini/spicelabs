import pytest
from spicelab_instrumentation import Channel, FrequencyCapture, TimeCapture

from dimensional import Hz, V, ms, s


def test_time_capture_snapshots_sequences_and_preserves_repeated_times():
    times = [0 * s, ms, ms, 3 * ms]
    samples = [0.0, 1.0, -1.0, 2.0]
    channel = Channel("input", "V", samples)
    channels = [channel]
    capture = TimeCapture(times, channels, source="measurement")
    samples.clear()
    channels.clear()
    times.clear()
    assert capture.times == (0 * s, ms, ms, 3 * ms)
    assert capture.channels[0].samples == (0, 1, -1, 2)
    assert capture.source == "measurement"


@pytest.mark.parametrize(
    ("name", "unit", "samples"),
    [
        ("", "V", (0,)),
        ("out", "W", (0,)),
        ("out", "A", ()),
        ("out", "V", (float("nan"),)),
        ("out", "V", (complex(0, float("inf")),)),
        ("out", "V", (True,)),
    ],
)
def test_invalid_channels(name, unit, samples):
    with pytest.raises(ValueError):
        Channel(name, unit, samples)


def test_invalid_captures():
    real = Channel("node", "V", (1.0, 2.0))
    with pytest.raises(ValueError, match="nondecreasing"):
        TimeCapture((ms, 0 * s), (real,))
    with pytest.raises(ValueError, match="axis length"):
        TimeCapture((ms,), (real,))
    with pytest.raises(ValueError, match="unique"):
        TimeCapture((0 * s, ms), (real, Channel("node", "A", (1, 2))))
    with pytest.raises(ValueError, match="finite Time"):
        TimeCapture((V, V), (real,))
    with pytest.raises(ValueError, match="Invalid capture source"):
        TimeCapture((0 * s, ms), (real,), source="unknown")
    with pytest.raises(ValueError, match="channel"):
        TimeCapture((ms,), ())
    with pytest.raises(ValueError, match="finite Time"):
        TimeCapture((), (real,))

    complex_channel = Channel("ac", "V", (1 + 2j, 0j))
    with pytest.raises(ValueError, match="real samples"):
        TimeCapture((0 * s, ms), (complex_channel,))
    with pytest.raises(ValueError, match="strictly increasing"):
        FrequencyCapture((Hz, Hz), (complex_channel,))
    with pytest.raises(ValueError, match="positive"):
        FrequencyCapture((0 * Hz, Hz), (complex_channel,))
    assert FrequencyCapture((Hz, 2 * Hz), (complex_channel,)).channels == (complex_channel,)
