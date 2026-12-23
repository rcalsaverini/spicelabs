from t01_model import Inductor, Resistor


def requires_resistor(value: Resistor) -> None:
    pass


def rejected(value: Inductor) -> None:
    requires_resistor(value)  # expect-error
