from t05_dsl import Block, BlockBuilder, DividerPorts, FilterPorts, Port


def requires_divider_block(block: Block[DividerPorts]) -> None:
    pass


def rejected(b: BlockBuilder) -> None:
    requires_divider_block(b.build(ports=FilterPorts(Port("vin"), Port("out"), Port("gnd"))))  # expect-error
