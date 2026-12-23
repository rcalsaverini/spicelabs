from t05_dsl import ResistorSpec, requires_resistor


def rejected(value: ResistorSpec) -> None:
    requires_resistor(value)  # expect-error
