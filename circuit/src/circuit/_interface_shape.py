"""Validated immutable shapes for reconstructing electrical interfaces."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, fields, is_dataclass
from typing import Generic, TypeVar, cast

from ._core import Address, Port, allocate_port
from .interfaces import PortVector

_P_co = TypeVar("_P_co", covariant=True)


@dataclass(frozen=True, slots=True)
class PortShape:
    pass


@dataclass(frozen=True, slots=True)
class TupleShape:
    width: int


@dataclass(frozen=True, slots=True)
class VectorShape:
    width: int


@dataclass(frozen=True, slots=True)
class DataclassShape:
    kind: type[object]
    members: tuple[tuple[str, Shape], ...]


type Shape = PortShape | TupleShape | VectorShape | DataclassShape


def _port_tuple(value: object, path: Address) -> tuple[Port, ...]:
    if type(value) is not tuple:
        raise TypeError(f"Interface {path!r}: expected a plain tuple of ports")
    ports: list[Port] = []
    for item in cast(tuple[object, ...], value):
        if not isinstance(item, Port):
            raise TypeError(f"Interface {path!r}: ordered buses require direct Port members")
        ports.append(item)
    return tuple(ports)


def _inspect(
    value: object,
    path: Address,
    leaves: list[tuple[Address, Port]],
    active: set[int],
) -> Shape:
    if isinstance(value, Port):
        leaves.append((path, value))
        return PortShape()
    if type(value) is tuple:
        ports = _port_tuple(cast(tuple[object, ...], value), path)
        leaves.extend(((*path, index), port) for index, port in enumerate(ports))
        return TupleShape(len(ports))
    if type(value) is PortVector:
        vector = cast(PortVector[object, int], value)
        width: object = getattr(vector, "width")
        ports = _port_tuple(getattr(vector, "ports"), path)
        if type(width) is not int or width < 1 or width != len(ports):
            raise ValueError(f"Interface {path!r}: invalid vector cardinality")
        leaves.extend(((*path, index), port) for index, port in enumerate(ports))
        return VectorShape(width)
    if not is_dataclass(value) or isinstance(value, type):
        raise TypeError(f"Interface {path!r}: unsupported shape {type(value).__name__}")
    kind = type(value)
    params: object = getattr(kind, "__dataclass_params__")
    if not getattr(params, "frozen", False):
        raise TypeError(f"Interface {path!r}: dataclass must be frozen")
    if type(kind) is not type or kind.__new__ is not object.__new__:
        raise TypeError(f"Interface {path!r}: custom instance allocation is unsupported")
    identity = id(value)
    if identity in active:
        raise ValueError(f"Interface {path!r}: cyclic shape")
    active.add(identity)
    try:
        members: list[tuple[str, Shape]] = []
        for field in fields(value):
            if not field.init:
                raise TypeError(f"Interface {(*path, field.name)!r}: field must be reconstructible")
            member: object = getattr(value, field.name, None)
            members.append((field.name, _inspect(member, (*path, field.name), leaves, active)))
        return DataclassShape(kind, tuple(members))
    finally:
        active.remove(identity)


def _reconstruct(shape: Shape, path: Address, allocate: Callable[[Address], Port]) -> object:
    if isinstance(shape, PortShape):
        return allocate(path)
    if isinstance(shape, TupleShape):
        return tuple(allocate((*path, index)) for index in range(shape.width))
    if isinstance(shape, VectorShape):
        return PortVector(shape.width, tuple(allocate((*path, i)) for i in range(shape.width)))
    values = {name: _reconstruct(member, (*path, name), allocate) for name, member in shape.members}
    constructor: Callable[..., object] = shape.kind
    try:
        return constructor(**values)
    except Exception as error:
        raise ValueError(
            f"Interface {path!r}: constructor failed for {shape.kind.__name__}"
        ) from error


@dataclass(frozen=True, slots=True)
class InterfaceTemplate(Generic[_P_co]):
    kind: type[_P_co]
    shape: Shape

    def materialize(
        self, prefix: tuple[str, ...]
    ) -> tuple[_P_co, tuple[tuple[Address, Port], ...]]:
        allocations: list[tuple[Address, Port, object, Address]] = []

        def allocate(path: Address) -> Port:
            address = (*prefix, *path)
            port = allocate_port(address)
            allocations.append((path, port, port.identity, address))
            return port

        rebuilt = _reconstruct(self.shape, (), allocate)
        actual: list[tuple[Address, Port]] = []
        shape = _inspect(rebuilt, (), actual, set())
        if shape != self.shape or type(rebuilt) is not self.kind or len(actual) != len(allocations):
            raise ValueError(f"Interface {prefix!r}: constructor changed its declared shape")
        for (actual_path, port), (path, expected, identity, address) in zip(
            actual, allocations, strict=True
        ):
            if (
                actual_path != path
                or port is not expected
                or port.identity is not identity
                or port.address != address
            ):
                raise ValueError(
                    f"Interface {(*prefix, *path)!r}: constructor changed port binding"
                )
        if not isinstance(rebuilt, self.kind):
            raise TypeError(f"Interface {prefix!r}: incorrect nominal interface")
        return rebuilt, tuple(actual)


def capture_interface[P](value: P) -> tuple[InterfaceTemplate[P], tuple[tuple[Address, Port], ...]]:
    leaves: list[tuple[Address, Port]] = []
    shape = _inspect(value, (), leaves, set())
    return InterfaceTemplate(type(value), shape), tuple(leaves)
