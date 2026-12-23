"""Executable T08 runtime probes; all expected values are independently stated."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from copy import copy
from dataclasses import InitVar, dataclass, field
from types import MappingProxyType
from typing import NamedTuple

from interface_model import (
    InterfaceError,
    InterfacePath,
    Port,
    PortVector,
    Scope,
    enumerate_interface,
    reify_interface,
    same_endpoint,
    same_net,
)


# ---------------------------------------------------------------------------
# Independently declared public interface fixtures
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Inner:
    left: Port
    right: Port


@dataclass(frozen=True)
class Composite:
    inner: Inner
    ordered: tuple[Port, Port]
    empty: tuple[()]
    first: Port
    repeated: Port
    bits: PortVector[Port, int]


@dataclass(frozen=True)
class Outer:
    composite: Composite
    tail: Port


@dataclass(frozen=True)
class Aliases:
    a: Port
    b: Port
    alias_a: Port
    alias_b: Port


@dataclass(frozen=True)
class Pair:
    left: Port
    right: Port


@dataclass(frozen=True)
class RepeatedNested:
    left: Inner
    right: Inner


@dataclass(frozen=True)
class RepeatedTuple:
    left: tuple[Port, Port]
    right: tuple[Port, Port]


@dataclass(frozen=True, slots=True, kw_only=True)
class SlotsPorts:
    positive: Port
    negative: Port


@dataclass(frozen=True)
class BasePorts:
    a: Port


@dataclass(frozen=True)
class DerivedPorts(BasePorts):
    b: Port


@dataclass(frozen=True)
class EmptyPorts:
    pass


@dataclass(frozen=True, init=False)
class CustomInitPorts:
    port: Port

    def __init__(self, port: Port) -> None:
        object.__setattr__(self, "port", port)


@dataclass(frozen=True)
class GuardedPorts:
    port: Port
    tag: str

    def __post_init__(self) -> None:
        if not self.tag:
            raise ValueError("tag must not be empty")


@dataclass(frozen=True)
class CachedPorts:
    port: Port
    _cache: int = field(init=False, default=0)


@dataclass
class MutablePorts:
    port: Port


@dataclass(frozen=True)
class HoldsMutable:
    port: Port
    nested: MutablePorts


@dataclass(frozen=True)
class BadLeaf:
    port: Port
    count: int


@dataclass(frozen=True)
class MappingField:
    port: Port
    meta: Mapping[str, Port]


@dataclass(frozen=True)
class ListField:
    port: Port
    extra: list[Port]


@dataclass(frozen=True)
class NonInitField:
    port: Port
    metadata: str = field(init=False, default="not-a-constructor-input")


@dataclass(frozen=True, init=False)
class MissingConstructorArgument:
    port: Port

    def __init__(self, port: Port, required_metadata: str) -> None:
        if not required_metadata:
            raise ValueError("required_metadata must not be empty")
        object.__setattr__(self, "port", port)


@dataclass(frozen=True)
class MissingInitVar:
    port: Port
    required_metadata: InitVar[str]


@dataclass(frozen=True)
class HasMissingConstructor:
    port: Port
    extra: MissingConstructorArgument


@dataclass(frozen=True)
class Cycle:
    child: object


class NamedTuplePorts(NamedTuple):
    left: Port
    right: Port


class UnknownContainer:
    pass


class ManualBits4:
    """Structurally satisfies HasBits4 but is not a supported runtime interface."""

    @property
    def bits(self) -> PortVector[Port, int]:
        raise AssertionError("traversal must not inspect structural properties")


class ArbitraryIterable:
    def __iter__(self) -> Iterator[Port]:
        raise AssertionError("an arbitrary iterable must never be consumed")


checks = 0


def check(condition: bool, message: str) -> None:
    global checks
    checks += 1
    if not condition:
        raise AssertionError(message)


def equal(actual: object, expected: object, message: str) -> None:
    check(actual == expected, f"{message}: expected {expected!r}, got {actual!r}")


def path_groups(value: object) -> tuple[tuple[str, ...], ...]:
    return tuple(
        tuple(path.render() for path in leaf.paths)
        for leaf in enumerate_interface(value)
    )


def leaf_ports(value: object) -> tuple[Port, ...]:
    return tuple(leaf.port for leaf in enumerate_interface(value))


def expect_error(
    label: str, operation: Callable[[], object], fragment: str
) -> str:
    try:
        operation()
    except InterfaceError as error:
        message = str(error)
        check(fragment in message, f"{label}: unexpected diagnostic {message!r}")
        return message
    raise AssertionError(f"{label}: operation unexpectedly succeeded")


def build_composite(scope: Scope) -> Composite:
    net_a = scope.net("A")
    net_b = scope.net("B")
    left = scope.export("left", net_a)
    right = scope.export("right", net_b)
    ordered_0 = scope.export("ordered_0", net_a)
    ordered_1 = scope.export("ordered_1", net_b)
    repeated = scope.export("repeated", net_a)
    bits = tuple(
        scope.export(f"bit_{index}", scope.net(f"D{index}"))
        for index in range(4)
    )
    return Composite(
        Inner(left, right),
        (ordered_0, ordered_1),
        (),
        repeated,
        repeated,
        PortVector(4, bits),
    )


def make_declaration(label: str = "declaration") -> Composite:
    return build_composite(Scope(label))


COMPOSITE_GROUPS = (
    ("$.inner.left",),
    ("$.inner.right",),
    ("$.ordered[0]",),
    ("$.ordered[1]",),
    ("$.first", "$.repeated"),
    ("$.bits[0]",),
    ("$.bits[1]",),
    ("$.bits[2]",),
    ("$.bits[3]",),
)


# ---------------------------------------------------------------------------
# Traversal, order, paths, and reification
# ---------------------------------------------------------------------------


def probe_nested_order_and_reification() -> None:
    declaration_scope = Scope("declaration")
    declaration = build_composite(declaration_scope)
    expected_groups = COMPOSITE_GROUPS
    equal(path_groups(declaration), expected_groups, "deterministic unique paths")
    equal(len(enumerate_interface(declaration)), 9, "unique Port count")
    equal(
        sum(len(leaf.paths) for leaf in enumerate_interface(declaration)),
        10,
        "all leaf encounters retained",
    )
    equal(
        [port.net_id.local_name for port in declaration.bits.ports],
        ["D0", "D1", "D2", "D3"],
        "declaration vector order",
    )
    equal(
        declaration.repeated.endpoint_id.address.render(),
        "$.repeated",
        "declaration-side export address uses exported name",
    )

    first_scope = Scope("U1")
    second_scope = Scope("U2")
    first = reify_interface(declaration, scope=first_scope)
    second = reify_interface(declaration, scope=second_scope)
    check(type(first) is Composite, "concrete public interface type was not preserved")
    check(type(second) is Composite, "second concrete type was not preserved")
    check(type(first.inner) is Inner, "nested concrete type was not preserved")
    check(type(first.bits) is PortVector, "nested PortVector concrete type changed")
    equal(first.bits.width, 4, "nested vector width")
    equal(len(first.bits.ports), 4, "nested vector cardinality")
    equal(
        [port.net_id.local_name for port in first.bits.ports],
        ["D0", "D1", "D2", "D3"],
        "reified vector order",
    )
    equal(path_groups(first), expected_groups, "first occurrence paths")
    equal(path_groups(second), expected_groups, "second occurrence paths")
    equal(len(enumerate_interface(first)), 9, "first occurrence unique count")
    equal(len(enumerate_interface(second)), 9, "second occurrence unique count")

    check(
        first.first is first.repeated,
        "a repeated original object must remain the same reified endpoint handle",
    )
    check(
        first.first is not first.ordered[0],
        "distinct public entries must remain distinct endpoint handles",
    )
    check(
        same_net(first.first, first.ordered[0]),
        "two entries bound to one local net must preserve shared binding",
    )
    check(
        not same_endpoint(first.first, first.ordered[0]),
        "shared net must not merge distinct public endpoint identities",
    )
    check(
        first.ordered[0] is not second.ordered[0],
        "independent occurrences reused an endpoint handle",
    )
    check(
        first.first.net_id.scope_token is first_scope.token,
        "endpoint net was not allocated in the supplied occurrence scope",
    )
    equal(
        first.repeated.endpoint_id.address.render(),
        "$.first",
        "reified occurrence address uses the first encounter path",
    )

    original_leaves = enumerate_interface(declaration)
    first_leaves = enumerate_interface(first)
    second_leaves = enumerate_interface(second)
    for index, (original, new) in enumerate(
        zip(original_leaves, first_leaves, strict=True)
    ):
        check(
            not same_endpoint(original.port, new.port),
            f"declaration endpoint {index} was not fresh",
        )
        equal(new.port.role, "endpoint", f"reified role {index}")
        equal(
            new.port.endpoint_id.address,
            original_leaves[index].paths[0],
            f"reified address {index}",
        )
        equal(
            new.port.net_id.local_name,
            original.port.net_id.local_name,
            f"net binding name {index}",
        )
        check(
            new.port.endpoint_id.scope_token is first_scope.token,
            f"endpoint token {index} is outside the occurrence scope",
        )
        check(
            new.port.net_id.scope_token is first_scope.token,
            f"net token {index} is outside the occurrence scope",
        )
    for old_leaf, new_leaf in zip(original_leaves, second_leaves, strict=True):
        check(
            not same_endpoint(old_leaf.port, new_leaf.port),
            "second occurrence reused declaration identity",
        )
    for left, right in zip(first_leaves, second_leaves, strict=True):
        check(
            not same_endpoint(left.port, right.port),
            "independent occurrences share semantic endpoint identity",
        )
        check(
            not same_net(left.port, right.port),
            "independent occurrences share net binding solely by name",
        )

    # Net equivalence is preserved pairwise, independently of display names.
    for old_index, old_leaf in enumerate(original_leaves):
        for new_index, new_leaf in enumerate(original_leaves):
            equal(
                same_net(first_leaves[old_index].port, first_leaves[new_index].port),
                same_net(old_leaf.port, new_leaf.port),
                f"net equivalence matrix {old_index},{new_index}",
            )
            check(
                not same_net(
                    first_leaves[old_index].port, second_leaves[new_index].port
                ),
                f"cross-occurrence net matrix {old_index},{new_index}",
            )

    equal(
        len({leaf.port.net_id for leaf in first_leaves}),
        6,
        "unique reified nets from A, B and D0..D3",
    )
    equal(
        {leaf.port.net_id.local_name for leaf in first_leaves},
        {"A", "B", "D0", "D1", "D2", "D3"},
        "reified net display names",
    )

    # Reification must not mutate the declaration input.
    equal(path_groups(declaration), expected_groups, "declaration unchanged")
    check(
        all(leaf.port.role == "export" for leaf in original_leaves),
        "declaration export roles changed during reification",
    )
    check(
        all(
            leaf.port.endpoint_id.scope_token is declaration_scope.token
            for leaf in original_leaves
        ),
        "declaration identities changed scope during reification",
    )

    # Two equivalent declarations, including equal paths and net names, stay disjoint.
    independent = make_declaration("declaration")
    independent_leaves = enumerate_interface(independent)
    for old_leaf, new_leaf in zip(
        original_leaves, independent_leaves, strict=True
    ):
        equal(
            old_leaf.port.endpoint_id.address,
            new_leaf.port.endpoint_id.address,
            "equivalent declarations have equal contextual addresses",
        )
        equal(
            old_leaf.port.net_id.local_name,
            new_leaf.port.net_id.local_name,
            "equivalent declarations have equal local net names",
        )
        check(
            not same_endpoint(old_leaf.port, new_leaf.port),
            "equal declaration addresses accidentally identify endpoints",
        )
        check(
            not same_net(old_leaf.port, new_leaf.port),
            "equal declaration net names accidentally connect nets",
        )


def probe_deep_nesting_and_empty_interface() -> None:
    declaration_scope = Scope("outer-declaration")
    composite = build_composite(declaration_scope)
    tail = declaration_scope.export("tail", declaration_scope.net("TAIL"))
    outer = Outer(composite, tail)
    expected_groups = (
        ("$.composite.inner.left",),
        ("$.composite.inner.right",),
        ("$.composite.ordered[0]",),
        ("$.composite.ordered[1]",),
        ("$.composite.first", "$.composite.repeated"),
        ("$.composite.bits[0]",),
        ("$.composite.bits[1]",),
        ("$.composite.bits[2]",),
        ("$.composite.bits[3]",),
        ("$.tail",),
    )
    equal(path_groups(outer), expected_groups, "three-level nested paths")
    equal(len(enumerate_interface(outer)), 10, "three-level unique Port count")

    occurrence = reify_interface(outer, scope=Scope("OUTER_U1"))
    check(type(occurrence) is Outer, "outer concrete type")
    check(type(occurrence.composite) is Composite, "middle concrete type")
    check(type(occurrence.composite.inner) is Inner, "deep concrete type")
    equal(path_groups(occurrence), expected_groups, "reified three-level paths")
    check(
        occurrence.composite.first is occurrence.composite.repeated,
        "deep alias did not keep one reified handle",
    )
    equal(
        [port.net_id.local_name for port in occurrence.composite.bits.ports],
        ["D0", "D1", "D2", "D3"],
        "deep vector order",
    )
    equal(occurrence.tail.net_id.local_name, "TAIL", "tail net binding")

    empty_input = EmptyPorts()
    equal(enumerate_interface(empty_input), (), "empty frozen interface enumeration")
    empty_scope = Scope("EMPTY_IFACE")
    empty_occurrence = reify_interface(empty_input, scope=empty_scope)
    check(type(empty_occurrence) is EmptyPorts, "empty interface concrete type")
    check(empty_occurrence is not empty_input, "empty interface must be freshly rebuilt")
    equal(empty_occurrence, empty_input, "empty interface value preserved")


def probe_scope_reuse_guard() -> None:
    declaration = make_declaration("reused-scope-declaration")
    reused = Scope("REUSED_SCOPE")
    first = reify_interface(declaration, scope=reused)
    expect_error(
        "reused scope",
        lambda: reify_interface(declaration, scope=reused),
        "Scope has already been used for an occurrence",
    )
    fresh = reify_interface(declaration, scope=Scope("REUSED_SCOPE"))
    check(
        not same_endpoint(first.first, fresh.first),
        "a fresh scope with the same label reused an endpoint identity",
    )
    check(
        not same_net(first.first, fresh.first),
        "a fresh scope with the same label reused a net identity",
    )


# ---------------------------------------------------------------------------
# Aliases, semantic endpoint identity, and no implicit connectivity
# ---------------------------------------------------------------------------


def probe_aliases_and_semantic_identity() -> None:
    scope = Scope("aliases")
    shared_net = scope.net("SHARED")
    a = scope.export("export_a", shared_net)
    b = scope.export("export_b", shared_net)
    declaration = Aliases(a, b, a, a)
    equal(
        path_groups(declaration),
        (("$.a", "$.alias_a", "$.alias_b"), ("$.b",)),
        "distinct exports and repeated-object aliases",
    )
    equal(
        declaration.a.endpoint_id.address.render(),
        "$.export_a",
        "declaration export address",
    )
    check(not same_endpoint(a, b), "distinct public exports collapsed by shared net")
    check(same_net(a, b), "distinct public exports lost their shared net binding")
    occurrence_scope = Scope("ALIASES_U1")
    occurrence = reify_interface(declaration, scope=occurrence_scope)
    check(
        not same_endpoint(occurrence.a, occurrence.b),
        "reification merged distinct aliased exports",
    )
    check(
        same_net(occurrence.a, occurrence.b),
        "reification split the intended shared net binding",
    )
    check(occurrence.a is occurrence.alias_a, "first object alias was not memoized")
    check(occurrence.a is occurrence.alias_b, "second object alias was not memoized")
    equal(
        occurrence.a.endpoint_id.address.render(),
        "$.a",
        "reified alias canonical address is first encounter",
    )

    same_handle = Port(a.endpoint_id, a.net_id, a.role)
    check(a != same_handle, "Port object equality must not define endpoint identity")
    check(
        same_endpoint(a, same_handle),
        "semantic endpoint identity did not survive a handle copy",
    )
    equal(
        enumerate_interface(Aliases(a, b, same_handle, same_handle))[0].paths,
        (
            InterfacePath(("a",)),
            InterfacePath(("alias_a",)),
            InterfacePath(("alias_b",)),
        ),
        "semantic rather than object-id deduplication",
    )

    other_scope = Scope("aliases")
    other_a = other_scope.export("export_a", other_scope.net("SHARED"))
    check(a != b, "dataclass/object equality must not merge endpoint handles")
    check(not same_endpoint(a, other_a), "same export name implies endpoint identity")
    check(not same_net(a, other_a), "same net name implies connectivity")

    # Same scope + same local name is the same declared net; the namespace is explicit.
    c = scope.export("export_c", scope.net("SHARED"))
    check(same_net(a, c), "same scoped net name did not denote the same net")
    check(not same_endpoint(a, c), "distinct export of one net merged endpoints")
    check(scope.net("SHARED") == shared_net, "NetId scoped-name equality")

    # Conflicting copied handles are rejected rather than silently merged.
    conflicting_net = Port(a.endpoint_id, scope.net("OTHER"), "export")
    conflicting_message = expect_error(
        "conflicting net handle",
        lambda: enumerate_interface(Aliases(a, b, conflicting_net, a)),
        "Conflicting handles for one endpoint at $.alias_a",
    )
    equal(
        conflicting_message,
        "Conflicting handles for one endpoint at $.alias_a",
        "conflicting net diagnostic",
    )
    conflicting_role = Port(a.endpoint_id, a.net_id, "endpoint")
    expect_error(
        "conflicting role handle",
        lambda: enumerate_interface(Aliases(a, b, conflicting_role, a)),
        "Conflicting handles for one endpoint at $.alias_a",
    )
    expect_error(
        "conflicting handle during reify",
        lambda: reify_interface(
            Aliases(a, b, conflicting_net, a), scope=Scope("CONFLICT")
        ),
        "Conflicting handles for one endpoint at $.alias_a",
    )


def probe_no_implicit_connectivity() -> None:
    # Field names do not connect nets; explicit NetId bindings do.
    scope = Scope("implicit")
    left = scope.export("left", scope.net("N"))
    right = scope.export("right", scope.net("M"))
    pair = Pair(left, right)
    equal(path_groups(pair), (("$.left",), ("$.right",)), "pair paths")
    check(not same_net(left, right), "distinct local nets connected by field names")
    occurrence_scope = Scope("IMPLICIT_U1")
    occurrence = reify_interface(pair, scope=occurrence_scope)
    check(
        not same_net(occurrence.left, occurrence.right),
        "reification invented connectivity between distinct local nets",
    )
    check(
        not same_endpoint(occurrence.left, occurrence.right),
        "reification invented endpoint identity for distinct ports",
    )

    # Different field names may still explicitly expose one local net.
    same_net_left = scope.export("any_name", scope.net("N"))
    same_net_right = scope.export("other_name", scope.net("N"))
    aliased = Pair(same_net_left, same_net_right)
    aliased_occurrence = reify_interface(aliased, scope=Scope("IMPLICIT_U2"))
    check(
        same_net(aliased_occurrence.left, aliased_occurrence.right),
        "explicit same scoped net was not preserved across field names",
    )
    check(
        not same_endpoint(aliased_occurrence.left, aliased_occurrence.right),
        "distinct entries bound to one net merged endpoint identities",
    )

    # Independent builds with identical field names, paths and net names stay disjoint.
    other_scope = Scope("implicit")
    other_pair = Pair(
        other_scope.export("left", other_scope.net("N")),
        other_scope.export("right", other_scope.net("M")),
    )
    other_occurrence = reify_interface(other_pair, scope=Scope("IMPLICIT_U3"))
    check(
        not same_net(other_occurrence.left, occurrence.left),
        "equal net display names connected independent builds",
    )
    check(
        not same_endpoint(other_occurrence.left, occurrence.left),
        "equal field paths connected independent builds",
    )


# ---------------------------------------------------------------------------
# Repeated references, vectors, tuples, and scalar ports
# ---------------------------------------------------------------------------


def probe_repeated_nested_dataclass() -> None:
    scope = Scope("diamond")
    inner = Inner(scope.export("l", scope.net("L")), scope.export("r", scope.net("R")))
    declaration = RepeatedNested(inner, inner)
    equal(
        path_groups(declaration),
        (
            ("$.left.left", "$.right.left"),
            ("$.left.right", "$.right.right"),
        ),
        "repeated nested dataclass is a diamond, not a cycle",
    )
    occurrence = reify_interface(declaration, scope=Scope("DIAMOND_U1"))
    check(occurrence.left is not occurrence.right, "container identity was required")
    check(
        occurrence.left.left is occurrence.right.left,
        "Port identity inside repeated nested containers was duplicated",
    )
    check(
        occurrence.left.right is occurrence.right.right,
        "second Port identity inside repeated nested containers was duplicated",
    )

    tuple_scope = Scope("repeated-tuple")
    first = tuple_scope.export("t0", tuple_scope.net("T0"))
    second = tuple_scope.export("t1", tuple_scope.net("T1"))
    shared_tuple = (first, second)
    tuple_declaration = RepeatedTuple(shared_tuple, shared_tuple)
    equal(
        path_groups(tuple_declaration),
        (
            ("$.left[0]", "$.right[0]"),
            ("$.left[1]", "$.right[1]"),
        ),
        "repeated tuple object is a diamond",
    )
    tuple_occurrence = reify_interface(
        tuple_declaration, scope=Scope("REPEATED_TUPLE_U1")
    )
    check(
        tuple_occurrence.left is not tuple_occurrence.right,
        "rebuilt tuples must not share container identity",
    )
    check(
        tuple_occurrence.left[0] is tuple_occurrence.right[0],
        "repeated tuple Port alias did not keep one reified handle",
    )


def probe_vectors_and_tuples() -> None:
    for width in (1, 4, 8):
        declaration_scope = Scope(f"vector-{width}")
        ports = tuple(
            declaration_scope.export(
                f"b{index}", declaration_scope.net(f"N{index}")
            )
            for index in range(width)
        )
        vector = PortVector(width, ports)
        occurrence_scope = Scope(f"VECTOR_U{width}")
        occurrence = reify_interface(vector, scope=occurrence_scope)
        check(type(occurrence) is PortVector, "PortVector concrete type changed")
        equal(occurrence.width, width, f"width {width}")
        equal(len(occurrence.ports), width, f"cardinality {width}")
        equal(
            tuple(port.net_id.local_name for port in occurrence.ports),
            tuple(f"N{index}" for index in range(width)),
            f"MSB-first declaration order {width}",
        )
        equal(
            path_groups(occurrence),
            tuple((f"$[{index}]",) for index in range(width)),
            f"vector paths {width}",
        )
        check(
            all(
                port.endpoint_id.scope_token is occurrence_scope.token
                for port in occurrence.ports
            ),
            f"vector endpoints scoped to occurrence {width}",
        )

    bad_widths: tuple[object, ...] = (0, -1, True, 1.0, "4", None)
    for bad_width in bad_widths:
        try:
            PortVector(bad_width, ())
        except ValueError as error:
            check(
                "positive integer" in str(error),
                f"invalid width {bad_width!r}: wrong diagnostic",
            )
        else:
            raise AssertionError(f"invalid width {bad_width!r} was accepted")
    scope = Scope("mismatch")
    port = scope.export("p", scope.net("P"))
    q = scope.export("q", scope.net("Q"))
    try:
        PortVector(2, [port, q])
    except ValueError as error:
        check(
            "Port-vector ports must be a tuple" in str(error),
            "non-tuple PortVector ports diagnostic",
        )
    else:
        raise AssertionError("PortVector accepted a mutable list of ports")
    for width, entries in ((2, (port,)), (1, ()), (0, ())):
        try:
            PortVector(width, entries)
        except ValueError as error:
            expected_fragment = (
                "positive integer" if width < 1 else "cardinality mismatch"
            )
            check(
                expected_fragment in str(error),
                f"invalid vector ({width}, {entries!r}): wrong diagnostic",
            )
        else:
            raise AssertionError(f"invalid vector ({width}, {entries!r}) accepted")

    ordered = (port, q)
    reified = reify_interface(ordered, scope=Scope("TUPLE_U1"))
    equal(
        tuple(item.net_id.local_name for item in reified),
        ("P", "Q"),
        "tuple order",
    )
    equal(path_groups(reified), (("$[0]",), ("$[1]",)), "tuple paths")
    check(type(reified) is tuple, "tuple concrete type changed")
    equal(
        reify_interface((), scope=Scope("EMPTY_TUPLE")),
        (),
        "empty tuple reification",
    )
    equal(enumerate_interface(()), (), "empty tuple enumeration")

    one_tuple = (port,)
    one_reified = reify_interface(one_tuple, scope=Scope("ONE_TUPLE"))
    equal(len(one_reified), 1, "single-element tuple length")
    equal(path_groups(one_reified), (("$[0]",),), "single-element tuple path")

    alias_tuple = (port, port)
    equal(
        path_groups(alias_tuple),
        (("$[0]", "$[1]"),),
        "repeated tuple element appears once with both paths",
    )
    alias_reified = reify_interface(alias_tuple, scope=Scope("ALIAS_TUPLE"))
    check(alias_reified[0] is alias_reified[1], "tuple alias handle not memoized")
    equal(
        path_groups(alias_reified),
        (("$[0]", "$[1]"),),
        "reified tuple alias paths",
    )

    scalar_scope = Scope("scalar-occurrence")
    scalar = reify_interface(port, scope=scalar_scope)
    check(type(scalar) is Port, "scalar Port concrete type changed")
    check(not same_endpoint(port, scalar), "scalar reification reused identity")
    equal(scalar.endpoint_id.address, InterfacePath(), "scalar occurrence path")
    equal(path_groups(scalar), (("$",),), "scalar path rendering")
    equal(
        enumerate_interface(port)[0].paths,
        (InterfacePath(),),
        "scalar declaration enumeration path",
    )


# ---------------------------------------------------------------------------
# Rejections, cycles, and constructor contract
# ---------------------------------------------------------------------------


def make_invalid_values(
    scope: Scope, port: Port
) -> tuple[tuple[str, object, str], ...]:
    def generator() -> Iterator[Port]:
        yield port

    cyclic_list: list[object] = []
    cyclic_list.append(cyclic_list)
    cyclic_dict: dict[str, object] = {}
    cyclic_dict["self"] = cyclic_dict
    mutated_vector_ports = PortVector(2, (port, port))
    object.__setattr__(mutated_vector_ports, "ports", [port, port])
    mutated_vector_width = PortVector(2, (port, port))
    object.__setattr__(mutated_vector_width, "width", 0)

    return (
        ("list", [port], "Unsupported iterable interface container list"),
        ("dict", {"p": port}, "Mappings are not supported interface containers"),
        (
            "mapping proxy",
            MappingProxyType({"p": port}),
            "Mappings are not supported interface containers",
        ),
        ("set", {port}, "Unsupported iterable interface container set"),
        (
            "frozenset",
            frozenset({port}),
            "Unsupported iterable interface container frozenset",
        ),
        ("string", "port", "Text/bytes are not interface containers"),
        ("bytes", b"port", "Text/bytes are not interface containers"),
        (
            "bytearray",
            bytearray(b"port"),
            "Text/bytes are not interface containers",
        ),
        ("range", range(2), "Unsupported iterable interface container range"),
        (
            "generator",
            generator(),
            "Unsupported iterable interface container generator",
        ),
        (
            "arbitrary iterable",
            ArbitraryIterable(),
            "Unsupported iterable interface container ArbitraryIterable",
        ),
        (
            "namedtuple",
            NamedTuplePorts(port, port),
            "Unsupported iterable interface container NamedTuplePorts",
        ),
        (
            "unknown container",
            UnknownContainer(),
            "Unsupported non-Port leaf UnknownContainer",
        ),
        (
            "structural protocol object",
            ManualBits4(),
            "Unsupported non-Port leaf ManualBits4",
        ),
        (
            "dataclass class object",
            Composite,
            "Unsupported non-Port leaf type",
        ),
        ("integer leaf", 3, "Unsupported non-Port leaf int"),
        ("None leaf", None, "Unsupported non-Port leaf NoneType"),
        (
            "mutable dataclass",
            MutablePorts(port),
            "Mutable dataclass MutablePorts",
        ),
        (
            "nested mutable dataclass",
            HoldsMutable(port, MutablePorts(port)),
            "Mutable dataclass MutablePorts at $.nested",
        ),
        (
            "non-Port field",
            BadLeaf(port, 1),
            "Unsupported non-Port leaf int at $.count",
        ),
        (
            "nested mapping field",
            MappingField(port, MappingProxyType({"p": port})),
            "Mappings are not supported interface containers at $.meta",
        ),
        (
            "nested list field",
            ListField(port, [port]),
            "Unsupported iterable interface container list at $.extra",
        ),
        (
            "deep mutable field",
            (port, [port]),
            "Only direct Port tuple entries are supported at $[1]; "
            "nested buses are deferred",
        ),
        (
            "nested tuple",
            ((port,),),
            "Only direct Port tuple entries are supported at $[0]; "
            "nested buses are deferred",
        ),
        (
            "nested vector",
            PortVector(1, (PortVector(1, (port,)),)),
            "Only direct Port vector entries are supported at $[0]; "
            "nested buses are deferred",
        ),
        (
            "nested dataclass in tuple",
            (Inner(port, port),),
            "Only direct Port tuple entries are supported at $[0]; "
            "nested buses are deferred",
        ),
        (
            "nested dataclass in vector",
            PortVector(1, (Inner(port, port),)),
            "Only direct Port vector entries are supported at $[0]; "
            "nested buses are deferred",
        ),
        (
            "non-init field",
            NonInitField(port),
            "Non-init dataclass field metadata",
        ),
        (
            "missing constructor argument",
            MissingConstructorArgument(port, "declared"),
            "required_metadata",
        ),
        (
            "nested missing constructor argument",
            HasMissingConstructor(port, MissingConstructorArgument(port, "declared")),
            "Constructor must accept every field by keyword at $.extra",
        ),
        (
            "missing InitVar",
            MissingInitVar(port, "declared"),
            "required_metadata",
        ),
        (
            "cached non-init field",
            CachedPorts(port),
            "Non-init dataclass field _cache",
        ),
        (
            "cyclic list",
            cyclic_list,
            "Unsupported iterable interface container list at $",
        ),
        (
            "cyclic dict",
            cyclic_dict,
            "Mappings are not supported interface containers at $",
        ),
        (
            "mutated vector ports",
            mutated_vector_ports,
            "Invalid PortVector at $: Port-vector ports must be a tuple",
        ),
        (
            "mutated vector width",
            mutated_vector_width,
            "Invalid vector width at $",
        ),
    )


def probe_rejections_and_constructor_contract() -> None:
    scope = Scope("rejections")
    port = scope.export("p", scope.net("P"))
    consumed: list[str] = []

    def tracked_generator() -> Iterator[Port]:
        consumed.append("consumed")
        yield port

    invalid_values = make_invalid_values(scope, port) + (
        (
            "tracked generator",
            tracked_generator(),
            "Unsupported iterable interface container generator",
        ),
    )
    for label, value, fragment in invalid_values:
        expect_error(
            f"enumerate {label}",
            lambda value=value: enumerate_interface(value),
            fragment,
        )
        expect_error(
            f"reify {label}",
            lambda value=value: reify_interface(value, scope=Scope("REJECT")),
            fragment,
        )
    equal(consumed, [], "arbitrary generators must not be consumed")

    # Roles are validated at construction; only export and endpoint are lawful.
    try:
        Port(port.endpoint_id, port.net_id, "invalid")
    except ValueError as error:
        check(
            "Port role must be export or endpoint" in str(error),
            "invalid Port role diagnostic",
        )
    else:
        raise AssertionError("Port accepted an invalid role")

    # Direct dataclass cycles are detected without unbounded recursion.
    cycle = Cycle(None)
    object.__setattr__(cycle, "child", cycle)
    cycle_message = expect_error(
        "cycle", lambda: enumerate_interface(cycle), "Cyclic interface container"
    )
    equal(
        cycle_message,
        "Cyclic interface container at $.child",
        "finite deterministic cycle diagnostic",
    )
    expect_error(
        "reify cycle",
        lambda: reify_interface(cycle, scope=Scope("CYCLE")),
        "Cyclic interface container at $.child",
    )

    left = Cycle(None)
    right = Cycle(left)
    object.__setattr__(left, "child", right)
    mutual_message = expect_error(
        "mutual cycle",
        lambda: enumerate_interface(left),
        "Cyclic interface container at $.child.child",
    )
    equal(
        mutual_message,
        "Cyclic interface container at $.child.child",
        "mutual cycle diagnostic",
    )

    # Supported constructor shapes: slots/kw_only, inheritance order, custom init.
    p1 = scope.export("p1", scope.net("P1"))
    p2 = scope.export("p2", scope.net("P2"))
    slots_input = SlotsPorts(positive=p1, negative=p2)
    slots_scope = Scope("SLOTS_U1")
    slots_occurrence = reify_interface(slots_input, scope=slots_scope)
    check(type(slots_occurrence) is SlotsPorts, "slots/kw_only concrete type")
    equal(
        path_groups(slots_occurrence),
        (("$.positive",), ("$.negative",)),
        "slots/kw_only field order",
    )
    equal(
        (
            slots_occurrence.positive.net_id.local_name,
            slots_occurrence.negative.net_id.local_name,
        ),
        ("P1", "P2"),
        "slots/kw_only field binding order",
    )
    check(
        slots_occurrence.positive.endpoint_id.scope_token is slots_scope.token,
        "slots occurrence endpoint scope",
    )

    base_input = DerivedPorts(
        a=scope.export("a", scope.net("A")),
        b=scope.export("b", scope.net("B")),
    )
    derived_occurrence = reify_interface(base_input, scope=Scope("DERIVED_U1"))
    check(type(derived_occurrence) is DerivedPorts, "derived dataclass concrete type")
    equal(
        path_groups(derived_occurrence),
        (("$.a",), ("$.b",)),
        "inherited dataclass field order",
    )
    equal(derived_occurrence.a.net_id.local_name, "A", "inherited base field")
    equal(derived_occurrence.b.net_id.local_name, "B", "derived field")

    custom_input = CustomInitPorts(port)
    custom_occurrence = reify_interface(custom_input, scope=Scope("CUSTOM_U1"))
    check(type(custom_occurrence) is CustomInitPorts, "custom init concrete type")
    equal(path_groups(custom_occurrence), (("$.port",),), "custom init path")
    check(
        not same_endpoint(custom_input.port, custom_occurrence.port),
        "custom init reification reused endpoint",
    )

    # The copy-with-controlled-internal-replacement alternative is not chosen:
    # it can preserve non-init state but bypasses __post_init__ validation.
    guarded_scope = Scope("guarded")
    guarded_port = guarded_scope.export("g", guarded_scope.net("G"))
    guarded = GuardedPorts(guarded_port, "ok")
    copied = copy(guarded)
    check(copied is not guarded and copied == guarded, "copy creates equal distinct clone")
    object.__setattr__(copied, "tag", "")
    check(copied.tag == "", "copy strategy can bypass frozen constructor validation")
    try:
        GuardedPorts(guarded_port, "")
    except ValueError as error:
        check("tag must not be empty" in str(error), "constructor validation diagnostic")
    else:
        raise AssertionError("GuardedPorts accepted an invalid tag")

    cached_port = guarded_scope.export("c", guarded_scope.net("C"))
    cached = CachedPorts(cached_port)
    object.__setattr__(cached, "_cache", 7)
    expect_error(
        "cached non-init field",
        lambda: enumerate_interface(cached),
        "Non-init dataclass field _cache",
    )
    copy_scope = Scope("cached-copy")
    replacement = copy_scope.endpoint(
        InterfacePath(("port",)), copy_scope.net("C")
    )
    copied_cached = copy(cached)
    object.__setattr__(copied_cached, "port", replacement)
    equal(copied_cached._cache, 7, "copy strategy preserves non-init state")
    check(copied_cached.port is replacement, "copy strategy replaced the Port field")
    check(
        cached.port is cached_port,
        "copy strategy must not mutate the original frozen instance",
    )


def main() -> None:
    probe_nested_order_and_reification()
    probe_deep_nesting_and_empty_interface()
    probe_scope_reuse_guard()
    probe_aliases_and_semantic_identity()
    probe_no_implicit_connectivity()
    probe_repeated_nested_dataclass()
    probe_vectors_and_tuples()
    probe_rejections_and_constructor_contract()
    print(f"T08 runtime PASS: {checks} assertions")
    print("Composite unique paths:", path_groups(make_declaration()))
    print("Widths checked in declaration order: 1, 4, 8")
    print("Empty tuple and empty frozen interface accepted; empty vector rejected")
    print("Nested buses rejected as deferred; arbitrary iterables never consumed")
    print("Fresh occurrence scopes preserve aliases but share no endpoint/net identity")
    print("Copy-with-object.__setattr__ documented as unsafe alternative to rebuild")


if __name__ == "__main__":
    main()
