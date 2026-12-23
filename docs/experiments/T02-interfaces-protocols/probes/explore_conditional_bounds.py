"""Exploration: can a TypeVar bound depend on another type parameter?

The attempted declaration lets D's bound refer to I's produced instance type.
If checkers reject it, Python cannot state the desired conditional constraint
through a TypeVar bound. This is not a passing fixture.
"""

from typing import Protocol

from prototype import Connectable


class Instantiable[I](Protocol):
    def instantiate(self, name: str) -> I: ...


def definition_bound[I: Connectable[object], D: Instantiable[I]](
    definition: D,
) -> I:
    return definition.instantiate("x")
