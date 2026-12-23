"""Interface shape, provenance, cardinality and reification contracts."""

from __future__ import annotations

from collections import namedtuple
from dataclasses import InitVar, dataclass, field, fields, is_dataclass
from types import MappingProxyType
from typing import Literal

import pytest
from dimensional import kOhm

import circuit as c


@dataclass(frozen=True)
class Pair:
    a: c.Port
    b: c.Port


@dataclass(frozen=True, slots=True, kw_only=True)
class Nested:
    pair: Pair
    bus: c.PortVector[c.Port, int]
    tail: tuple[c.Port, ...]


@dataclass(frozen=True)
class ExtendedPair(Pair):
    extra: c.Port


@dataclass(frozen=True)
class Empty:
    pass


def test_detached_port_vectors_preserve_order_and_specialized_cardinality() -> None:
    occurrence = c.ResistorSpec(10 * kOhm).instantiate("R")
    ports = occurrence.ports.terminals
    vector = c.PortVector[c.Port, Literal[2]](width=2, ports=ports)
    assert vector.width == 2
    assert vector.ports == ports
    with pytest.raises((TypeError, AttributeError)):
        setattr(vector, "ports", ())


@pytest.mark.parametrize(
    "width,ports", [
        (0, ()), (-1, ()), (True, (1,)), (1.0, (1,)),
        (1, ()), (2, (1,)), (1, [1]), (1, "x"),
    ],
)
def test_port_vector_constructor_rejects_invalid_storage_and_cardinality(width, ports) -> None:
    with pytest.raises((TypeError, ValueError)):
        c.PortVector(width=width, ports=ports)


def _export_pair(builder, name: str = "R"):
    resistor = builder.instantiate(name, c.ResistorSpec(10 * kOhm))
    left = builder.net(f"{name}_left", resistor.ports.a)
    right = builder.net(f"{name}_right", resistor.ports.b)
    return builder.expose(left), builder.expose(right)


def _leaf_paths(value, path=()):
    """Independent traversal of the supported test interface shapes."""
    if isinstance(value, c.Port):
        yield path, value
    elif isinstance(value, c.PortVector):
        for index, port in enumerate(value.ports):
            yield from _leaf_paths(port, (*path, index))
    elif type(value) is tuple:
        for index, port in enumerate(value):
            yield from _leaf_paths(port, (*path, index))
    elif is_dataclass(value):
        for item in fields(value):
            yield from _leaf_paths(getattr(value, item.name), (*path, item.name))
    else:
        raise AssertionError(f"unexpected fixture interface at {path}: {value!r}")


def _assert_projection(occurrence, expected_bindings):
    """Every field must refer to the exact handle that the graph registers."""
    actual = dict(_leaf_paths(occurrence.ports))
    registered = dict(occurrence.local_ports)
    assert actual.keys() == registered.keys() == expected_bindings.keys()
    assert dict(occurrence.port_bindings) == expected_bindings
    for path, port in actual.items():
        assert port is registered[path]
        # A repeated handle may use its first path as a canonical address.
        corresponding_paths = [p for p, other in actual.items() if other is port]
        assert port.address in [(*occurrence.path, *p) for p in corresponding_paths]


@pytest.mark.requires_local_block
@pytest.mark.parametrize("width", [1, 2, 4, 8, 13, 32])
def test_port_vector_preserves_width_order_and_immutable_container(width) -> None:
    with c.BlockBuilder() as builder:
        exports = []
        expected = {}
        for index in range(width):
            resistor = builder.instantiate(f"R{index}", c.ResistorSpec(1 * kOhm))
            name = f"bit_{index}"
            net = builder.net(name, resistor.ports.a)
            builder.no_connect(resistor.ports.b)
            exports.append(builder.expose(net))
            expected[(index,)] = name
        vector = c.PortVector(width=width, ports=tuple(exports))
        assert vector.width == width
        assert type(vector.ports) is tuple
        assert vector.ports == tuple(exports)
        with pytest.raises((AttributeError, TypeError)):
            setattr(vector, "width", width + 1)
        with pytest.raises((AttributeError, TypeError)):
            setattr(vector, "ports", ())
        block = builder.build(ports=vector)

    left = block.instantiate("LEFT")
    right = block.instantiate("RIGHT")
    for occurrence in (left, right):
        assert type(occurrence.ports) is type(vector)
        assert occurrence.ports.width == width
        assert len(occurrence.ports.ports) == width
        _assert_projection(occurrence, expected)
        assert tuple(p for _, p in occurrence.local_ports) == occurrence.ports.ports
        for index, port in enumerate(occurrence.ports.ports):
            assert port.address == (*occurrence.path, index)
    assert {p.identity for p in left.ports.ports}.isdisjoint(
        p.identity for p in right.ports.ports
    )
    assert all(port not in exports for port in left.ports.ports)


