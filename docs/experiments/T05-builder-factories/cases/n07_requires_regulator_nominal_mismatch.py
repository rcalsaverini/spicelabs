from t05_dsl import Connectable, DividerPorts, requires_regulator


def rejected(value: Connectable[DividerPorts]) -> None:
    requires_regulator(value)  # expect-error
