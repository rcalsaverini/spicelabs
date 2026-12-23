"""Exact primitive aliases and real dimensional quantities (§§8.3, 9, 15.1)."""

from typing import assert_type

from contract_helpers import (
    accepts_bjt_def,
    accepts_capacitor_def,
    accepts_nonpolarized_def,
    accepts_polarized_def,
    accepts_resistor_def,
    accepts_two_terminal_def,
    nominal_parallel_capacitance,
    requires_bjt,
    requires_npn,
)
from dimensional import (
    Capacitance,
    Current,
    Inductance,
    Power,
    Resistance,
    V,
    Voltage,
    kOhm,
    mA,
    mW,
    nF,
    uF,
    uH,
)

from circuit import (
    BJT,
    NE555,
    BipolarElectrolyticCapacitor,
    BipolarElectrolyticCapacitorSpec,
    BJTPorts,
    BlockBuilder,
    BufferPorts,
    Capacitor,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    ComparatorPorts,
    ControlledSink,
    ControlledSinkPorts,
    ControlledSinkSpec,
    Diode,
    DiodePorts,
    DiodeSpec,
    FilmCapacitor,
    FilmCapacitorSpec,
    IdealComparator,
    IdealComparatorSpec,
    IdealOpAmp,
    IdealOpAmpSpec,
    IncandescentLamp,
    IncandescentLampSpec,
    Inductor,
    InductorSpec,
    NE555Spec,
    NonPolarizedCapacitor,
    NonPolarizedPorts,
    NPNTransistor,
    NPNTransistorSpec,
    OpAmpPorts,
    OutputBuffer,
    OutputBufferSpec,
    PNPTransistor,
    PNPTransistorSpec,
    PolarizedCapacitor,
    PolarizedElectrolyticCapacitor,
    PolarizedElectrolyticCapacitorSpec,
    PolarizedPorts,
    Port,
    Resistor,
    ResistorSpec,
    Timer555Ports,
    TimerLatch,
    TimerLatchPorts,
    TimerLatchSpec,
)


def primitive_inference(b: BlockBuilder) -> None:
    r = b.instantiate("R", ResistorSpec(10 * kOhm, tolerance=0.01, rated_power=250 * mW))
    coil = b.instantiate("L", InductorSpec(10 * uH))
    c = b.instantiate("C", CeramicCapacitorSpec(100 * nF, rated_voltage=50 * V))
    film = b.instantiate("F", FilmCapacitorSpec(100 * nF))
    polar = b.instantiate("E", PolarizedElectrolyticCapacitorSpec(10 * uF))
    bipolar = b.instantiate("B", BipolarElectrolyticCapacitorSpec(10 * uF))
    diode = b.instantiate(
        "D", DiodeSpec(max_reverse_voltage=100 * V, max_forward_current=200 * mA),
    )
    npn = b.instantiate("QN", NPNTransistorSpec(part="BC547A"))
    pnp = b.instantiate("QP", PNPTransistorSpec(part="BC557"))
    lamp = b.instantiate("LAMP", IncandescentLampSpec())

    assert_type(r, Resistor)
    assert_type(r.definition.resistance, Resistance)
    assert_type(r.definition.rated_power, Power | None)
    assert_type(r.definition.tolerance, float | None)
    assert_type(r.ports, NonPolarizedPorts)
    assert_type(coil, Inductor)
    assert_type(coil.definition.inductance, Inductance)
    assert_type(coil.ports, NonPolarizedPorts)
    assert_type(c, CeramicCapacitor)
    assert_type(c.definition.capacitance, Capacitance)
    assert_type(c.definition.rated_voltage, Voltage | None)
    assert_type(c.ports, NonPolarizedPorts)
    assert_type(film, FilmCapacitor)
    assert_type(film.definition, FilmCapacitorSpec)
    assert_type(polar, PolarizedElectrolyticCapacitor)
    assert_type(polar.ports, PolarizedPorts)
    assert_type(polar.ports.positive, Port)
    assert_type(polar.ports.negative, Port)
    assert_type(bipolar, BipolarElectrolyticCapacitor)
    assert_type(bipolar.ports, NonPolarizedPorts)
    assert_type(diode, Diode)
    assert_type(diode.ports, DiodePorts)
    assert_type(diode.definition.max_reverse_voltage, Voltage | None)
    assert_type(diode.definition.max_forward_current, Current | None)
    assert_type(diode.ports.anode, Port)
    assert_type(diode.ports.cathode, Port)
    assert_type(npn, NPNTransistor)
    assert_type(npn.ports, BJTPorts)
    assert_type(npn.ports.base, Port)
    assert_type(npn.ports.collector, Port)
    assert_type(npn.ports.emitter, Port)
    assert_type(pnp, PNPTransistor)
    assert_type(lamp, IncandescentLamp)
    assert_type(lamp.ports, NonPolarizedPorts)
    assert_type(nominal_parallel_capacitance(c, polar), Capacitance)
    assert_type(5 * V / r.definition.resistance, Current)

    accepts_resistor_def(r.definition)
    accepts_capacitor_def(c.definition)
    accepts_capacitor_def(polar.definition)
    accepts_nonpolarized_def(film.definition)
    accepts_nonpolarized_def(bipolar.definition)
    accepts_polarized_def(polar.definition)
    accepts_two_terminal_def(coil.definition)
    accepts_two_terminal_def(diode.definition)
    accepts_bjt_def(npn.definition)
    accepts_bjt_def(pnp.definition)
    requires_bjt(npn)
    requires_bjt(pnp)
    requires_npn(npn)


