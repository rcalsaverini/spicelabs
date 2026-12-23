from t05_dsl import Resistor, requires_capacitor


def rejected(value: Resistor) -> None:
    requires_capacitor(value)  # expect-error
