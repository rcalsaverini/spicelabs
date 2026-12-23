"""Exploration: inferred result of one TypeVar shared by two arguments.

The expected type ``int`` is deliberately wrong: each checker responds with the
type it actually inferred. These are probes, not acceptance fixtures.
"""

from typing import assert_type

from prototype import Animal, Cat, Dog, Inductor, Resistor, same_type


def same_with_bound[T: Animal](left: T, right: T) -> T:
    return left


def reveal(
    dog: Dog, cat: Cat, animal: Animal, resistor: Resistor, inductor: Inductor
) -> None:
    assert_type(same_type(dog, cat), int)
    assert_type(same_type(dog, Dog()), int)
    assert_type(same_type(dog, animal), int)
    assert_type(same_with_bound(dog, cat), int)
    assert_type(same_type(1, "one"), int)
    assert_type(same_type(resistor, inductor), int)
