"""Scoped allocation preserves the complete static result of a definition."""

from dataclasses import dataclass
from typing import assert_type

from contract_helpers import requires_capacitor, requires_two_terminals
from dimensional import kOhm, mH, nF, uF

from circuit import (
    NE555,
    BipolarElectrolyticCapacitor,
    BipolarElectrolyticCapacitorSpec,
    BlockBuilder,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    Connectable,
    ControlledSink,
    ControlledSinkSpec,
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
    OutputBuffer,
    OutputBufferSpec,
    PhysicalOpAmp,
    PNPTransistor,
    PNPTransistorSpec,
    PolarizedElectrolyticCapacitor,
    PolarizedElectrolyticCapacitorSpec,
    Port,
    Resistor,
    ResistorSpec,
    TimerLatch,
    TimerLatchSpec,
    TwoTerminalPorts,
)


def exact_occurrences() -> None:
    with BlockBuilder() as b:
        assert_type(b, BlockBuilder)
        r = b.instantiate("R", ResistorSpec(10 * kOhm))
        assert_type(r, Resistor)
        assert_type(r.definition, ResistorSpec)
        assert_type(r.ports, NonPolarizedPorts)
        assert_type(r.ports.a, Port)
        assert_type(b.instantiate("L", InductorSpec(1 * mH)), Inductor)
        ceramic = b.instantiate("C", CeramicCapacitorSpec(100 * nF))
        assert_type(ceramic, CeramicCapacitor)
        requires_capacitor(ceramic)
        requires_two_terminals(ceramic)
        assert_type(b.instantiate("F", FilmCapacitorSpec(100 * nF)), FilmCapacitor)
        assert_type(
            b.instantiate("B", BipolarElectrolyticCapacitorSpec(10 * uF)),
            BipolarElectrolyticCapacitor,
        )
        assert_type(
            b.instantiate("P", PolarizedElectrolyticCapacitorSpec(10 * uF)),
            PolarizedElectrolyticCapacitor,
        )
        assert_type(b.instantiate("D", DiodeSpec()), Diode)
        assert_type(b.instantiate("N", NPNTransistorSpec()), NPNTransistor)
        assert_type(b.instantiate("Q", PNPTransistorSpec()), PNPTransistor)
        assert_type(b.instantiate("LAMP", IncandescentLampSpec()), IncandescentLamp)
        assert_type(b.instantiate("A", IdealOpAmpSpec()), IdealOpAmp)
        assert_type(b.instantiate("PA", OpAmpSpec("TL072")), PhysicalOpAmp)
        assert_type(b.instantiate("CMP", IdealComparatorSpec()), IdealComparator)
        assert_type(b.instantiate("U", NE555Spec()), NE555)
        assert_type(b.instantiate("T", TimerLatchSpec()), TimerLatch)
        assert_type(b.instantiate("BUF", OutputBufferSpec()), OutputBuffer)
        assert_type(b.instantiate("SINK", ControlledSinkSpec()), ControlledSink)


def register[I: Connectable[object]](builder: BlockBuilder, definition: Definition[I]) -> I:
    return builder.instantiate("PART", definition)


def widened(builder: BlockBuilder, definition: Definition[Connectable[TwoTerminalPorts]]) -> None:
    assert_type(builder.instantiate("WIDE", definition), Connectable[TwoTerminalPorts])
    assert_type(register(builder, definition), Connectable[TwoTerminalPorts])


@dataclass(frozen=True)
class Delegate:
    spec: ResistorSpec

    def instantiate(self, name: str) -> Resistor:
        return self.spec.instantiate(name)


@dataclass(frozen=True)
class IndependentOccurrence:
    ports: NonPolarizedPorts


class IndependentDefinition:
    def instantiate(self, name: str) -> IndependentOccurrence:
        return IndependentOccurrence(ResistorSpec(10 * kOhm).instantiate(name).ports)


def structural_types(builder: BlockBuilder) -> None:
    definition = Delegate(ResistorSpec(10 * kOhm))
    assert_type(builder.instantiate("R", definition), Resistor)
    assert_type(register(builder, definition), Resistor)
    widened(builder, definition)
    # The type system can express a structural result independently of runtime trust.
    assert_type(builder.instantiate("X", IndependentDefinition()), IndependentOccurrence)
