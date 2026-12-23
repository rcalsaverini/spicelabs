from typing import Literal, assert_type

from dimensional import Capacitance, Resistance, kOhm, mH, nF, uF

from t05_dsl import (
    AmplifierPorts,
    AstablePorts,
    BJTPorts,
    BipolarElectrolyticCapacitor,
    BipolarElectrolyticCapacitorSpec,
    Block,
    BlockBuilder,
    BlockInstance,
    BridgePorts,
    BufferPorts,
    Capacitor,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    ChargePumpPorts,
    ComparatorPorts,
    ControlledSink,
    ControlledSinkPorts,
    ControlledSinkSpec,
    DACPorts,
    Diode,
    DiodePorts,
    DiodeSpec,
    DividerPorts,
    DualSupplyOscillatorPorts,
    FilmCapacitor,
    FilmCapacitorSpec,
    FilterPorts,
    IdealComparator,
    IdealComparatorSpec,
    IdealOpAmp,
    IdealOpAmpSpec,
    IncandescentLamp,
    IncandescentLampSpec,
    Inductor,
    InductorSpec,
    NPNTransistor,
    NPNTransistorSpec,
    NE555,
    NE555Spec,
    NonPolarizedCapacitor,
    NonPolarizedCapacitorDef,
    NonPolarizedPorts,
    OpAmpPorts,
    OutputBuffer,
    OutputBufferSpec,
    PassThroughPorts,
    PhysicalComparator,
    PhysicalOpAmp,
    ComparatorSpec,
    OpAmpSpec,
    PolarizedElectrolyticCapacitor,
    PolarizedElectrolyticCapacitorSpec,
    PolarizedPorts,
    Port,
    PortVector,
    RectifierPorts,
    Resistor,
    ResistorSpec,
    Timer555Ports,
    TimerLatch,
    TimerLatchPorts,
    TimerLatchSpec,
    VoltageRegulatorPorts,
    accepts_any_dac,
    extract_ports,
    r2r_ladder,
    requires_8bits,
    requires_capacitor,
    requires_nonpolarized,
    requires_polarized,
    requires_powered,
    requires_resistor,
    requires_two_terminals,
    voltage_divider,
)


def accept_resistor(value: Resistor) -> Resistor:
    return value


def accept_capacitor(value: Capacitor) -> Capacitor:
    return value


def accept_nonpolarized_capacitor(value: NonPolarizedCapacitor) -> NonPolarizedCapacitor:
    return value


def accept_nonpolarized_def(
    value: NonPolarizedCapacitorDef,
) -> NonPolarizedCapacitorDef:
    return value


def all_named_ports() -> None:
    p = Port("p")
    nonpolarized = NonPolarizedPorts(p, p)
    polarized = PolarizedPorts(p, p)
    diode = DiodePorts(p, p)
    bjt = BJTPorts(p, p, p)
    opamp = OpAmpPorts(p, p, p, p, p)
    comparator = ComparatorPorts(p, p, p, p, p)
    timer = Timer555Ports(p, p, p, p, p, p, p, p)
    latch = TimerLatchPorts(p, p, p, p, p, p, p)
    buffer = BufferPorts(p, p, p, p)
    sink = ControlledSinkPorts(p, p, p)
    divider = DividerPorts(p, p, p)
    filt = FilterPorts(p, p, p)
    bridge = BridgePorts(p, p, p, p)
    rectifier = RectifierPorts(p, p, p, p)
    amplifier = AmplifierPorts(p, p, p, p)
    oscillator = DualSupplyOscillatorPorts(p, p, p, p)
    pump = ChargePumpPorts(p, p, p, p)
    astable = AstablePorts(p, p, p)
    pass_through = PassThroughPorts(p, p, p)
    regulator = VoltageRegulatorPorts(p, p, p)

    assert_type(nonpolarized, NonPolarizedPorts)
    assert_type(nonpolarized.terminals, tuple[Port, Port])
    assert_type(polarized, PolarizedPorts)
    assert_type(polarized.terminals, tuple[Port, Port])
    assert_type(diode, DiodePorts)
    assert_type(diode.terminals, tuple[Port, Port])
    assert_type(bjt, BJTPorts)
    assert_type(opamp, OpAmpPorts)
    assert_type(comparator, ComparatorPorts)
    assert_type(timer, Timer555Ports)
    assert_type(latch, TimerLatchPorts)
    assert_type(buffer, BufferPorts)
    assert_type(sink, ControlledSinkPorts)
    assert_type(divider, DividerPorts)
    assert_type(filt, FilterPorts)
    assert_type(bridge, BridgePorts)
    assert_type(rectifier, RectifierPorts)
    assert_type(amplifier, AmplifierPorts)
    assert_type(oscillator, DualSupplyOscillatorPorts)
    assert_type(pump, ChargePumpPorts)
    assert_type(astable, AstablePorts)
    assert_type(pass_through, PassThroughPorts)
    assert_type(regulator, VoltageRegulatorPorts)
    assert_type(timer.vcc, Port)
    assert_type(divider.out, Port)


