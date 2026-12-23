"""build() requires the explicit ports keyword."""

from runtime_model import BlockBuilder


def build_without_ports(builder: BlockBuilder) -> None:
    _ = builder.build()  # expect-error
