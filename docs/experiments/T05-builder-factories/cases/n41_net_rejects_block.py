from t05_dsl import Block, BlockBuilder, DividerPorts


def rejected(b: BlockBuilder, block: Block[DividerPorts]) -> None:
    b.net("n", block)  # expect-error
