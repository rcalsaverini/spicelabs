from prototype import Reified, ThirdPartySpec, WrongPoweredPorts, requires_powered


def reject_wrong_gnd_type(
    value: Reified[ThirdPartySpec, WrongPoweredPorts],
) -> None:
    requires_powered(value)  # expect-error
