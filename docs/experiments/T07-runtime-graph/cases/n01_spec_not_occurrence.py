"""A definition/specification value cannot stand in for an occurrence."""

from runtime_model import Resistor, ResistorSpec


def consume_resistor(value: Resistor) -> None:
    _ = value


consume_resistor(ResistorSpec(10.0))  # expect-error
