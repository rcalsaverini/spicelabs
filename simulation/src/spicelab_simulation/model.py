"""Bench, analysis, result, and failure contracts."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from math import isfinite
from pathlib import Path

from circuit import Port
from dimensional import Current, Frequency, Quantity, Time, Voltage


class InvalidSimulationRequest(ValueError):
    """The circuit or bench cannot be used with the requested analysis."""


class UnsupportedComponent(InvalidSimulationRequest):
    """The simulator has no model for this circuit occurrence."""

    def __init__(self, path: tuple[str, ...], definition: object):
        self.path = path
        super().__init__(f"Unsupported component {type(definition).__name__} at {path!r}")


def _quantity(value: Quantity, kind: type[Quantity], field: str) -> float:
    if not isinstance(value, kind) or not isfinite(value.value):
        raise InvalidSimulationRequest(f"{field} must be a finite {kind.__name__}")
    return value.value


@dataclass(frozen=True, slots=True)
class DcVoltage:
    name: str
    positive: Port
    negative: Port
    voltage: Voltage

    def __post_init__(self) -> None:
        _quantity(self.voltage, Voltage, "DC voltage")


@dataclass(frozen=True, slots=True)
class AcVoltage:
    name: str
    positive: Port
    negative: Port
    dc: Voltage
    magnitude: Voltage
    phase_degrees: float

    def __post_init__(self) -> None:
        _quantity(self.dc, Voltage, "DC bias")
        if _quantity(self.magnitude, Voltage, "AC magnitude") < 0:
            raise InvalidSimulationRequest("AC magnitude must be nonnegative")
        if type(self.phase_degrees) not in (int, float) or not isfinite(self.phase_degrees):
            raise InvalidSimulationRequest("AC phase must be finite")


@dataclass(frozen=True, slots=True)
class StepVoltage:
    name: str
    positive: Port
    negative: Port
    low: Voltage
    high: Voltage
    delay: Time
    rise: Time

    def __post_init__(self) -> None:
        _quantity(self.low, Voltage, "Step low voltage")
        _quantity(self.high, Voltage, "Step high voltage")
        delay = _quantity(self.delay, Time, "Step delay")
        rise = _quantity(self.rise, Time, "Step rise time")
        if delay < 0 or rise <= 0 or not isfinite(delay + rise) or delay + rise <= delay:
            raise InvalidSimulationRequest(
                "Step delay and rise must define a finite rising interval"
            )


type Source = DcVoltage | AcVoltage | StepVoltage


@dataclass(frozen=True, slots=True)
class Bench:
    reference: Port
    sources: tuple[Source, ...] = ()


@dataclass(frozen=True, slots=True)
class VoltageProbe:
    name: str
    positive: Port
    negative: Port | None = None


@dataclass(frozen=True, slots=True)
class SourceCurrent:
    """Current into the positive terminal of a named bench source."""

    name: str
    source: str


type Probe = VoltageProbe | SourceCurrent


@dataclass(frozen=True, slots=True)
class OperatingPoint:
    """Request one DC operating point."""


class AcSpacing(StrEnum):
    LINEAR = "lin"
    DECADE = "dec"


@dataclass(frozen=True, slots=True)
class AcSweep:
    start: Frequency
    stop: Frequency
    points: int
    spacing: AcSpacing = AcSpacing.LINEAR

    def __post_init__(self) -> None:
        start = _quantity(self.start, Frequency, "AC start")
        stop = _quantity(self.stop, Frequency, "AC stop")
        if not 0 < start < stop:
            raise InvalidSimulationRequest("AC frequencies must satisfy 0 < start < stop")
        if not isinstance(self.spacing, AcSpacing):
            raise InvalidSimulationRequest("Invalid AC spacing")
        minimum = 2 if self.spacing is AcSpacing.LINEAR else 1
        if type(self.points) is not int or self.points < minimum:
            raise InvalidSimulationRequest(f"AC point count must be an integer >= {minimum}")


@dataclass(frozen=True, slots=True)
class Transient:
    stop: Time
    step: Time
    max_step: Time

    def __post_init__(self) -> None:
        stop = _quantity(self.stop, Time, "Transient stop")
        step = _quantity(self.step, Time, "Transient output step")
        maximum = _quantity(self.max_step, Time, "Maximum integration step")
        if not (0 < step <= stop and 0 < maximum <= stop):
            raise InvalidSimulationRequest(
                "Transient steps must be positive and no greater than stop"
            )


type Analysis = OperatingPoint | AcSweep | Transient


@dataclass(frozen=True, slots=True)
class RunEvidence:
    netlist: str
    backend_version: str | None
    stdout: str
    stderr: str
    artifacts_dir: Path | None


class SimulationError(RuntimeError):
    """ngspice did not produce a complete, valid result."""

    def __init__(self, message: str, evidence: RunEvidence):
        self.evidence = evidence
        super().__init__(message)


class SimulatorUnavailable(SimulationError):
    """The requested ngspice executable could not be started."""


@dataclass(frozen=True, slots=True)
class OperatingPointResult:
    evidence: RunEvidence
    voltages: Mapping[str, Voltage]
    currents: Mapping[str, Current]

    def voltage(self, name: str) -> Voltage:
        return self.voltages[name]

    def current(self, name: str) -> Current:
        return self.currents[name]


@dataclass(frozen=True, slots=True)
class AcResult:
    evidence: RunEvidence
    frequencies: tuple[Frequency, ...]
    voltages: Mapping[str, tuple[complex, ...]]
    currents: Mapping[str, tuple[complex, ...]]

    def voltage(self, name: str) -> tuple[complex, ...]:
        """Return complex volts."""
        return self.voltages[name]

    def current(self, name: str) -> tuple[complex, ...]:
        """Return complex amperes."""
        return self.currents[name]


@dataclass(frozen=True, slots=True)
class TransientResult:
    evidence: RunEvidence
    times: tuple[Time, ...]
    voltages: Mapping[str, tuple[float, ...]]
    currents: Mapping[str, tuple[float, ...]]

    def voltage(self, name: str) -> tuple[float, ...]:
        """Return volts at the recorded times."""
        return self.voltages[name]

    def current(self, name: str) -> tuple[float, ...]:
        """Return amperes at the recorded times."""
        return self.currents[name]
