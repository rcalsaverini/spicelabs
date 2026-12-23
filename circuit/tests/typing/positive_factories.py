"""Type-check every §14 factory body and representative call site."""

from typing import Literal, assert_type

from contract_helpers import accepts_any_dac, accepts_opamp, requires_8bits
from dimensional import Ohm, kOhm, mH, nF, uF
from reference_circuits import (
    AmplifierPorts,
    AstablePorts,
    BridgePorts,
    ChargePumpPorts,
    DividerPorts,
    DualSupplyOscillatorPorts,
    FilterPorts,
    PassThroughPorts,
    RectifierPorts,
    cascaded_dividers,
    common_emitter,
    comparator_block,
    controlled_sink_block,
    divider_for_values,
    full_wave_rectifier,
    half_wave_rectifier,
    ne555_functional,
    ne555_functional_from,
    opamp_block,
    output_buffer_block,
    pass_through_decoupler,
    r2r_ladder,
    r2r_ladder_generic,
    rc_lowpass,
    rlc_lowpass,
    timer555_astable,
    timer_latch_block,
    voltage_divider,
    voltage_doubler,
    wheatstone_bridge,
    wien_bridge_oscillator,
)

from circuit import (
    BipolarElectrolyticCapacitorSpec,
    Block,
    BlockBuilder,
    BlockInstance,
    CeramicCapacitorSpec,
    Connectable,
    ControlledSinkSpec,
    DACPorts,
    Definition,
    DiodeSpec,
    FilmCapacitorSpec,
    IdealComparatorSpec,
    IdealOpAmpSpec,
    IncandescentLampSpec,
    InductorSpec,
    NE555Spec,
    NonPolarizedPorts,
    NPNTransistorSpec,
    OpAmpSpec,
    OutputBufferSpec,
    PolarizedElectrolyticCapacitorSpec,
    Port,
    ResistorSpec,
    Timer555Def,
    Timer555Ports,
    TimerLatchSpec,
)


def divider_factory() -> None:
    r10k = ResistorSpec(10 * kOhm)
    divider = voltage_divider(r10k, r10k)
    assert_type(divider, Block[DividerPorts])


def filter_factories() -> None:
    rc = rc_lowpass(ResistorSpec(10 * kOhm), CeramicCapacitorSpec(100 * nF))
    assert_type(rc, Block[FilterPorts])

    film = rc_lowpass(ResistorSpec(10 * kOhm), FilmCapacitorSpec(100 * nF))
    assert_type(film, Block[FilterPorts])

    bipolar = rc_lowpass(
        ResistorSpec(10 * kOhm),
        BipolarElectrolyticCapacitorSpec(10 * uF),
    )
    assert_type(bipolar, Block[FilterPorts])

    rlc = rlc_lowpass(
        ResistorSpec(100 * Ohm),
        InductorSpec(10 * mH),
        CeramicCapacitorSpec(100 * nF),
    )
    assert_type(rlc, Block[FilterPorts])


def composition_factories() -> None:
    r = ResistorSpec(10 * kOhm)
    bridge = wheatstone_bridge(r, r, r, r)
    assert_type(bridge, Block[BridgePorts])

    divider = voltage_divider(r, r)
    cascade = cascaded_dividers(divider, divider)
    assert_type(cascade, Block[DividerPorts])

    values = divider_for_values(10 * kOhm, 22 * kOhm)
    assert_type(values, Block[DividerPorts])

    decoupler = pass_through_decoupler(CeramicCapacitorSpec(100 * nF))
    assert_type(decoupler, Block[PassThroughPorts])


def rectifier_factories() -> None:
    diode = DiodeSpec()
    reservoir = PolarizedElectrolyticCapacitorSpec(100 * uF)
    load = ResistorSpec(10 * kOhm)

    half = half_wave_rectifier(diode, reservoir, load)
    full = full_wave_rectifier(diode, reservoir, load)
    assert_type(half, Block[RectifierPorts])
    assert_type(full, Block[RectifierPorts])


def amplifier_factory() -> None:
    amplifier = common_emitter(
        NPNTransistorSpec(part="BC547A"),
        ResistorSpec(47 * kOhm),
        ResistorSpec(10 * kOhm),
        ResistorSpec(4_700 * Ohm),
        ResistorSpec(1_000 * Ohm),
        FilmCapacitorSpec(1 * uF),
        FilmCapacitorSpec(1 * uF),
    )
    assert_type(amplifier, Block[AmplifierPorts])


def oscillator_factories(opamp: IdealOpAmpSpec) -> None:
    oscillator = wien_bridge_oscillator(
        opamp,
        ResistorSpec(10 * kOhm),
        CeramicCapacitorSpec(10 * nF),
        ResistorSpec(10 * kOhm),
        IncandescentLampSpec(),
    )
    assert_type(oscillator, Block[DualSupplyOscillatorPorts])

    pump = voltage_doubler(
        DiodeSpec(),
        CeramicCapacitorSpec(1 * uF),
        PolarizedElectrolyticCapacitorSpec(10 * uF),
    )
    assert_type(pump, Block[ChargePumpPorts])


