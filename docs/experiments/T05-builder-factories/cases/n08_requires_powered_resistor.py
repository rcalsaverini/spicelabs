from t05_dsl import Resistor, requires_powered


def rejected(value: Resistor) -> None:
    requires_powered(value)  # expect-error
