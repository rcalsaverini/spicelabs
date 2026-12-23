from t05_dsl import Block, DividerPorts


def rejected(block: Block[DividerPorts]) -> None:
    _ = block.ports  # expect-error
