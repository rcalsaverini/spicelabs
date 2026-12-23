from typing import assert_type

from prototype import (
    DerivedDefinition,
    Reified,
    SpecializedThirdPartyPorts,
    accept_explicit_reified,
)


def positive_covariance(
    value: Reified[DerivedDefinition, SpecializedThirdPartyPorts],
) -> None:
    accept_explicit_reified(value)
    assert_type(value.definition, DerivedDefinition)
    assert_type(value.ports, SpecializedThirdPartyPorts)
