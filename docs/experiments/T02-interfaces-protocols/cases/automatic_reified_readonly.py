"""PEP 695 read-only properties infer covariance in every checker."""

from typing import assert_type

from prototype import (
    AutoReifiedReadOnly,
    BaseDefinition,
    DerivedDefinition,
    NonPolarizedPorts,
    ResistorSpec,
    SpecializedThirdPartyPorts,
    ThirdPartyPorts,
    extract_ports,
    requires_powered,
    requires_two_terminals,
)


def accept_base(
    value: AutoReifiedReadOnly[BaseDefinition, ThirdPartyPorts],
) -> None:
    pass


def positive_covariance(
    value: AutoReifiedReadOnly[DerivedDefinition, SpecializedThirdPartyPorts],
) -> None:
    accept_base(value)
    assert_type(value.definition, DerivedDefinition)
    assert_type(value.ports, SpecializedThirdPartyPorts)


def positive_structural(
    value: AutoReifiedReadOnly[ResistorSpec, NonPolarizedPorts],
) -> None:
    assert_type(extract_ports(value), NonPolarizedPorts)
    requires_two_terminals(value)
    assert_type(value.definition, ResistorSpec)


def positive_powered(
    value: AutoReifiedReadOnly[ResistorSpec, SpecializedThirdPartyPorts],
) -> None:
    requires_powered(value)
    assert_type(extract_ports(value), SpecializedThirdPartyPorts)
