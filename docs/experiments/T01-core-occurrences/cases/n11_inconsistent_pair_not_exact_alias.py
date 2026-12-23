from t01_model import BJTPorts, Reified, Resistor, ResistorSpec


def requires_resistor(value: Resistor) -> None:
    pass


def rejected(value: Reified[ResistorSpec, BJTPorts]) -> None:
    requires_resistor(value)  # expect-error
