"""Probe: PEP 695 automatic variance vs explicit covariant TypeVars.

Not part of the passing fixture suite: Pyright/ty/basedpyright reject covariant
assignment for PEP 695 frozen-dataclass fields, while mypy/Pyrefly/Zuban infer
the frozen field as covariant.  Explicit covariant TypeVars, PEP 695 protocols,
and PEP 695 read-only properties agree across all six tools.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar


class Ports:
    pass


P_co = TypeVar("P_co", covariant=True)


class Pep695Protocol[P](Protocol):
    @property
    def ports(self) -> P: ...


@dataclass(frozen=True)
class Pep695Frozen[P]:
    ports: P


@dataclass(frozen=True)
class ExplicitFrozen(Generic[P_co]):
    ports: P_co


class Pep695Property[P]:
    @property
    def ports(self) -> P:
        raise NotImplementedError


def takes_pep695_protocol(value: Pep695Protocol[object]) -> None:
    pass


def from_pep695_protocol(value: Pep695Protocol[Ports]) -> None:
    takes_pep695_protocol(value)


def takes_pep695_frozen(value: Pep695Frozen[object]) -> None:
    pass


def from_pep695_frozen(value: Pep695Frozen[Ports]) -> None:
    takes_pep695_frozen(value)


def takes_explicit_frozen(value: ExplicitFrozen[object]) -> None:
    pass


def from_explicit_frozen(value: ExplicitFrozen[Ports]) -> None:
    takes_explicit_frozen(value)


def takes_pep695_property(value: Pep695Property[object]) -> None:
    pass


def from_pep695_property(value: Pep695Property[Ports]) -> None:
    takes_pep695_property(value)