class IntegerSubclass(int):
    pass


@pytest.mark.requires_wiring
@pytest.mark.parametrize(
    "width", [0, -1, True, False, 1.0, "1", None, IntegerSubclass(1)],
)
def test_port_vector_width_must_be_a_positive_builtin_integer(width) -> None:
    vector_type = c.PortVector
    with c.BlockBuilder() as builder:
        first, _ = _export_pair(builder)
        with pytest.raises((TypeError, ValueError)):
            vector_type(width=width, ports=(first,))


@pytest.mark.requires_wiring
@pytest.mark.parametrize("width,count", [(1, 0), (1, 2), (4, 3), (8, 7), (8, 9)])
def test_vector_constructor_validates_cardinality(width, count) -> None:
    with c.BlockBuilder() as builder:
        first, _ = _export_pair(builder)
        with pytest.raises((TypeError, ValueError)):
            c.PortVector(width=width, ports=(first,) * count)


@pytest.mark.requires_wiring
def test_specialized_vector_constructor_cannot_bypass_runtime_cardinality() -> None:
    vector_type = c.PortVector[c.Port, Literal[8]]
    with c.BlockBuilder() as builder:
        first, _ = _export_pair(builder)
        assert vector_type(width=8, ports=(first,) * 8).width == 8
        with pytest.raises((TypeError, ValueError)):
            vector_type(width=8, ports=(first,) * 7)
        with pytest.raises((TypeError, ValueError)):
            vector_type(width=True, ports=(first,))


class TupleSubclass(tuple):
    pass


@pytest.mark.requires_wiring
@pytest.mark.parametrize(
    "make_container",
    [
        pytest.param(lambda p: [p], id="list"),
        pytest.param(lambda p: TupleSubclass((p,)), id="tuple-subclass"),
        pytest.param(lambda p: namedtuple("Pair", "port")(p), id="namedtuple"),
        pytest.param(lambda p: iter((p,)), id="iterator"),
        pytest.param(lambda p: {p}, id="set"),
    ],
)
def test_vector_constructor_requires_plain_immutable_tuple(make_container) -> None:
    with c.BlockBuilder() as builder:
        first, _ = _export_pair(builder)
        with pytest.raises((TypeError, ValueError)):
            c.PortVector(width=1, ports=make_container(first))


@pytest.mark.requires_local_block
def test_nested_dataclass_tuple_and_vector_reification_preserves_every_path() -> None:
    with c.BlockBuilder() as builder:
        a, b = _export_pair(builder, "FIRST")
        d, e = _export_pair(builder, "SECOND")
        f, g = _export_pair(builder, "THIRD")
        interface = Nested(pair=Pair(a, b), bus=c.PortVector(2, (e, d)), tail=(g, f))
        block = builder.build(ports=interface)

    root = block.instantiate("ROOT")
    assert type(root.ports) is Nested
    assert type(root.ports.pair) is Pair
    assert type(root.ports.bus) is c.PortVector
    assert type(root.ports.tail) is tuple
    assert root.ports.bus.width == 2
    expected = {
        ("pair", "a"): "FIRST_left",
        ("pair", "b"): "FIRST_right",
        ("bus", 0): "SECOND_right",
        ("bus", 1): "SECOND_left",
        ("tail", 0): "THIRD_right",
        ("tail", 1): "THIRD_left",
    }
    _assert_projection(root, expected)
    assert tuple(path for path, _ in root.local_ports) == tuple(expected)
    assert len({p.identity for _, p in root.local_ports}) == 6


