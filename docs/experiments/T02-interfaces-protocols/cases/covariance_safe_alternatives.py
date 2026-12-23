from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar, assert_type

T_co = TypeVar("T_co", covariant=True)


@dataclass(frozen=True)
class FrozenBox(Generic[T_co]):
    value: T_co


class ReadOnlyBox(Protocol[T_co]):
    @property
    def value(self) -> T_co: ...


class Base:
    pass


class Derived(Base):
    pass


def consume_frozen(value: FrozenBox[Base]) -> None:
    pass


def consume_read_only(value: ReadOnlyBox[Base]) -> None:
    pass


def positive_frozen_and_read_only(derived: Derived) -> None:
    frozen = FrozenBox(derived)
    consume_frozen(frozen)
    consume_read_only(frozen)
    assert_type(frozen.value, Derived)
