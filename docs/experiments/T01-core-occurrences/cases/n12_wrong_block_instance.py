from t01_model import BJTPorts, BlockInstance, DividerPorts


def requires_divider_block(value: BlockInstance[DividerPorts]) -> None:
    pass


def rejected(value: BlockInstance[BJTPorts]) -> None:
    requires_divider_block(value)  # expect-error
