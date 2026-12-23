"""A Block has no public .ports interface; instantiate it first."""

from runtime_model import ResistorSpec, voltage_divider


def read_ports() -> None:
    divider = voltage_divider(ResistorSpec(10.0), ResistorSpec(10.0))
    _ = divider.ports  # expect-error
