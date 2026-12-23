"""An uninstantiated Block does not expose usable occurrence endpoints."""

from runtime_model import Connectable, ResistorSpec, voltage_divider


def endpoints_of[P](value: Connectable[P]) -> P:
    return value.ports


divider = voltage_divider(ResistorSpec(10.0), ResistorSpec(10.0))
endpoints_of(divider)  # expect-error
