"""An instantiated occurrence is not the uninstantiated Block definition."""

from runtime_model import Block, DividerPorts, ResistorSpec, voltage_divider


def requires_block(value: Block[DividerPorts]) -> None:
    _ = value


def pass_occurrence() -> None:
    divider = voltage_divider(ResistorSpec(10.0), ResistorSpec(10.0))
    requires_block(divider.instantiate("VD"))  # expect-error
