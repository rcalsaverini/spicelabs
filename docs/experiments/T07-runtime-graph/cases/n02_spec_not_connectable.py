"""A primitive specification is not itself Connectable."""

from runtime_model import Connectable, ResistorSpec


def endpoints_of[P](value: Connectable[P]) -> P:
    return value.ports


endpoints_of(ResistorSpec(10.0))  # expect-error
