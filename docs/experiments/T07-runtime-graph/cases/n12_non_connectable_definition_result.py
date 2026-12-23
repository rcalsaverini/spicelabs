"""A definition returning a non-Connectable instance cannot be instantiated."""

from runtime_model import BlockBuilder


class NotConnectable:
    pass


class BadDefinition:
    def instantiate(self, name: str) -> NotConnectable:
        return NotConnectable()


def instantiate_bad(builder: BlockBuilder) -> None:
    _ = builder.instantiate("X", BadDefinition())  # expect-error