@pytest.mark.requires_local_block
def test_inherited_frozen_interface_fields_and_concrete_type_are_preserved() -> None:
    with c.BlockBuilder() as builder:
        a, b = _export_pair(builder, "R1")
        extra, _ = _export_pair(builder, "R2")
        block = builder.build(ports=ExtendedPair(a, b, extra))
    root = block.instantiate("ROOT")
    assert type(root.ports) is ExtendedPair
    expected = {("a",): "R1_left", ("b",): "R1_right", ("extra",): "R2_left"}
    _assert_projection(root, expected)
    assert tuple(path for path, _ in root.local_ports) == tuple(expected)


@pytest.mark.requires_local_block
def test_keyword_constructible_custom_frozen_interface_is_supported() -> None:
    @dataclass(frozen=True, init=False)
    class KeywordInterface:
        pin: c.Port

        def __init__(self, *, pin: c.Port):
            object.__setattr__(self, "pin", pin)

    with c.BlockBuilder() as builder:
        first, _ = _export_pair(builder)
        block = builder.build(ports=KeywordInterface(pin=first))
    root = block.instantiate("ROOT")
    assert type(root.ports) is KeywordInterface
    _assert_projection(root, {("pin",): "R_left"})


@pytest.mark.requires_local_block
@pytest.mark.parametrize("shape", ["port", "tuple", "empty-tuple", "empty-dataclass"])
def test_top_level_and_empty_interfaces(shape) -> None:
    with c.BlockBuilder() as builder:
        first, second = _export_pair(builder)
        match shape:
            case "port":
                interface, expected = first, {(): "R_left"}
            case "tuple":
                interface, expected = (second, first), {(0,): "R_right", (1,): "R_left"}
            case "empty-tuple":
                interface, expected = (), {}
            case _:
                interface, expected = Empty(), {}
        block = builder.build(ports=interface)
    root = block.instantiate("ROOT")
    assert type(root.ports) is type(interface)
    _assert_projection(root, expected)


@pytest.mark.requires_local_block
def test_distinct_export_calls_to_same_net_keep_distinct_endpoint_identity() -> None:
    with c.BlockBuilder() as builder:
        resistor = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        net = builder.net("shared", resistor.ports.a)
        builder.no_connect(resistor.ports.b)
        block = builder.build(ports=Pair(builder.expose(net), builder.expose(net)))

    root = block.instantiate("ROOT")
    _assert_projection(root, {("a",): "shared", ("b",): "shared"})
    assert root.ports.a.identity != root.ports.b.identity
    assert root.ports.a != root.ports.b


@pytest.mark.requires_hierarchy
def test_repeated_export_handle_diamond_preserves_all_bindings() -> None:
    # T07 allocates per path, T08 per semantic handle. Both retain every
    # binding. The observable connectivity is required independently of
    # that still-open identity policy.
    @dataclass(frozen=True)
    class Diamond:
        left: Pair
        right: Pair

    with c.BlockBuilder() as builder:
        a, b = _export_pair(builder)
        shared = Pair(a, b)
        block = builder.build(ports=Diamond(shared, shared))
    expected = {
        ("left", "a"): "R_left", ("left", "b"): "R_right",
        ("right", "a"): "R_left", ("right", "b"): "R_right",
    }
    root = block.instantiate("ROOT")
    _assert_projection(root, expected)
    with c.BlockBuilder() as parent:
        child = parent.instantiate("CHILD", block)
        unique = {port.identity: port for _, port in child.local_ports}
        for port in unique.values():
            parent.no_connect(port)
        containing = parent.build(ports=())
    materialized = containing.instantiate("PARENT")
    assert len(materialized.opens) == len(unique)


@dataclass
class MutableInterface:
    pin: c.Port


@dataclass(frozen=True)
class MutableField:
    pins: list[c.Port]


@dataclass(frozen=True)
class ScalarMetadata:
    pin: c.Port
    label: str


