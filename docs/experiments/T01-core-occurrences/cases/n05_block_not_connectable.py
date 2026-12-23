from t01_model import Block, Connectable, DividerPorts


def requires_connectable(value: Connectable[DividerPorts]) -> None:
    pass


def rejected(value: Block[DividerPorts]) -> None:
    requires_connectable(value)  # expect-error
