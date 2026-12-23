from t05_dsl import BlockBuilder, DividerPorts, Port


def rejected(b: BlockBuilder) -> None:
    b.instantiate("X", DividerPorts(vin=Port("vin"), out=Port("out"), gnd=Port("gnd")))  # expect-error
