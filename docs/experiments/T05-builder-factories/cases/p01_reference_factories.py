from typing import Literal, assert_type

from dimensional import Ohm, kOhm, mH, nF, uF

from t05_dsl import (
    AmplifierPorts,
    AstablePorts,
    Block,
    BridgePorts,
    CeramicCapacitorSpec,
    ChargePumpPorts,
    DACPorts,
    DividerPorts,
    DiodeSpec,
    DualSupplyOscillatorPorts,
    FilmCapacitorSpec,
    FilterPorts,
    IdealOpAmpSpec,
    IncandescentLampSpec,
    InductorSpec,
    NPNTransistorSpec,
    NE555Spec,
    PassThroughPorts,
    PolarizedElectrolyticCapacitorSpec,
    RectifierPorts,
    ResistorSpec,
    Timer555Ports,
    BipolarElectrolyticCapacitorSpec,
    common_emitter,
    divider_for_values,
    full_wave_rectifier,
    half_wave_rectifier,
    ne555_functional,
    pass_through_decoupler,
    rc_lowpass,
    r2r_ladder,
    rlc_lowpass,
    timer555_astable,
    voltage_divider,
    voltage_doubler,
    wheatstone_bridge,
    wien_bridge_oscillator,
    cascaded_dividers,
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

    # Pyright 1.1.414 widens a literal passed through a generic TypeVar
    # parameter to int. Explicit expected-type contexts preserve the public
    # literal-width contract; the raw section 14.9 inference is isolated in
    # probes/raw_r2r_inference.py and overloads are tested in p07.
    dac1: Block[DACPorts[Literal[1]]] = r2r_ladder(width1, 10 * kOhm)
    dac4: Block[DACPorts[Literal[4]]] = r2r_ladder(width4, 10 * kOhm)
    dac8: Block[DACPorts[Literal[8]]] = r2r_ladder(width8, 10 * kOhm)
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
