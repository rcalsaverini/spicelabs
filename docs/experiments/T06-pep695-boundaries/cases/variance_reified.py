"""Read-only property-based Reified and parameterised alias covariance."""

from typing import assert_type


class Spec:
    pass


class DogSpec(Spec):
    pass


class Ports:
    pass


class DogPorts(Ports):
    pass


class Reified[D, P]:
    def __init__(self, definition: D, ports: P) -> None:
        self._definition = definition
        self._ports = ports

    @property
    def definition(self) -> D:
        return self._definition

    @property
    def ports(self) -> P:
        return self._ports


type PropsInstance[P] = Reified[Spec, P]


def accept_reified(value: Reified[Spec, Ports]) -> None:
    pass


def accept_alias(value: PropsInstance[Ports]) -> None:
    pass


reified_value = Reified(DogSpec(), DogPorts())
assert_type(reified_value, Reified[DogSpec, DogPorts])
accept_reified(reified_value)

alias_value: PropsInstance[DogPorts] = Reified(DogSpec(), DogPorts())
accept_alias(alias_value)
