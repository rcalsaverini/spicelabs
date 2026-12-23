from t05_dsl import BlockBuilder, DividerPorts, Port


def rejected(b: BlockBuilder) -> None:
    b.build(DividerPorts(vin=Port("vin"), out=Port("out"), gnd=Port("gnd")))  # expect-error
