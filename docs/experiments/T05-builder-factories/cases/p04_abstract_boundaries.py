from typing import Literal, assert_type

from dimensional import kOhm, nF, uF

from t05_dsl import (
    AstablePorts,
    BipolarElectrolyticCapacitorSpec,
    Block,
    BlockBuilder,
    CeramicCapacitorSpec,
    ComparatorDef,
    Connectable,
    Definition,
    DividerPorts,
    DualSupplyOscillatorPorts,
    FilmCapacitorSpec,
    FilterPorts,
    IdealComparatorSpec,
    IdealOpAmpSpec,
    IncandescentLampSpec,
    NE555Spec,
    NonPolarizedCapacitorDef,
    OpAmpSpec,
    OutputBufferSpec,
    Port,
    PolarizedElectrolyticCapacitorSpec,
    ResistorSpec,
    Timer555Def,
    Timer555Ports,
    TimerLatchSpec,
    ControlledSinkSpec,
    ne555_functional,
    ne555_functional_from,
    rc_lowpass,
    timer555_astable,
    voltage_divider,
    wien_bridge_oscillator,
)
from t05_composites import (
    comparator_block,
    controlled_sink_block,
    opamp_block,
    output_buffer_block,
    timer_latch_block,
)


def as_timer_definition(value: Timer555Def) -> Timer555Def:
    return value


def as_comparator_definition(value: ComparatorDef) -> ComparatorDef:
    return value


def as_divider_definition(
    value: Definition[Connectable[DividerPorts]],
) -> Definition[Connectable[DividerPorts]]:
    return value


def promote_object(value: object) -> object:
    return value


def accepts_timer_astable(timer: Timer555Def) -> Block[AstablePorts]:
    astable = timer555_astable(
        timer,
        ResistorSpec(1 * kOhm),
        ResistorSpec(68 * kOhm),
        PolarizedElectrolyticCapacitorSpec(10 * uF),
        CeramicCapacitorSpec(10 * nF),
    )
    assert_type(astable, Block[AstablePorts])
    return astable


def accepts_timer_ports(b: BlockBuilder, timer: Timer555Def) -> Timer555Ports:
    occurrence = b.instantiate("U1", timer)
    assert_type(occurrence, Connectable[Timer555Ports])
    assert_type(occurrence.ports, Timer555Ports)
    assert_type(occurrence.ports.vcc, Port)
    return occurrence.ports


def interchangable_timers(b: BlockBuilder) -> None:
    ic_clock = accepts_timer_astable(NE555Spec())
    functional_clock = accepts_timer_astable(ne555_functional())
    assert_type(ic_clock, Block[AstablePorts])
    assert_type(functional_clock, Block[AstablePorts])

    ic_ports = accepts_timer_ports(b, NE555Spec())
    functional_ports = accepts_timer_ports(b, ne555_functional())
    assert_type(ic_ports, Timer555Ports)
    assert_type(functional_ports, Timer555Ports)
    assert_type(ic_ports.trigger, Port)


def choose_timer(use_ic: bool) -> Timer555Def:
    if use_ic:
        return NE555Spec()
    return ne555_functional()


def choose_timer_union(use_ic: bool) -> NE555Spec | Block[Timer555Ports]:
    if use_ic:
        return NE555Spec()
    return ne555_functional()


def branch_and_union(b: BlockBuilder, use_ic: bool) -> None:
    chosen = choose_timer(use_ic)
    assert_type(chosen, Timer555Def)
    accepts_timer_astable(chosen)

    union = choose_timer_union(use_ic)
    assert_type(union, NE555Spec | Block[Timer555Ports])
    wide_definition = as_timer_definition(union)
    assert_type(wide_definition, Timer555Def)
    accepts_timer_astable(wide_definition)

    occurrence = b.instantiate("U", union)
    assert_type(occurrence.ports, Timer555Ports)
    assert_type(occurrence.ports.trigger, Port)


def instantiate_any[P](b: BlockBuilder, definition: Definition[Connectable[P]]) -> P:
    occurrence = b.instantiate("X", definition)
    assert_type(occurrence, Connectable[P])
    return occurrence.ports


def generic_boundaries(b: BlockBuilder, erased: Timer555Def) -> None:
    from_primitive = instantiate_any(b, NE555Spec())
    from_composite = instantiate_any(b, ne555_functional())
    from_erased = instantiate_any(b, erased)
    from_divider = instantiate_any(
        b, voltage_divider(ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm))
    )
    assert_type(from_primitive, Timer555Ports)
    assert_type(from_composite, Timer555Ports)
    assert_type(from_erased, Timer555Ports)
    assert_type(from_divider, DividerPorts)
    assert_type(from_primitive.vcc, Port)
    assert_type(from_divider.vin, Port)


def pick_ports[P](
    first: Definition[Connectable[P]],
    second: Definition[Connectable[P]],
) -> P:
    return first.instantiate("A").ports