def active_inference(b: BlockBuilder) -> None:
    opamp = b.instantiate("A", IdealOpAmpSpec())
    comparator = b.instantiate("CMP", IdealComparatorSpec())
    timer = b.instantiate("T", NE555Spec())
    latch = b.instantiate("L", TimerLatchSpec())
    buffer = b.instantiate("B", OutputBufferSpec())
    sink = b.instantiate("S", ControlledSinkSpec())

    assert_type(opamp, IdealOpAmp)
    assert_type(opamp.definition, IdealOpAmpSpec)
    assert_type(opamp.ports, OpAmpPorts)
    assert_type(opamp.ports.vplus, Port)
    assert_type(opamp.ports.vminus, Port)
    assert_type(comparator, IdealComparator)
    assert_type(comparator.ports, ComparatorPorts)
    assert_type(comparator.ports.non_inverting, Port)
    assert_type(comparator.ports.inverting, Port)
    assert_type(comparator.ports.out, Port)
    assert_type(timer, NE555)
    assert_type(timer.definition, NE555Spec)
    assert_type(timer.ports, Timer555Ports)
    assert_type(timer.ports.trigger, Port)
    assert_type(timer.ports.threshold, Port)
    assert_type(timer.ports.discharge, Port)
    assert_type(latch, TimerLatch)
    assert_type(latch.ports, TimerLatchPorts)
    assert_type(latch.ports.q, Port)
    assert_type(latch.ports.qbar, Port)
    assert_type(buffer, OutputBuffer)
    assert_type(buffer.ports, BufferPorts)
    assert_type(buffer.ports.inp, Port)
    assert_type(sink, ControlledSink)
    assert_type(sink.ports, ControlledSinkPorts)
    assert_type(sink.ports.control, Port)


def ceramic_widens(value: CeramicCapacitor) -> NonPolarizedCapacitor:
    return value


def nonpolarized_widens(value: NonPolarizedCapacitor) -> Capacitor:
    return value


def polarized_widens(value: PolarizedCapacitor) -> Capacitor:
    return value


def npn_widens(value: NPNTransistor) -> BJT:
    return value


def pnp_widens(value: PNPTransistor) -> BJT:
    return value
