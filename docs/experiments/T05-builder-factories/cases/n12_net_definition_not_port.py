from t05_dsl import BlockBuilder, Resistor, ResistorSpec


def rejected(b: BlockBuilder, value: ResistorSpec, resistor: Resistor) -> None:
    b.net("n", value, resistor.ports.a)  # expect-error
