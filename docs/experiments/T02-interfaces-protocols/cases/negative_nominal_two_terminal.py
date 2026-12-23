from prototype import Connectable, PolarizedPorts, requires_nonpolarized


def reject_structurally_connectable_interface(
    value: Connectable[PolarizedPorts],
) -> None:
    requires_nonpolarized(value)  # expect-error
