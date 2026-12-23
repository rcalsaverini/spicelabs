from prototype import (
    DiodeSpec,
    NonPolarizedPorts,
    Reified,
    requires_two_terminal_resistive,
)


def reject_definition_without_resistance(
    value: Reified[DiodeSpec, NonPolarizedPorts],
) -> None:
    requires_two_terminal_resistive(value)  # expect-error
