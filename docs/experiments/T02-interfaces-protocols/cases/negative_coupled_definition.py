from prototype import (
    ResistorSpec,
    requires_polarized_coupled,
    requires_third_party_coupled,
)


def reject_wrong_interface_coupled() -> None:
    requires_polarized_coupled(ResistorSpec(10_000.0))  # expect-error


def reject_wrong_third_party_interface_coupled() -> None:
    requires_third_party_coupled(ResistorSpec(10_000.0))  # expect-error
