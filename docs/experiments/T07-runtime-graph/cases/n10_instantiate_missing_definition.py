"""instantiate() requires a definition argument."""

from runtime_model import BlockBuilder


def instantiate_without_definition(builder: BlockBuilder) -> None:
    _ = builder.instantiate("R1")  # expect-error
