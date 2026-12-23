"""Isolated raw section 14.9/15.1 literal-width inference.

Excluded from cases/*.py because required Pyright 1.1.414 widens the literal
through the generic TypeVar parameter. The exact failing lines are recorded in
results/probe-raw-r2r-inference.json and report.md.
"""

from typing import Literal, assert_type

from dimensional import kOhm

from t05_dsl import (
    Block,
    BlockBuilder,
    BlockInstance,
    DACPorts,
    accepts_any_dac,
    r2r_ladder,
    requires_8bits,
)


def reference_14_9() -> None:
    width4: Literal[4] = 4
    width8: Literal[8] = 8
    dac4 = r2r_ladder(width4, 10 * kOhm)
    dac8 = r2r_ladder(width8, 10 * kOhm)
    assert_type(dac4, Block[DACPorts[Literal[4]]])
    assert_type(dac8, Block[DACPorts[Literal[8]]])


def reference_15_1(b: BlockBuilder) -> None:
    width: Literal[8] = 8
    dac = b.instantiate("DAC", r2r_ladder(width, 10 * kOhm))
    assert_type(dac, BlockInstance[DACPorts[Literal[8]]])
    assert_type(dac.ports.bits.width, Literal[8])
    requires_8bits(dac)
    assert_type(accepts_any_dac(dac), Literal[8])
