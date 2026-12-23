from prototype import DiodeSpec, Reified, DiodePorts, requires_resistance


def reject_missing_resistance(value: Reified[DiodeSpec, DiodePorts]) -> None:
    requires_resistance(value)  # expect-error
