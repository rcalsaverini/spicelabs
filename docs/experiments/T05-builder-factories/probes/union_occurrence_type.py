"""Exact occurrence union inferred from instantiating a definition union."""

from typing import assert_type

from t05_dsl import (
    Block,
    BlockBuilder,
    NE555Spec,
    Reified,
    Timer555Ports,
    ne555_functional,
)


def choose(use_ic: bool) -> NE555Spec | Block[Timer555Ports]:
    if use_ic:
        return NE555Spec()
    return ne555_functional()


def check(b: BlockBuilder, use_ic: bool) -> None:
    occurrence = b.instantiate("U", choose(use_ic))
    assert_type(
        occurrence,
        Reified[NE555Spec, Timer555Ports]
        | Reified[Block[Timer555Ports], Timer555Ports],
    )
    assert_type(occurrence.ports, Timer555Ports)
