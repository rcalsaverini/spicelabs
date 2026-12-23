from t05_dsl import BlockBuilder, NonPolarizedPorts, Port


def rejected(b: BlockBuilder) -> None:
    b.net("n", NonPolarizedPorts(Port("a"), Port("b")))  # expect-error
