"""Static acceptance versus runtime rejection boundary for T08.

``reify_interface`` and ``enumerate_interface`` are intentionally polymorphic:
supported containers are a runtime traversal rule, not a static constraint.
Every function here must pass static checking without markers; the runtime
probe records the corresponding rejections.
"""

from typing import Literal, assert_type

from interface_fixtures import accept_bits4
from interface_model import (
    Port,
    PortLeaf,
    PortVector,
    Scope,
    enumerate_interface,
    reify_interface,
)


def list_is_statically_generic(value: list[Port], scope: Scope) -> list[Port]:
    result = reify_interface(value, scope=scope)
    assert_type(result, list[Port])
    return result


def dictionary_is_statically_generic(
    value: dict[str, Port], scope: Scope
) -> dict[str, Port]:
    result = reify_interface(value, scope=scope)
    assert_type(result, dict[str, Port])
    return result


def enumerate_accepts_any_value(value: list[Port]) -> tuple[PortLeaf, ...]:
    return enumerate_interface(value)


class ManualBits4:
    """Structurally satisfies HasBits4 but is not a supported runtime interface."""

    @property
    def bits(self) -> PortVector[Port, Literal[4]]:
        raise NotImplementedError


def manual_protocol_satisfies_structural_consumer(value: ManualBits4) -> None:
    accept_bits4(value)


def manual_protocol_is_statically_generic(
    value: ManualBits4, scope: Scope
) -> ManualBits4:
    result = reify_interface(value, scope=scope)
    assert_type(result, ManualBits4)
    return result
