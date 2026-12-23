"""Exploration: automatic PEP 695 variance versus explicit covariant TypeVars.

This is not a passing fixture. It records which checkers infer covariance for
read-only and frozen declarations and which reject invariant ones. Variables are
bound first so a constructor cannot be contextually typed to the target type.
"""

from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar, assert_type

T_co = TypeVar("T_co", covariant=True)


class Base:
    pass


class Derived(Base):
    pass


class AutoReadOnly[T]:
    def __init__(self, value: T) -> None:
        self._value = value

    @property
    def value(self) -> T:
        return self._value


class AutoProtocol[T](Protocol):
    @property
    def value(self) -> T: ...


@dataclass(frozen=True)
class AutoFrozen[T]:
    value: T


@dataclass
class AutoMutable[T]:
    value: T


@dataclass(frozen=True)
class LegacyFrozen(Generic[T_co]):
    value: T_co


@dataclass
class LegacyMutable(Generic[T_co]):
    value: T_co


def take_auto_ro(x: AutoReadOnly[Base]) -> Base:
    return x.value


def take_auto_proto(x: AutoProtocol[Base]) -> Base:
    return x.value


def take_auto_frozen(x: AutoFrozen[Base]) -> Base:
    return x.value


def take_auto_mutable(x: AutoMutable[Base]) -> Base:
    return x.value


def take_legacy_frozen(x: LegacyFrozen[Base]) -> Base:
    return x.value


def take_legacy_mutable(x: LegacyMutable[Base]) -> Base:
    return x.value


class AutoProtocolImpl:
    @property
    def value(self) -> Derived:
        return Derived()


def exercise() -> None:
    ro = AutoReadOnly(Derived())
    proto = AutoProtocolImpl()
    frozen = AutoFrozen(Derived())
    mutable = AutoMutable(Derived())
    legacy_frozen = LegacyFrozen(Derived())
    legacy_mutable = LegacyMutable(Derived())
    assert_type(take_auto_ro(ro), Base)
    assert_type(take_auto_proto(proto), Base)
    assert_type(take_auto_frozen(frozen), Base)
    assert_type(take_auto_mutable(mutable), Base)
    assert_type(take_legacy_frozen(legacy_frozen), Base)
    assert_type(take_legacy_mutable(legacy_mutable), Base)