def port_vector_contract(p: Port) -> None:
    vector = PortVector[Port, Literal[8]](
        width=8, ports=(p, p, p, p, p, p, p, p)
    )
    dac = DACPorts[Literal[8]](bits=vector, out=p, gnd=p)
    assert_type(vector, PortVector[Port, Literal[8]])
    assert_type(vector.width, Literal[8])
    assert_type(dac, DACPorts[Literal[8]])
    assert_type(dac.bits, PortVector[Port, Literal[8]])
    assert_type(dac.bits.width, Literal[8])


def primitive_occurrences(b: BlockBuilder) -> None:
    r = b.instantiate("R", ResistorSpec(10 * kOhm))
    assert_type(r, Resistor)
    assert_type(r.definition, ResistorSpec)
    assert_type(r.definition.resistance, Resistance)
    assert_type(r.ports, NonPolarizedPorts)
    assert_type(r.ports.a, Port)

    c = b.instantiate("C", CeramicCapacitorSpec(100 * nF))
    assert_type(c, CeramicCapacitor)
    assert_type(c.definition, CeramicCapacitorSpec)
    assert_type(c.definition.capacitance, Capacitance)
    assert_type(c.ports, NonPolarizedPorts)

    film = b.instantiate("F", FilmCapacitorSpec(100 * nF))
    assert_type(film, FilmCapacitor)
    assert_type(film.ports, NonPolarizedPorts)

    bipolar = b.instantiate("BP", BipolarElectrolyticCapacitorSpec(10 * uF))
    assert_type(bipolar, BipolarElectrolyticCapacitor)
    assert_type(bipolar.ports, NonPolarizedPorts)

    e = b.instantiate("E", PolarizedElectrolyticCapacitorSpec(10 * uF))
    assert_type(e, PolarizedElectrolyticCapacitor)
    assert_type(e.definition, PolarizedElectrolyticCapacitorSpec)
    assert_type(e.ports, PolarizedPorts)

    d = b.instantiate("D", DiodeSpec())
    assert_type(d, Diode)
    assert_type(d.ports, DiodePorts)

    inductor = b.instantiate("L", InductorSpec(10 * mH))
    assert_type(inductor, Inductor)
    assert_type(inductor.ports, NonPolarizedPorts)

    q = b.instantiate("Q", NPNTransistorSpec(part="BC547A"))
    assert_type(q, NPNTransistor)
    assert_type(q.definition, NPNTransistorSpec)
    assert_type(q.definition.part, str | None)
    assert_type(q.ports, BJTPorts)

    opamp = b.instantiate("OA", IdealOpAmpSpec())
    assert_type(opamp, IdealOpAmp)
    assert_type(opamp.ports, OpAmpPorts)

    physical_opamp = b.instantiate("POA", OpAmpSpec(part="TL072"))
    assert_type(physical_opamp, PhysicalOpAmp)
    assert_type(physical_opamp.definition.part, str)
    assert_type(physical_opamp.ports, OpAmpPorts)

    comparator = b.instantiate("CMP", IdealComparatorSpec())
    assert_type(comparator, IdealComparator)
    assert_type(comparator.ports, ComparatorPorts)

    physical_comparator = b.instantiate("PCMP", ComparatorSpec(part="LM393"))
    assert_type(physical_comparator, PhysicalComparator)
    assert_type(physical_comparator.ports, ComparatorPorts)

    lamp = b.instantiate("LAMP", IncandescentLampSpec())
    assert_type(lamp, IncandescentLamp)
    assert_type(lamp.ports, NonPolarizedPorts)

    timer = b.instantiate("U", NE555Spec())
    assert_type(timer, NE555)
    assert_type(timer.definition.part, str | None)
    assert_type(timer.ports, Timer555Ports)

    latch = b.instantiate("LATCH", TimerLatchSpec())
    assert_type(latch, TimerLatch)
    assert_type(latch.ports, TimerLatchPorts)

    buf = b.instantiate("BUF", OutputBufferSpec())
    assert_type(buf, OutputBuffer)
    assert_type(buf.ports, BufferPorts)

    sink = b.instantiate("SINK", ControlledSinkSpec())
    assert_type(sink, ControlledSink)
    assert_type(sink.ports, ControlledSinkPorts)