def ladder_factory() -> None:
    width1: Literal[1] = 1
    width4: Literal[4] = 4
    width8: Literal[8] = 8

    dac1 = r2r_ladder(width1, 10 * kOhm)
    dac4 = r2r_ladder(width4, 10 * kOhm)
    dac8 = r2r_ladder(width8, 10 * kOhm)
    assert_type(dac1, Block[DACPorts[Literal[1]]])
    assert_type(dac4, Block[DACPorts[Literal[4]]])
    assert_type(dac8, Block[DACPorts[Literal[8]]])
    assert_type(dac8.instantiate("D8").ports.bits.width, Literal[8])


def timer_factories() -> None:
    timer_functional = ne555_functional()
    assert_type(timer_functional, Block[Timer555Ports])

    functional_as_def = timer_functional.instantiate("T1")
    assert_type(functional_as_def.ports, Timer555Ports)

    ra = ResistorSpec(1 * kOhm)
    rb = ResistorSpec(68 * kOhm)
    ct = PolarizedElectrolyticCapacitorSpec(10 * uF)
    cc = CeramicCapacitorSpec(10 * nF)

    clock_ic = timer555_astable(NE555Spec(), ra, rb, ct, cc)
    clock_functional = timer555_astable(ne555_functional(), ra, rb, ct, cc)
    assert_type(clock_ic, Block[AstablePorts])
    assert_type(clock_functional, Block[AstablePorts])


def ladder_dynamic_width(width: int) -> None:
    dynamic = r2r_ladder(width, 10 * kOhm)
    assert_type(dynamic, Block[DACPorts[int]])
    assert_type(dynamic.instantiate("D").ports.bits.width, int)


def literal_builder_path(b: BlockBuilder) -> None:
    width: Literal[8] = 8
    dac = b.instantiate("D", r2r_ladder(width, 10 * kOhm))
    assert_type(dac, BlockInstance[DACPorts[Literal[8]]])
    assert_type(dac.ports.bits.width, Literal[8])
    requires_8bits(dac)
    assert_type(accepts_any_dac(dac), Literal[8])
    bare = b.instantiate("D4", r2r_ladder(4, 10 * kOhm))
    assert_type(bare, BlockInstance[DACPorts[Literal[4]]])
    assert_type(bare.ports.bits.width, Literal[4])

    # Portable expected-type binding for arbitrary literal specialization of
    # the raw generic function. One outer annotation around b.instantiate is
    # insufficient for Pyright.
    width7: Literal[7] = 7
    block: Block[DACPorts[Literal[7]]] = r2r_ladder_generic(width7, 10 * kOhm)
    seven = b.instantiate("D7", block)
    assert_type(seven.ports.bits.width, Literal[7])


def erased_timer_and_divider(
    b: BlockBuilder,
    timer: Timer555Def,
    divider: Definition[Connectable[DividerPorts]],
) -> None:
    timer_instance = b.instantiate("T", timer)
    assert_type(timer_instance, Connectable[Timer555Ports])
    assert_type(timer_instance.ports.trigger, Port)
    divider_instance = b.instantiate("V", divider)
    assert_type(divider_instance, Connectable[DividerPorts])
    assert_type(divider_instance.ports.out, Port)


def union_definitions(
    b: BlockBuilder,
    capacitor: CeramicCapacitorSpec | FilmCapacitorSpec | BipolarElectrolyticCapacitorSpec,
) -> None:
    occurrence = b.instantiate("C", capacitor)
    assert_type(occurrence.ports, NonPolarizedPorts)
    assert_type(rc_lowpass(ResistorSpec(10 * kOhm), capacitor), Block[FilterPorts])


def active_substitutions() -> None:
    primitive = ne555_functional_from(
        IdealComparatorSpec(), IdealComparatorSpec(), TimerLatchSpec(),
        OutputBufferSpec(), ControlledSinkSpec(),
    )
    composite = ne555_functional_from(
        comparator_block(), comparator_block(), timer_latch_block(),
        output_buffer_block(), controlled_sink_block(),
    )
    assert_type(primitive, Block[Timer555Ports])
    assert_type(composite, Block[Timer555Ports])
    accepts_opamp(IdealOpAmpSpec())
    accepts_opamp(OpAmpSpec(part="TL072"))
    accepts_opamp(opamp_block())
    oscillator = wien_bridge_oscillator(
        opamp_block(), ResistorSpec(10 * kOhm), CeramicCapacitorSpec(10 * nF),
        ResistorSpec(10 * kOhm), IncandescentLampSpec(),
    )
    assert_type(oscillator, Block[DualSupplyOscillatorPorts])


def external_timer_definition(ports: Timer555Ports) -> Timer555Def:
    class ExternalOccurrence:
        @property
        def ports(self) -> Timer555Ports:
            return ports

    class ExternalTimer:
        def instantiate(self, name: str) -> ExternalOccurrence:
            return ExternalOccurrence()

    return ExternalTimer()


def third_party_timer(b: BlockBuilder, ports: Timer555Ports) -> None:
    definition = external_timer_definition(ports)
    assert_type(definition, Timer555Def)
    timer = b.instantiate("T", definition)
    assert_type(timer, Connectable[Timer555Ports])
    assert_type(timer.ports.control, Port)
    result = timer555_astable(
        definition, ResistorSpec(1 * kOhm), ResistorSpec(68 * kOhm),
        PolarizedElectrolyticCapacitorSpec(10 * uF), CeramicCapacitorSpec(10 * nF),
    )
    assert_type(result, Block[AstablePorts])
