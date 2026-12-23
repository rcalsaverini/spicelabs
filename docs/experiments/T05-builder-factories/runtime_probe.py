"""Minimal T05 runtime probe for factory execution and build completeness.

This is not a graph or interface-reification conformance suite (T07/T08 own
those). It verifies that the reference factory bodies execute, return the
declared public interface types, preserve fresh endpoint identity, and never
finalize an unfinished builder.
"""

from __future__ import annotations

from typing import Callable

from dimensional import Ohm, kOhm, mH, nF, uF

from t05_composites import (
    comparator_block,
    controlled_sink_block,
    opamp_block,
    output_buffer_block,
    timer_latch_block,
)
from t05_dsl import (
    AmplifierPorts,
    AstablePorts,
    Block,
    BlockBuilder,
    BridgePorts,
    CeramicCapacitorSpec,
    ChargePumpPorts,
    ControlledSinkSpec,
    DiodeSpec,
    DividerPorts,
    DualSupplyOscillatorPorts,
    FilmCapacitorSpec,
    FilterPorts,
    IdealComparatorSpec,
    IdealOpAmpSpec,
    IncandescentLampSpec,
    InductorSpec,
    NPNTransistorSpec,
    NE555Spec,
    OpAmpPorts,
    OpAmpSpec,
    OutputBufferSpec,
    PassThroughPorts,
    PolarizedElectrolyticCapacitorSpec,
    Port,
    RectifierPorts,
    ResistorSpec,
    Timer555Ports,
    TimerLatchSpec,
    ComparatorPorts,
    BufferPorts,
    ControlledSinkPorts,
    TimerLatchPorts,
    BipolarElectrolyticCapacitorSpec,
    common_emitter,
    divider_for_values,
    full_wave_rectifier,
    half_wave_rectifier,
    ne555_functional,
    ne555_functional_from,
    pass_through_decoupler,
    r2r_ladder,
    r2r_ladder_typed,
    rc_lowpass,
    rlc_lowpass,
    timer555_astable,
    voltage_divider,
    voltage_doubler,
    wheatstone_bridge,
    wien_bridge_oscillator,
    cascaded_dividers,
)

checks = 0


def check(condition: bool, label: str) -> None:
    global checks
    assert condition, label
    checks += 1


def check_equal(actual: object, expected: object, label: str) -> None:
    check(actual == expected, f"{label}: {actual!r} != {expected!r}")


def check_raises_value_error(call: Callable[[], object], label: str) -> None:
    try:
        call()
    except ValueError:
        check(True, label)
    else:
        raise AssertionError(f"{label}: expected ValueError")


def check_ports_type(block: Block[object], expected: type[object], label: str) -> None:
    instance = block.instantiate("X")
    check(type(instance.ports) is expected, f"{label}: {type(instance.ports).__name__}")


def factory_interfaces() -> None:
    divider = voltage_divider(ResistorSpec(10 * kOhm), ResistorSpec(22 * kOhm))
    check(type(divider) is Block, "voltage_divider returns Block")
    check_ports_type(divider, DividerPorts, "voltage_divider")

    for cap, label in (
        (CeramicCapacitorSpec(100 * nF), "ceramic"),
        (FilmCapacitorSpec(100 * nF), "film"),
        (BipolarElectrolyticCapacitorSpec(10 * uF), "bipolar"),
    ):
        rc = rc_lowpass(ResistorSpec(10 * kOhm), cap)
        check(type(rc) is Block, f"rc_lowpass {label} returns Block")
        check_ports_type(rc, FilterPorts, f"rc_lowpass {label}")

    rlc = rlc_lowpass(
        ResistorSpec(100 * Ohm), InductorSpec(10 * mH), CeramicCapacitorSpec(100 * nF)
    )
    check_ports_type(rlc, FilterPorts, "rlc_lowpass")

    r = ResistorSpec(10 * kOhm)
    bridge = wheatstone_bridge(r, r, r, r)
    check_ports_type(bridge, BridgePorts, "wheatstone_bridge")

    diode = DiodeSpec()
    reservoir = PolarizedElectrolyticCapacitorSpec(100 * uF)
    load = ResistorSpec(10 * kOhm)
    check_ports_type(half_wave_rectifier(diode, reservoir, load), RectifierPorts, "half_wave")
    check_ports_type(full_wave_rectifier(diode, reservoir, load), RectifierPorts, "full_wave")

    amplifier = common_emitter(
        NPNTransistorSpec(part="BC547A"),
        ResistorSpec(47 * kOhm),
        ResistorSpec(10 * kOhm),
        ResistorSpec(4_700 * Ohm),
        ResistorSpec(1_000 * Ohm),
        FilmCapacitorSpec(1 * uF),
        FilmCapacitorSpec(1 * uF),
    )
    check_ports_type(amplifier, AmplifierPorts, "common_emitter")

    oscillator = wien_bridge_oscillator(
        IdealOpAmpSpec(),
        ResistorSpec(10 * kOhm),
        CeramicCapacitorSpec(10 * nF),
        ResistorSpec(10 * kOhm),
        IncandescentLampSpec(),
    )
    check_ports_type(oscillator, DualSupplyOscillatorPorts, "wien ideal opamp")

    physical = wien_bridge_oscillator(
        OpAmpSpec(part="TL072"),
        ResistorSpec(10 * kOhm),
        CeramicCapacitorSpec(10 * nF),
        ResistorSpec(10 * kOhm),
        IncandescentLampSpec(),
    )
    check_ports_type(physical, DualSupplyOscillatorPorts, "wien physical opamp")

    composite = wien_bridge_oscillator(
        opamp_block(),
        ResistorSpec(10 * kOhm),
        CeramicCapacitorSpec(10 * nF),
        ResistorSpec(10 * kOhm),
        IncandescentLampSpec(),
    )
    check_ports_type(composite, DualSupplyOscillatorPorts, "wien composite opamp")

    pump = voltage_doubler(
        DiodeSpec(),
        CeramicCapacitorSpec(1 * uF),
        PolarizedElectrolyticCapacitorSpec(10 * uF),
    )
    check_ports_type(pump, ChargePumpPorts, "voltage_doubler")

    timer = ne555_functional()
    check_ports_type(timer, Timer555Ports, "ne555_functional")

    composed = ne555_functional_from(
        comparator_block(),
        comparator_block(),
        timer_latch_block(),
        output_buffer_block(),
        controlled_sink_block(),
    )
    check_ports_type(composed, Timer555Ports, "ne555_functional_from composites")

    primitive = ne555_functional_from(
        IdealComparatorSpec(),
        IdealComparatorSpec(),
        TimerLatchSpec(),
        OutputBufferSpec(),
        ControlledSinkSpec(),
    )
    check_ports_type(primitive, Timer555Ports, "ne555_functional_from primitives")

    ra = ResistorSpec(1 * kOhm)
    rb = ResistorSpec(68 * kOhm)
    ct = PolarizedElectrolyticCapacitorSpec(10 * uF)
    cc = CeramicCapacitorSpec(10 * nF)
    ic_clock = timer555_astable(NE555Spec(), ra, rb, ct, cc)
    func_clock = timer555_astable(ne555_functional(), ra, rb, ct, cc)
    check_ports_type(ic_clock, AstablePorts, "timer555_astable NE555")
    check_ports_type(func_clock, AstablePorts, "timer555_astable composite")

    decoupler = pass_through_decoupler(CeramicCapacitorSpec(100 * nF))
    check_ports_type(decoupler, PassThroughPorts, "pass_through_decoupler")

    cascade = cascaded_dividers(divider, divider)
    check_ports_type(cascade, DividerPorts, "cascaded_dividers")

    values = divider_for_values(10 * kOhm, 22 * kOhm)
    check_ports_type(values, DividerPorts, "divider_for_values")


