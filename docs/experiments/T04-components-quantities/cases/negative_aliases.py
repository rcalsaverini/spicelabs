"""Negative alias constructor, isinstance, and exact-specialization cases."""

from prototype import (
    BJTPorts,
    Capacitor,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    Inductor,
    PolarizedPorts,
    Reified,
    Resistor,
    ResistorSpec,
    requires_inductor,
    requires_resistor,
)


def reject_resistor_alias_constructor() -> None:
    Resistor()  # expect-error


def reject_ceramic_alias_constructor() -> None:
    CeramicCapacitor()  # expect-error


def reject_isinstance_with_resistor_alias(value: Resistor) -> None:
    isinstance(value, Resistor)  # expect-error


def reject_isinstance_with_ceramic_alias(value: CeramicCapacitor) -> None:
    isinstance(value, CeramicCapacitor)  # expect-error


def reject_ceramic_spec_as_occurrence(
    spec: CeramicCapacitorSpec,
) -> CeramicCapacitor:
    return spec  # expect-error


def reject_ceramic_occurrence_as_spec(
    occurrence: CeramicCapacitor,
) -> CeramicCapacitorSpec:
    return occurrence  # expect-error


def reject_resistor_spec_as_occurrence(spec: ResistorSpec) -> Resistor:
    return spec  # expect-error


def reject_resistor_with_bjt_ports_as_resistor(
    value: Reified[ResistorSpec, BJTPorts],
) -> Resistor:
    return value  # expect-error


def reject_resistor_with_polarized_ports_as_resistor(
    value: Reified[ResistorSpec, PolarizedPorts],
) -> Resistor:
    return value  # expect-error


def reject_inconsistent_pair_as_capacitor(
    value: Reified[ResistorSpec, PolarizedPorts],
) -> Capacitor:
    return value  # expect-error


def reject_inductor_as_resistor(inductor: Inductor) -> Resistor:
    return inductor  # expect-error


def reject_inductor_for_resistor_consumer(inductor: Inductor) -> None:
    requires_resistor(inductor)  # expect-error


def reject_resistor_for_inductor_consumer(resistor: Resistor) -> None:
    requires_inductor(resistor)  # expect-error
