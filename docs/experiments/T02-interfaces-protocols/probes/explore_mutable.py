"""Exploration: unsafe covariance of mutable fields and checker diagnostics.

mypy and Pyright accept a covariant mutable dataclass and allow a write through
a function parameter typed as the base specialization. Pyright's only local
diagnostic is caused by assignment narrowing, not by a sound covariance check.
Both reject a covariant mutable Protocol declaration. This is not a fixture.
"""

from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar, assert_type

T_co = TypeVar("T_co", covariant=True)


class Base:
    pass


class Derived(Base):
    pass


@dataclass
class LegacyMutable(Generic[T_co]):
    value: T_co


class MutableProtocol(Protocol[T_co]):
    value: T_co


def overwrite(via: LegacyMutable[Base]) -> None:
    via.value = Base()


def test_function_overwrite(value: LegacyMutable[Derived]) -> None:
    overwrite(value)
    assert_type(value.value, Derived)


def test_local_widening(value: LegacyMutable[Derived]) -> None:
    widened: LegacyMutable[Base] = value
    widened.value = Base()
    assert_type(value.value, Derived)
