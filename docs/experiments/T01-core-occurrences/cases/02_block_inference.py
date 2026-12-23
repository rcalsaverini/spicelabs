from typing import assert_type

from t01_model import (
    Block,
    BlockBuilder,
    BlockInstance,
    DividerPorts,
    ResistorSpec,
    extract_ports,
    voltage_divider,
)


def exercise(b: BlockBuilder, top: ResistorSpec, bottom: ResistorSpec) -> None:
    divider = voltage_divider(top, bottom)
    assert_type(divider, Block[DividerPorts])
    left = b.instantiate("LEFT", divider)
    right = b.instantiate("RIGHT", divider)
    assert_type(left, BlockInstance[DividerPorts])
    assert_type(right, BlockInstance[DividerPorts])
    assert_type(left.definition, Block[DividerPorts])
    assert_type(left.ports, DividerPorts)
    assert_type(extract_ports(left), DividerPorts)
    assert_type(right.definition, Block[DividerPorts])
    assert_type(right.ports, DividerPorts)
