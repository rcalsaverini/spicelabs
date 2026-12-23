from t05_dsl import BlockBuilder, Resistor


def rejected(b: BlockBuilder, resistor: Resistor) -> None:
    b.net("n", resistor)  # expect-error