def aliases_and_structural_consumers(b: BlockBuilder) -> None:
    r = b.instantiate("R", ResistorSpec(10 * kOhm))
    c = b.instantiate("C", CeramicCapacitorSpec(100 * nF))
    film = b.instantiate("F", FilmCapacitorSpec(100 * nF))
    bipolar = b.instantiate("BP", BipolarElectrolyticCapacitorSpec(10 * uF))
    e = b.instantiate("E", PolarizedElectrolyticCapacitorSpec(10 * uF))
    d = b.instantiate("D", DiodeSpec())

    requires_resistor(r)
    requires_capacitor(c)
    requires_capacitor(film)
    requires_capacitor(bipolar)
    requires_capacitor(e)
    requires_polarized(e)
    requires_nonpolarized(c)
    requires_nonpolarized(film)
    requires_nonpolarized(bipolar)

    assert_type(extract_ports(r), NonPolarizedPorts)
    requires_two_terminals(r)
    requires_two_terminals(c)
    requires_two_terminals(film)
    requires_two_terminals(bipolar)
    requires_two_terminals(e)
    requires_two_terminals(d)

    broad_resistor = accept_resistor(r)
    broad_capacitor = accept_capacitor(c)
    nonpolarized_cap = accept_nonpolarized_capacitor(c)
    nonpolarized_def = accept_nonpolarized_def(CeramicCapacitorSpec(100 * nF))
    assert_type(broad_resistor, Resistor)
    assert_type(broad_capacitor, Capacitor)
    assert_type(nonpolarized_cap, NonPolarizedCapacitor)
    assert_type(nonpolarized_def, NonPolarizedCapacitorDef)


def divider_and_dac_consumers(b: BlockBuilder) -> None:
    r = ResistorSpec(10 * kOhm)
    divider = voltage_divider(r, r)
    assert_type(divider, Block[DividerPorts])
    vd = b.instantiate("VD", divider)
    assert_type(vd, BlockInstance[DividerPorts])
    assert_type(extract_ports(vd), DividerPorts)
    requires_powered(vd)
    assert_type(vd.ports.vin, Port)

    width8: Literal[8] = 8
    dac: Block[DACPorts[Literal[8]]] = r2r_ladder(width8, 10 * kOhm)
    dac_instance = dac.instantiate("DAC")
    assert_type(dac_instance, BlockInstance[DACPorts[Literal[8]]])
    assert_type(dac_instance.ports.bits.width, Literal[8])
    requires_8bits(dac_instance)
    assert_type(accepts_any_dac(dac_instance), Literal[8])
