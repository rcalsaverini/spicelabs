"""Consumer-defined requirements used by the DSL's static conformance fixtures."""

from dataclasses import dataclass
from typing import Literal, Protocol

from dimensional import Capacitance, Resistance

from circuit import (
    BJT,
    BJTPorts,
    Capacitor,
    ComparatorPorts,
    Connectable,
    DACPorts,
    Definition,
    ElectrolyticCapacitorSpec,
    IdealComparatorSpec,
    IdealOpAmpSpec,
    NonPolarizedCapacitor,
    NonPolarizedCapacitorDef,
    NonPolarizedPorts,
    NPNTransistorSpec,
    OpAmpPorts,
    PolarizedCapacitor,
    PolarizedCapacitorDef,
    PolarizedPorts,
    Port,
    Reified,
    Resistor,
    Timer555Ports,
    TwoTerminalPorts,
)


@dataclass(frozen=True)
class VoltageRegulatorPorts:
    vin: Port
    out: Port
    gnd: Port


@dataclass(frozen=True)
class ThirdPartyPorts:
    vin: Port
    out: Port
    gnd: Port
    monitor: Port


@dataclass(frozen=True)
class WrongPoweredPorts:
    vin: Port
    out: str
    gnd: Port


@dataclass(frozen=True)
class PartialPoweredPorts:
    vin: Port
    out: Port


class PoweredSignalSource(Protocol):
    @property
    def vin(self) -> Port: ...
    @property
    def out(self) -> Port: ...
    @property
    def gnd(self) -> Port: ...


class HasResistance(Protocol):
    @property
    def resistance(self) -> Resistance: ...


def extract_ports[P](value: Connectable[P]) -> P:
    return value.ports


def preserve_powered[P: PoweredSignalSource](value: Connectable[P]) -> Connectable[P]:
    return value


def requires_powered[P: PoweredSignalSource](value: Connectable[P]) -> None: ...
def requires_regulator(value: Connectable[VoltageRegulatorPorts]) -> None: ...
def requires_two_terminals(value: Connectable[TwoTerminalPorts]) -> None: ...
def requires_resistor(value: Resistor) -> None: ...
def requires_capacitor(value: Capacitor) -> None: ...
def requires_nonpolarized(value: NonPolarizedCapacitor) -> None: ...
def requires_polarized(value: PolarizedCapacitor) -> None: ...
def requires_nonpolarized_interface(value: Connectable[NonPolarizedPorts]) -> None: ...
def requires_polarized_interface(value: Connectable[PolarizedPorts]) -> None: ...
def requires_bjt(value: BJT) -> None: ...
def requires_npn(value: Reified[NPNTransistorSpec, BJTPorts]) -> None: ...


def requires_electrolytic[P: TwoTerminalPorts](
    value: Reified[ElectrolyticCapacitorSpec, P],
) -> None: ...


def accepts_capacitor_def(value: Definition[Capacitor]) -> None: ...
def accepts_nonpolarized_def(value: NonPolarizedCapacitorDef) -> None: ...
def accepts_polarized_def(value: PolarizedCapacitorDef) -> None: ...
def accepts_resistor_def(value: Definition[Resistor]) -> None: ...
def accepts_two_terminal_def(value: Definition[Connectable[TwoTerminalPorts]]) -> None: ...
def accepts_bjt_def(value: Definition[BJT]) -> None: ...


def accepts_ideal_opamp(value: Definition[Reified[IdealOpAmpSpec, OpAmpPorts]]) -> None: ...
def accepts_ideal_comparator(
    value: Definition[Reified[IdealComparatorSpec, ComparatorPorts]],
) -> None: ...


def accepts_opamp(value: Definition[Connectable[OpAmpPorts]]) -> None: ...
def accepts_comparator(value: Definition[Connectable[ComparatorPorts]]) -> None: ...
def accepts_timer(value: Definition[Connectable[Timer555Ports]]) -> None: ...


def requires_resistance[D: HasResistance, P](value: Reified[D, P]) -> Resistance:
    return value.definition.resistance


def requires_two_terminal_resistance[D: HasResistance](
    value: Reified[D, TwoTerminalPorts],
) -> Resistance:
    return value.definition.resistance


def nominal_parallel_capacitance(first: Capacitor, second: Capacitor) -> Capacitance:
    return first.definition.capacitance + second.definition.capacitance


def requires_8bits(value: Connectable[DACPorts[Literal[8]]]) -> None: ...


def accepts_any_dac[N: int](value: Connectable[DACPorts[N]]) -> N:
    return value.ports.bits.width
