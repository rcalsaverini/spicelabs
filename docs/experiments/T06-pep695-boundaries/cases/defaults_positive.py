"""PEP 696 generic defaults on classes, protocols, functions and aliases.

An unparameterized ``DACAlias`` (a generic alias with its own default) is
deliberately exercised only in ``probes/alias_default_bare.py``: Pyright and
basedpyright substitute the bound instead of the alias default.
"""

from dataclasses import dataclass
from typing import Literal, Protocol, assert_type


class DACPorts[N: int = Literal[8]]:
    width: int

    def __init__(self, width: int = 8) -> None:
        self.width = width


type DACAlias[N: int = Literal[8]] = DACPorts[N]
type DefaultDAC = DACPorts
type SixteenDAC = DACPorts[Literal[16]]
type FixedAlias = DACAlias[Literal[8]]


default_ports = DACPorts()
assert_type(default_ports, DACPorts[Literal[8]])

unknown_ports = DACPorts[int]()
assert_type(unknown_ports, DACPorts[int])

eight_ports = DACPorts[Literal[8]]()
assert_type(eight_ports, DACPorts[Literal[8]])

sixteen_ports = DACPorts[Literal[16]]()
assert_type(sixteen_ports, DACPorts[Literal[16]])

# The runtime constructor argument is independent of the class generic default.
constructor_override = DACPorts(16)
assert_type(constructor_override, DACPorts[Literal[8]])

explicit_alias: DACAlias[Literal[8]] = DACPorts()
assert_type(explicit_alias, DACPorts[Literal[8]])

explicit_alias_unknown: DACAlias[int] = DACPorts[int]()
assert_type(explicit_alias_unknown, DACPorts[int])

default_via_alias: DefaultDAC = DACPorts()
assert_type(default_via_alias, DACPorts[Literal[8]])

sixteen_via_alias: SixteenDAC = DACPorts[Literal[16]]()
assert_type(sixteen_via_alias, DACPorts[Literal[16]])

fixed_alias: FixedAlias = DACPorts()
assert_type(fixed_alias, DACPorts[Literal[8]])


def empty_list[T = Literal[8]]() -> list[T]:
    return []


assert_type(empty_list(), list[Literal[8]])


class DefaultReader[T = Literal[8]](Protocol):
    @property
    def value(self) -> T: ...


class LiteralEightReader:
    @property
    def value(self) -> Literal[8]:
        return 8


def read_default[T = Literal[8]](reader: DefaultReader[T]) -> T:
    return reader.value


assert_type(read_default(LiteralEightReader()), Literal[8])

@dataclass(frozen=True)
class FrozenDAC[N: int = Literal[8]]:
    width: int = 8


default_frozen = FrozenDAC()
assert_type(default_frozen, FrozenDAC[Literal[8]])
explicit_frozen = FrozenDAC[Literal[16]](width=16)
assert_type(explicit_frozen, FrozenDAC[Literal[16]])
unknown_frozen = FrozenDAC[int](width=8)
assert_type(unknown_frozen, FrozenDAC[int])

