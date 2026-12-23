"""A Net value is not a local occurrence endpoint."""

from runtime_model import BlockBuilder, Net


def wire_net(builder: BlockBuilder, net: Net) -> None:
    builder.net("n", net)  # expect-error
