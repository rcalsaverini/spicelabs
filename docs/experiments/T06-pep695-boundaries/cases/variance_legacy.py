"""Explicit Generic covariant TypeVars as the checker-independent fallback."""

from typing import Generic, Protocol, TypeVar, assert_type


T_co = TypeVar("T_co", covariant=True)
D_co = TypeVar("D_co", covariant=True)
P_co = TypeVar("P_co", covariant=True)


class Animal:
    pass


class Dog(Animal):
    pass


class Spec:
    pass


class DogSpec(Spec):
    pass


class Ports:
    pass


class DogPorts(Ports):
    pass


class LegacyReadOnly(Generic[T_co]):
    def __init__(self, value: T_co) -> None:
        self._value = value

    @property
    def value(self) -> T_co:
        return self._value


class LegacyProtocol(Protocol[T_co]):
    @property
    def value(self) -> T_co: ...


class LegacyReified(Generic[D_co, P_co]):
    def __init__(self, definition: D_co, ports: P_co) -> None:
        self._definition = definition
        self._ports = ports

    @property
    def definition(self) -> D_co:
        return self._definition

    @property
    def ports(self) -> P_co:
        return self._ports


def accept_legacy(value: LegacyReadOnly[Animal]) -> Animal:
    return value.value


def accept_legacy_protocol(value: LegacyProtocol[Animal]) -> Animal:
    return value.value


def accept_legacy_reified(value: LegacyReified[Spec, Ports]) -> None:
    pass


legacy_dog = LegacyReadOnly(Dog())
assert_type(legacy_dog, LegacyReadOnly[Dog])
assert_type(accept_legacy(legacy_dog), Animal)
assert_type(accept_legacy_protocol(legacy_dog), Animal)

legacy_reified = LegacyReified(DogSpec(), DogPorts())
assert_type(legacy_reified, LegacyReified[DogSpec, DogPorts])
accept_legacy_reified(legacy_reified)
