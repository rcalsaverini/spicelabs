"""A resistor's NonPolarizedPorts interface is not a DividerPorts interface."""

from runtime_model import Connectable, DividerPorts, Resistor


def requires_divider(value: Connectable[DividerPorts]) -> None:
    _ = value


def pass_resistor(resistor: Resistor) -> None:
    requires_divider(resistor)  # expect-error
