"""An uninstantiated Block is not accepted as a local endpoint."""

from runtime_model import BlockBuilder, ResistorSpec, voltage_divider


def wire_block(builder: BlockBuilder) -> None:
    divider = voltage_divider(ResistorSpec(10.0), ResistorSpec(10.0))
    builder.net("n", divider)  # expect-error
