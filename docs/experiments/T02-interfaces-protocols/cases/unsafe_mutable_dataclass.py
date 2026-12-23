from dataclasses import dataclass
from typing import Generic, TypeVar, assert_type

T_co = TypeVar("T_co", covariant=True)


@dataclass
class MutableBox(Generic[T_co]):
    value: T_co


class Base:
    pass


class Derived(Base):
    pass


def overwrite(value: MutableBox[Base]) -> None:
    value.value = Base()


def accepted_but_unsound(value: MutableBox[Derived]) -> None:
    overwrite(value)
    # Checkers still report Derived even though overwrite can store Base.
    assert_type(value.value, Derived)
