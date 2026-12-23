from t05_dsl import BlockBuilder, Port


def rejected(b: BlockBuilder, port: Port) -> None:
    b.expose(port)  # expect-error
