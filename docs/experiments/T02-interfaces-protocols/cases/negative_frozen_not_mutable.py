from prototype import SignalSourcePorts, requires_mutable_powered


def reject_read_only_frozen_fields(value: SignalSourcePorts) -> None:
    requires_mutable_powered(value)  # expect-error
