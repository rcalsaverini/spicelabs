from dimensional import V

from t05_dsl import ResistorSpec


def rejected() -> None:
    ResistorSpec(5 * V)  # expect-error
