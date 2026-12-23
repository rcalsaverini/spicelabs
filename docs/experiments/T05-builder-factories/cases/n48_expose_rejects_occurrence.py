from t05_dsl import BlockBuilder, Resistor


def rejected(b: BlockBuilder, resistor: Resistor) -> None:
    b.expose(resistor)  # expect-error
