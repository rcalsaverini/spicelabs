"""Typing-only T05 reference DSL surface.

This is a disposable proof for builder/build inference and the section 14
reference factory signatures. It deliberately implements only enough runtime
bookkeeping to execute the reference factory bodies. Scope validation, graph
algorithms, interface reification traversal and component semantics belong to
T01/T03/T04/T06/T07/T08; see T05 ``report.md`` for the precise boundary.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field, fields, is_dataclass
from types import TracebackType
from typing import Generic, Literal, Protocol, Self, TypeGuard, TypeVar, overload

from dimensional import (
    Capacitance,
    Inductance,
    Power,
    Resistance,
    Voltage,
    kOhm,
)

# Explicit covariant TypeVars: Pyright 1.1.414 and ty 1.5.0 treat PEP 695
# dataclass type parameters as invariant even for frozen read-only fields.
# T02/T06 own the complete variance matrix; T05 needs sound covariance for
# Definition[Connectable[P]] and the capacitor definition aliases.
P_co = TypeVar("P_co", covariant=True)
I_co = TypeVar("I_co", covariant=True)
D_co = TypeVar("D_co", covariant=True)
N_co = TypeVar("N_co", bound=int, covariant=True)

# ---------------------------------------------------------------------------
# Ports and interfaces (sections 5.1-5.3, 9.2 and 14)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Port:
    """Common nominal annotation for declaration handles and occurrence endpoints.

    Section 5.2 / 16.2 deliberately keep one nominal ``Port`` surface; role and
    scope are runtime responsibilities. Identity is an internal object so
    distinct occurrences never compare equal merely because their local names do.
    """

    name: str
    _identity: object = field(default_factory=object, init=False, repr=False)

    def __deepcopy__(self, _memo: dict[int, object]) -> Port:
        # Reification must produce fresh endpoint handles. Full interface
        # traversal and alias handling are T08's responsibility.
        return Port(self.name)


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


@dataclass(frozen=True, slots=True)
class TimerLatchPorts:
    trigger_set: Port
    threshold_reset: Port
    reset_n: Port
    q: Port
    qbar: Port
    vcc: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class BufferPorts:
    inp: Port
    out: Port
    vcc: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class ControlledSinkPorts:
    control: Port
    drain: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class DividerPorts:
    vin: Port
    out: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class FilterPorts:
    vin: Port
    out: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class BridgePorts:
    excitation_positive: Port
    excitation_negative: Port
    sense_positive: Port
    sense_negative: Port


@dataclass(frozen=True, slots=True)
class RectifierPorts:
    ac1: Port
    ac2: Port
    dc_positive: Port
    dc_negative: Port


@dataclass(frozen=True, slots=True)
class AmplifierPorts:
    vin: Port
    out: Port
    vcc: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class DualSupplyOscillatorPorts:
    vplus: Port
    vminus: Port
    ref: Port
    out: Port


@dataclass(frozen=True, slots=True)
class ChargePumpPorts:
    vin: Port
    clock: Port
    out: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class AstablePorts:
    vcc: Port
    gnd: Port
    out: Port


@dataclass(frozen=True, slots=True)
class PassThroughPorts:
    vin: Port
    vout: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class VoltageRegulatorPorts:
    vin: Port
    out: Port
    gnd: Port


class PoweredSignalSource(Protocol):
    @property
    def vin(self) -> Port: ...

    @property
    def out(self) -> Port: ...

    @property
    def gnd(self) -> Port: ...


def _checked_width(width: object) -> int:
    """Runtime cardinality guard; static typing cannot prove tuple length."""

    if type(width) is not int:
        raise ValueError("Width must be a positive integer")
    if width < 1:
        raise ValueError("Width must be a positive integer")
    return width


@dataclass(frozen=True, slots=True)
class PortVector(Generic[P_co, N_co]):
    width: N_co
    ports: tuple[P_co, ...]

    def __post_init__(self) -> None:
        _checked_width(self.width)
        if len(self.ports) != self.width:
            raise ValueError("Port-vector cardinality mismatch")


@dataclass(frozen=True, slots=True)
class DACPorts(Generic[N_co]):
    bits: PortVector[Port, N_co]  # explicitly MSB first in the reference ladder
    out: Port
    gnd: Port


# ---------------------------------------------------------------------------
# Core type system (sections 3.1, 8.1-8.3)
# ---------------------------------------------------------------------------


class Connectable(Protocol[P_co]):
    @property
    def ports(self) -> P_co: ...


class Definition(Protocol[I_co]):
    def instantiate(self, name: str) -> I_co: ...


@dataclass(frozen=True, slots=True)
class Reified(Generic[D_co, P_co]):
    name: str
    definition: D_co
    ports: P_co
    _children: tuple[Connectable[object], ...] = ()
    _path: tuple[str, ...] = ()


type BlockInstance[P] = Reified[Block[P], P]


@dataclass(frozen=True, slots=True)
class _Child:
    name: str
    definition: Definition[Connectable[object]]


@dataclass(frozen=True, slots=True)
class Block(Generic[P_co]):
    _ports: P_co
    _children: tuple[_Child, ...] = ()

    def instantiate(self, name: str) -> BlockInstance[P_co]:
        children: tuple[Connectable[object], ...] = tuple(
            child.definition.instantiate(f"{name}.{child.name}") for child in self._children
        )
        return _make_reified(name, self, deepcopy(self._ports), children)


def _make_reified[D, P](
    name: str,
    definition: D,
    ports: P,
    children: tuple[Connectable[object], ...] = (),
) -> Reified[D, P]:
    return Reified(
        name=name.rsplit(".", 1)[-1],
        definition=definition,
        ports=ports,
        _children=children,
        _path=tuple(name.split(".")),
    )


@dataclass(frozen=True, slots=True)
class Net:
    name: str
    endpoints: tuple[Port, ...]


def _collect_ports(value: object) -> set[Port]:
    """Collect direct Port leaves for T05's minimal build-completeness guard.

    This deliberately ignores foreign scopes, duplicates, roles and unknown
    containers; those are runtime validation responsibilities of T07/T08.
    """

    found: set[Port] = set()
    _walk_ports(value, found)
    return found


def _is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return isinstance(value, tuple)


def _walk_ports(value: object, found: set[Port]) -> None:
    if isinstance(value, Port):
        found.add(value)
        return
    if _is_tuple(value):
        for item in value:
            _walk_ports(item, found)
        return
    if is_dataclass(value) and not isinstance(value, type):
        for field_info in fields(value):
            _walk_ports(getattr(value, field_info.name), found)


class BlockBuilder:
    """Minimal construction state for factory bodies.

    Only local names/registration, T05's build-completeness guard and fresh
    handles are stubbed here. Full validation is deliberately out of scope.
    """

    def __init__(self) -> None:
        self._children: list[_Child] = []
        self._child_ports: set[Port] = set()
        self._assigned_ports: set[Port] = set()
        self._built = False

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        pass

    def instantiate[I: Connectable[object]](self, name: str, definition: Definition[I]) -> I:
        if self._built:
            raise RuntimeError("builder is already built")
        occurrence = definition.instantiate(name)
        self._child_ports |= _collect_ports(occurrence.ports)
        self._children.append(_Child(name, definition))
        return occurrence

    def net(self, name: str, *endpoints: Port) -> Net:
        if not endpoints:
            raise ValueError("a net requires at least one endpoint")
        for endpoint in endpoints:
            self._assigned_ports.add(endpoint)
        return Net(name, endpoints)

    def no_connect(self, endpoint: Port) -> None:
        self._assigned_ports.add(endpoint)

    def expose(self, net: Net) -> Port:
        return Port(net.name)

    def build[P](self, *, ports: P) -> Block[P]:
        if self._built:
            raise RuntimeError("builder is already built")
        missing = self._child_ports - self._assigned_ports
        if missing:
            names = sorted(port.name for port in missing)
            raise ValueError(f"unassigned local terminals: {', '.join(names)}")
        self._built = True
        return Block(ports, tuple(self._children))


def extract_ports[P](connectable: Connectable[P]) -> P:
    return connectable.ports


# ---------------------------------------------------------------------------
# Primitive component specifications and aliases (section 9)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ResistorSpec:
    resistance: Resistance
    tolerance: float | None = None
    rated_power: Power | None = None

    def instantiate(self, name: str) -> Resistor:
        return _make_reified(name, self, NonPolarizedPorts(Port("a"), Port("b")))


@dataclass(frozen=True, slots=True)
class InductorSpec:
    inductance: Inductance
    tolerance: float | None = None

    def instantiate(self, name: str) -> Inductor:
        return _make_reified(name, self, NonPolarizedPorts(Port("a"), Port("b")))


@dataclass(frozen=True, slots=True)
class CapacitorSpec:
    capacitance: Capacitance
    rated_voltage: Voltage | None = None
    tolerance: float | None = None


@dataclass(frozen=True, slots=True)
class CeramicCapacitorSpec(CapacitorSpec):
    dielectric: str | None = None

    def instantiate(self, name: str) -> CeramicCapacitor:
        return _make_reified(name, self, NonPolarizedPorts(Port("a"), Port("b")))


@dataclass(frozen=True, slots=True)
class FilmCapacitorSpec(CapacitorSpec):
    def instantiate(self, name: str) -> FilmCapacitor:
        return _make_reified(name, self, NonPolarizedPorts(Port("a"), Port("b")))


@dataclass(frozen=True, slots=True)
class ElectrolyticCapacitorSpec(CapacitorSpec):
    """Nominal technology base; concrete variants choose their interface."""


@dataclass(frozen=True, slots=True)
class PolarizedElectrolyticCapacitorSpec(ElectrolyticCapacitorSpec):
    def instantiate(self, name: str) -> PolarizedElectrolyticCapacitor:
        return _make_reified(name, self, PolarizedPorts(Port("positive"), Port("negative")))


@dataclass(frozen=True, slots=True)
class BipolarElectrolyticCapacitorSpec(ElectrolyticCapacitorSpec):
    def instantiate(self, name: str) -> BipolarElectrolyticCapacitor:
        return _make_reified(name, self, NonPolarizedPorts(Port("a"), Port("b")))


@dataclass(frozen=True, slots=True)
class DiodeSpec:
    part: str | None = None
    max_reverse_voltage: Voltage | None = None

    def instantiate(self, name: str) -> Diode:
        return _make_reified(name, self, DiodePorts(Port("anode"), Port("cathode")))


@dataclass(frozen=True, slots=True)
class BJTSpec:
    part: str | None = None


@dataclass(frozen=True, slots=True)
class NPNTransistorSpec(BJTSpec):
    def instantiate(self, name: str) -> NPNTransistor:
        return _make_reified(
            name,
            self,
            BJTPorts(Port("base"), Port("collector"), Port("emitter")),
        )


@dataclass(frozen=True, slots=True)
class PNPTransistorSpec(BJTSpec):
    def instantiate(self, name: str) -> PNPTransistor:
        return _make_reified(
            name,
            self,
            BJTPorts(Port("base"), Port("collector"), Port("emitter")),
        )


@dataclass(frozen=True, slots=True)
class IdealOpAmpSpec:
    def instantiate(self, name: str) -> IdealOpAmp:
        return _make_reified(
            name,
            self,
            OpAmpPorts(
                Port("non_inverting"),
                Port("inverting"),
                Port("out"),
                Port("vplus"),
                Port("vminus"),
            ),
        )


@dataclass(frozen=True, slots=True)
class OpAmpSpec:
    part: str

    def instantiate(self, name: str) -> PhysicalOpAmp:
        return _make_reified(
            name,
            self,
            OpAmpPorts(
                Port("non_inverting"),
                Port("inverting"),
                Port("out"),
                Port("vplus"),
                Port("vminus"),
            ),
        )


@dataclass(frozen=True, slots=True)
class IdealComparatorSpec:
    def instantiate(self, name: str) -> IdealComparator:
        return _make_reified(
            name,
            self,
            ComparatorPorts(
                Port("non_inverting"),
                Port("inverting"),
                Port("out"),
                Port("vcc"),
                Port("gnd"),
            ),
        )


@dataclass(frozen=True, slots=True)
class ComparatorSpec:
    part: str

    def instantiate(self, name: str) -> PhysicalComparator:
        return _make_reified(
            name,
            self,
            ComparatorPorts(
                Port("non_inverting"),
                Port("inverting"),
                Port("out"),
                Port("vcc"),
                Port("gnd"),
            ),
        )


@dataclass(frozen=True, slots=True)
class IncandescentLampSpec:
    part: str | None = None
    rated_voltage: Voltage | None = None

    def instantiate(self, name: str) -> IncandescentLamp:
        return _make_reified(name, self, NonPolarizedPorts(Port("a"), Port("b")))


@dataclass(frozen=True, slots=True)
class NE555Spec:
    part: str | None = None

    def instantiate(self, name: str) -> NE555:
        return _make_reified(
            name,
            self,
            Timer555Ports(
                Port("vcc"),
                Port("gnd"),
                Port("trigger"),
                Port("threshold"),
                Port("reset"),
                Port("control"),
                Port("discharge"),
                Port("out"),
            ),
        )


@dataclass(frozen=True, slots=True)
class TimerLatchSpec:
    def instantiate(self, name: str) -> TimerLatch:
        return _make_reified(
            name,
            self,
            TimerLatchPorts(
                Port("trigger_set"),
                Port("threshold_reset"),
                Port("reset_n"),
                Port("q"),
                Port("qbar"),
                Port("vcc"),
                Port("gnd"),
            ),
        )


@dataclass(frozen=True, slots=True)
class OutputBufferSpec:
    def instantiate(self, name: str) -> OutputBuffer:
        return _make_reified(
            name,
            self,
            BufferPorts(Port("inp"), Port("out"), Port("vcc"), Port("gnd")),
        )


@dataclass(frozen=True, slots=True)
class ControlledSinkSpec:
    def instantiate(self, name: str) -> ControlledSink:
        return _make_reified(
            name,
            self,
            ControlledSinkPorts(Port("control"), Port("drain"), Port("gnd")),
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


# ---------------------------------------------------------------------------
# Shared typed consumer probes (sections 8.1-8.7, 15.1-15.2)
# ---------------------------------------------------------------------------


def requires_resistor(value: Resistor) -> Resistor:
    return value


def requires_capacitor(value: Capacitor) -> Capacitor:
    return value


def requires_polarized(value: PolarizedCapacitor) -> PolarizedCapacitor:
    return value


def requires_nonpolarized(value: NonPolarizedCapacitor) -> NonPolarizedCapacitor:
    return value


def requires_two_terminals(
    value: Connectable[TwoTerminalPorts],
) -> tuple[Port, Port]:
    return value.ports.terminals


def requires_regulator(value: Connectable[VoltageRegulatorPorts]) -> None:
    pass


def requires_powered[P: PoweredSignalSource](value: Connectable[P]) -> None:
    pass


def requires_8bits(dac: Connectable[DACPorts[Literal[8]]]) -> None:
    pass


def accepts_any_dac[N: int](dac: Connectable[DACPorts[N]]) -> N:
    return dac.ports.bits.width


# ---------------------------------------------------------------------------
# Reference factories (section 14, plus section 7/10/11 helpers)
# ---------------------------------------------------------------------------


def voltage_divider(top: ResistorSpec, bottom: ResistorSpec) -> Block[DividerPorts]:
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", top)
        r2 = b.instantiate("R2", bottom)

        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, r2.ports.a)
        gnd = b.net("gnd", r2.ports.b)

        return b.build(
            ports=DividerPorts(
                vin=b.expose(vin),
                out=b.expose(out),
                gnd=b.expose(gnd),
            )
        )


def rc_lowpass(
    resistor: ResistorSpec,
    capacitor: NonPolarizedCapacitorDef,
) -> Block[FilterPorts]:
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", resistor)
        c1 = b.instantiate("C1", capacitor)
        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, c1.ports.a)
        gnd = b.net("gnd", c1.ports.b)
        return b.build(
            ports=FilterPorts(
                vin=b.expose(vin),
                out=b.expose(out),
                gnd=b.expose(gnd),
            )
        )


def rlc_lowpass(
    resistor: ResistorSpec,
    inductor: InductorSpec,
    capacitor: NonPolarizedCapacitorDef,
) -> Block[FilterPorts]:
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", resistor)
        l1 = b.instantiate("L1", inductor)
        c1 = b.instantiate("C1", capacitor)
        vin = b.net("vin", r1.ports.a)
        b.net("rl_junction", r1.ports.b, l1.ports.a)
        out = b.net("out", l1.ports.b, c1.ports.a)
        gnd = b.net("gnd", c1.ports.b)
        return b.build(
            ports=FilterPorts(
                vin=b.expose(vin),
                out=b.expose(out),
                gnd=b.expose(gnd),
            )
        )


def wheatstone_bridge(
    r1: ResistorSpec,
    r2: ResistorSpec,
    r3: ResistorSpec,
    r4: ResistorSpec,
) -> Block[BridgePorts]:
    with BlockBuilder() as b:
        left = b.instantiate("LEFT", voltage_divider(r1, r2))
        right = b.instantiate("RIGHT", voltage_divider(r3, r4))
        ep = b.net("exc_positive", left.ports.vin, right.ports.vin)
        en = b.net("exc_negative", left.ports.gnd, right.ports.gnd)
        sp = b.net("sense_positive", left.ports.out)
        sn = b.net("sense_negative", right.ports.out)
        return b.build(
            ports=BridgePorts(
                excitation_positive=b.expose(ep),
                excitation_negative=b.expose(en),
                sense_positive=b.expose(sp),
                sense_negative=b.expose(sn),
            )
        )


def half_wave_rectifier(
    diode: DiodeSpec,
    reservoir: PolarizedCapacitorDef,
    load: ResistorSpec,
) -> Block[RectifierPorts]:
    with BlockBuilder() as b:
        d1 = b.instantiate("D1", diode)
        c1 = b.instantiate("C1", reservoir)
        rl = b.instantiate("RL", load)
        ac1 = b.net("ac1", d1.ports.anode)
        p = b.net("positive", d1.ports.cathode, c1.ports.positive, rl.ports.a)
        n = b.net("negative", c1.ports.negative, rl.ports.b)
        return b.build(
            ports=RectifierPorts(
                ac1=b.expose(ac1),
                ac2=b.expose(n),
                dc_positive=b.expose(p),
                dc_negative=b.expose(n),
            )
        )


def full_wave_rectifier(
    diode: DiodeSpec,
    reservoir: PolarizedCapacitorDef,
    load: ResistorSpec,
) -> Block[RectifierPorts]:
    with BlockBuilder() as b:
        d1 = b.instantiate("D1", diode)
        d2 = b.instantiate("D2", diode)
        d3 = b.instantiate("D3", diode)
        d4 = b.instantiate("D4", diode)
        c1 = b.instantiate("C1", reservoir)
        rl = b.instantiate("RL", load)

        ac1 = b.net("ac1", d1.ports.anode, d3.ports.cathode)
        ac2 = b.net("ac2", d2.ports.anode, d4.ports.cathode)
        p = b.net(
            "positive",
            d1.ports.cathode,
            d2.ports.cathode,
            c1.ports.positive,
            rl.ports.a,
        )
        n = b.net(
            "negative",
            d3.ports.anode,
            d4.ports.anode,
            c1.ports.negative,
            rl.ports.b,
        )
        return b.build(
            ports=RectifierPorts(
                ac1=b.expose(ac1),
                ac2=b.expose(ac2),
                dc_positive=b.expose(p),
                dc_negative=b.expose(n),
            )
        )


def common_emitter(
    transistor: NPNTransistorSpec,
    bias_top: ResistorSpec,
    bias_bottom: ResistorSpec,
    collector: ResistorSpec,
    emitter: ResistorSpec,
    input_cap: NonPolarizedCapacitorDef,
    output_cap: NonPolarizedCapacitorDef,
) -> Block[AmplifierPorts]:
    with BlockBuilder() as b:
        bias = b.instantiate("BIAS", voltage_divider(bias_top, bias_bottom))
        q1 = b.instantiate("Q1", transistor)
        rc = b.instantiate("RC", collector)
        re = b.instantiate("RE", emitter)
        cin = b.instantiate("CIN", input_cap)
        cout = b.instantiate("COUT", output_cap)

        vcc = b.net("vcc", bias.ports.vin, rc.ports.a)
        gnd = b.net("gnd", bias.ports.gnd, re.ports.b)
        b.net("base", bias.ports.out, q1.ports.base, cin.ports.b)
        b.net("collector", rc.ports.b, q1.ports.collector, cout.ports.a)
        b.net("emitter", q1.ports.emitter, re.ports.a)
        vin = b.net("vin", cin.ports.a)
        out = b.net("out", cout.ports.b)

        return b.build(
            ports=AmplifierPorts(
                vin=b.expose(vin),
                out=b.expose(out),
                vcc=b.expose(vcc),
                gnd=b.expose(gnd),
            )
        )


def wien_bridge_oscillator(
    opamp: OpAmpDef,
    frequency_resistor: ResistorSpec,
    frequency_capacitor: NonPolarizedCapacitorDef,
    feedback_resistor: ResistorSpec,
    lamp: IncandescentLampSpec,
) -> Block[DualSupplyOscillatorPorts]:
    with BlockBuilder() as b:
        u1 = b.instantiate("U1", opamp)
        rs = b.instantiate("RS", frequency_resistor)
        cs = b.instantiate("CS", frequency_capacitor)
        rp = b.instantiate("RP", frequency_resistor)
        cp = b.instantiate("CP", frequency_capacitor)
        rf = b.instantiate("RF", feedback_resistor)
        rg = b.instantiate("LAMP", lamp)

        out = b.net("out", u1.ports.out, rs.ports.a, rf.ports.a)
        b.net("series_rc", rs.ports.b, cs.ports.a)
        b.net(
            "positive_feedback",
            cs.ports.b,
            rp.ports.a,
            cp.ports.a,
            u1.ports.non_inverting,
        )
        b.net("negative_feedback", rf.ports.b, rg.ports.a, u1.ports.inverting)
        ref = b.net("ref", rp.ports.b, cp.ports.b, rg.ports.b)
        vplus = b.net("vplus", u1.ports.vplus)
        vminus = b.net("vminus", u1.ports.vminus)

        return b.build(
            ports=DualSupplyOscillatorPorts(
                vplus=b.expose(vplus),
                vminus=b.expose(vminus),
                ref=b.expose(ref),
                out=b.expose(out),
            )
        )


def r2r_ladder[N: int](n_bits: N, resistance: Resistance) -> Block[DACPorts[N]]:
    _checked_width(n_bits)
    r = ResistorSpec(resistance)
    r2 = ResistorSpec(2 * resistance)

    with BlockBuilder() as b:
        horizontal = [b.instantiate(f"R_{i}", r) for i in range(n_bits - 1)]
        vertical = [b.instantiate(f"2R_{i}", r2) for i in range(n_bits)]
        termination = b.instantiate("TERM", r2)

        ladder_nets: list[Net] = []
        for i in range(n_bits):
            endpoints = [vertical[i].ports.a]

            if i > 0:
                endpoints.append(horizontal[i - 1].ports.b)
            if i < n_bits - 1:
                endpoints.append(horizontal[i].ports.a)
            if i == n_bits - 1:
                endpoints.append(termination.ports.a)

            ladder_nets.append(b.net(f"LADDER_{i}", *endpoints))

        bit_nets = [b.net(f"BIT_{i}", branch.ports.b) for i, branch in enumerate(vertical)]
        gnd = b.net("gnd", termination.ports.b)

        bits = PortVector(
            width=n_bits,
            ports=tuple(b.expose(net) for net in bit_nets),
        )
        ports: DACPorts[N] = DACPorts(
            bits=bits,
            out=b.expose(ladder_nets[0]),
            gnd=b.expose(gnd),
        )
        return b.build(ports=ports)


# T05 recommendation for checkers that widen a literal passed to a generic
# TypeVar (Pyright 1.1.414): finite literal overloads plus a generic fallback.
@overload
def r2r_ladder_typed(
    n_bits: Literal[1], resistance: Resistance
) -> Block[DACPorts[Literal[1]]]: ...


@overload
def r2r_ladder_typed(
    n_bits: Literal[4], resistance: Resistance
) -> Block[DACPorts[Literal[4]]]: ...


@overload
def r2r_ladder_typed(
    n_bits: Literal[8], resistance: Resistance
) -> Block[DACPorts[Literal[8]]]: ...


@overload
def r2r_ladder_typed[N: int](
    n_bits: N, resistance: Resistance
) -> Block[DACPorts[N]]: ...


def r2r_ladder_typed(
    n_bits: int, resistance: Resistance
) -> Block[DACPorts[int]]:
    return r2r_ladder(n_bits, resistance)


def voltage_doubler(
    diode: DiodeSpec,
    flying_cap: NonPolarizedCapacitorDef,
    reservoir: PolarizedCapacitorDef,
) -> Block[ChargePumpPorts]:
    with BlockBuilder() as b:
        d1 = b.instantiate("D1", diode)
        d2 = b.instantiate("D2", diode)
        cf = b.instantiate("CFLY", flying_cap)
        co = b.instantiate("COUT", reservoir)

        vin = b.net("vin", d1.ports.anode)
        b.net("pump", d1.ports.cathode, d2.ports.anode, cf.ports.a)
        clock = b.net("clock", cf.ports.b)
        out = b.net("out", d2.ports.cathode, co.ports.positive)
        gnd = b.net("gnd", co.ports.negative)

        return b.build(
            ports=ChargePumpPorts(
                vin=b.expose(vin),
                clock=b.expose(clock),
                out=b.expose(out),
                gnd=b.expose(gnd),
            )
        )


def ne555_functional() -> Block[Timer555Ports]:
    reference_r = ResistorSpec(5 * kOhm)  # nominal idealized ladder

    with BlockBuilder() as b:
        r1 = b.instantiate("R1", reference_r)
        r2 = b.instantiate("R2", reference_r)
        r3 = b.instantiate("R3", reference_r)

        upper = b.instantiate("UPPER", IdealComparatorSpec())
        lower = b.instantiate("LOWER", IdealComparatorSpec())
        latch = b.instantiate("LATCH", TimerLatchSpec())
        buffer = b.instantiate("BUFFER", OutputBufferSpec())
        discharge = b.instantiate("DISCHARGE", ControlledSinkSpec())

        vcc = b.net(
            "vcc",
            r1.ports.a,
            upper.ports.vcc,
            lower.ports.vcc,
            latch.ports.vcc,
            buffer.ports.vcc,
        )
        gnd = b.net(
            "gnd",
            r3.ports.b,
            upper.ports.gnd,
            lower.ports.gnd,
            latch.ports.gnd,
            buffer.ports.gnd,
            discharge.ports.gnd,
        )

        control = b.net(
            "reference_upper",
            r1.ports.b,
            r2.ports.a,
            upper.ports.inverting,
        )
        b.net(
            "reference_lower",
            r2.ports.b,
            r3.ports.a,
            lower.ports.non_inverting,
        )

        threshold = b.net("threshold", upper.ports.non_inverting)
        trigger = b.net("trigger", lower.ports.inverting)

        b.net("threshold_reset", upper.ports.out, latch.ports.threshold_reset)
        b.net("trigger_set", lower.ports.out, latch.ports.trigger_set)
        reset = b.net("reset", latch.ports.reset_n)

        b.net("output_state", latch.ports.q, buffer.ports.inp)
        b.net("discharge_state", latch.ports.qbar, discharge.ports.control)
        out = b.net("out", buffer.ports.out)
        disch = b.net("discharge", discharge.ports.drain)

        return b.build(
            ports=Timer555Ports(
                vcc=b.expose(vcc),
                gnd=b.expose(gnd),
                trigger=b.expose(trigger),
                threshold=b.expose(threshold),
                reset=b.expose(reset),
                control=b.expose(control),
                discharge=b.expose(disch),
                out=b.expose(out),
            )
        )


def timer555_astable(
    timer: Timer555Def,
    ra: ResistorSpec,
    rb: ResistorSpec,
    timing_cap: PolarizedCapacitorDef,
    control_cap: NonPolarizedCapacitorDef,
) -> Block[AstablePorts]:
    with BlockBuilder() as b:
        u1 = b.instantiate("U1", timer)
        r1 = b.instantiate("RA", ra)
        r2 = b.instantiate("RB", rb)
        ct = b.instantiate("CT", timing_cap)
        cc = b.instantiate("CC", control_cap)

        vcc = b.net("vcc", u1.ports.vcc, u1.ports.reset, r1.ports.a)
        b.net("discharge", u1.ports.discharge, r1.ports.b, r2.ports.a)
        b.net(
            "timing",
            r2.ports.b,
            ct.ports.positive,
            u1.ports.trigger,
            u1.ports.threshold,
        )
        b.net("control", u1.ports.control, cc.ports.a)
        gnd = b.net("gnd", u1.ports.gnd, ct.ports.negative, cc.ports.b)
        out = b.net("out", u1.ports.out)
        return b.build(
            ports=AstablePorts(
                vcc=b.expose(vcc),
                gnd=b.expose(gnd),
                out=b.expose(out),
            )
        )


def pass_through_decoupler(cap: NonPolarizedCapacitorDef) -> Block[PassThroughPorts]:
    with BlockBuilder() as b:
        c = b.instantiate("C1", cap)
        power = b.net("power", c.ports.a)
        ground = b.net("ground", c.ports.b)
        return b.build(
            ports=PassThroughPorts(
                vin=b.expose(power),
                vout=b.expose(power),
                gnd=b.expose(ground),
            )
        )


def divider_for_values(top: Resistance, bottom: Resistance) -> Block[DividerPorts]:
    return voltage_divider(ResistorSpec(top), ResistorSpec(bottom))


def cascaded_dividers(
    first: Block[DividerPorts],
    second: Block[DividerPorts],
) -> Block[DividerPorts]:
    with BlockBuilder() as b:
        a = b.instantiate("A", first)
        c = b.instantiate("B", second)
        vin = b.net("vin", a.ports.vin)
        b.net("middle", a.ports.out, c.ports.vin)
        out = b.net("out", c.ports.out)
        gnd = b.net("gnd", a.ports.gnd, c.ports.gnd)
        return b.build(
            ports=DividerPorts(
                vin=b.expose(vin),
                out=b.expose(out),
                gnd=b.expose(gnd),
            )
        )


# ---------------------------------------------------------------------------
# T05 extension: factories parameterized by abstract primitive definitions
# ---------------------------------------------------------------------------


def ne555_functional_from(
    upper_def: ComparatorDef,
    lower_def: ComparatorDef,
    latch_def: TimerLatchDef,
    buffer_def: BufferDef,
    discharge_def: ControlledSinkDef,
) -> Block[Timer555Ports]:
    """§14.11 topology with comparator/latch/buffer/sink definitions injected.

    Recommended experiment for the §14.11 contract that replacement comparator,
    latch, buffer or sink definitions be usable through compatible interfaces.
    """

    reference_r = ResistorSpec(5 * kOhm)

    with BlockBuilder() as b:
        r1 = b.instantiate("R1", reference_r)
        r2 = b.instantiate("R2", reference_r)
        r3 = b.instantiate("R3", reference_r)

        upper = b.instantiate("UPPER", upper_def)
        lower = b.instantiate("LOWER", lower_def)
        latch = b.instantiate("LATCH", latch_def)
        buffer = b.instantiate("BUFFER", buffer_def)
        discharge = b.instantiate("DISCHARGE", discharge_def)

        vcc = b.net(
            "vcc",
            r1.ports.a,
            upper.ports.vcc,
            lower.ports.vcc,
            latch.ports.vcc,
            buffer.ports.vcc,
        )
        gnd = b.net(
            "gnd",
            r3.ports.b,
            upper.ports.gnd,
            lower.ports.gnd,
            latch.ports.gnd,
            buffer.ports.gnd,
            discharge.ports.gnd,
        )

        control = b.net(
            "reference_upper",
            r1.ports.b,
            r2.ports.a,
            upper.ports.inverting,
        )
        b.net(
            "reference_lower",
            r2.ports.b,
            r3.ports.a,
            lower.ports.non_inverting,
        )

        threshold = b.net("threshold", upper.ports.non_inverting)
        trigger = b.net("trigger", lower.ports.inverting)

        b.net("threshold_reset", upper.ports.out, latch.ports.threshold_reset)
        b.net("trigger_set", lower.ports.out, latch.ports.trigger_set)
        reset = b.net("reset", latch.ports.reset_n)

        b.net("output_state", latch.ports.q, buffer.ports.inp)
        b.net("discharge_state", latch.ports.qbar, discharge.ports.control)
        out = b.net("out", buffer.ports.out)
        disch = b.net("discharge", discharge.ports.drain)

        return b.build(
            ports=Timer555Ports(
                vcc=b.expose(vcc),
                gnd=b.expose(gnd),
                trigger=b.expose(trigger),
                threshold=b.expose(threshold),
                reset=b.expose(reset),
                control=b.expose(control),
                discharge=b.expose(disch),
                out=b.expose(out),
            )
        )