def inference_widening() -> None:
    same = pick_ports(NE555Spec(), ne555_functional())
    assert_type(same, Timer555Ports)

    # Mypy widens P to object here while Pyright/ty/pyrefly/zuban infer
    # Timer555Ports | DividerPorts; only object is common to all six.
    mixed_object = promote_object(
        pick_ports(
            NE555Spec(),
            voltage_divider(ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm)),
        )
    )
    assert_type(mixed_object, object)


def choose_cap(
    kind: Literal["ceramic", "film", "bipolar"],
) -> NonPolarizedCapacitorDef:
    if kind == "ceramic":
        return CeramicCapacitorSpec(100 * nF)
    if kind == "film":
        return FilmCapacitorSpec(100 * nF)
    return BipolarElectrolyticCapacitorSpec(10 * uF)


def cap_union_definitions() -> CeramicCapacitorSpec | FilmCapacitorSpec | BipolarElectrolyticCapacitorSpec:
    return CeramicCapacitorSpec(100 * nF)


def cap_branches(kind: Literal["ceramic", "film", "bipolar"]) -> None:
    definition = choose_cap(kind)
    assert_type(definition, NonPolarizedCapacitorDef)
    filt = rc_lowpass(ResistorSpec(10 * kOhm), definition)
    assert_type(filt, Block[FilterPorts])

    union = cap_union_definitions()
    assert_type(
        union,
        CeramicCapacitorSpec | FilmCapacitorSpec | BipolarElectrolyticCapacitorSpec,
    )
    union_filter = rc_lowpass(ResistorSpec(10 * kOhm), union)
    assert_type(union_filter, Block[FilterPorts])


def composite_from_definitions() -> None:
    primitive = ne555_functional_from(
        IdealComparatorSpec(),
        IdealComparatorSpec(),
        TimerLatchSpec(),
        OutputBufferSpec(),
        ControlledSinkSpec(),
    )
    composite = ne555_functional_from(
        comparator_block(),
        comparator_block(),
        timer_latch_block(),
        output_buffer_block(),
        controlled_sink_block(),
    )
    assert_type(primitive, Block[Timer555Ports])
    assert_type(composite, Block[Timer555Ports])

    comparator_def = as_comparator_definition(comparator_block())
    assert_type(comparator_def, ComparatorDef)


def oscillators_with_opamp_definitions() -> None:
    ideal = wien_bridge_oscillator(
        IdealOpAmpSpec(),
        ResistorSpec(10 * kOhm),
        CeramicCapacitorSpec(10 * nF),
        ResistorSpec(10 * kOhm),
        IncandescentLampSpec(),
    )
    physical = wien_bridge_oscillator(
        OpAmpSpec(part="TL072"),
        ResistorSpec(10 * kOhm),
        CeramicCapacitorSpec(10 * nF),
        ResistorSpec(10 * kOhm),
        IncandescentLampSpec(),
    )
    composite = wien_bridge_oscillator(
        opamp_block(),
        ResistorSpec(10 * kOhm),
        CeramicCapacitorSpec(10 * nF),
        ResistorSpec(10 * kOhm),
        IncandescentLampSpec(),
    )
    assert_type(ideal, Block[DualSupplyOscillatorPorts])
    assert_type(physical, Block[DualSupplyOscillatorPorts])
    assert_type(composite, Block[DualSupplyOscillatorPorts])


def use_divider_as_definition(
    definition: Definition[Connectable[DividerPorts]], b: BlockBuilder
) -> DividerPorts:
    occurrence = b.instantiate("VD", definition)
    assert_type(occurrence, Connectable[DividerPorts])
    assert_type(occurrence.ports, DividerPorts)
    return occurrence.ports


def block_as_definition(b: BlockBuilder) -> None:
    divider = voltage_divider(ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm))
    assert_type(divider, Block[DividerPorts])
    ports = use_divider_as_definition(divider, b)
    assert_type(ports, DividerPorts)
    assert_type(ports.out, Port)

    wide_definition = as_divider_definition(divider)
    assert_type(wide_definition, Definition[Connectable[DividerPorts]])
    occurrence = b.instantiate("VD2", wide_definition)
    assert_type(occurrence, Connectable[DividerPorts])
    assert_type(occurrence.ports, DividerPorts)


def external_timer_definition() -> Timer555Def:
    class ExternalOccurrence:
        @property
        def ports(self) -> Timer555Ports:
            raise NotImplementedError

    class ExternalTimer:
        def instantiate(self, name: str) -> ExternalOccurrence:
            return ExternalOccurrence()

    return ExternalTimer()


def third_party_timer(b: BlockBuilder) -> None:
    external = external_timer_definition()
    assert_type(external, Timer555Def)
    accepts_timer_astable(external)
    ports = accepts_timer_ports(b, external)
    assert_type(ports, Timer555Ports)
