"""Immutable specifications for the initial shared component vocabulary."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from math import isfinite

from dimensional import Capacitance, Current, Inductance, Power, Quantity, Resistance, Voltage

from ._allocation import instantiate_primitive
from ._core import Connectable, Definition, Port, Reified
from .interfaces import (
    BJTPorts,
    BufferPorts,
    ComparatorPorts,
    ControlledSinkPorts,
    DiodePorts,
    NonPolarizedPorts,
    OpAmpPorts,
    PolarizedPorts,
    Timer555Ports,
    TimerLatchPorts,
    TwoTerminalPorts,
)


def _validate_quantity(
    value: object, expected: type[Quantity], field_name: str, *, optional: bool = False
) -> None:
    if optional and value is None:
        return
    if not isinstance(value, expected):
        raise TypeError(f"{field_name} must be {expected.__name__}")
    if not isfinite(value.value) or value.value <= 0:
        raise ValueError(f"{field_name} must be positive and finite")


def _validate_tolerance(value: object) -> None:
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise TypeError("tolerance must be a fractional number or None")
    if not 0 <= value < 1:
        raise ValueError("tolerance must be finite and in [0, 1)")


def _nonpolarized(port: Callable[[str], Port]) -> NonPolarizedPorts:
    return NonPolarizedPorts(a=port("a"), b=port("b"))


def _bjt(port: Callable[[str], Port]) -> BJTPorts:
    return BJTPorts(base=port("base"), collector=port("collector"), emitter=port("emitter"))


def _opamp(port: Callable[[str], Port]) -> OpAmpPorts:
    return OpAmpPorts(
        non_inverting=port("non_inverting"),
        inverting=port("inverting"),
        out=port("out"),
        vplus=port("vplus"),
        vminus=port("vminus"),
    )


def _comparator(port: Callable[[str], Port]) -> ComparatorPorts:
    return ComparatorPorts(
        non_inverting=port("non_inverting"),
        inverting=port("inverting"),
        out=port("out"),
        vcc=port("vcc"),
        gnd=port("gnd"),
    )


@dataclass(frozen=True, slots=True)
class ResistorSpec:
    resistance: Resistance
    tolerance: float | None = None
    rated_power: Power | None = None

    def __post_init__(self) -> None:
        _validate_quantity(self.resistance, Resistance, "resistance")
        _validate_tolerance(self.tolerance)
        _validate_quantity(self.rated_power, Power, "rated_power", optional=True)

    def instantiate(self, name: str) -> Resistor:
        return instantiate_primitive(name, self, _nonpolarized)


@dataclass(frozen=True, slots=True)
class InductorSpec:
    inductance: Inductance
    tolerance: float | None = None

    def __post_init__(self) -> None:
        _validate_quantity(self.inductance, Inductance, "inductance")
        _validate_tolerance(self.tolerance)

    def instantiate(self, name: str) -> Inductor:
        return instantiate_primitive(name, self, _nonpolarized)


@dataclass(frozen=True, slots=True)
class CapacitorSpec:
    """Metadata common to capacitor technologies, irrespective of polarity."""

    capacitance: Capacitance
    rated_voltage: Voltage | None = None
    tolerance: float | None = None

    def __post_init__(self) -> None:
        _validate_quantity(self.capacitance, Capacitance, "capacitance")
        _validate_quantity(self.rated_voltage, Voltage, "rated_voltage", optional=True)
        _validate_tolerance(self.tolerance)


@dataclass(frozen=True, slots=True)
class CeramicCapacitorSpec(CapacitorSpec):
    dielectric: str | None = None

    def instantiate(self, name: str) -> CeramicCapacitor:
        return instantiate_primitive(name, self, _nonpolarized)


@dataclass(frozen=True, slots=True)
class FilmCapacitorSpec(CapacitorSpec):
    def instantiate(self, name: str) -> FilmCapacitor:
        return instantiate_primitive(name, self, _nonpolarized)


@dataclass(frozen=True, slots=True)
class ElectrolyticCapacitorSpec(CapacitorSpec):
    """Common electrolytic technology metadata."""


@dataclass(frozen=True, slots=True)
class PolarizedElectrolyticCapacitorSpec(ElectrolyticCapacitorSpec):
    def instantiate(self, name: str) -> PolarizedElectrolyticCapacitor:
        return instantiate_primitive(
            name,
            self,
            lambda port: PolarizedPorts(positive=port("positive"), negative=port("negative")),
        )


@dataclass(frozen=True, slots=True)
class BipolarElectrolyticCapacitorSpec(ElectrolyticCapacitorSpec):
    def instantiate(self, name: str) -> BipolarElectrolyticCapacitor:
        return instantiate_primitive(name, self, _nonpolarized)


@dataclass(frozen=True, slots=True)
class DiodeSpec:
    part: str | None = None
    max_reverse_voltage: Voltage | None = None
    max_forward_current: Current | None = None

    def __post_init__(self) -> None:
        _validate_quantity(self.max_reverse_voltage, Voltage, "max_reverse_voltage", optional=True)
        _validate_quantity(self.max_forward_current, Current, "max_forward_current", optional=True)

    def instantiate(self, name: str) -> Diode:
        return instantiate_primitive(
            name, self, lambda port: DiodePorts(anode=port("anode"), cathode=port("cathode"))
        )


@dataclass(frozen=True, slots=True)
class BJTSpec:
    """Metadata shared by NPN and PNP transistor definitions."""

    part: str | None = None


@dataclass(frozen=True, slots=True)
class NPNTransistorSpec(BJTSpec):
    def instantiate(self, name: str) -> NPNTransistor:
        return instantiate_primitive(name, self, _bjt)


@dataclass(frozen=True, slots=True)
class PNPTransistorSpec(BJTSpec):
    def instantiate(self, name: str) -> PNPTransistor:
        return instantiate_primitive(name, self, _bjt)


@dataclass(frozen=True, slots=True)
class IdealOpAmpSpec:
    def instantiate(self, name: str) -> IdealOpAmp:
        return instantiate_primitive(name, self, _opamp)


@dataclass(frozen=True, slots=True)
class OpAmpSpec:
    part: str

    def instantiate(self, name: str) -> PhysicalOpAmp:
        return instantiate_primitive(name, self, _opamp)


@dataclass(frozen=True, slots=True)
class IdealComparatorSpec:
    def instantiate(self, name: str) -> IdealComparator:
        return instantiate_primitive(name, self, _comparator)


@dataclass(frozen=True, slots=True)
class ComparatorSpec:
    part: str

    def instantiate(self, name: str) -> PhysicalComparator:
        return instantiate_primitive(name, self, _comparator)


@dataclass(frozen=True, slots=True)
class IncandescentLampSpec:
    part: str | None = None
    rated_voltage: Voltage | None = None

    def __post_init__(self) -> None:
        _validate_quantity(self.rated_voltage, Voltage, "rated_voltage", optional=True)

    def instantiate(self, name: str) -> IncandescentLamp:
        return instantiate_primitive(name, self, _nonpolarized)


@dataclass(frozen=True, slots=True)
class NE555Spec:
    part: str | None = None

    def instantiate(self, name: str) -> NE555:
        return instantiate_primitive(
            name,
            self,
            lambda port: Timer555Ports(
                vcc=port("vcc"),
                gnd=port("gnd"),
                trigger=port("trigger"),
                threshold=port("threshold"),
                reset=port("reset"),
                control=port("control"),
                discharge=port("discharge"),
                out=port("out"),
            ),
        )


@dataclass(frozen=True, slots=True)
class TimerLatchSpec:
    """Abstract timing latch: active-low reset, trigger set, threshold reset, hold."""

    def instantiate(self, name: str) -> TimerLatch:
        return instantiate_primitive(
            name,
            self,
            lambda port: TimerLatchPorts(
                trigger_set=port("trigger_set"),
                threshold_reset=port("threshold_reset"),
                reset_n=port("reset_n"),
                q=port("q"),
                qbar=port("qbar"),
                vcc=port("vcc"),
                gnd=port("gnd"),
            ),
        )


@dataclass(frozen=True, slots=True)
class OutputBufferSpec:
    """Abstract output buffer."""

    def instantiate(self, name: str) -> OutputBuffer:
        return instantiate_primitive(
            name,
            self,
            lambda port: BufferPorts(
                inp=port("inp"), out=port("out"), vcc=port("vcc"), gnd=port("gnd")
            ),
        )


@dataclass(frozen=True, slots=True)
class ControlledSinkSpec:
    """Abstract active-high controlled sink."""

    def instantiate(self, name: str) -> ControlledSink:
        return instantiate_primitive(
            name,
            self,
            lambda port: ControlledSinkPorts(
                control=port("control"), drain=port("drain"), gnd=port("gnd")
            ),
        )


type Resistor = Reified[ResistorSpec, NonPolarizedPorts]
type Inductor = Reified[InductorSpec, NonPolarizedPorts]
type Capacitor = Reified[CapacitorSpec, TwoTerminalPorts]
type PolarizedCapacitor = Reified[CapacitorSpec, PolarizedPorts]
type NonPolarizedCapacitor = Reified[CapacitorSpec, NonPolarizedPorts]
type CeramicCapacitor = Reified[CeramicCapacitorSpec, NonPolarizedPorts]
type FilmCapacitor = Reified[FilmCapacitorSpec, NonPolarizedPorts]
type PolarizedElectrolyticCapacitor = Reified[PolarizedElectrolyticCapacitorSpec, PolarizedPorts]
type BipolarElectrolyticCapacitor = Reified[BipolarElectrolyticCapacitorSpec, NonPolarizedPorts]
type NonPolarizedCapacitorDef = Definition[NonPolarizedCapacitor]
type PolarizedCapacitorDef = Definition[PolarizedCapacitor]
type Diode = Reified[DiodeSpec, DiodePorts]
type BJT = Reified[BJTSpec, BJTPorts]
type NPNTransistor = Reified[NPNTransistorSpec, BJTPorts]
type PNPTransistor = Reified[PNPTransistorSpec, BJTPorts]
type IdealOpAmp = Reified[IdealOpAmpSpec, OpAmpPorts]
type PhysicalOpAmp = Reified[OpAmpSpec, OpAmpPorts]
type OpAmpDef = Definition[Connectable[OpAmpPorts]]
type IdealComparator = Reified[IdealComparatorSpec, ComparatorPorts]
type PhysicalComparator = Reified[ComparatorSpec, ComparatorPorts]
type ComparatorDef = Definition[Connectable[ComparatorPorts]]
type IncandescentLamp = Reified[IncandescentLampSpec, NonPolarizedPorts]
type NE555 = Reified[NE555Spec, Timer555Ports]
type Timer555Def = Definition[Connectable[Timer555Ports]]
type TimerLatch = Reified[TimerLatchSpec, TimerLatchPorts]
type TimerLatchDef = Definition[Connectable[TimerLatchPorts]]
type OutputBuffer = Reified[OutputBufferSpec, BufferPorts]
type BufferDef = Definition[Connectable[BufferPorts]]
type ControlledSink = Reified[ControlledSinkSpec, ControlledSinkPorts]
type ControlledSinkDef = Definition[Connectable[ControlledSinkPorts]]
