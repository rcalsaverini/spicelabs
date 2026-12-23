"""Expected type probe for same-TypeVar widening (mypy)."""

from typing import assert_type

from dimensional import kOhm

from t05_dsl import (
    Connectable,
    Definition,
    NE555Spec,
    ResistorSpec,
    voltage_divider,
)


def pick_ports[P](
    first: Definition[Connectable[P]],
    second: Definition[Connectable[P]],
) -> P:
    return first.instantiate("A").ports


def check() -> None:
    mixed = pick_ports(
        NE555Spec(),
        voltage_divider(ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm)),
    )
    assert_type(mixed, object)
