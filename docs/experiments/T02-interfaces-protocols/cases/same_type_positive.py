"""A shared TypeVar widens to a common supertype for comparable arguments."""

from typing import assert_type

from prototype import (
    Animal,
    Dog,
    Resistor,
    requires_resistor,
    same_type,
)


def positive_comparable_pair(dog: Dog, animal: Animal) -> None:
    assert_type(same_type(dog, dog), Dog)
    assert_type(same_type(dog, animal), Animal)
    assert_type(same_type(animal, dog), Animal)


def positive_component_alias(resistor: Resistor) -> None:
    assert_type(same_type(resistor, resistor), Resistor)
    requires_resistor(same_type(resistor, resistor))
