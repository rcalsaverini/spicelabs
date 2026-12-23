"""Primitive definition hooks before any containing block is involved."""

from typing import Literal, assert_type

from dimensional import kOhm, mH, nF, uF

from circuit import (
    BJT,
    NE555,
    BipolarElectrolyticCapacitor,
    BipolarElectrolyticCapacitorSpec,
    Capacitor,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    Connectable,
    DACPorts,
    Definition,
    Diode,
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
    NonPolarizedPorts,
    NPNTransistor,
    NPNTransistorSpec,
    OpAmpSpec,
    PhysicalOpAmp,
    PNPTransistor,
    PNPTransistorSpec,
    PolarizedElectrolyticCapacitor,
    PolarizedElectrolyticCapacitorSpec,
    Port,
    PortVector,
    Reified,
    Resistor,
    ResistorSpec,
    TwoTerminalPorts,
)


def exact_primitive_occurrences() -> None:
    resistor = ResistorSpec(10 * kOhm).instantiate("R")
    assert_type(resistor, Resistor)
    assert_type(resistor.definition, ResistorSpec)
    assert_type(resistor.ports, NonPolarizedPorts)
    assert_type(InductorSpec(1 * mH).instantiate("L"), Inductor)
    assert_type(CeramicCapacitorSpec(100 * nF).instantiate("C"), CeramicCapacitor)
    assert_type(FilmCapacitorSpec(100 * nF).instantiate("C"), FilmCapacitor)
    assert_type(
        BipolarElectrolyticCapacitorSpec(10 * uF).instantiate("C"),
        BipolarElectrolyticCapacitor,
    )
    assert_type(
        PolarizedElectrolyticCapacitorSpec(10 * uF).instantiate("C"),
        PolarizedElectrolyticCapacitor,
    )
    assert_type(DiodeSpec().instantiate("D"), Diode)
    assert_type(NPNTransistorSpec().instantiate("Q"), NPNTransistor)
    assert_type(PNPTransistorSpec().instantiate("Q"), PNPTransistor)
    assert_type(IncandescentLampSpec().instantiate("LAMP"), IncandescentLamp)
    assert_type(IdealOpAmpSpec().instantiate("A"), IdealOpAmp)
    assert_type(OpAmpSpec("TL072").instantiate("A"), PhysicalOpAmp)
    assert_type(IdealComparatorSpec().instantiate("CMP"), IdealComparator)
    assert_type(NE555Spec().instantiate("U"), NE555)


def widen_occurrence(value: Resistor) -> Reified[object, TwoTerminalPorts]:
    return value


def widen_definition(value: Definition[Resistor]) -> Definition[Connectable[TwoTerminalPorts]]:
    return value


def widen_capacitor(value: CeramicCapacitor) -> Capacitor:
    return value


def widen_transistor(value: NPNTransistor) -> BJT:
    return value


def specialized_vector(port: Port) -> DACPorts[Literal[4]]:
    vector = PortVector[Port, Literal[4]](width=4, ports=(port,) * 4)
    assert_type(vector.width, Literal[4])
    return DACPorts(bits=vector, out=port, gnd=port)


def widen_vector(value: PortVector[Port, Literal[4]]) -> PortVector[object, int]:
    return value
