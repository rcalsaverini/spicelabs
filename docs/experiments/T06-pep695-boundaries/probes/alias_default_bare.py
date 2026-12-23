"""Bare generic-alias default: Pyright/basedpyright substitute the bound.

mypy, ty, Pyrefly and Zuban apply the PEP 696 default (Literal[8]) when a
generic alias with its own type-parameter default is used unparameterized.
Pyright and basedpyright 1.1.414 instead produce DACPorts[int]. This probe is
intentionally outside cases/ because required Pyright fails on it.
"""

from typing import Literal, assert_type


class DACPorts[N: int = Literal[8]]:
    pass


type DACAlias[N: int = Literal[8]] = DACPorts[N]

alias_default: DACAlias = DACPorts()
assert_type(alias_default, DACPorts[Literal[8]])


def make_alias() -> DACAlias:
    return DACPorts()


assert_type(make_alias(), DACPorts[Literal[8]])
