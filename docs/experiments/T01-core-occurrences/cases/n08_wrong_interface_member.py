from t01_model import Resistor


def rejected(value: Resistor) -> None:
    value.ports.base  # expect-error
