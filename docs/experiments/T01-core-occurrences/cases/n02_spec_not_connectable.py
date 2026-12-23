from t01_model import Connectable, NonPolarizedPorts, ResistorSpec


def requires_two_terminals(value: Connectable[NonPolarizedPorts]) -> None:
    pass


def rejected(spec: ResistorSpec) -> None:
    requires_two_terminals(spec)  # expect-error
