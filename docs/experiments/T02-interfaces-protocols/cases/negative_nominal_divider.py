from prototype import Connectable, DividerPorts, requires_regulator


def reject_structurally_identical_interface(
    value: Connectable[DividerPorts],
) -> None:
    requires_regulator(value)  # expect-error
