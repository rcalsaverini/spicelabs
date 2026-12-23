from prototype import ResistorSpec, requires_two_terminals


def reject_specification() -> None:
    requires_two_terminals(ResistorSpec(10_000.0))  # expect-error
