"""Immutable sampling and signal data for offline instrumentation."""

from cmath import isfinite
from dataclasses import dataclass
from itertools import pairwise
from typing import Literal

from dimensional import Frequency, Time

type ChannelUnit = Literal["V", "A"]
type CaptureSource = Literal["simulation", "measurement", "unspecified"]


@dataclass(frozen=True, slots=True)
class Channel[T: (float, complex)]:
    name: str
    unit: ChannelUnit
    samples: tuple[T, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Channel name must be nonempty")
        if self.unit not in ("V", "A"):
            raise ValueError(f"Invalid unit for channel {self.name!r}: {self.unit!r}")
        samples = tuple(self.samples)
        if not samples or any(
            isinstance(sample, bool)
            or not isinstance(sample, (float, int, complex))
            or not isfinite(sample)
            for sample in samples
        ):
            raise ValueError(f"Channel {self.name!r} must contain finite numeric samples")
        object.__setattr__(self, "samples", samples)


def _validate_channels(
    channels: tuple[Channel[float], ...] | tuple[Channel[complex], ...],
    count: int,
    source: CaptureSource,
) -> None:
    if source not in ("simulation", "measurement", "unspecified"):
        raise ValueError(f"Invalid capture source {source!r}")
    if not channels:
        raise ValueError("A capture must contain at least one channel")
    if any(not isinstance(channel, Channel) for channel in channels):
        raise ValueError("A capture requires Channel objects")
    if len({channel.name for channel in channels}) != len(channels):
        raise ValueError("Capture channel names must be unique")
    for channel in channels:
        if len(channel.samples) != count:
            raise ValueError(f"Channel {channel.name!r} does not match the capture axis length")


@dataclass(frozen=True, slots=True)
class TimeCapture:
    times: tuple[Time, ...]
    channels: tuple[Channel[float], ...]
    source: CaptureSource = "unspecified"

    def __post_init__(self) -> None:
        times, channels = tuple(self.times), tuple(self.channels)
        if not times or any(not isinstance(t, Time) or not isfinite(t.value) for t in times):
            raise ValueError("The time axis must contain finite Time values")
        if any(b.value < a.value for a, b in pairwise(times)):
            raise ValueError("Time samples must be nondecreasing")
        _validate_channels(channels, len(times), self.source)
        if any(isinstance(sample, complex) for channel in channels for sample in channel.samples):
            raise ValueError("Time channels must contain real samples")
        object.__setattr__(self, "times", times)
        object.__setattr__(self, "channels", channels)


@dataclass(frozen=True, slots=True)
class FrequencyCapture:
    frequencies: tuple[Frequency, ...]
    channels: tuple[Channel[complex], ...]
    source: CaptureSource = "unspecified"

    def __post_init__(self) -> None:
        frequencies, channels = tuple(self.frequencies), tuple(self.channels)
        if not frequencies or any(
            not isinstance(f, Frequency) or not isfinite(f.value) or f.value <= 0
            for f in frequencies
        ):
            raise ValueError("The frequency axis must contain positive finite Frequency values")
        if any(b.value <= a.value for a, b in pairwise(frequencies)):
            raise ValueError("Frequency samples must be strictly increasing")
        _validate_channels(channels, len(frequencies), self.source)
        object.__setattr__(self, "frequencies", frequencies)
        object.__setattr__(self, "channels", channels)