@dataclass(frozen=True)
class NonInitField:
    pin: c.Port
    extra: c.Port = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, "extra", self.pin)


@dataclass(frozen=True)
class InitOnlyArgument:
    pin: c.Port
    extra: InitVar[str]


class StructuralButUnknown:
    def __init__(self, pin):
        self.pin = pin


@pytest.mark.requires_local_block
@pytest.mark.parametrize(
    "make_interface",
    [
        pytest.param(lambda p: [p], id="mutable-list"),
        pytest.param(lambda p: {"pin": p}, id="mapping"),
        pytest.param(lambda p: MappingProxyType({"pin": p}), id="immutable-mapping"),
        pytest.param(lambda p: {p}, id="set"),
        pytest.param(lambda p: frozenset((p,)), id="frozenset"),
        pytest.param(lambda p: TupleSubclass((p,)), id="tuple-subclass"),
        pytest.param(lambda p: namedtuple("Bus", "pin")(p), id="namedtuple"),
        pytest.param(lambda p: [(p,)], id="mutable-nested-container"),
        pytest.param(lambda p: ((p,),), id="nested-tuple-bus"),
        pytest.param(lambda p: (Pair(p, p),), id="tuple-of-dataclasses"),
        pytest.param(lambda p: c.PortVector(1, (Pair(p, p),)), id="vector-of-dataclasses"),
        pytest.param(
            lambda p: c.PortVector(1, (c.PortVector(1, (p,)),)), id="vector-of-vectors",
        ),
        pytest.param(lambda p: MutableInterface(p), id="mutable-dataclass"),
        pytest.param(lambda p: MutableField([p]), id="nested-mutable-field"),
        pytest.param(lambda p: ScalarMetadata(p, "metadata"), id="non-port-leaf"),
        pytest.param(lambda p: NonInitField(p), id="init-false-field"),
        pytest.param(lambda p: InitOnlyArgument(p, "required"), id="required-initvar"),
        pytest.param(lambda p: StructuralButUnknown(p), id="unsupported-structural-object"),
        pytest.param(lambda p: Pair, id="dataclass-class"),
        pytest.param(lambda p: "not a port", id="string"),
        pytest.param(lambda p: b"bytes", id="bytes"),
        pytest.param(lambda p: bytearray(b"bytes"), id="bytearray"),
        pytest.param(lambda p: object(), id="object"),
        pytest.param(lambda p: None, id="none"),
        pytest.param(lambda p: 10, id="integer"),
        pytest.param(lambda p: (p, "not a port"), id="invalid-tuple-member"),
        pytest.param(lambda p: c.PortVector(1, ("not a port",)), id="invalid-vector-member"),
    ],
)
def test_finalization_rejects_unsupported_interface_containers(make_interface) -> None:
    with c.BlockBuilder() as builder:
        first, _ = _export_pair(builder)
        with pytest.raises((TypeError, ValueError)):
            interface = make_interface(first)
            builder.build(ports=interface)


@pytest.mark.requires_local_block
def test_arbitrary_iterables_are_rejected_without_consumption() -> None:
    with c.BlockBuilder() as builder:
        first, _ = _export_pair(builder)
        consumed = []

        def generator():
            consumed.append(True)
            yield first

        with pytest.raises((TypeError, ValueError)):
            builder.build(ports=generator())
        assert consumed == []


@pytest.mark.requires_local_block
@pytest.mark.parametrize("cycle", ["self", "mutual", "list", "mapping"])
def test_cyclic_interface_containers_are_rejected_explicitly(cycle) -> None:
    @dataclass(frozen=True)
    class Recursive:
        entry: object

    with c.BlockBuilder() as builder:
        first, _ = _export_pair(builder)
        if cycle == "self":
            interface = Recursive(first)
            object.__setattr__(interface, "entry", interface)
        elif cycle == "mutual":
            interface = Recursive(first)
            other = Recursive(interface)
            object.__setattr__(interface, "entry", other)
        elif cycle == "list":
            interface = []
            interface.append(interface)
        else:
            interface = {}
            interface["cycle"] = interface
        # RecursionError is deliberately excluded: a cycle is a domain error.
        with pytest.raises((TypeError, ValueError)):
            builder.build(ports=interface)


