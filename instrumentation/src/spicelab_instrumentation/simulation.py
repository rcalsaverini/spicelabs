"""Convert completed simulator results to instrumentation captures."""

from spicelab_simulation import AcResult, TransientResult

from .capture import Channel, FrequencyCapture, TimeCapture


def capture_from_transient(result: TransientResult) -> TimeCapture:
    return TimeCapture(
        result.times,
        tuple(Channel(name, "V", samples) for name, samples in result.voltages.items())
        + tuple(Channel(name, "A", samples) for name, samples in result.currents.items()),
        source="simulation",
    )


def capture_from_ac(result: AcResult) -> FrequencyCapture:
    return FrequencyCapture(
        result.frequencies,
        tuple(Channel(name, "V", samples) for name, samples in result.voltages.items())
        + tuple(Channel(name, "A", samples) for name, samples in result.currents.items()),
        source="simulation",
    )
