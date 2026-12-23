from t05_dsl import Inductor, requires_resistor


def rejected(value: Inductor) -> None:
    requires_resistor(value)  # expect-error
