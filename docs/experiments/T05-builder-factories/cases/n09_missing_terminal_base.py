from t05_dsl import Resistor


def rejected(value: Resistor) -> None:
    _ = value.ports.base  # expect-error
