"""PEP 695 frozen Reified fields are typed even when auto-variance is invariant."""

from typing import assert_type

from prototype import (
    AutoReified,
    DerivedDefinition,
    SpecializedThirdPartyPorts,
    extract_ports,
    requires_powered,
)


def positive_fields(
    value: AutoReified[DerivedDefinition, SpecializedThirdPartyPorts],
) -> None:
    assert_type(value.name, str)
    assert_type(value.definition, DerivedDefinition)
    assert_type(value.ports, SpecializedThirdPartyPorts)
    assert_type(extract_ports(value), SpecializedThirdPartyPorts)
    requires_powered(value)
