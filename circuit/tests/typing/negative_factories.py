"""Reference factory restrictions and literal-width rejection in the builder."""

from typing import Literal

from contract_helpers import requires_8bits
from dimensional import V, kOhm, nF, uF, uH
from reference_circuits import (
    DividerPorts,
    FilterPorts,
    common_emitter,
    full_wave_rectifier,
    half_wave_rectifier,
    ne555_functional_from,
    r2r_ladder,
    rc_lowpass,
    rlc_lowpass,
    timer555_astable,
    voltage_divider,
    voltage_doubler,
    wheatstone_bridge,
    wien_bridge_oscillator,
)

from circuit import (
    Block,
    BlockBuilder,
    CeramicCapacitorSpec,
    ControlledSinkSpec,
    DACPorts,
    DiodeSpec,
    FilmCapacitorSpec,
    IdealComparatorSpec,
    IdealOpAmpSpec,
    IncandescentLampSpec,
    InductorSpec,
    NE555Spec,
    NPNTransistorSpec,
    OutputBufferSpec,
    PNPTransistorSpec,
    PolarizedElectrolyticCapacitorSpec,
    ResistorSpec,
    Timer555Def,
    TimerLatchSpec,
)


def reject_component_constraints() -> None:
    r = ResistorSpec(10 * kOhm)
    coil = InductorSpec(10 * uH)
    polar = PolarizedElectrolyticCapacitorSpec(10 * uF)
    ceramic = CeramicCapacitorSpec(10 * nF)
    film = FilmCapacitorSpec(10 * nF)
    d = DiodeSpec()

    rc_lowpass(r, polar)  # E[arg-type;reportArgumentType]
    rc_lowpass(coil, film)  # E[arg-type;reportArgumentType]
    rc_lowpass(r, 5 * V)  # E[arg-type;reportArgumentType]
    rlc_lowpass(r, coil, polar)  # E[arg-type;reportArgumentType]
    half_wave_rectifier(d, ceramic, r)  # E[arg-type;reportArgumentType]
    full_wave_rectifier(d, ceramic, r)  # E[arg-type;reportArgumentType]
    voltage_doubler(d, polar, polar)  # E[arg-type;reportArgumentType]
    voltage_doubler(d, film, film)  # E[arg-type;reportArgumentType]
    voltage_divider(r, coil)  # E[arg-type;reportArgumentType]
    wheatstone_bridge(r, r, r, coil)  # E[arg-type;reportArgumentType]
    timer555_astable(NE555Spec(), r, r, ceramic, ceramic)  # E[arg-type;reportArgumentType]
    timer555_astable(NE555Spec(), r, r, polar, polar)  # E[arg-type;reportArgumentType]
    common_emitter(PNPTransistorSpec(), r, r, r, r, film, film)  # E[arg-type;reportArgumentType]
    npn = NPNTransistorSpec()
    common_emitter(npn, r, r, r, r, polar, film)  # E[arg-type;reportArgumentType]
    common_emitter(npn, r, r, r, r, film, polar)  # E[arg-type;reportArgumentType]
    lamp = IncandescentLampSpec()
    opamp = IdealOpAmpSpec()
    wien_bridge_oscillator(opamp, r, polar, r, lamp)  # E[arg-type;reportArgumentType]


def reject_powered_factory_inputs(
    divider: Block[DividerPorts], r: ResistorSpec, ceramic: CeramicCapacitorSpec,
    polar: PolarizedElectrolyticCapacitorSpec,
) -> None:
    timer555_astable(divider, r, r, polar, ceramic)  # E[arg-type;reportArgumentType]
    lamp = IncandescentLampSpec()
    wien_bridge_oscillator(divider, r, ceramic, r, lamp)  # E[arg-type;reportArgumentType]
    comp = IdealComparatorSpec()
    latch, buffer, sink = TimerLatchSpec(), OutputBufferSpec(), ControlledSinkSpec()
    ne555_functional_from(divider, comp, latch, buffer, sink)  # E[arg-type;reportArgumentType]


def reject_width_inference(b: BlockBuilder) -> None:
    four: Literal[4] = 4
    instance = b.instantiate("D4", r2r_ladder(four, 10 * kOhm))
    requires_8bits(instance)  # E[arg-type;reportArgumentType]


def reject_unknown_width(b: BlockBuilder, width: int) -> None:
    instance = b.instantiate("D", r2r_ladder(width, 10 * kOhm))
    requires_8bits(instance)  # E[arg-type;reportArgumentType]


def reject_width_result(four: Block[DACPorts[Literal[4]]]) -> Block[DACPorts[Literal[8]]]:
    return four  # E[return-value;reportReturnType]


def reject_dac_inputs() -> None:
    r2r_ladder(8, 5 * V)  # E[call-overload|arg-type;reportCallIssue|reportArgumentType]
    r2r_ladder("8", 10 * kOhm)  # E[call-overload|type-var;reportCallIssue|reportArgumentType]


def reject_union_timer(value: NE555Spec | Block[FilterPorts]) -> Timer555Def:
    return value  # E[return-value;reportReturnType]
