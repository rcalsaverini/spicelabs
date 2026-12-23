from typing import assert_type

from prototype import (
    Connectable,
    SpecializedThirdPartyPorts,
    accept_connectable_object,
    accept_explicit_connectable,
    extract_ports,
)


def positive_covariance(
    value: Connectable[SpecializedThirdPartyPorts],
) -> None:
    accept_explicit_connectable(value)
    accept_connectable_object(value)
    assert_type(extract_ports(value), SpecializedThirdPartyPorts)
