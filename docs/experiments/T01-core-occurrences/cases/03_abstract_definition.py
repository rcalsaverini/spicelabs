from typing import assert_type

from t01_model import (
    BlockBuilder,
    Connectable,
    Definition,
    DividerPorts,
    extract_ports,
)


class ExternalOccurrence:
    @property
    def ports(self) -> DividerPorts:
        raise NotImplementedError


class ExternalDefinition:
    def instantiate(self, name: str) -> ExternalOccurrence:
        raise NotImplementedError


def abstract_definition[P](
    b: BlockBuilder, definition: Definition[Connectable[P]]
) -> P:
    occurrence = b.instantiate("THIRD", definition)
    assert_type(occurrence, Connectable[P])
    assert_type(occurrence.ports, P)
    assert_type(extract_ports(occurrence), P)
    return extract_ports(occurrence)


def concrete_is_erased_at_abstract_boundary(
    b: BlockBuilder, definition: ExternalDefinition
) -> None:
    direct = b.instantiate("DIRECT", definition)
    assert_type(direct, ExternalOccurrence)
    assert_type(direct.ports, DividerPorts)
    assert_type(abstract_definition(b, definition), DividerPorts)

    erased: Definition[Connectable[DividerPorts]] = definition
    occurrence = instantiate_erased(b, erased)
    assert_type(occurrence, Connectable[DividerPorts])
    assert_type(occurrence.ports, DividerPorts)


def instantiate_erased(
    b: BlockBuilder, definition: Definition[Connectable[DividerPorts]]
) -> Connectable[DividerPorts]:
    occurrence = b.instantiate("ERASED", definition)
    assert_type(occurrence, Connectable[DividerPorts])
    return occurrence
