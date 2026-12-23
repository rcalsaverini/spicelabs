"""A component specification is not a usable endpoint."""

from runtime_model import BlockBuilder, ResistorSpec


def wire_spec(builder: BlockBuilder) -> None:
    builder.net("n", ResistorSpec(10.0))  # expect-error
