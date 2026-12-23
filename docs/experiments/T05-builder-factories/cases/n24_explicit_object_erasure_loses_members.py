from t05_dsl import BlockBuilder, Connectable, Definition


def rejected(b: BlockBuilder, definition: Definition[Connectable[object]]) -> None:
    occurrence = b.instantiate("X", definition)
    _ = occurrence.ports.vin  # expect-error
