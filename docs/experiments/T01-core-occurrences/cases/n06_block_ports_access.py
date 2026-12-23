from t01_model import Block, DividerPorts


def rejected(value: Block[DividerPorts]) -> None:
    value.ports  # expect-error
