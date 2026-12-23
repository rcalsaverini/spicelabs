from t01_model import Resistor, ResistorSpec


def requires_resistor(value: Resistor) -> None:
    pass


def rejected(spec: ResistorSpec) -> None:
    requires_resistor(spec)  # expect-error
