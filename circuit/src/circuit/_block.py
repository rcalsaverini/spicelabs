"""Immutable local block declarations and detached materialization."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import InitVar, dataclass, field, fields, is_dataclass
from typing import Generic, Self, TypeVar, cast

from dimensional import Capacitance, Current, Inductance, Power, Quantity, Resistance, Voltage

from ._allocation import capture_occurrence, validate_tree
from ._core import (
    Address,
    Allocation,
    Port,
    Reified,
    allocate_net,
    allocate_occurrence,
    publish_allocation,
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


@dataclass(frozen=True, slots=True)
class CompositeDeclaration:
    name: str
    block: Block[object]


type ChildDeclaration = PrimitiveDeclaration | CompositeDeclaration


def capture_child(record: Allocation) -> ChildDeclaration:
    definition = record.definition
    if isinstance(definition, Block):
        # The concrete interface type remains available through the captured
        # Block object. Composite children are heterogeneous in the parent.
        return CompositeDeclaration(record.name, cast(Block[object], definition))
    interface, _ = capture_interface(record.interface)
    return PrimitiveDeclaration(record.name, _capture_spec(definition), interface)


@dataclass(frozen=True, slots=True)
class NetDeclaration:
    name: str
    endpoints: tuple[Address, ...]


@dataclass(frozen=True, slots=True, eq=False)
class Block(Generic[_P_co]):
    """A reusable immutable circuit declaration with a typed public interface."""

    _interface: InterfaceTemplate[_P_co]
    _children: tuple[ChildDeclaration, ...]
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
        """Materialize a fresh occurrence tree from immutable declarations."""
        validate_local_name(name, "occurrence")
        path = (name,)
        records: dict[tuple[str, ...], Allocation] = {}
        active = {id(self)}
        pending = self._child_tasks(path)
        while pending:
            child_path, declaration, expanded = pending.pop()
            if isinstance(declaration, PrimitiveDeclaration):
                records[child_path] = capture_occurrence(declaration.materialize(child_path[:-1]))
                continue

            block = declaration.block
            if expanded:
                children = tuple(
                    records.pop((*child_path, child.name)) for child in block._children
                )
                occurrence = block._assemble(child_path, children)
                records[child_path] = capture_occurrence(occurrence, children, composite=True)
                active.remove(id(block))
            else:
                if id(block) in active:
                    raise ValueError(f"Cyclic block containment at {child_path!r}")
                active.add(id(block))
                pending.append((child_path, declaration, True))
                pending.extend(
                    ((*child_path, child.name), child, False) for child in reversed(block._children)
                )

        children = tuple(records.pop((*path, child.name)) for child in self._children)
        root = self._assemble(path, children)
        record = capture_occurrence(root, children, composite=True)
        validate_tree(record)
        publish_allocation(record)
        return root

    def _child_tasks(
        self, path: tuple[str, ...]
    ) -> list[tuple[tuple[str, ...], ChildDeclaration, bool]]:
        names = [child.name for child in self._children]
        if len(set(names)) != len(names):
            raise ValueError(f"{path!r}: duplicate child declaration name")
        return [((*path, child.name), child, False) for child in reversed(self._children)]

    def _assemble(
        self, path: tuple[str, ...], records: tuple[Allocation, ...]
    ) -> BlockInstance[_P_co]:
        ports, local_ports = self._interface.materialize(path)
        children = tuple(record.occurrence for record in records)
        endpoints: dict[Address, Port] = {
            (record.name, *entry.path): entry.port
            for record in records
            for entry in record.endpoints
        }
        try:
            nets = tuple(
                allocate_net(net.name, tuple(endpoints[address] for address in net.endpoints))
                for net in self._nets
            )
            opens = tuple(endpoints[address] for address in self._opens)
        except KeyError as error:
            raise ValueError(
                f"{path!r}: invalid local endpoint address {error.args[0]!r}"
            ) from error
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
    children: tuple[ChildDeclaration, ...],
    nets: tuple[NetDeclaration, ...],
    opens: tuple[Address, ...],
    bindings: tuple[tuple[Address, str], ...],
) -> Block[P]:
    # Probe the keyword reconstruction contract before publishing the declaration.
    interface.materialize(("$validation",))
    return Block(interface, children, nets, opens, bindings, _authority=_BLOCK_CONSTRUCTION)
