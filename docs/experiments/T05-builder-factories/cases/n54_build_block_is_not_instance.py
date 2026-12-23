from t05_dsl import BlockBuilder, BlockInstance, DividerPorts, Port


def requires_instance(instance: BlockInstance[DividerPorts]) -> None:
    pass


def rejected(b: BlockBuilder) -> None:
    requires_instance(b.build(ports=DividerPorts(vin=Port("vin"), out=Port("out"), gnd=Port("gnd"))))  # expect-error
