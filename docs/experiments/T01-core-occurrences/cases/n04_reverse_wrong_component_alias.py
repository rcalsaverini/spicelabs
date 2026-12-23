from t01_model import Inductor, Resistor


def requires_inductor(value: Inductor) -> None:
    pass


def rejected(value: Resistor) -> None:
    requires_inductor(value)  # expect-error
