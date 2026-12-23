from prototype import (
    Connectable,
    VoltageRegulatorPorts,
    requires_two_terminals,
)


def reject_three_terminal_interface(
    value: Connectable[VoltageRegulatorPorts],
) -> None:
    requires_two_terminals(value)  # expect-error
