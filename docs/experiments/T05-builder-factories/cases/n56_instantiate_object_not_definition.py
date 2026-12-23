from t05_dsl import BlockBuilder


def rejected(b: BlockBuilder) -> None:
    b.instantiate("X", object())  # expect-error
