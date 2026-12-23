from t05_dsl import BlockBuilder


def rejected(b: BlockBuilder) -> None:
    b.build()  # expect-error
