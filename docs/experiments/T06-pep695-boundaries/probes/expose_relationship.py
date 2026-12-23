"""Relating a Connectable's port type to a separate P argument.

Python rejects a bound that mentions another TypeVar (see
cases/bounds_dependent.py). Passing Connectable[P] as an ordinary parameter
type does not enforce the relationship: the mismatched call is accepted and
inference widens P to a common supertype (mypy: object) or a union (Pyright,
basedpyright, ty, Pyrefly, Zuban). The assert_type contract below records the
mypy reading; the other five report the inferred union.
"""

from typing import Protocol, assert_type


class Ports:
    pass


class OtherPorts:
    pass


class Spec:
    @property
    def ports(self) -> Ports:
        return Ports()


class Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...


def expose[P](instance: Connectable[P], ports: P) -> tuple[Connectable[P], P]:
    return instance, ports


matched = expose(Spec(), Ports())
assert_type(matched, tuple[Connectable[Ports], Ports])

mixed = expose(Spec(), OtherPorts())
assert_type(mixed, tuple[Connectable[object], object])
