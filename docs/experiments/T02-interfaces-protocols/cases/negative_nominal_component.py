from prototype import Inductor, requires_resistor


def reject_same_ports_different_definition(value: Inductor) -> None:
    requires_resistor(value)  # expect-error
