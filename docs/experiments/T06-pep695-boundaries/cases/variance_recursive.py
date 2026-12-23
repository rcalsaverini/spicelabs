"""Covariance of a recursive PEP 695 alias."""

from typing import assert_type


class Animal:
    pass


class Dog(Animal):
    pass


type Nested[T] = T | tuple[Nested[T], ...]


def nested_identity[T](value: Nested[T]) -> Nested[T]:
    return value


def accept_nested(value: Nested[Animal]) -> Animal:
    if isinstance(value, Animal):
        return value
    return Animal()


dog_nested: Nested[Dog] = Dog()
assert_type(nested_identity(dog_nested), Nested[Dog])
assert_type(accept_nested(dog_nested), Animal)
