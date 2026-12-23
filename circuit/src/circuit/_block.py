"""Immutable local block declarations and detached materialization."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import InitVar, dataclass, field, fields, is_dataclass
from typing import Generic, Self, TypeVar, cast

from dimensional import Capacitance, Current, Inductance, Power, Quantity, Resistance, Voltage

from ._core import (
    Address,
    Allocation,
    Port,
    Reified,
    allocate_net,
    allocate_occurrence,
    validate_local_name,
)
from ._interface_shape import InterfaceTemplate, capture_interface
from .components import (
    BipolarElectrolyticCapacitorSpec,
    CeramicCapacitorSpec,
    ComparatorSpec,
    ControlledSinkSpec,
    DiodeSpec,
    FilmCapacitorSpec,
    IdealComparatorSpec,
    IdealOpAmpSpec,
    IncandescentLampSpec,
    InductorSpec,
    NE555Spec,
    NPNTransistorSpec,
    OpAmpSpec,
    OutputBufferSpec,
    PNPTransistorSpec,
    PolarizedElectrolyticCapacitorSpec,
    ResistorSpec,
    TimerLatchSpec,
)

_P_co = TypeVar("_P_co", covariant=True)
_BLOCK_CONSTRUCTION = object()

# Only the library's current primitive definitions have a known immutable
# value schema. A structural wrapper may delegate to any of these.
_PRIMITIVES = {
    ResistorSpec,
    InductorSpec,
    CeramicCapacitorSpec,
    FilmCapacitorSpec,
    PolarizedElectrolyticCapacitorSpec,
    BipolarElectrolyticCapacitorSpec,
    DiodeSpec,
    NPNTransistorSpec,
    PNPTransistorSpec,
    IdealOpAmpSpec,
    OpAmpSpec,
    IdealComparatorSpec,
    ComparatorSpec,
    IncandescentLampSpec,
    NE555Spec,
    TimerLatchSpec,
    OutputBufferSpec,
    ControlledSinkSpec,
}
_QUANTITIES = {Resistance, Inductance, Capacitance, Power, Voltage, Current}


@dataclass(frozen=True, slots=True)
class QuantityValue:
    kind: type[Quantity]
    magnitude: float

    def materialize(self) -> Quantity:
        return self.kind(self.magnitude)


type SpecValue = str | int | float | None | QuantityValue


def _capture_spec_value(value: object) -> SpecValue:
    if value is None:
        return None
    if isinstance(value, (str, int, float)) and type(value) in (str, int, float):
        return value
    if type(value) in _QUANTITIES:
        quantity = cast(Quantity, value)
        if type(quantity.value) not in (int, float):
            raise TypeError("Unsupported physical quantity magnitude")
        return QuantityValue(type(quantity), float(quantity.value))
    raise TypeError(f"Unsupported mutable or unknown primitive specification field: {type(value)}")


@dataclass(frozen=True, slots=True)
class PrimitiveSpecTemplate:
    kind: type[object]
    values: tuple[tuple[str, SpecValue], ...]

    def materialize(self) -> object:
        constructor: Callable[..., object] = self.kind
        return constructor(
            **{
                name: value.materialize() if isinstance(value, QuantityValue) else value
                for name, value in self.values
            }
        )


def _capture_spec(definition: object) -> PrimitiveSpecTemplate:
    if (
        type(definition) not in _PRIMITIVES
        or not is_dataclass(definition)
        or isinstance(definition, type)
    ):
        raise TypeError(f"Unsupported primitive definition: {type(definition).__name__}")
    template = PrimitiveSpecTemplate(
        type(definition),
        tuple(
            (field.name, _capture_spec_value(getattr(definition, field.name)))
            for field in fields(definition)
        ),
    )
    # Validate the captured values through the actual trusted specification constructor.
    template.materialize()
    return template


@dataclass(frozen=True, slots=True)
class PrimitiveDeclaration:
    name: str
    specification: PrimitiveSpecTemplate
    interface: InterfaceTemplate[object]

    def materialize(self, parent: tuple[str, ...]) -> Reified[object, object]:
        path = (*parent, self.name)
        ports, local_ports = self.interface.materialize(path)
        return allocate_occurrence(path, self.specification.materialize(), ports, local_ports)


def capture_primitive(record: Allocation) -> PrimitiveDeclaration:
    interface, _ = capture_interface(record.interface)
    return PrimitiveDeclaration(record.name, _capture_spec(record.definition), interface)


@dataclass(frozen=True, slots=True)
class NetDeclaration:
    name: str
    endpoints: tuple[Address, ...]


@dataclass(frozen=True, slots=True, eq=False)
class Block(Generic[_P_co]):
    """A reusable immutable circuit declaration with a typed public interface."""

    _interface: InterfaceTemplate[_P_co]
    _children: tuple[PrimitiveDeclaration, ...]
    _nets: tuple[NetDeclaration, ...]
    _opens: tuple[Address, ...]
    _bindings: tuple[tuple[Address, str], ...]
    _authority: InitVar[object] = field(kw_only=True)

    def __post_init__(self, _authority: object) -> None:
        if _authority is not _BLOCK_CONSTRUCTION:
            raise ValueError("Blocks require trusted finalization")

    def __copy__(self) -> Self:
        return self

    def __deepcopy__(self, memo: dict[int, object]) -> Self:
        return self

    def instantiate(self, name: str) -> BlockInstance[_P_co]:
        """Materialize this local declaration with fresh occurrence and endpoint identities."""
        validate_local_name(name, "occurrence")
        path = (name,)
        ports, local_ports = self._interface.materialize(path)
        children = tuple(child.materialize(path) for child in self._children)
        endpoints: dict[Address, Port] = {
            (child.name, *local_path): port
            for child in children
            for local_path, port in child.local_ports
        }
        nets = tuple(
            allocate_net(net.name, tuple(endpoints[address] for address in net.endpoints))
            for net in self._nets
        )
        opens = tuple(endpoints[address] for address in self._opens)
        return allocate_occurrence(
            path,
            self,
            ports,
            local_ports,
            children=children,
            nets=nets,
            port_bindings=self._bindings,
            opens=opens,
        )


type BlockInstance[P] = Reified[Block[P], P]


def finalize_block[P](
    interface: InterfaceTemplate[P],
    children: tuple[PrimitiveDeclaration, ...],
    nets: tuple[NetDeclaration, ...],
    opens: tuple[Address, ...],
    bindings: tuple[tuple[Address, str], ...],
) -> Block[P]:
    # Probe the keyword reconstruction contract before publishing the declaration.
    interface.materialize(("$validation",))
    return Block(interface, children, nets, opens, bindings, _authority=_BLOCK_CONSTRUCTION)