@pytest.mark.requires_local_block
@pytest.mark.parametrize("mutation", ["wrong-width", "mutable-list", "wrong-element"])
def test_finalization_revalidates_vector_contents(mutation) -> None:
    with c.BlockBuilder() as builder:
        first, _ = _export_pair(builder)
        vector = c.PortVector(1, (first,))
        # Model a deliberately malformed value supplied by an untyped caller.
        if mutation == "wrong-width":
            field_name, replacement = "width", 2
        elif mutation == "mutable-list":
            field_name, replacement = "ports", [first]
        else:
            field_name, replacement = "ports", ("wrong leaf",)
        try:
            object.__setattr__(vector, field_name, replacement)
        except (AttributeError, TypeError):
            # An implementation that prevents the malformed value entirely is
            # equally valid. A normal valid interface must still build.
            block = builder.build(ports=vector)
            _assert_projection(block.instantiate("ROOT"), {(0,): "R_left"})
        else:
            with pytest.raises((TypeError, ValueError)):
                builder.build(ports=vector)


@pytest.mark.requires_local_block
def test_mixed_source_scopes_cannot_merge_identically_named_nets() -> None:
    # T08's raw reifier collapsed separate NetIds when their local names
    # matched. The public builder must reject the foreign export before
    # publishing a declaration.
    with c.BlockBuilder() as foreign:
        foreign_port, _ = _export_pair(foreign, "R")
        with c.BlockBuilder() as local:
            local_port, _ = _export_pair(local, "R")
            with pytest.raises((TypeError, ValueError)):
                local.build(ports=Pair(local_port, foreign_port))


@pytest.mark.requires_local_block
@pytest.mark.parametrize("behavior", ["swap", "duplicate", "replace"])
def test_interface_constructor_cannot_change_endpoint_binding_during_reification(
    behavior,
) -> None:
    transformations = []

    @dataclass(frozen=True)
    class TransformingInterface:
        a: c.Port
        b: c.Port

        def __post_init__(self):
            if behavior == "swap":
                transformations.append(behavior)
                a, b = self.a, self.b
                object.__setattr__(self, "a", b)
                object.__setattr__(self, "b", a)
            elif behavior == "duplicate":
                # Only occurrence addresses include this root name. A
                # malicious constructor changes the already-declared mapping
                # when invoked for reification.
                if self.a.address[:1] == ("ROOT",):
                    transformations.append(behavior)
                    object.__setattr__(self, "b", self.a)
            elif self.a.address[:1] == ("ROOT",):
                transformations.append(behavior)
                object.__setattr__(self, "a", object())

    with c.BlockBuilder() as builder:
        first, second = _export_pair(builder)
        interface = TransformingInterface(first, second)
        transformations.clear()
        expected = {
            ("a",): "R_left" if interface.a is first else "R_right",
            ("b",): "R_left" if interface.b is first else "R_right",
        }
        try:
            block = builder.build(ports=interface)
        except (TypeError, ValueError):
            # The finalization probe must actually exercise the changing constructor.
            assert transformations == [behavior]
            return
    # A constructor can depend on the eventual occurrence name. Reject an
    # inconsistent reconstruction atomically, including at materialization.
    try:
        root = block.instantiate("ROOT")
    except (TypeError, ValueError):
        assert transformations == [behavior]
    else:
        _assert_projection(root, expected)
        assert root.ports.a is not root.ports.b


@pytest.mark.requires_local_block
def test_rebuilding_interface_keeps_nominal_type_even_with_equal_shape() -> None:
    @dataclass(frozen=True)
    class OtherPair:
        a: c.Port
        b: c.Port

    with c.BlockBuilder() as builder:
        first, second = _export_pair(builder)
        block = builder.build(ports=OtherPair(first, second))
    root = block.instantiate("ROOT")
    assert type(root.ports) is OtherPair
    assert not isinstance(root.ports, Pair)
    _assert_projection(root, {("a",): "R_left", ("b",): "R_right"})
