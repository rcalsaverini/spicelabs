from prototype import Connectable, ThirdPartyPorts, requires_regulator


def reject_structural_third_party_as_regulator(
    value: Connectable[ThirdPartyPorts],
) -> None:
    requires_regulator(value)  # expect-error
