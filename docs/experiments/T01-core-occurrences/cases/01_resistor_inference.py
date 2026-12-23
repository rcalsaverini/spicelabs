from typing import assert_type

from t01_model import (
    BlockBuilder,
    Connectable,
    Inductor,
    NonPolarizedPorts,
    Resistor,
    ResistorSpec,
    extract_ports,
)


def requires_resistor(value: Resistor) -> Resistor:
    return value


def requires_inductor(value: Inductor) -> Inductor:
    return value


def requires_non_polarized(value: Connectable[NonPolarizedPorts]) -> None:
    pass


def exercise(b: BlockBuilder, spec: ResistorSpec) -> None:
    r1 = b.instantiate("R1", spec)
    r2 = b.instantiate("R2", spec)
    assert_type(r1, Resistor)
    assert_type(r2, Resistor)
    assert_type(r1.definition, ResistorSpec)
    assert_type(r1.ports, NonPolarizedPorts)
    assert_type(extract_ports(r1), NonPolarizedPorts)
    assert_type(r2.definition, ResistorSpec)
    assert_type(requires_resistor(r1), Resistor)
    assert_type(requires_resistor(r2), Resistor)
    requires_non_polarized(r1)
    requires_non_polarized(r2)
