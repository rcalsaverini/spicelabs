"""A repeated TypeVar unifies to a common supertype, not exact type equality."""

from typing import assert_type


class Animal:
    pass


class Dog(Animal):
    pass


class Rock:
    pass


def same_type[T](left: T, right: T) -> tuple[T, T]:
    return left, right


matched = same_type(Dog(), Animal())
assert_type(matched, tuple[Animal, Animal])

# Accepted because inference chooses a common supertype. The exact inferred
# type differs by checker (see probes/same_type_inference.py).
mismatched = same_type(Dog(), Rock())
