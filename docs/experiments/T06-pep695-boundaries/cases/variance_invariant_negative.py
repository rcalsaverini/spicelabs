"""Automatic inference is invariant or contravariant when T is consumed."""

from typing import assert_type


class Animal:
    pass


class Dog(Animal):
    pass


class MutableBox[T]:
    def __init__(self, value: T) -> None:
        self._value = value

    @property
    def value(self) -> T:
        return self._value

    def replace(self, value: T) -> None:
        self._value = value


class SetterBox[T]:
    def __init__(self, value: T) -> None:
        self._value = value

    @property
    def value(self) -> T:
        return self._value

    @value.setter
    def value(self, new: T) -> None:
        self._value = new


class PublicAttr[T]:
    value: T

    def __init__(self, value: T) -> None:
        self.value = value


def accept_mutable(value: MutableBox[Animal]) -> None:
    value.replace(Animal())


def accept_setter(value: SetterBox[Animal]) -> None:
    pass


def accept_public(value: PublicAttr[Animal]) -> None:
    pass


dog_box = MutableBox(Dog())
assert_type(dog_box, MutableBox[Dog])


def reject_mutable_covariance() -> None:
    accept_mutable(dog_box)  # expect-error


setter_box = SetterBox(Dog())


def reject_setter_covariance() -> None:
    accept_setter(setter_box)  # expect-error


public_box = PublicAttr(Dog())


def reject_public_attribute_covariance() -> None:
    accept_public(public_box)  # expect-error
