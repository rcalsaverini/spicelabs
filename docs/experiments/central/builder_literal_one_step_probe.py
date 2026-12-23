"""Exploratory counterexample, not an acceptance fixture.

Retained from the independent-review finding: a one-step expected-type
annotation on ``b.instantiate("DAC", r2r_ladder(...))`` does not propagate the
literal width through Pyright/basedpyright, even though mypy, ty, Pyrefly and
Zuban accept it. Use the overload helper or the two-step binding in
``builder_literal_probe.py`` for the portable §15.1 path.
"""

from typing import Literal, assert_type

from dimensional import kOhm

from t05_dsl import (
    BlockBuilder,
    BlockInstance,
    DACPorts,
    r2r_ladder,
)


def one_step_expected_type(b: BlockBuilder, width8: Literal[8]) -> None:
    occurrence: BlockInstance[DACPorts[Literal[8]]] = b.instantiate(
        "DAC", r2r_ladder(width8, 10 * kOhm)
    )
    assert_type(occurrence, BlockInstance[DACPorts[Literal[8]]])
