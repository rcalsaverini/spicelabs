"""Compare erasure at a function boundary with an annotated local variable."""

from typing import assert_type

from t05_dsl import (
    BlockBuilder,
    Connectable,
    Definition,
    NE555Spec,
    Timer555Def,
    Timer555Ports,
)


def parameter_erasure(b: BlockBuilder, definition: Timer555Def) -> None:
    occurrence = b.instantiate("X", definition)
    assert_type(occurrence, Connectable[Timer555Ports])
    assert_type(occurrence.ports, Timer555Ports)


def definition_protocol_erasure(
    b: BlockBuilder, definition: Definition[Connectable[Timer555Ports]]
) -> None:
    occurrence = b.instantiate("Y", definition)
    assert_type(occurrence, Connectable[Timer555Ports])
    assert_type(occurrence.ports, Timer555Ports)


def annotated_local_variable(b: BlockBuilder) -> None:
    erased: Timer555Def = NE555Spec()
    occurrence = b.instantiate("X", erased)
    assert_type(occurrence, Connectable[Timer555Ports])
    assert_type(occurrence.ports, Timer555Ports)