def composites() -> None:
    check_ports_type(comparator_block(), ComparatorPorts, "comparator_block")
    check_ports_type(opamp_block(), OpAmpPorts, "opamp_block")
    check_ports_type(timer_latch_block(), TimerLatchPorts, "timer_latch_block")
    check_ports_type(output_buffer_block(), BufferPorts, "output_buffer_block")
    check_ports_type(controlled_sink_block(), ControlledSinkPorts, "controlled_sink_block")


def ladder_probe() -> None:
    for width in (1, 4, 8):
        block = r2r_ladder(width, 10 * kOhm)
        ports = block.instantiate("D").ports
        check_equal(len(ports.bits.ports), width, f"r2r_ladder width {width} count")
        check_equal(ports.bits.width, width, f"r2r_ladder width {width} width")
        typed = r2r_ladder_typed(width, 10 * kOhm)
        typed_ports = typed.instantiate("D").ports
        check_equal(len(typed_ports.bits.ports), width, f"r2r_ladder_typed {width} count")
        check_equal(typed_ports.bits.width, width, f"r2r_ladder_typed {width} width")

    check_raises_value_error(lambda: r2r_ladder(0, 10 * kOhm), "r2r_ladder width 0")
    check_raises_value_error(lambda: r2r_ladder(-1, 10 * kOhm), "r2r_ladder width -1")
    check_raises_value_error(lambda: r2r_ladder_typed(0, 10 * kOhm), "r2r_ladder_typed width 0")


def identity_and_surface_probe() -> None:
    divider = voltage_divider(ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm))
    check(not hasattr(divider, "ports"), "Block exposes no public ports")
    left = divider.instantiate("LEFT")
    right = divider.instantiate("RIGHT")
    check(left.ports.vin != right.ports.vin, "fresh block instance endpoints")
    check(left.definition == right.definition, "block instances retain definition")

    other = voltage_divider(ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm))
    check(
        divider.instantiate("A").ports.vin != other.instantiate("A").ports.vin,
        "independent builds do not share endpoint identity",
    )

    spec = ResistorSpec(10 * kOhm)
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", spec)
        r2 = b.instantiate("R2", spec)
        check(r1.ports.a != r2.ports.a, "repeated spec instantiation is fresh")
        check(r1.definition == r2.definition, "repeated spec instantiation keeps spec")
        check_equal(type(r1.ports.a), Port, "occurrence endpoint type")


def build_completeness_probe() -> None:
    with BlockBuilder() as incomplete:
        incomplete.instantiate("R", ResistorSpec(10 * kOhm))
        check_raises_value_error(
            lambda: incomplete.build(
                ports=DividerPorts(Port("vin"), Port("out"), Port("gnd"))
            ),
            "build rejects unassigned local terminals",
        )

    with BlockBuilder() as complete:
        r1 = complete.instantiate("R1", ResistorSpec(10 * kOhm))
        r2 = complete.instantiate("R2", ResistorSpec(10 * kOhm))
        vin = complete.net("vin", r1.ports.a)
        out = complete.net("out", r1.ports.b, r2.ports.a)
        gnd = complete.net("gnd", r2.ports.b)
        built = complete.build(
            ports=DividerPorts(
                vin=complete.expose(vin),
                out=complete.expose(out),
                gnd=complete.expose(gnd),
            )
        )
        check(type(built) is Block, "complete build returns Block")


def main() -> None:
    factory_interfaces()
    composites()
    ladder_probe()
    identity_and_surface_probe()
    build_completeness_probe()
    print(f"T05 runtime probe: {checks} checks passed")


if __name__ == "__main__":
    main()
