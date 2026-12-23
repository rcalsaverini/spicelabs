from t05_dsl import BlockBuilder, CeramicCapacitor


def rejected(b: BlockBuilder, capacitor: CeramicCapacitor) -> None:
    b.net("n", capacitor.ports.positive)  # expect-error
