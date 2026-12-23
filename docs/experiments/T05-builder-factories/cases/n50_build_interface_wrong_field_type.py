from t05_dsl import BlockBuilder, DividerPorts, Net, Port


def rejected(b: BlockBuilder, net: Net) -> None:
    b.build(ports=DividerPorts(vin=net, out=Port("out"), gnd=Port("gnd")))  # expect-error
