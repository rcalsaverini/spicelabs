from typing import assert_type

from prototype import (
    AutoConnectable,
    SpecializedThirdPartyPorts,
    accept_auto_connectable,
    auto_extract_ports,
)


def positive_covariance(
    value: AutoConnectable[SpecializedThirdPartyPorts],
) -> None:
    accept_auto_connectable(value)
    assert_type(auto_extract_ports(value), SpecializedThirdPartyPorts)
