from prototype import (
    Reified,
    ThirdPartySpec,
    TwoOfThreePorts,
    requires_powered,
)


def reject_missing_gnd(
    value: Reified[ThirdPartySpec, TwoOfThreePorts],
) -> None:
    requires_powered(value)  # expect-error
