from t05_dsl import ResistorSpec, requires_two_terminals


def rejected(value: ResistorSpec) -> None:
    requires_two_terminals(value)  # expect-error
