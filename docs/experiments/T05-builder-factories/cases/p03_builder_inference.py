from typing import assert_type

from dimensional import kOhm

from t05_dsl import (
    Block,
    BlockBuilder,
    BlockInstance,
    BufferDef,
    BufferPorts,
    ComparatorDef,
    ComparatorPorts,
    Connectable,
    ControlledSink,
    ControlledSinkDef,
    ControlledSinkPorts,
    ControlledSinkSpec,
    Definition,
    DividerPorts,
    IdealComparator,
    IdealComparatorSpec,
    NE555,
    NE555Spec,
    Net,
    NonPolarizedPorts,
    OpAmpDef,
    OpAmpPorts,
    OutputBuffer,
    OutputBufferSpec,
    Port,
    Resistor,
    ResistorSpec,
    Timer555Def,
    Timer555Ports,
    TimerLatch,
    TimerLatchDef,
    TimerLatchPorts,
    TimerLatchSpec,
    extract_ports,
    requires_powered,
    voltage_divider,
)


def concrete_instantiations(b: BlockBuilder) -> None:
    r = b.instantiate("R", ResistorSpec(10 * kOhm))
    assert_type(r, Resistor)
    assert_type(r.definition, ResistorSpec)
    assert_type(r.ports, NonPolarizedPorts)

    comparator = b.instantiate("CMP", IdealComparatorSpec())
    assert_type(comparator, IdealComparator)
    assert_type(comparator.ports, ComparatorPorts)

    timer = b.instantiate("TIMER", NE555Spec())
    assert_type(timer, NE555)
    assert_type(timer.ports, Timer555Ports)

    latch = b.instantiate("LATCH", TimerLatchSpec())
    assert_type(latch, TimerLatch)
    assert_type(latch.ports, TimerLatchPorts)

    buffer = b.instantiate("BUF", OutputBufferSpec())
    assert_type(buffer, OutputBuffer)
    assert_type(buffer.ports, BufferPorts)

    sink = b.instantiate("SINK", ControlledSinkSpec())
    assert_type(sink, ControlledSink)
    assert_type(sink.ports, ControlledSinkPorts)


def abstract_definitions(
    b: BlockBuilder,
    comparator: ComparatorDef,
    timer: Timer555Def,
    latch: TimerLatchDef,
    buffer: BufferDef,
    sink: ControlledSinkDef,
    opamp: OpAmpDef,
) -> None:
    comparator_occ = b.instantiate("CMP", comparator)
    assert_type(comparator_occ, Connectable[ComparatorPorts])
    assert_type(comparator_occ.ports, ComparatorPorts)
    assert_type(comparator_occ.ports.non_inverting, Port)
    assert_type(comparator_occ.ports.out, Port)

    timer_occ = b.instantiate("TIMER", timer)
    assert_type(timer_occ, Connectable[Timer555Ports])
    assert_type(timer_occ.ports, Timer555Ports)
    assert_type(timer_occ.ports.trigger, Port)
    assert_type(timer_occ.ports.discharge, Port)

    latch_occ = b.instantiate("LATCH", latch)
    assert_type(latch_occ, Connectable[TimerLatchPorts])
    assert_type(latch_occ.ports, TimerLatchPorts)
    assert_type(latch_occ.ports.q, Port)
    assert_type(latch_occ.ports.qbar, Port)

    buffer_occ = b.instantiate("BUF", buffer)
    assert_type(buffer_occ, Connectable[BufferPorts])
    assert_type(buffer_occ.ports, BufferPorts)
    assert_type(buffer_occ.ports.inp, Port)

    sink_occ = b.instantiate("SINK", sink)
    assert_type(sink_occ, Connectable[ControlledSinkPorts])
    assert_type(sink_occ.ports, ControlledSinkPorts)
    assert_type(sink_occ.ports.drain, Port)

    opamp_occ = b.instantiate("OA", opamp)
    assert_type(opamp_occ, Connectable[OpAmpPorts])
    assert_type(opamp_occ.ports, OpAmpPorts)
    assert_type(opamp_occ.ports.vplus, Port)
    assert_type(opamp_occ.ports.vminus, Port)


def block_instantiations(b: BlockBuilder) -> None:
    top = ResistorSpec(10 * kOhm)
    bottom = ResistorSpec(22 * kOhm)
    divider = voltage_divider(top, bottom)
    assert_type(divider, Block[DividerPorts])

    occurrence = b.instantiate("VD", divider)
    assert_type(occurrence, BlockInstance[DividerPorts])
    assert_type(occurrence.definition, Block[DividerPorts])
    assert_type(occurrence.ports, DividerPorts)
    assert_type(extract_ports(occurrence), DividerPorts)
    assert_type(occurrence.ports.vin, Port)
    requires_powered(occurrence)


def builder_surface(b: BlockBuilder) -> None:
    r = b.instantiate("R", ResistorSpec(10 * kOhm))
    assert_type(r.ports.a, Port)
    n = b.net("n", r.ports.a)
    assert_type(n, Net)
    exported = b.expose(n)
    assert_type(exported, Port)
    b.no_connect(r.ports.b)


def complete_build() -> None:
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", ResistorSpec(10 * kOhm))
        r2 = b.instantiate("R2", ResistorSpec(10 * kOhm))
        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, r2.ports.a)
        gnd = b.net("gnd", r2.ports.b)
        assert_type(r1, Resistor)

        exported_out = b.expose(out)
        assert_type(exported_out, Port)
        ports = DividerPorts(
            vin=b.expose(vin),
            out=exported_out,
            gnd=b.expose(gnd),
        )
        assert_type(ports, DividerPorts)

        block = b.build(ports=ports)
        assert_type(block, Block[DividerPorts])

        instance = block.instantiate("VD")
        assert_type(instance, BlockInstance[DividerPorts])
        assert_type(instance.ports, DividerPorts)
        assert_type(extract_ports(instance), DividerPorts)
        requires_powered(instance)


def instantiate_erased(
    b: BlockBuilder, definition: Definition[Connectable[DividerPorts]]
) -> Connectable[DividerPorts]:
    occurrence = b.instantiate("ERASED", definition)
    assert_type(occurrence, Connectable[DividerPorts])
    assert_type(occurrence.ports, DividerPorts)
    return occurrence


def third_party_definition(b: BlockBuilder) -> None:
    class ExternalOccurrence:
        @property
        def ports(self) -> DividerPorts:
            raise NotImplementedError

    class ExternalDefinition:
        def instantiate(self, name: str) -> ExternalOccurrence:
            return ExternalOccurrence()

    definition = ExternalDefinition()
    occurrence = b.instantiate("EXT", definition)
    assert_type(occurrence, ExternalOccurrence)
    assert_type(occurrence.ports, DividerPorts)
    assert_type(definition.instantiate("X").ports, DividerPorts)

    erased_occ = instantiate_erased(b, definition)
    assert_type(erased_occ, Connectable[DividerPorts])
    assert_type(erased_occ.ports, DividerPorts)
