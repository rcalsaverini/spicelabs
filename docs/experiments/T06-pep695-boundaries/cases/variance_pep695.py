"""PEP 695 automatic variance for read-only classes and Protocol properties."""

from typing import Protocol, assert_type


class Animal:
    pass


class Dog(Animal):
    pass


class ReadOnly[T]:
    def __init__(self, value: T) -> None:
        self._value = value

    @property
    def value(self) -> T:
        return self._value


class ReadProtocol[T](Protocol):
    @property
    def value(self) -> T: ...


class Sink[T]:
    def put(self, value: T) -> None:
        pass


class Definition[I](Protocol):
    def instantiate(self, name: str) -> I: ...


class AnimalSpec:
    def instantiate(self, name: str) -> Animal:
        return Animal()


class DogSpec:
    def instantiate(self, name: str) -> Dog:
        return Dog()


def accept_readonly(value: ReadOnly[Animal]) -> Animal:
    return value.value


def accept_protocol(value: ReadProtocol[Animal]) -> Animal:
    return value.value


def accept_sink_dog(value: Sink[Dog]) -> None:
    pass


def accept_animal_definition(value: Definition[Animal]) -> None:
    pass


auto_dog = ReadOnly(Dog())
assert_type(auto_dog, ReadOnly[Dog])
assert_type(accept_readonly(auto_dog), Animal)
assert_type(accept_protocol(auto_dog), Animal)

# T appears only as an input, so inference makes Sink contravariant.
accept_sink_dog(Sink[Animal]())

# Definition[I] is covariant in its produced instance type I.
accept_animal_definition(DogSpec())
