from t05_dsl import BlockBuilder, DividerPorts, Port


def rejected(b: BlockBuilder) -> None:
    b.build(ports=DividerPorts(vin=Port("vin"), out=Port("out")))  # expect-error
