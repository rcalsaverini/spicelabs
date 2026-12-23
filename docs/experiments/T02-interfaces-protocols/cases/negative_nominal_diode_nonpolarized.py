from prototype import Connectable, DiodePorts, requires_nonpolarized


def reject_diode_as_nonpolarized(value: Connectable[DiodePorts]) -> None:
    requires_nonpolarized(value)  # expect-error
