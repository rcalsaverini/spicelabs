from t01_model import Connectable, NonPolarizedPorts, Resistor


def requires_resistor(value: Resistor) -> None:
    pass


def rejected(value: Connectable[NonPolarizedPorts]) -> None:
    requires_resistor(value)  # expect-error
