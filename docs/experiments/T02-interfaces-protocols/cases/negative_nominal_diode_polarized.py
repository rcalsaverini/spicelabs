from prototype import Connectable, DiodePorts, requires_polarized_ports


def reject_diode_as_polarized(value: Connectable[DiodePorts]) -> None:
    requires_polarized_ports(value)  # expect-error
