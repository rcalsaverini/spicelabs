from prototype import (
    Reified,
    ResistorSpec,
    VoltageRegulatorPorts,
    terminal_ports,
)


def reject_non_two_terminal_interface(
    value: Reified[ResistorSpec, VoltageRegulatorPorts],
) -> None:
    terminal_ports(value)  # expect-error
