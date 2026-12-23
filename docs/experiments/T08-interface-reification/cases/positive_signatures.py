"""Positive exact-type and generic-inference fixtures."""

from typing import Literal, assert_type

from interface_fixtures import (
    CompositePorts,
    DacPorts,
    HasBits4,
    NestedPorts,
    OtherPorts,
    SlotsPorts,
    accept_bits4,
)
from interface_model import (
    Port,
    PortLeaf,
    PortVector,
    Scope,
    enumerate_interface,
    reify_interface,
)


def preserve_generic[P](value: P, scope: Scope) -> P:
    result = reify_interface(value, scope=scope)
    assert_type(result, P)
    return result


def concrete_dac4(value: DacPorts[Literal[4]], scope: Scope) -> None:
    result = reify_interface(value, scope=scope)
    assert_type(result, DacPorts[Literal[4]])
    assert_type(result.bits, PortVector[Port, Literal[4]])
    assert_type(result.bits.width, Literal[4])
    assert_type(result.bits.ports, tuple[Port, ...])
    assert_type(result.out, Port)
    accept_bits4(result)
    leaves = enumerate_interface(value)
    assert_type(leaves, tuple[PortLeaf, ...])


def literal_widths(
    one: DacPorts[Literal[1]], eight: DacPorts[Literal[8]], scope: Scope
) -> None:
    one_result = reify_interface(one, scope=scope)
    eight_result = reify_interface(eight, scope=Scope("eight-occurrence"))
    assert_type(one_result.bits.width, Literal[1])
    assert_type(eight_result.bits.width, Literal[8])
    assert_type(one_result.bits, PortVector[Port, Literal[1]])
    assert_type(eight_result.bits, PortVector[Port, Literal[8]])


def composite_paths(value: CompositePorts, scope: Scope) -> None:
    result = reify_interface(value, scope=scope)
    assert_type(result, CompositePorts)
    assert_type(result.nested, NestedPorts)
    assert_type(result.nested.left, Port)
    assert_type(result.ordered, tuple[Port, Port])
    assert_type(result.empty, tuple[()])
    assert_type(result.first, Port)
    assert_type(result.repeated, Port)


def slots_interface(value: SlotsPorts, scope: Scope) -> None:
    result = reify_interface(value, scope=scope)
    assert_type(result, SlotsPorts)
    assert_type(result.positive, Port)
    assert_type(result.negative, Port)


def scalar_port(value: Port, scope: Scope) -> None:
    result = reify_interface(value, scope=scope)
    assert_type(result, Port)
    leaves = enumerate_interface(value)
    assert_type(leaves, tuple[PortLeaf, ...])


def ordered_tuple(value: tuple[Port, Port], scope: Scope) -> None:
    result = reify_interface(value, scope=scope)
    assert_type(result, tuple[Port, Port])
    empty: tuple[()] = ()
    empty_result = reify_interface(empty, scope=Scope("empty-tuple-occurrence"))
    assert_type(empty_result, tuple[()])


def port_vector(value: PortVector[Port, Literal[4]], scope: Scope) -> None:
    result = reify_interface(value, scope=scope)
    assert_type(result, PortVector[Port, Literal[4]])
    assert_type(result.width, Literal[4])
    assert_type(result.ports, tuple[Port, ...])


def generic_factory[N: int](
    value: DacPorts[N], scope: Scope
) -> DacPorts[N]:
    result = reify_interface(value, scope=scope)
    assert_type(result, DacPorts[N])
    assert_type(result.bits, PortVector[Port, N])
    assert_type(result.bits.width, N)
    return result


def dynamic_width_remains_int(
    value: DacPorts[int], scope: Scope
) -> DacPorts[int]:
    result = reify_interface(value, scope=scope)
    assert_type(result.bits.width, int)
    return result


def structural_compatibility_preserves_subtype[P: HasBits4](
    value: P, scope: Scope
) -> P:
    result = reify_interface(value, scope=scope)
    assert_type(result, P)
    accept_bits4(result)
    return result


def nominal_other_satisfies_structural_protocol(value: OtherPorts) -> None:
    assert_type(value.bits, PortVector[Port, Literal[4]])
    accept_bits4(value)
