from prototype import PropertyOnlyPorts, requires_mutable_powered


def reject_read_only_properties(value: PropertyOnlyPorts) -> None:
    requires_mutable_powered(value)  # expect-error
