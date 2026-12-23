"""Exploration: PEP 695 Reified auto-variance and read-only property alternative.

``AutoReified`` is a frozen dataclass; pyright/ty/basedpyright infer invariance
despite runtime immutability, while mypy/pyrefly/zuban accept covariance.
``AutoReifiedReadOnly`` exposes read-only properties and infers covariance in
every checker. This is not a passing fixture.
"""

from dataclasses import dataclass
from typing import assert_type

from prototype import (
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


@dataclass(frozen=True)
class AutoReified[D, P]:
    name: str
    definition: D
    ports: P


class AutoReifiedReadOnly[D, P]:
    def __init__(self, name: str, definition: D, ports: P) -> None:
        self._name = name
        self._definition = definition
        self._ports = ports

    @property
    def name(self) -> str:
        return self._name

    @property
    def definition(self) -> D:
        return self._definition

    @property
    def ports(self) -> P:
        return self._ports


def take_auto_ro(
    value: AutoReifiedReadOnly[BaseDefinition, ThirdPartyPorts],
) -> None:
    pass


def take_auto_frozen(
    value: AutoReified[BaseDefinition, ThirdPartyPorts],
) -> None:
    pass


def positive_readonly(
    value: AutoReifiedReadOnly[DerivedDefinition, SpecializedThirdPartyPorts],
) -> None:
    take_auto_ro(value)
    assert_type(value.definition, DerivedDefinition)
    assert_type(value.ports, SpecializedThirdPartyPorts)


def positive_frozen(
    value: AutoReified[DerivedDefinition, SpecializedThirdPartyPorts],
) -> None:
    take_auto_frozen(value)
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
