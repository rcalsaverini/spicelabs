from prototype import (
    NonPolarizedPorts,
    Reified,
    ResistorSpec,
    requires_powered,
)


def reject_missing_vin_out_gnd(
    value: Reified[ResistorSpec, NonPolarizedPorts],
) -> None:
    requires_powered(value)  # expect-error
