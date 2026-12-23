from typing import Literal, assert_type

from dimensional import kOhm

from t05_dsl import (
    Block,
    BlockInstance,
    DACPorts,
    accepts_any_dac,
    r2r_ladder,
    r2r_ladder_typed,
    requires_8bits,
)


def reference_generic_with_context() -> None:
    width1: Literal[1] = 1
    width4: Literal[4] = 4
    width8: Literal[8] = 8

    # The bare §14.9 generic signature needs an expected-type context to
    # preserve literal widths under Pyright 1.1.414 (see probes/).
    dac1: Block[DACPorts[Literal[1]]] = r2r_ladder(width1, 10 * kOhm)
    dac4: Block[DACPorts[Literal[4]]] = r2r_ladder(width4, 10 * kOhm)
    dac8: Block[DACPorts[Literal[8]]] = r2r_ladder(width8, 10 * kOhm)

    assert_type(dac1, Block[DACPorts[Literal[1]]])
    assert_type(dac4, Block[DACPorts[Literal[4]]])
    assert_type(dac8, Block[DACPorts[Literal[8]]])


def recommended_overloads() -> None:
    width1: Literal[1] = 1
    width4: Literal[4] = 4
    width8: Literal[8] = 8

    dac1 = r2r_ladder_typed(width1, 10 * kOhm)
    dac4 = r2r_ladder_typed(width4, 10 * kOhm)
    dac8 = r2r_ladder_typed(width8, 10 * kOhm)
    assert_type(dac1, Block[DACPorts[Literal[1]]])
    assert_type(dac4, Block[DACPorts[Literal[4]]])
    assert_type(dac8, Block[DACPorts[Literal[8]]])

    bare4 = r2r_ladder_typed(4, 10 * kOhm)
    bare8 = r2r_ladder_typed(8, 10 * kOhm)
    assert_type(bare4, Block[DACPorts[Literal[4]]])
    assert_type(bare8, Block[DACPorts[Literal[8]]])

    instance = dac8.instantiate("D8")
    assert_type(instance, BlockInstance[DACPorts[Literal[8]]])
    assert_type(instance.ports.bits.width, Literal[8])
    requires_8bits(instance)
    assert_type(accepts_any_dac(instance), Literal[8])


def dynamic_width_preserved(width: int) -> None:
    dynamic = r2r_ladder_typed(width, 10 * kOhm)
    assert_type(dynamic, Block[DACPorts[int]])
    assert_type(dynamic.instantiate("D").ports.bits.width, int)
