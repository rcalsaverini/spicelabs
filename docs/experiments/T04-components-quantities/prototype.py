"""Disposable T04 component/quantity typing probe.

Not the production circuit implementation: graph scope, builder lifecycle and
electrical behavior are out of scope.  Covers the capacitor technology /
interface matrix and enough component vocabulary for spec §§8.3, 9.1-9.2,
12, 14.2-14.3, 14.5-14.7, 14.10-14.12 and 15.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Generic, Protocol, TypeVar, runtime_checkable

from dimensional import (
    Capacitance,
    Current,
    Inductance,
    Power,
    Resistance,
    Voltage,
)


D_co = TypeVar("D_co", covariant=True)
P_co = TypeVar("P_co", covariant=True)
I_co = TypeVar("I_co", covariant=True)


@dataclass(frozen=True, slots=True, eq=False)
class Port:
    """An occurrence endpoint; graph/scope identity is T01/T07 scope."""


@runtime_checkable
class TwoTerminalPorts(Protocol):
    @property
    def terminals(self) -> tuple[Port, Port]: ...


@dataclass(frozen=True, slots=True)
class NonPolarizedPorts:
    a: Port
    b: Port

    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.a, self.b


@dataclass(frozen=True, slots=True)
class PolarizedPorts:
    positive: Port
    negative: Port

    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.positive, self.negative


@dataclass(frozen=True, slots=True)
class DiodePorts:
    anode: Port
    cathode: Port

    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.anode, self.cathode


@dataclass(frozen=True, slots=True)
class BJTPorts:
    base: Port
    collector: Port
    emitter: Port


@dataclass(frozen=True, slots=True)
class OpAmpPorts:
    non_inverting: Port
    inverting: Port
    out: Port
    vplus: Port
    vminus: Port


@dataclass(frozen=True, slots=True)
class ComparatorPorts:
    non_inverting: Port
    inverting: Port
    out: Port
    vcc: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class Timer555Ports:
    vcc: Port
    gnd: Port
    trigger: Port
    threshold: Port
    reset: Port
    control: Port
    discharge: Port
    out: Port


class Connectable(Protocol[P_co]):
    @property
    def ports(self) -> P_co: ...


class Definition(Protocol[I_co]):
    def instantiate(self, name: str) -> I_co: ...


class HasResistance(Protocol):
    @property
    def resistance(self) -> Resistance: ...


def _class_name(value: object) -> str:
    return type(value).__name__


def _non_polarized_ports() -> NonPolarizedPorts:
    return NonPolarizedPorts(Port(), Port())


def _polarized_ports() -> PolarizedPorts:
    return PolarizedPorts(Port(), Port())


def _diode_ports() -> DiodePorts:
    return DiodePorts(Port(), Port())


def _bjt_ports() -> BJTPorts:
    return BJTPorts(Port(), Port(), Port())


def _op_amp_ports() -> OpAmpPorts:
    return OpAmpPorts(Port(), Port(), Port(), Port(), Port())


def _comparator_ports() -> ComparatorPorts:
    return ComparatorPorts(Port(), Port(), Port(), Port(), Port())


def _timer_ports() -> Timer555Ports:
    return Timer555Ports(
        Port(), Port(), Port(), Port(), Port(), Port(), Port(), Port()
    )


def _declared_port_type(definition: object) -> type[object] | None:
    """Return the nominal occurrence interface declared by a definition.

    This is also the trusted-hook pairing rule: a mismatched D/P pair is
    rejected by Reified construction.  Technology bases without a concrete
    interface (CapacitorSpec, ElectrolyticCapacitorSpec) deliberately return
    None, so they cannot become authoritative occurrences.
    """

    if isinstance(definition, PolarizedElectrolyticCapacitorSpec):
        return PolarizedPorts
    if isinstance(
        definition,
        (
            ResistorSpec,
            InductorSpec,
            CeramicCapacitorSpec,
            FilmCapacitorSpec,
            BipolarElectrolyticCapacitorSpec,
        ),
    ):
        return NonPolarizedPorts
    if isinstance(definition, DiodeSpec):
        return DiodePorts
    if isinstance(definition, BJTSpec):
        return BJTPorts
    if isinstance(definition, (IdealOpAmpSpec, OpAmpSpec, CompositeOpAmpSpec)):
        return OpAmpPorts
    if isinstance(
        definition,
        (IdealComparatorSpec, ComparatorSpec, CompositeComparatorSpec),
    ):
        return ComparatorPorts
    if isinstance(definition, (NE555Spec, NE555Functional)):
        return Timer555Ports
    return None


@dataclass(frozen=True, slots=True)
class Reified(Generic[D_co, P_co]):
    name: str
    definition: D_co
    ports: P_co

    def __post_init__(self) -> None:
        expected = _declared_port_type(self.definition)
        if expected is None:
            raise TypeError(
                f"{_class_name(self.definition)} has no declared occurrence interface"
            )
        if type(self.ports) is not expected:
            raise TypeError(
                f"{_class_name(self.definition)} requires {expected.__name__}; "
                f"got {_class_name(self.ports)}"
            )


def _require_resistance(value: object) -> Resistance:
    if not isinstance(value, Resistance):
        raise TypeError(f"resistance must be Resistance; got {_class_name(value)}")
    return value


def _require_capacitance(value: object) -> Capacitance:
    if not isinstance(value, Capacitance):
        raise TypeError(f"capacitance must be Capacitance; got {_class_name(value)}")
    return value


def _require_inductance(value: object) -> Inductance:
    if not isinstance(value, Inductance):
        raise TypeError(f"inductance must be Inductance; got {_class_name(value)}")
    return value


def _require_optional_voltage(value: object, label: str) -> Voltage | None:
    if value is None:
        return None
    if not isinstance(value, Voltage):
        raise TypeError(f"{label} must be Voltage or None; got {_class_name(value)}")
    return value


def _require_optional_power(value: object, label: str) -> Power | None:
    if value is None:
        return None
    if not isinstance(value, Power):
        raise TypeError(f"{label} must be Power or None; got {_class_name(value)}")
    return value


def _require_optional_current(value: object, label: str) -> Current | None:
    if value is None:
        return None
    if not isinstance(value, Current):
        raise TypeError(f"{label} must be Current or None; got {_class_name(value)}")
    return value


def _positive_finite(
    value: Resistance | Capacitance | Inductance,
    label: str,
) -> None:
    if not isfinite(value.value) or value.value <= 0:
        raise ValueError(f"{label} must be positive and finite")


def _positive_finite_optional(
    value: Voltage | Power | Current | None,
    label: str,
) -> None:
    if value is not None and (not isfinite(value.value) or value.value <= 0):
        raise ValueError(f"{label} must be positive and finite")


def _validate_tolerance(value: object) -> None:
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"tolerance must be a float or None; got {_class_name(value)}")
    tolerance = float(value)
    if not isfinite(tolerance) or not 0 <= tolerance < 1:
        raise ValueError("tolerance must be finite and in [0, 1)")


@dataclass(frozen=True, slots=True)
class ResistorSpec:
    resistance: Resistance
    tolerance: float | None = None
    rated_power: Power | None = None

    def __post_init__(self) -> None:
        _positive_finite(_require_resistance(self.resistance), "resistance")
        _validate_tolerance(self.tolerance)
        _positive_finite_optional(
            _require_optional_power(self.rated_power, "rated_power"),
            "rated_power",
        )

    def instantiate(self, name: str) -> Resistor:
        return Reified(name, self, _non_polarized_ports())


@dataclass(frozen=True, slots=True)
class InductorSpec:
    inductance: Inductance
    tolerance: float | None = None

    def __post_init__(self) -> None:
        _positive_finite(_require_inductance(self.inductance), "inductance")
        _validate_tolerance(self.tolerance)

    def instantiate(self, name: str) -> Inductor:
        return Reified(name, self, _non_polarized_ports())


@dataclass(frozen=True, slots=True)
class CapacitorSpec:
    capacitance: Capacitance
    rated_voltage: Voltage | None = None
    tolerance: float | None = None

    def __post_init__(self) -> None:
        _positive_finite(_require_capacitance(self.capacitance), "capacitance")
        _positive_finite_optional(
            _require_optional_voltage(self.rated_voltage, "rated_voltage"),
            "rated_voltage",
        )
        _validate_tolerance(self.tolerance)


@dataclass(frozen=True, slots=True)
class CeramicCapacitorSpec(CapacitorSpec):
    dielectric: str | None = None

    def instantiate(self, name: str) -> CeramicCapacitor:
        return Reified(name, self, _non_polarized_ports())


@dataclass(frozen=True, slots=True)
class FilmCapacitorSpec(CapacitorSpec):
    def instantiate(self, name: str) -> FilmCapacitor:
        return Reified(name, self, _non_polarized_ports())


@dataclass(frozen=True, slots=True)
class ElectrolyticCapacitorSpec(CapacitorSpec):
    """Nominal family; it deliberately does not commit to one interface."""


@dataclass(frozen=True, slots=True)
class PolarizedElectrolyticCapacitorSpec(ElectrolyticCapacitorSpec):
    def instantiate(self, name: str) -> PolarizedElectrolyticCapacitor:
        return Reified(name, self, _polarized_ports())


@dataclass(frozen=True, slots=True)
class BipolarElectrolyticCapacitorSpec(ElectrolyticCapacitorSpec):
    def instantiate(self, name: str) -> BipolarElectrolyticCapacitor:
        return Reified(name, self, _non_polarized_ports())


@dataclass(frozen=True, slots=True)
class DiodeSpec:
    part: str | None = None
    max_reverse_voltage: Voltage | None = None
    max_forward_current: Current | None = None

    def __post_init__(self) -> None:
        _positive_finite_optional(
            _require_optional_voltage(
                self.max_reverse_voltage, "max_reverse_voltage"
            ),
            "max_reverse_voltage",
        )
        _positive_finite_optional(
            _require_optional_current(
                self.max_forward_current, "max_forward_current"
            ),
            "max_forward_current",
        )

    def instantiate(self, name: str) -> Diode:
        return Reified(name, self, _diode_ports())


@dataclass(frozen=True, slots=True)
class BJTSpec:
    part: str | None = None

    def instantiate(self, name: str) -> BJT:
        return Reified(name, self, _bjt_ports())


@dataclass(frozen=True, slots=True)
class NPNTransistorSpec(BJTSpec):
    def instantiate(self, name: str) -> NPNTransistor:
        return Reified(name, self, _bjt_ports())


@dataclass(frozen=True, slots=True)
class PNPTransistorSpec(BJTSpec):
    def instantiate(self, name: str) -> PNPTransistor:
        return Reified(name, self, _bjt_ports())


@dataclass(frozen=True, slots=True)
class IdealOpAmpSpec:
    def instantiate(self, name: str) -> IdealOpAmp:
        return Reified(name, self, _op_amp_ports())


@dataclass(frozen=True, slots=True)
class OpAmpSpec:
    part: str

    def instantiate(self, name: str) -> PhysicalOpAmp:
        return Reified(name, self, _op_amp_ports())


@dataclass(frozen=True, slots=True)
class CompositeOpAmpSpec:
    """Stand-in for a compatible composite op-amp definition (no internals)."""

    def instantiate(self, name: str) -> CompositeOpAmp:
        return Reified(name, self, _op_amp_ports())


@dataclass(frozen=True, slots=True)
class IdealComparatorSpec:
    def instantiate(self, name: str) -> IdealComparator:
        return Reified(name, self, _comparator_ports())


@dataclass(frozen=True, slots=True)
class ComparatorSpec:
    part: str

    def instantiate(self, name: str) -> PhysicalComparator:
        return Reified(name, self, _comparator_ports())


@dataclass(frozen=True, slots=True)
class CompositeComparatorSpec:
    """Stand-in for a compatible composite comparator definition."""

    def instantiate(self, name: str) -> CompositeComparator:
        return Reified(name, self, _comparator_ports())


@dataclass(frozen=True, slots=True)
class NE555Spec:
    part: str = "NE555"

    def instantiate(self, name: str) -> NE555:
        return Reified(name, self, _timer_ports())


@dataclass(frozen=True, slots=True)
class NE555Functional:
    """Stand-in for the §14.11 functional composite (internals out of scope)."""

    def instantiate(self, name: str) -> FunctionalTimer555:
        return Reified(name, self, _timer_ports())


type Resistor = Reified[ResistorSpec, NonPolarizedPorts]
type Inductor = Reified[InductorSpec, NonPolarizedPorts]
type Capacitor = Reified[CapacitorSpec, TwoTerminalPorts]
type PolarizedCapacitor = Reified[CapacitorSpec, PolarizedPorts]
type NonPolarizedCapacitor = Reified[CapacitorSpec, NonPolarizedPorts]
type CeramicCapacitor = Reified[CeramicCapacitorSpec, NonPolarizedPorts]
type FilmCapacitor = Reified[FilmCapacitorSpec, NonPolarizedPorts]
type PolarizedElectrolyticCapacitor = Reified[
    PolarizedElectrolyticCapacitorSpec, PolarizedPorts
]
type BipolarElectrolyticCapacitor = Reified[
    BipolarElectrolyticCapacitorSpec, NonPolarizedPorts
]
type NonPolarizedCapacitorDef = Definition[NonPolarizedCapacitor]
type PolarizedCapacitorDef = Definition[PolarizedCapacitor]
type Diode = Reified[DiodeSpec, DiodePorts]
type BJT = Reified[BJTSpec, BJTPorts]
type NPNTransistor = Reified[NPNTransistorSpec, BJTPorts]
type PNPTransistor = Reified[PNPTransistorSpec, BJTPorts]
type IdealOpAmp = Reified[IdealOpAmpSpec, OpAmpPorts]
type PhysicalOpAmp = Reified[OpAmpSpec, OpAmpPorts]
type CompositeOpAmp = Reified[CompositeOpAmpSpec, OpAmpPorts]
type OpAmpDef = Definition[Connectable[OpAmpPorts]]
type IdealComparator = Reified[IdealComparatorSpec, ComparatorPorts]
type PhysicalComparator = Reified[ComparatorSpec, ComparatorPorts]
type CompositeComparator = Reified[CompositeComparatorSpec, ComparatorPorts]
type ComparatorDef = Definition[Connectable[ComparatorPorts]]
type NE555 = Reified[NE555Spec, Timer555Ports]
type FunctionalTimer555 = Reified[NE555Functional, Timer555Ports]
type Timer555Def = Definition[Connectable[Timer555Ports]]


@dataclass(frozen=True, slots=True)
class FilterParts:
    resistor: Resistor
    capacitor: NonPolarizedCapacitor


@dataclass(frozen=True, slots=True)
class RlcParts:
    resistor: Resistor
    inductor: Inductor
    capacitor: NonPolarizedCapacitor


@dataclass(frozen=True, slots=True)
class AstableParts:
    timer: Connectable[Timer555Ports]
    ra: Resistor
    rb: Resistor
    timing_cap: PolarizedCapacitor
    control_cap: NonPolarizedCapacitor


def instantiate_definition[I](name: str, definition: Definition[I]) -> I:
    return definition.instantiate(name)


def requires_resistor(resistor: Resistor) -> ResistorSpec:
    return resistor.definition


def requires_inductor(inductor: Inductor) -> InductorSpec:
    return inductor.definition


def requires_diode(diode: Diode) -> DiodeSpec:
    return diode.definition


def requires_capacitor(capacitor: Capacitor) -> CapacitorSpec:
    return capacitor.definition


def requires_polarized(capacitor: PolarizedCapacitor) -> PolarizedPorts:
    return capacitor.ports


def requires_nonpolarized(capacitor: NonPolarizedCapacitor) -> NonPolarizedPorts:
    return capacitor.ports


def requires_nonpolarized_interface(
    connectable: Connectable[NonPolarizedPorts],
) -> NonPolarizedPorts:
    return connectable.ports


def requires_polarized_interface(
    connectable: Connectable[PolarizedPorts],
) -> PolarizedPorts:
    return connectable.ports


def requires_two_terminals(
    connectable: Connectable[TwoTerminalPorts],
) -> tuple[Port, Port]:
    return connectable.ports.terminals


def requires_two_terminal_resistive[D: HasResistance](
    component: Reified[D, TwoTerminalPorts],
) -> Resistance:
    return component.definition.resistance


def requires_electrolytic[P: TwoTerminalPorts](
    capacitor: Reified[ElectrolyticCapacitorSpec, P],
) -> ElectrolyticCapacitorSpec:
    return capacitor.definition


def requires_bjt(transistor: BJT) -> BJTSpec:
    return transistor.definition


def requires_npn(transistor: NPNTransistor) -> NPNTransistorSpec:
    return transistor.definition


def requires_pnp(transistor: PNPTransistor) -> PNPTransistorSpec:
    return transistor.definition


def requires_ideal_opamp(definition: Definition[IdealOpAmp]) -> None:
    pass


def requires_ideal_comparator(definition: Definition[IdealComparator]) -> None:
    pass


def requires_opamp(definition: OpAmpDef) -> None:
    pass


def requires_comparator(definition: ComparatorDef) -> None:
    pass


def requires_timer555(definition: Timer555Def) -> None:
    pass


def opamp_ports(definition: OpAmpDef) -> OpAmpPorts:
    return definition.instantiate("U1").ports


def comparator_ports(definition: ComparatorDef) -> ComparatorPorts:
    return definition.instantiate("U1").ports


def timer555_ports(definition: Timer555Def) -> Timer555Ports:
    return definition.instantiate("U1").ports


def nominal_parallel_capacitance(c1: Capacitor, c2: Capacitor) -> Capacitance:
    return c1.definition.capacitance + c2.definition.capacitance


def _is_capacitor_spec(value: object) -> bool:
    return isinstance(value, CapacitorSpec)


def accept_non_polarized(
    definition: NonPolarizedCapacitorDef,
) -> NonPolarizedCapacitor:
    occurrence = definition.instantiate("C1")
    ports_value: object = occurrence.ports
    if (
        not _is_capacitor_spec(occurrence.definition)
        or type(ports_value) is not NonPolarizedPorts
    ):
        raise TypeError("factory requires a non-polarized capacitor definition")
    return occurrence


def accept_polarized(definition: PolarizedCapacitorDef) -> PolarizedCapacitor:
    occurrence = definition.instantiate("C1")
    ports_value: object = occurrence.ports
    if (
        not _is_capacitor_spec(occurrence.definition)
        or type(ports_value) is not PolarizedPorts
    ):
        raise TypeError("factory requires a polarized capacitor definition")
    return occurrence


def rc_lowpass_design(
    resistor: ResistorSpec,
    capacitor: NonPolarizedCapacitorDef,
) -> FilterParts:
    """§14.2/§14.3 input contract, without topology or simulation."""

    return FilterParts(
        resistor=resistor.instantiate("R1"),
        capacitor=accept_non_polarized(capacitor),
    )


def rlc_lowpass_design(
    resistor: ResistorSpec,
    inductor: InductorSpec,
    capacitor: NonPolarizedCapacitorDef,
) -> RlcParts:
    """§14.3 input contract: same non-polarized capacitor restriction."""

    return RlcParts(
        resistor=resistor.instantiate("R1"),
        inductor=inductor.instantiate("L1"),
        capacitor=accept_non_polarized(capacitor),
    )


def half_wave_reservoir(reservoir: PolarizedCapacitorDef) -> PolarizedCapacitor:
    """§14.5/§14.6 reservoir input contract."""

    return accept_polarized(reservoir)


def npn_stage(transistor: NPNTransistorSpec) -> NPNTransistor:
    """§14.7 NPN-only input contract."""

    return transistor.instantiate("Q1")


def pnp_stage(transistor: PNPTransistorSpec) -> PNPTransistor:
    return transistor.instantiate("Q1")


def timer555_astable_parts(
    timer: Timer555Def,
    ra: ResistorSpec,
    rb: ResistorSpec,
    timing_cap: PolarizedCapacitorDef,
    control_cap: NonPolarizedCapacitorDef,
) -> AstableParts:
    """§14.12 substitution contract for IC and composite timer definitions."""

    return AstableParts(
        timer=timer.instantiate("U1"),
        ra=ra.instantiate("RA"),
        rb=rb.instantiate("RB"),
        timing_cap=accept_polarized(timing_cap),
        control_cap=accept_non_polarized(control_cap),
    )
