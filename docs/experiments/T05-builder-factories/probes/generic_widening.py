"""Reveal inferred types for same-TypeVar definitions and branch unions."""

from typing import Literal, reveal_type

from dimensional import kOhm

from t05_dsl import (
    Block,
    BlockBuilder,
    Connectable,
    Definition,
    NE555Spec,
    ResistorSpec,
    Timer555Def,
    Timer555Ports,
    voltage_divider,
    ne555_functional,
)


def pick_ports[P](
    first: Definition[Connectable[P]],
    second: Definition[Connectable[P]],
) -> P:
    return first.instantiate("A").ports


def instantiate_any[P](b: BlockBuilder, definition: Definition[Connectable[P]]) -> P:
    return b.instantiate("X", definition).ports


def choose_union(use_ic: bool) -> NE555Spec | Block[Timer555Ports]:
    if use_ic:
        return NE555Spec()
    return ne555_functional()


def reveal(b: BlockBuilder, use_ic: bool) -> None:
    same = pick_ports(NE555Spec(), ne555_functional())
    reveal_type(same)
    mixed = pick_ports(
        NE555Spec(),
        voltage_divider(ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm)),
    )
    reveal_type(mixed)
    union = choose_union(use_ic)
    reveal_type(union)
    occurrence = b.instantiate("U", union)
    reveal_type(occurrence)
    reveal_type(occurrence.ports)
    erased = instantiate_any(b, union)
    reveal_type(erased)
    erased_boundary: Timer555Def = union
    reveal_type(erased_boundary)
    literal_width: Literal[8] = 8
    reveal_type(literal_width)
