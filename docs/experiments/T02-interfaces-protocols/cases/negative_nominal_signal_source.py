from prototype import Connectable, SignalSourcePorts, requires_regulator


def reject_structurally_identical_interface(
    value: Connectable[SignalSourcePorts],
) -> None:
    requires_regulator(value)  # expect-error
