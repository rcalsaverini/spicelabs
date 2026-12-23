from t05_dsl import Block, Connectable, DividerPorts


def requires_divider_connectable(value: Connectable[DividerPorts]) -> None:
    pass


def rejected(block: Block[DividerPorts]) -> None:
    requires_divider_connectable(block)  # expect-error
