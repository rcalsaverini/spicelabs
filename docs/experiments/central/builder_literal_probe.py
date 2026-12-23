"""Lead synthesis probe: literal width through BlockBuilder.instantiate.

The independent review identified that T03/T05/T06 establish literal-width
workarounds at the factory call site but do not retain a fixture for the full
§15.1 path through ``b.instantiate``. This file verifies the two portable
patterns: a tested overload helper, and a two-step expected-type binding.

Run with ``PYTHONPATH=docs/experiments/T05-builder-factories`` because it uses
the T05 disposable reference declarations.
"""

from typing import Literal, assert_type

from dimensional import kOhm

from t05_dsl import (
    Block,
    BlockBuilder,
    BlockInstance,
    DACPorts,
    r2r_ladder,
    r2r_ladder_typed,
)


def overload_through_builder(b: BlockBuilder, width8: Literal[8]) -> None:
    dac_block = r2r_ladder_typed(width8, 10 * kOhm)
    assert_type(dac_block, Block[DACPorts[Literal[8]]])
    occurrence = b.instantiate("DAC", dac_block)
    assert_type(occurrence, BlockInstance[DACPorts[Literal[8]]])
    assert_type(occurrence.ports.bits.width, Literal[8])


def two_step_binding(b: BlockBuilder) -> None:
    width8: Literal[8] = 8
    dac_block: Block[DACPorts[Literal[8]]] = r2r_ladder(width8, 10 * kOhm)
    assert_type(dac_block, Block[DACPorts[Literal[8]]])
    occurrence = b.instantiate("DAC", dac_block)
    assert_type(occurrence, BlockInstance[DACPorts[Literal[8]]])
    assert_type(occurrence.ports.bits.width, Literal[8])


def dynamic_width_remains_int(b: BlockBuilder, width: int) -> None:
    dac_block = r2r_ladder_typed(width, 10 * kOhm)
    assert_type(dac_block, Block[DACPorts[int]])
    occurrence = b.instantiate("DAC", dac_block)
    assert_type(occurrence, BlockInstance[DACPorts[int]])
