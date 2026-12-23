"""Exact types inferred for mismatched arguments to ``same_type[T]``.

All checkers accept the mismatched calls, so a repeated TypeVar is not exact
type equality. mypy unifies to a common base class (Animal/object); Pyright,
basedpyright, ty, Pyrefly and Zuban infer a union (Dog | Cat, Dog | Rock).
The assert_type contracts below record the mypy reading.
"""

from typing import assert_type


class Animal:
    pass


class Dog(Animal):
    pass


class Cat(Animal):
    pass


class Rock:
    pass


def same_type[T](left: T, right: T) -> tuple[T, T]:
    return left, right


matched = same_type(Dog(), Animal())
assert_type(matched, tuple[Animal, Animal])

mismatched = same_type(Dog(), Cat())
assert_type(mismatched, tuple[Animal, Animal])

unrelated = same_type(Dog(), Rock())
assert_type(unrelated, tuple[object, object])
