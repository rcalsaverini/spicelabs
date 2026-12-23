from t01_model import BlockBuilder, ResistorSpec


def rejected(b: BlockBuilder, spec: ResistorSpec) -> None:
    b.net("bad", spec)  # expect-error
