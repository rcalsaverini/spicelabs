"""expose() requires a local Net, not an occurrence endpoint."""

from runtime_model import BlockBuilder, Resistor


def expose_endpoint(builder: BlockBuilder, resistor: Resistor) -> None:
    _ = builder.expose(resistor.ports.a)  # expect-error
