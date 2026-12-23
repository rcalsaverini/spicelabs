from dimensional import kOhm

from t05_dsl import BlockBuilder, ResistorSpec, requires_regulator, voltage_divider


def rejected(b: BlockBuilder) -> None:
    vd = b.instantiate(
        "VD",
        voltage_divider(ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm)),
    )
    requires_regulator(vd)  # expect-error
