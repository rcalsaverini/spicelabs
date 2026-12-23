from t05_dsl import BlockBuilder, Net


def rejected(b: BlockBuilder, net: Net) -> None:
    b.net("n", net)  # expect-error
