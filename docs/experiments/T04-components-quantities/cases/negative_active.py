"""Negative NPN/PNP, BJT, and active-definition substitution cases."""

from prototype import (
    BJT,
    CeramicCapacitorSpec,
    ComparatorSpec,
    CompositeComparatorSpec,
    CompositeOpAmpSpec,
    IdealComparator,
    IdealComparatorSpec,
    IdealOpAmp,
    IdealOpAmpSpec,
    NE555,
    NE555Functional,
    NE555Spec,
    NPNTransistor,
    NPNTransistorSpec,
    OpAmpSpec,
    PNPTransistor,
    PNPTransistorSpec,
    PhysicalComparator,
    PhysicalOpAmp,
    PolarizedElectrolyticCapacitorSpec,
    Resistor,
    ResistorSpec,
    npn_stage,
    pnp_stage,
    requires_bjt,
    requires_comparator,
    requires_ideal_comparator,
    requires_ideal_opamp,
    requires_npn,
    requires_opamp,
    requires_pnp,
    requires_timer555,
    timer555_astable_parts,
)


def reject_pnp_for_npn_stage(pnp: PNPTransistorSpec) -> None:
    npn_stage(pnp)  # expect-error


def reject_npn_for_pnp_stage(npn: NPNTransistorSpec) -> None:
    pnp_stage(npn)  # expect-error


def reject_pnp_occurrence_for_npn(pnp: PNPTransistor) -> None:
    requires_npn(pnp)  # expect-error


def reject_npn_occurrence_for_pnp(npn: NPNTransistor) -> None:
    requires_pnp(npn)  # expect-error


def reject_generic_bjt_for_npn(bjt: BJT) -> None:
    requires_npn(bjt)  # expect-error


def reject_npn_as_pnp(npn: NPNTransistor) -> PNPTransistor:
    return npn  # expect-error


def reject_pnp_as_npn(pnp: PNPTransistor) -> NPNTransistor:
    return pnp  # expect-error


def reject_resistor_for_bjt(resistor: Resistor) -> None:
    requires_bjt(resistor)  # expect-error


def reject_physical_opamp_as_ideal_alias(opamp: PhysicalOpAmp) -> IdealOpAmp:
    return opamp  # expect-error


def reject_ideal_opamp_as_physical_alias(opamp: IdealOpAmp) -> PhysicalOpAmp:
    return opamp  # expect-error


def reject_physical_comparator_as_ideal_alias(
    comparator: PhysicalComparator,
) -> IdealComparator:
    return comparator  # expect-error


def reject_physical_opamp_for_ideal_consumer(definition: OpAmpSpec) -> None:
    requires_ideal_opamp(definition)  # expect-error


def reject_composite_opamp_for_ideal_consumer(
    definition: CompositeOpAmpSpec,
) -> None:
    requires_ideal_opamp(definition)  # expect-error


def reject_physical_comparator_for_ideal_consumer(
    definition: ComparatorSpec,
) -> None:
    requires_ideal_comparator(definition)  # expect-error


def reject_composite_comparator_for_ideal_consumer(
    definition: CompositeComparatorSpec,
) -> None:
    requires_ideal_comparator(definition)  # expect-error


def reject_opamp_for_comparator_consumer(definition: IdealOpAmpSpec) -> None:
    requires_comparator(definition)  # expect-error


def reject_comparator_for_opamp_consumer(definition: IdealComparatorSpec) -> None:
    requires_opamp(definition)  # expect-error


def reject_opamp_for_ideal_comparator_consumer(definition: IdealOpAmpSpec) -> None:
    requires_ideal_comparator(definition)  # expect-error


def reject_comparator_for_ideal_opamp_consumer(
    definition: IdealComparatorSpec,
) -> None:
    requires_ideal_opamp(definition)  # expect-error


def reject_timer_for_opamp_consumer(definition: NE555Spec) -> None:
    requires_opamp(definition)  # expect-error


def reject_functional_timer_for_opamp_consumer(
    definition: NE555Functional,
) -> None:
    requires_opamp(definition)  # expect-error


def reject_opamp_for_timer_consumer(definition: IdealOpAmpSpec) -> None:
    requires_timer555(definition)  # expect-error


def reject_comparator_for_timer_consumer(definition: IdealComparatorSpec) -> None:
    requires_timer555(definition)  # expect-error


def reject_opamp_occurrence_as_definition(opamp: IdealOpAmp) -> None:
    requires_opamp(opamp)  # expect-error


def reject_comparator_occurrence_as_definition(comparator: IdealComparator) -> None:
    requires_comparator(comparator)  # expect-error


def reject_timer_occurrence_as_definition(timer: NE555) -> None:
    requires_timer555(timer)  # expect-error


def reject_ceramic_as_astable_timing_cap(
    ra: ResistorSpec,
    rb: ResistorSpec,
    ceramic: CeramicCapacitorSpec,
    control: CeramicCapacitorSpec,
) -> None:
    timer555_astable_parts(NE555Spec(), ra, rb, ceramic, control)  # expect-error


def reject_polarized_as_astable_control_cap(
    ra: ResistorSpec,
    rb: ResistorSpec,
    timing: PolarizedElectrolyticCapacitorSpec,
    polarized: PolarizedElectrolyticCapacitorSpec,
) -> None:
    timer555_astable_parts(NE555Spec(), ra, rb, timing, polarized)  # expect-error
