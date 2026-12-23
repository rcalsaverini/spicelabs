"""Variance of Reified representations: properties, attributes and frozen data.

Read-only properties are covariant in all six checkers. Public attributes are
invariant in all six. A frozen dataclass is covariant in mypy, Pyrefly and
Zuban, but invariant in Pyright, basedpyright and ty. Run directly or through
the probe command; this file is outside the required gate.
"""

from dataclasses import dataclass


class Spec:
    pass


class DogSpec(Spec):
    pass


class Ports:
    pass


class DogPorts(Ports):
    pass


class Props[D, P]:
    def __init__(self, definition: D, ports: P) -> None:
        self._definition = definition
        self._ports = ports

    @property
    def definition(self) -> D:
        return self._definition

    @property
    def ports(self) -> P:
        return self._ports


class Attrs[D, P]:
    def __init__(self, definition: D, ports: P) -> None:
        self.definition = definition
        self.ports = ports


@dataclass(frozen=True)
class Frozen[D, P]:
    definition: D
    ports: P


def accept_props(value: Props[Spec, Ports]) -> None:
    pass


def accept_attrs(value: Attrs[Spec, Ports]) -> None:
    pass


def accept_frozen(value: Frozen[Spec, Ports]) -> None:
    pass


props_value = Props(DogSpec(), DogPorts())
accept_props(props_value)

attrs_value = Attrs(DogSpec(), DogPorts())
accept_attrs(attrs_value)

frozen_value = Frozen(DogSpec(), DogPorts())
accept_frozen(frozen_value)
