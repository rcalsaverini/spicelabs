from t05_dsl import Resistor


def rejected(value: Resistor) -> None:
    _ = value.definition.capacitance  # expect-error
