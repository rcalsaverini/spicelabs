from t05_dsl import BlockBuilder, ResistorSpec


def rejected(b: BlockBuilder, spec: ResistorSpec) -> None:
    b.net("n", spec)  # expect-error
