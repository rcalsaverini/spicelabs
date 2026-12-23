"""Runtime graph contracts for the circuit DSL (§§3–8, 10, 12 and 15.3).

These tests inspect occurrences through their public, read-only view. The
connectivity oracle uses local junction memberships and export bindings
directly, independently of any production flattening or graph algorithm.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator
from concurrent.futures import Future
from dataclasses import dataclass, replace
from threading import Barrier, Lock, Thread

import pytest
from dimensional import kOhm
from hypothesis import given, settings
from hypothesis import strategies as st

import circuit as c

pytestmark = pytest.mark.requires_local_block

type Address = tuple[str | int, ...]

# The specification leaves the concrete validation exception hierarchy open.
# In particular, an accidental RecursionError is not deliberate cycle detection.
VALIDATION_ERRORS = (ValueError, TypeError, RuntimeError)


@dataclass(frozen=True)
class Pair:
    a: c.Port
    b: c.Port


@dataclass(frozen=True)
class Divider:
    vin: c.Port
    out: c.Port
    gnd: c.Port


@dataclass(frozen=True)
class PassThrough:
    vin: c.Port
    vout: c.Port
    gnd: c.Port


@dataclass(frozen=True)
class OnePort:
    node: c.Port


def resistive_divider(*, reverse_declaration_order: bool = False) -> c.Block[Divider]:
    """Two equal resistance values, four terminal identities, three nets."""
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as builder:
        if reverse_declaration_order:
            bottom = builder.instantiate("R2", spec)
            top = builder.instantiate("R1", spec)
            gnd = builder.net("gnd", bottom.ports.b)
            out = builder.net("out", bottom.ports.a, top.ports.b)
            vin = builder.net("vin", top.ports.a)
        else:
            top = builder.instantiate("R1", spec)
            bottom = builder.instantiate("R2", spec)
            vin = builder.net("vin", top.ports.a)
            out = builder.net("out", top.ports.b, bottom.ports.a)
            gnd = builder.net("gnd", bottom.ports.b)
        return builder.build(
            ports=Divider(builder.expose(vin), builder.expose(out), builder.expose(gnd))
        )


def pass_through() -> c.Block[PassThrough]:
    """Two public endpoints deliberately bind the same local junction."""
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        power = builder.net("power", r.ports.a)
        ground = builder.net("gnd", r.ports.b)
        return builder.build(
            ports=PassThrough(builder.expose(power), builder.expose(power), builder.expose(ground))
        )


def walk(root: c.Reified[object, object]) -> Iterator[c.Reified[object, object]]:
    pending = [root]
    while pending:
        node = pending.pop()
        yield node
        pending.extend(reversed(node.children))


def child_at(node: c.Reified[object, object], name: str) -> c.Reified[object, object]:
    return next(child for child in node.children if child.path[-1] == name)


def net_membership(node: c.Reified[object, object]) -> dict[str, frozenset[Address]]:
    return {
        net.name: frozenset(endpoint.address for endpoint in net.endpoints) for net in node.nets
    }


def assert_well_formed(root: c.Reified[object, object]) -> None:
    """Verify immediate-child ownership and exact coverage at every scope."""
    occurrence_ids = set()
    endpoint_ids = set()
    for node in walk(root):
        assert node.identity not in occurrence_ids
        occurrence_ids.add(node.identity)
        public = dict(node.local_ports)
        assert len(public) == len(node.local_ports)
        for path, endpoint in node.local_ports:
            assert endpoint.address == (*node.path, *path)
            assert endpoint.identity not in endpoint_ids
            endpoint_ids.add(endpoint.identity)

        assert len({child.path[-1] for child in node.children}) == len(node.children)
        assert all(child.path[:-1] == node.path for child in node.children)
        assert len({net.name for net in node.nets}) == len(node.nets)
        assert all(net.endpoints for net in node.nets)

        # Using a Counter is important: a set alone misses repeated assignment.
        expected = Counter(
            endpoint.identity for child in node.children for _, endpoint in child.local_ports
        )
        actual = Counter(endpoint.identity for net in node.nets for endpoint in net.endpoints)
        actual.update(endpoint.identity for endpoint in node.opens)
        assert all(count == 1 for count in expected.values())
        assert actual == expected, f"invalid terminal assignment at {node.path!r}"
        registered_addresses = {
            endpoint.identity: endpoint.address
            for child in node.children
            for _, endpoint in child.local_ports
        }
        for net in node.nets:
            for endpoint in net.endpoints:
                assert endpoint.address == registered_addresses[endpoint.identity]
        for endpoint in node.opens:
            assert endpoint.address == registered_addresses[endpoint.identity]

        if isinstance(node.definition, c.Block):
            bindings = dict(node.port_bindings)
            assert len(bindings) == len(node.port_bindings)
            assert set(bindings) == set(public)
            assert set(bindings.values()) <= {net.name for net in node.nets}


def identity_groups(root: c.Reified[object, object]) -> set[frozenset[object]]:
    """Connected components of explicit junctions, ignoring device conduction."""
    adjacency: dict[object, set[object]] = {}

    def join_group(identities: set[object]) -> None:
        for identity in identities:
            adjacency.setdefault(identity, set()).update(identities - {identity})

    for node in walk(root):
        for _, port in node.local_ports:
            join_group({port.identity})
        public = dict(node.local_ports)
        net_identities = {net.name: {port.identity for port in net.endpoints} for net in node.nets}
        for path, net_name in node.port_bindings:
            net_identities[net_name].add(public[path].identity)
        for identities in net_identities.values():
            join_group(identities)

    groups: set[frozenset[object]] = set()
    unseen = set(adjacency)
    while unseen:
        pending = [unseen.pop()]
        group: set[object] = set()
        while pending:
            current = pending.pop()
            group.add(current)
            neighbors = adjacency[current] - group
            unseen.difference_update(neighbors)
            pending.extend(neighbors)
        groups.add(frozenset(group))
    return groups


def equivalence_groups(root: c.Reified[object, object]) -> set[frozenset[Address]]:
    addresses = {port.identity: port.address for node in walk(root) for _, port in node.local_ports}
    return {frozenset(addresses[identity] for identity in group) for group in identity_groups(root)}


def equivalent(root: c.Reified[object, object], left: c.Port, right: c.Port) -> bool:
    return any({left.identity, right.identity} <= group for group in identity_groups(root))


def topology_snapshot(
    root: c.Reified[object, object],
) -> dict[tuple[str, ...], tuple[object, ...]]:
    """Compare declaration semantics independent of generated identity and order."""
    return {
        node.path: (
            net_membership(node),
            dict(node.port_bindings),
            frozenset(port.address for port in node.opens),
            tuple(path for path, _ in node.local_ports),
        )
        for node in walk(root)
    }


def all_endpoint_identities(root: c.Reified[object, object]) -> set[object]:
    return {endpoint.identity for node in walk(root) for _, endpoint in node.local_ports}


def all_occurrence_identities(root: c.Reified[object, object]) -> set[object]:
    return {node.identity for node in walk(root)}


def assert_rejected(operation: Callable[[], object], *context: str) -> None:
    with pytest.raises(VALIDATION_ERRORS) as error:
        operation()
    assert not isinstance(error.value, RecursionError)
    for fragment in context:
        assert fragment in str(error.value)


def test_same_specification_yields_independent_occurrences() -> None:
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as builder:
        first = builder.instantiate("R1", spec)
        second = builder.instantiate("R2", spec)
        third = builder.instantiate("R3", c.ResistorSpec(10 * kOhm))
        for i, r in enumerate((first, second, third), 1):
            assert r.path == (f"R{i}",)
            assert r.ports.a.address == (*r.path, "a")
            assert r.ports.b.address == (*r.path, "b")
            assert r.definition == spec
            builder.no_connect(r.ports.a)
            builder.no_connect(r.ports.b)
        assert first != second
        assert first.ports.a != second.ports.a
        assert len({r.identity for r in (first, second, third)}) == 3
        assert len({p.identity for r in (first, second, third) for p in r.ports.terminals}) == 6
        block = builder.build(ports=())
    assert_well_formed(block.instantiate("ROOT"))


def test_occurrences_and_interfaces_are_read_only() -> None:
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        for target, member, value in (
            (r, "name", "changed"),
            (r, "definition", c.ResistorSpec(20 * kOhm)),
            (r, "ports", r.ports.b),
            (r.ports, "a", r.ports.b),
            (r.ports.a, "address", ("elsewhere",)),
        ):
            with pytest.raises((AttributeError, TypeError)):
                setattr(target, member, value)
        builder.no_connect(r.ports.a)
        builder.no_connect(r.ports.b)
        block = builder.build(ports=())
    occurrence = block.instantiate("ROOT")
    assert isinstance(occurrence.children, tuple)
    assert isinstance(occurrence.nets, tuple)
    assert isinstance(occurrence.local_ports, tuple)
    assert isinstance(occurrence.port_bindings, tuple)
    assert isinstance(occurrence.opens, tuple)


def test_empty_occurrences_still_have_distinct_identity() -> None:
    with c.BlockBuilder() as builder:
        block = builder.build(ports=())
    first = block.instantiate("EMPTY")
    second = block.instantiate("EMPTY")
    assert first.path == second.path == ("EMPTY",)
    assert first.definition is second.definition
    assert first.identity != second.identity
    assert first != second, "structural occurrence equality erases instance identity"


@pytest.mark.requires_hierarchy
def test_composite_reuse_preserves_names_and_allocates_descendants() -> None:
    block = resistive_divider()
    assert not hasattr(block, "ports")
    with c.BlockBuilder() as builder:
        left = builder.instantiate("LEFT", block)
        right = builder.instantiate("RIGHT", block)
        assert left.definition is right.definition is block
        assert all_occurrence_identities(left).isdisjoint(all_occurrence_identities(right))
        assert all_endpoint_identities(left).isdisjoint(all_endpoint_identities(right))
        for instance in (left, right):
            prefix = instance.path
            assert {node.path for node in walk(instance)} == {
                prefix,
                (*prefix, "R1"),
                (*prefix, "R2"),
            }
            assert net_membership(instance) == {
                "vin": frozenset({(*prefix, "R1", "a")}),
                "out": frozenset({(*prefix, "R1", "b"), (*prefix, "R2", "a")}),
                "gnd": frozenset({(*prefix, "R2", "b")}),
            }
            for port in (instance.ports.vin, instance.ports.out, instance.ports.gnd):
                builder.no_connect(port)
        root = builder.build(ports=()).instantiate("ROOT")
    assert_well_formed(root)


def test_independent_equivalent_builds_have_equal_topology_and_disjoint_identity() -> None:
    first = resistive_divider().instantiate("SAME")
    second = resistive_divider(reverse_declaration_order=True).instantiate("SAME")
    assert topology_snapshot(first) == topology_snapshot(second)
    assert equivalence_groups(first) == equivalence_groups(second)
    assert all_occurrence_identities(first).isdisjoint(all_occurrence_identities(second))
    assert all_endpoint_identities(first).isdisjoint(all_endpoint_identities(second))
    assert_well_formed(first)
    assert_well_formed(second)


def test_duplicate_occurrence_name_rejects_with_context_and_preserves_builder() -> None:
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R1", spec)
        assert_rejected(lambda: builder.instantiate("R1", spec), "R1")
        other = builder.instantiate("R2", spec)
        for p in (*r.ports.terminals, *other.ports.terminals):
            builder.no_connect(p)
        block = builder.build(ports=())
    assert {child.path[-1] for child in block.instantiate("ROOT").children} == {"R1", "R2"}


@pytest.mark.parametrize(
    "bad_kind", ["occurrence", "port", "object", "none", "noncallable_hook", "scalar_result"]
)
def test_invalid_definition_or_hook_result_does_not_register_an_occurrence(
    bad_kind: str,
) -> None:
    spec = c.ResistorSpec(10 * kOhm)

    class NoncallableDefinition:
        instantiate = "not a method"

    class ScalarDefinition:
        def instantiate(self, name: str) -> int:
            return 17

    with c.BlockBuilder() as builder:
        first = builder.instantiate("FIRST", spec)
        bad = {
            "occurrence": first,
            "port": first.ports.a,
            "object": object(),
            "none": None,
            "noncallable_hook": NoncallableDefinition(),
            "scalar_result": ScalarDefinition(),
        }[bad_kind]
        assert_rejected(lambda: builder.instantiate("SECOND", bad))
        # Failed validation must not reserve SECOND or consume FIRST's terminals.
        second = builder.instantiate("SECOND", spec)
        for port in (*first.ports.terminals, *second.ports.terminals):
            builder.no_connect(port)
        block = builder.build(ports=())
    root = block.instantiate("ROOT")
    assert {child.path[-1] for child in root.children} == {"FIRST", "SECOND"}
    assert_well_formed(root)


def test_duplicate_net_name_does_not_consume_the_new_endpoint() -> None:
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        first = builder.net("shared", r.ports.a)
        assert_rejected(lambda: builder.net("shared", r.ports.b), "shared")
        other = builder.net("other", r.ports.b)
        block = builder.build(ports=Pair(builder.expose(first), builder.expose(other)))
    root = block.instantiate("ROOT")
    assert net_membership(root) == {
        "shared": frozenset({("ROOT", "R", "a")}),
        "other": frozenset({("ROOT", "R", "b")}),
    }
    assert_well_formed(root)


def test_occurrence_net_and_interface_namespaces_are_independent() -> None:
    with c.BlockBuilder() as builder:
        r = builder.instantiate("node", c.ResistorSpec(10 * kOhm))
        net = builder.net("node", r.ports.a)
        builder.no_connect(r.ports.b)
        block = builder.build(ports=OnePort(builder.expose(net)))
    root = block.instantiate("ROOT")
    assert root.children[0].path == ("ROOT", "node")
    assert dict(root.port_bindings) == {("node",): "node"}
    assert net_membership(root) == {"node": frozenset({("ROOT", "node", "a")})}
    assert root.ports.node.address == ("ROOT", "node")
    assert_well_formed(root)


@pytest.mark.parametrize("bad_name", ["", None, 23], ids=["empty", "none", "integer"])
def test_invalid_occurrence_or_net_name_rejected(bad_name: object) -> None:
    with c.BlockBuilder() as builder:
        spec = c.ResistorSpec(10 * kOhm)
        assert_rejected(lambda: builder.instantiate(bad_name, spec))
        r = builder.instantiate("R", spec)
        assert_rejected(lambda: builder.net(bad_name, r.ports.a))
        valid = builder.net("valid", r.ports.a)
        builder.no_connect(r.ports.b)
        block = builder.build(ports=OnePort(builder.expose(valid)))
    assert_well_formed(block.instantiate("ROOT"))


def test_repeated_endpoint_rejected_atomically() -> None:
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        assert_rejected(lambda: builder.net("junction", r.ports.a, r.ports.a), "junction")
        net = builder.net("junction", r.ports.a)
        builder.no_connect(r.ports.b)
        block = builder.build(ports=OnePort(builder.expose(net)))
    assert net_membership(block.instantiate("ROOT")) == {
        "junction": frozenset({("ROOT", "R", "a")})
    }


def test_overlapping_net_rejection_is_atomic_even_after_valid_endpoint() -> None:
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        existing = builder.net("existing", r.ports.a)
        # The first argument is still free; the second creates the conflict.
        assert_rejected(lambda: builder.net("new", r.ports.b, r.ports.a), "existing", "new")
        new = builder.net("new", r.ports.b)
        block = builder.build(ports=Pair(builder.expose(existing), builder.expose(new)))
    root = block.instantiate("ROOT")
    assert net_membership(root) == {
        "existing": frozenset({("ROOT", "R", "a")}),
        "new": frozenset({("ROOT", "R", "b")}),
    }
    assert_well_formed(root)


def test_empty_net_is_rejected_but_singleton_is_exportable() -> None:
    with c.BlockBuilder() as builder:
        assert_rejected(lambda: builder.net("single"), "single")
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        single = builder.net("single", r.ports.a)
        builder.no_connect(r.ports.b)
        block = builder.build(ports=OnePort(builder.expose(single)))
    root = block.instantiate("ROOT")
    assert net_membership(root) == {"single": frozenset({("ROOT", "R", "a")})}
    assert dict(root.port_bindings) == {("node",): "single"}
    assert equivalent(root, root.ports.node, root.children[0].ports.a)
    assert not equivalent(root, root.ports.node, root.children[0].ports.b)
    assert_well_formed(root)


@pytest.mark.requires_hierarchy
@pytest.mark.parametrize("source", ["foreign", "abandoned", "detached", "private", "export"])
@pytest.mark.parametrize("action", ["net", "no_connect"])
def test_wiring_rejects_every_nonlocal_or_nonendpoint_role(source: str, action: str) -> None:
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as foreign:
        first = foreign.instantiate("FOREIGN", spec)
        with c.BlockBuilder() as local:
            r = local.instantiate("R", spec)
            composite = local.instantiate("COMPOSITE", resistive_divider())
            if source == "foreign":
                bad = first.ports.a
            elif source == "abandoned":
                # Exercise an actually closed context rather than a foreign active one.
                with c.BlockBuilder() as abandoned:
                    abandoned_r = abandoned.instantiate("ABANDONED", spec)
                    bad = abandoned_r.ports.a
            elif source == "detached":
                # Direct use of definition hooks may itself be forbidden.
                try:
                    detached = spec.instantiate("DETACHED")
                except VALIDATION_ERRORS as error:
                    assert not isinstance(error, RecursionError)
                    detached = None
                bad = detached.ports.a if detached is not None else first.ports.a
            elif source == "private":
                bad = composite.children[0].ports.a
                assert bad.address[:2] == ("COMPOSITE", "R1")
            else:
                net = local.net("created", r.ports.a)
                bad = local.expose(net)

            if action == "net":
                assert_rejected(lambda: local.net("illegal", r.ports.b, bad))
            else:
                assert_rejected(lambda: local.no_connect(bad))
            if source != "export":
                local.no_connect(r.ports.a)
            local.no_connect(r.ports.b)
            for p in (composite.ports.vin, composite.ports.out, composite.ports.gnd):
                local.no_connect(p)
            block = local.build(ports=())
    assert_well_formed(block.instantiate("ROOT"))


@pytest.mark.parametrize("bad_kind", ["spec", "occurrence", "block", "net", "object", "none"])
@pytest.mark.parametrize("action", ["net", "no_connect"])
def test_wiring_rejects_nonendpoint_values_without_consuming_valid_terminal(
    bad_kind: str,
    action: str,
) -> None:
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", spec)
        net = builder.net("already", r.ports.a)
        bad = {
            "spec": spec,
            "occurrence": r,
            "block": resistive_divider(),
            "net": net,
            "object": object(),
            "none": None,
        }[bad_kind]
        if action == "net":
            assert_rejected(lambda: builder.net("illegal", r.ports.b, bad))
        else:
            assert_rejected(lambda: builder.no_connect(bad))
        builder.no_connect(r.ports.b)
        block = builder.build(ports=())
    assert_well_formed(block.instantiate("ROOT"))


@pytest.mark.parametrize(
    "source",
    [
        "foreign_active",
        "abandoned",
        pytest.param("descendant", marks=pytest.mark.requires_hierarchy),
        "endpoint",
        "object",
    ],
)
def test_expose_requires_a_local_declared_net(source: str) -> None:
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as foreign:
        other = foreign.instantiate("R", spec)
        foreign_net = foreign.net("foreign", other.ports.a)
        with c.BlockBuilder() as local:
            r = local.instantiate("R", spec)
            if source == "foreign_active":
                bad = foreign_net
            elif source == "abandoned":
                with c.BlockBuilder() as abandoned:
                    abandoned_r = abandoned.instantiate("R", spec)
                    bad = abandoned.net("abandoned", abandoned_r.ports.a)
            elif source == "descendant":
                descendant = local.instantiate("D", resistive_divider())
                bad = descendant.nets[0]
                for p in (descendant.ports.vin, descendant.ports.out, descendant.ports.gnd):
                    local.no_connect(p)
            elif source == "endpoint":
                bad = r.ports.a
            else:
                bad = object()
            assert_rejected(lambda: local.expose(bad))
            n = local.net("local", r.ports.a)
            local.no_connect(r.ports.b)
            block = local.build(ports=OnePort(local.expose(n)))
    assert_well_formed(block.instantiate("ROOT"))


@pytest.mark.parametrize("first", ["net", "open"])
def test_no_connect_and_net_membership_are_mutually_exclusive(first: str) -> None:
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        if first == "net":
            builder.net("n", r.ports.a)
            assert_rejected(lambda: builder.no_connect(r.ports.a))
        else:
            builder.no_connect(r.ports.a)
            assert_rejected(lambda: builder.net("n", r.ports.b, r.ports.a))
        builder.no_connect(r.ports.b)
        root = builder.build(ports=()).instantiate("ROOT")
    expected_opens = {("ROOT", "R", "b")}
    if first == "open":
        expected_opens.add(("ROOT", "R", "a"))
    assert {p.address for p in root.opens} == expected_opens
    assert_well_formed(root)


def test_repeated_no_connect_cannot_publish_duplicate_open_records() -> None:
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        builder.no_connect(r.ports.a)
        try:
            builder.no_connect(r.ports.a)
        except VALIDATION_ERRORS as error:
            assert not isinstance(error, RecursionError)
        # An implementation may make repeat declaration idempotent or reject it.
        builder.no_connect(r.ports.b)
        root = builder.build(ports=()).instantiate("ROOT")
    assert Counter(p.address for p in root.opens) == {("ROOT", "R", "a"): 1, ("ROOT", "R", "b"): 1}
    assert_well_formed(root)


def test_finalization_rejects_missing_status_for_primitive_terminal() -> None:
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R_missing", c.ResistorSpec(10 * kOhm))
        builder.no_connect(r.ports.a)
        assert_rejected(lambda: builder.build(ports=()), "R_missing")


@pytest.mark.requires_hierarchy
def test_finalization_rejects_missing_status_for_composite_public_terminal() -> None:
    with c.BlockBuilder() as builder:
        node = builder.instantiate("VD_missing", resistive_divider())
        builder.no_connect(node.ports.vin)
        builder.no_connect(node.ports.out)
        assert_rejected(lambda: builder.build(ports=()), "VD_missing")


def test_deliberately_open_child_ports_preserved_and_electrically_isolated() -> None:
    with c.BlockBuilder() as builder:
        first = builder.instantiate("A", c.ResistorSpec(10 * kOhm))
        second = builder.instantiate("B", c.ResistorSpec(10 * kOhm))
        n = builder.net("junction", first.ports.a, second.ports.a)
        builder.no_connect(first.ports.b)
        builder.no_connect(second.ports.b)
        root = builder.build(ports=OnePort(builder.expose(n))).instantiate("ROOT")
    assert equivalence_groups(root) == {
        frozenset({("ROOT", "node"), ("ROOT", "A", "a"), ("ROOT", "B", "a")}),
        frozenset({("ROOT", "A", "b")}),
        frozenset({("ROOT", "B", "b")}),
    }
    assert_well_formed(root)


def test_multiple_public_entries_can_bind_one_net_without_merging_handles() -> None:
    root = pass_through().instantiate("ROOT")
    assert dict(root.port_bindings) == {("vin",): "power", ("vout",): "power", ("gnd",): "gnd"}
    assert root.ports.vin.identity != root.ports.vout.identity
    assert root.ports.vin != root.ports.vout
    assert equivalent(root, root.ports.vin, root.ports.vout)
    assert not equivalent(root, root.ports.vin, root.ports.gnd)
    assert_well_formed(root)


@pytest.mark.requires_hierarchy
def test_child_alias_connects_parent_junctions_without_collapsing_declaration() -> None:
    with c.BlockBuilder() as builder:
        left = builder.instantiate("LEFT", pass_through())
        right = builder.instantiate("RIGHT", pass_through())
        source = builder.instantiate("SOURCE", c.ResistorSpec(10 * kOhm))
        load = builder.instantiate("LOAD", c.ResistorSpec(10 * kOhm))
        upstream = builder.net("upstream", source.ports.a, left.ports.vin)
        builder.net("middle", left.ports.vout, right.ports.vin)
        downstream = builder.net("downstream", right.ports.vout, load.ports.a)
        ret = builder.net("return", source.ports.b, left.ports.gnd, right.ports.gnd, load.ports.b)
        block = builder.build(
            ports=Divider(builder.expose(upstream), builder.expose(downstream), builder.expose(ret))
        )
    root = block.instantiate("ROOT")
    assert net_membership(root) == {
        "upstream": frozenset({("ROOT", "SOURCE", "a"), ("ROOT", "LEFT", "vin")}),
        "middle": frozenset({("ROOT", "LEFT", "vout"), ("ROOT", "RIGHT", "vin")}),
        "downstream": frozenset({("ROOT", "RIGHT", "vout"), ("ROOT", "LOAD", "a")}),
        "return": frozenset(
            {
                ("ROOT", "SOURCE", "b"),
                ("ROOT", "LEFT", "gnd"),
                ("ROOT", "RIGHT", "gnd"),
                ("ROOT", "LOAD", "b"),
            }
        ),
    }
    assert equivalence_groups(root) == {
        frozenset(
            {
                ("ROOT", "vin"),
                ("ROOT", "out"),
                ("ROOT", "SOURCE", "a"),
                ("ROOT", "LOAD", "a"),
                ("ROOT", "LEFT", "vin"),
                ("ROOT", "LEFT", "vout"),
                ("ROOT", "LEFT", "R", "a"),
                ("ROOT", "RIGHT", "vin"),
                ("ROOT", "RIGHT", "vout"),
                ("ROOT", "RIGHT", "R", "a"),
            }
        ),
        frozenset(
            {
                ("ROOT", "gnd"),
                ("ROOT", "SOURCE", "b"),
                ("ROOT", "LOAD", "b"),
                ("ROOT", "LEFT", "gnd"),
                ("ROOT", "LEFT", "R", "b"),
                ("ROOT", "RIGHT", "gnd"),
                ("ROOT", "RIGHT", "R", "b"),
            }
        ),
    }
    assert_well_formed(root)


@pytest.mark.requires_hierarchy
@pytest.mark.parametrize("join_grounds", [False, True], ids=["separate", "explicit"])
def test_same_local_ground_names_never_imply_global_connectivity(join_grounds: bool) -> None:
    definition = resistive_divider()
    with c.BlockBuilder() as builder:
        left = builder.instantiate("LEFT", definition)
        right = builder.instantiate("RIGHT", definition)
        for name, child in (("left", left), ("right", right)):
            builder.net(f"{name}_in", child.ports.vin)
            builder.net(f"{name}_out", child.ports.out)
        if join_grounds:
            builder.net("joined_gnd", left.ports.gnd, right.ports.gnd)
        else:
            builder.net("left_gnd", left.ports.gnd)
            builder.net("right_gnd", right.ports.gnd)
        block = builder.build(ports=())
    root = block.instantiate("ROOT")
    first, second = child_at(root, "LEFT"), child_at(root, "RIGHT")
    assert set(net_membership(first)) == {"vin", "out", "gnd"}
    assert set(net_membership(second)) == {"vin", "out", "gnd"}
    assert equivalent(root, first.ports.gnd, second.ports.gnd) is join_grounds
    assert not equivalent(root, first.ports.vin, second.ports.vin)
    assert not equivalent(root, first.ports.out, second.ports.out)
    assert len(equivalence_groups(root)) == (5 if join_grounds else 6)
    assert_well_formed(root)


@pytest.mark.requires_hierarchy
def test_finite_feedback_is_legal_even_with_nested_composites() -> None:
    with c.BlockBuilder() as builder:
        left = builder.instantiate("LEFT", resistive_divider())
        right = builder.instantiate("RIGHT", resistive_divider())
        builder.net("left_to_right", left.ports.out, right.ports.vin)
        builder.net("right_to_left", right.ports.out, left.ports.vin)
        builder.net("return", right.ports.gnd, left.ports.gnd)
        block = builder.build(ports=())
    root = block.instantiate("ROOT")
    assert net_membership(root) == {
        "left_to_right": frozenset({("ROOT", "LEFT", "out"), ("ROOT", "RIGHT", "vin")}),
        "right_to_left": frozenset({("ROOT", "RIGHT", "out"), ("ROOT", "LEFT", "vin")}),
        "return": frozenset({("ROOT", "LEFT", "gnd"), ("ROOT", "RIGHT", "gnd")}),
    }
    assert len(equivalence_groups(root)) == 3
    assert len(list(walk(root))) == 7
    assert_well_formed(root)


@pytest.mark.requires_hierarchy
@pytest.mark.parametrize("depth", [1, 10, 140])
def test_finite_generated_containment_has_no_fixed_128_level_cutoff(depth: int) -> None:
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        n = builder.net("n", r.ports.a)
        builder.no_connect(r.ports.b)
        definition = builder.build(ports=OnePort(builder.expose(n)))
    for _ in range(depth):
        with c.BlockBuilder() as builder:
            current = builder.instantiate("CHILD", definition)
            n = builder.net("n", current.ports.node)
            definition = builder.build(ports=OnePort(builder.expose(n)))

    root = definition.instantiate("ROOT")
    assert len(list(walk(root))) == depth + 2
    leaf = next(node for node in walk(root) if isinstance(node.definition, c.ResistorSpec))
    assert leaf.path == ("ROOT", *("CHILD",) * depth, "R")
    assert len(equivalence_groups(root)) == 2
    assert_well_formed(root)


@pytest.mark.requires_hierarchy
@pytest.mark.parametrize("kind", ["self", "mutual", "fresh"])
def test_cyclic_or_infinite_definition_expansion_rejected_without_recursion_error(
    kind: str,
) -> None:
    calls = 0

    class Recursive:
        def __init__(self) -> None:
            self.next_definition: Recursive = self

        def instantiate(self, name: str) -> c.BlockInstance[tuple[()]]:
            nonlocal calls
            calls += 1
            assert calls <= 1024, "infinite expansion was not bounded"
            with c.BlockBuilder() as nested:
                next_definition = Recursive() if kind == "fresh" else self.next_definition
                nested.instantiate("NEXT", next_definition)
                block = nested.build(ports=())
            return block.instantiate(name)

    definition = Recursive()
    if kind == "mutual":
        other = Recursive()
        definition.next_definition = other
        other.next_definition = definition
    with c.BlockBuilder() as builder:
        assert_rejected(lambda: builder.instantiate("CYCLE", definition))

    # A failed recursive allocation may not corrupt the following independent build.
    assert_well_formed(resistive_divider().instantiate("AFTER"))


@pytest.mark.requires_hierarchy
def test_external_structural_definition_can_delegate_to_a_valid_block() -> None:
    """A third-party factory may wrap an existing definition with the same interface."""

    @dataclass(frozen=True)
    class ExternalPorts:
        entry: c.Port

    with c.BlockBuilder() as b:
        r = b.instantiate("R", c.ResistorSpec(10 * kOhm))
        n = b.net("in", r.ports.a)
        b.no_connect(r.ports.b)
        block = b.build(ports=ExternalPorts(b.expose(n)))

    @dataclass(frozen=True)
    class ExternalDefinition:
        wrapped: c.Block[ExternalPorts]

        def instantiate(self, name: str) -> c.BlockInstance[ExternalPorts]:
            return self.wrapped.instantiate(name)

    with c.BlockBuilder() as builder:
        instance = builder.instantiate("EXTERNAL", ExternalDefinition(block))
        assert type(instance.ports) is ExternalPorts
        n = builder.net("external", instance.ports.entry)
        parent = builder.build(ports=OnePort(builder.expose(n)))
    root = parent.instantiate("ROOT")
    assert equivalent(root, root.ports.node, root.children[0].children[0].ports.a)
    assert_well_formed(root)


@pytest.mark.parametrize("method", ["instantiate", "net", "no_connect", "expose", "build"])
def test_context_exit_does_not_implicitly_build_and_closed_builder_is_unusable(method: str) -> None:
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", spec)
        net = builder.net("n", r.ports.a)
        # R.b is intentionally unassigned. Context exit must not implicitly finalize.
    actions = {
        "instantiate": lambda: builder.instantiate("OTHER", spec),
        "net": lambda: builder.net("another", r.ports.b),
        "no_connect": lambda: builder.no_connect(r.ports.b),
        "expose": lambda: builder.expose(net),
        "build": lambda: builder.build(ports=()),
    }
    assert_rejected(actions[method])


@pytest.mark.parametrize("operation", ["instantiate", "build"])
def test_builder_requires_active_context_before_construction(operation: str) -> None:
    builder = c.BlockBuilder()
    spec = c.ResistorSpec(10 * kOhm)
    actions = {
        "instantiate": lambda: builder.instantiate("R", spec),
        "build": lambda: builder.build(ports=()),
    }
    assert_rejected(actions[operation])
    # Rejecting premature use must not consume its ordinary construction lifetime.
    with builder:
        r = builder.instantiate("R", spec)
        builder.no_connect(r.ports.a)
        builder.no_connect(r.ports.b)
        block = builder.build(ports=())
    assert_well_formed(block.instantiate("ROOT"))


def test_reentering_an_active_builder_cannot_replace_its_construction_scope() -> None:
    builder = c.BlockBuilder()
    with builder:
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        with pytest.raises(VALIDATION_ERRORS) as error:
            with builder:
                pytest.fail("An active builder accepted re-entry")
        assert not isinstance(error.value, RecursionError)
        builder.no_connect(r.ports.a)
        builder.no_connect(r.ports.b)
        block = builder.build(ports=())
    assert_well_formed(block.instantiate("ROOT"))


def test_successful_build_cannot_be_mutated_by_subsequent_builder_operations() -> None:
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        n = builder.net("n", r.ports.a)
        builder.no_connect(r.ports.b)
        block = builder.build(ports=OnePort(builder.expose(n)))
        snapshot = topology_snapshot(block.instantiate("ROOT"))
        assert_rejected(lambda: builder.instantiate("OTHER", c.ResistorSpec(10 * kOhm)))
        assert_rejected(lambda: builder.net("later", r.ports.b))
        assert_rejected(lambda: builder.no_connect(r.ports.a))
        assert_rejected(lambda: builder.expose(n))
        assert_rejected(lambda: builder.build(ports=()))
    assert topology_snapshot(block.instantiate("ROOT")) == snapshot


def test_exceptional_context_exit_abandons_handles() -> None:
    class IntentionalAbort(Exception):
        pass

    with pytest.raises(IntentionalAbort):
        with c.BlockBuilder() as builder:
            failed = builder.instantiate("ABORTED", c.ResistorSpec(10 * kOhm))
            failed_net = builder.net("aborted", failed.ports.a)
            raise IntentionalAbort

    with c.BlockBuilder() as other:
        valid = other.instantiate("ABORTED", c.ResistorSpec(10 * kOhm))
        assert_rejected(lambda: other.net("aborted", failed.ports.a))
        assert_rejected(lambda: other.expose(failed_net))
        n = other.net("aborted", valid.ports.a)
        other.no_connect(valid.ports.b)
        block = other.build(ports=OnePort(other.expose(n)))
    assert_well_formed(block.instantiate("ROOT"))


def test_failed_finalization_does_not_publish_partial_graph_or_leak_state() -> None:
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        n = builder.net("n", r.ports.a)
        export = builder.expose(n)
        assert_rejected(lambda: builder.build(ports=OnePort(export)))
        # Retry semantics are open: a builder can be poisoned or allow repair,
        # but it must never return an invalid partially finalized definition.
        try:
            builder.no_connect(r.ports.b)
            repaired = builder.build(ports=OnePort(export))
        except VALIDATION_ERRORS as error:
            assert not isinstance(error, RecursionError)
        else:
            assert_well_formed(repaired.instantiate("REPAIRED"))

    with c.BlockBuilder() as independent:
        valid = independent.instantiate("R", c.ResistorSpec(10 * kOhm))
        local = independent.net("n", valid.ports.a)
        assert_rejected(lambda: independent.no_connect(r.ports.b))
        assert_rejected(lambda: independent.expose(n))
        independent.no_connect(valid.ports.b)
        root = independent.build(ports=OnePort(independent.expose(local))).instantiate("ROOT")
    assert_well_formed(root)


@pytest.mark.requires_hierarchy
def test_nested_builder_scopes_are_isolated_and_outer_context_remains_active() -> None:
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as outer:
        first = outer.instantiate("R", spec)
        with c.BlockBuilder() as inner:
            second = inner.instantiate("R", spec)
            assert_rejected(lambda: inner.net("same", first.ports.a))
            junction = inner.net("same", second.ports.a)
            inner.no_connect(second.ports.b)
            child = inner.build(ports=OnePort(inner.expose(junction)))
        assert_rejected(lambda: outer.net("same", second.ports.a))
        occurrence = outer.instantiate("CHILD", child)
        parent_net = outer.net("same", first.ports.a, occurrence.ports.node)
        outer.no_connect(first.ports.b)
        block = outer.build(ports=OnePort(outer.expose(parent_net)))
    root = block.instantiate("ROOT")
    assert equivalent(root, root.ports.node, child_at(root, "R").ports.a)
    assert_well_formed(root)


def test_concurrent_independent_builders_never_share_connectivity_or_identity() -> None:
    """Both builders are active at the same time and use identical local names."""
    spec = c.ResistorSpec(10 * kOhm)
    interleave = Barrier(2, timeout=5)
    handles: dict[int, c.Port] = {}
    lock = Lock()
    results: list[Future[c.BlockInstance[OnePort]]] = [Future(), Future()]

    def construct(index: int) -> None:
        try:
            with c.BlockBuilder() as builder:
                r = builder.instantiate("SAME", spec)
                with lock:
                    handles[index] = r.ports.a
                interleave.wait()
                with lock:
                    foreign = handles[1 - index]
                assert_rejected(lambda: builder.net("n", foreign))
                n = builder.net("n", r.ports.a)
                builder.no_connect(r.ports.b)
                # Neither context exits before both builders have wired locally.
                interleave.wait()
                block = builder.build(ports=OnePort(builder.expose(n)))
            root = block.instantiate("ROOT")
        except BaseException as error:
            interleave.abort()
            results[index].set_exception(error)
        else:
            results[index].set_result(root)

    # Daemon workers plus bounded waits make a broken synchronization
    # implementation fail the test without hanging the complete suite.
    threads = [Thread(target=construct, args=(index,), daemon=True) for index in range(2)]
    for thread in threads:
        thread.start()
    try:
        first, second = [result.result(timeout=10) for result in results]
    finally:
        interleave.abort()
        for thread in threads:
            thread.join(timeout=1)
    assert not any(thread.is_alive() for thread in threads)
    assert topology_snapshot(first) == topology_snapshot(second)
    assert net_membership(first) == {"n": frozenset({("ROOT", "SAME", "a")})}
    assert all_endpoint_identities(first).isdisjoint(all_endpoint_identities(second))
    assert all_occurrence_identities(first).isdisjoint(all_occurrence_identities(second))
    assert_well_formed(first)
    assert_well_formed(second)


def test_dataclass_replace_cannot_forge_a_definition_interface_pair() -> None:
    """Review regression: T07 forwarded its trusted token through replace()."""
    resistor = c.ResistorSpec(10 * kOhm)
    comparator = c.IdealComparatorSpec()

    class ForgedDefinition:
        def instantiate(self, name: str) -> c.Reified[object, object]:
            occurrence = resistor.instantiate(name)
            return replace(occurrence, definition=comparator)

    with c.BlockBuilder() as builder:

        def publish() -> c.Block[tuple[()]]:
            fake = builder.instantiate("FORGED", ForgedDefinition())
            for _, port in fake.local_ports:
                builder.no_connect(port)
            block = builder.build(ports=())
            block.instantiate("ROOT")
            return block

        assert_rejected(publish)
    assert_well_formed(resistive_divider().instantiate("AFTER"))


@pytest.mark.parametrize("attack", ["foreign_field", "invalid_leaf", "missing_local_port"])
def test_definition_hook_cannot_publish_mismatched_ports_and_inspection_records(
    attack: str,
) -> None:
    """A valid nominal interface is insufficient without leaf provenance."""
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as foreign:
        foreign_port = foreign.instantiate("FOREIGN", spec).ports.a

        class ForgedDefinition:
            def instantiate(self, name: str) -> c.Reified[object, object]:
                occurrence = spec.instantiate(name)
                if attack == "foreign_field":
                    ports = c.NonPolarizedPorts(foreign_port, occurrence.ports.b)
                    return replace(occurrence, ports=ports)
                if attack == "invalid_leaf":
                    ports = c.NonPolarizedPorts("not a Port", occurrence.ports.b)
                    return replace(occurrence, ports=ports)
                return replace(occurrence, local_ports=occurrence.local_ports[:1])

        with c.BlockBuilder() as builder:

            def publish() -> c.Block[tuple[()]]:
                fake = builder.instantiate("FORGED", ForgedDefinition())
                # Assigning every advertised inspection endpoint must not hide
                # inconsistencies in the occurrence's actual typed interface.
                for _, port in fake.local_ports:
                    builder.no_connect(port)
                block = builder.build(ports=())
                block.instantiate("ROOT")
                return block

            assert_rejected(publish)
    assert_well_formed(resistive_divider().instantiate("AFTER"))


def test_dataclass_replace_cannot_clone_occurrence_identity_with_new_name() -> None:
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        try:
            clone = replace(r, name="CHANGED")
        except VALIDATION_ERRORS as error:
            assert not isinstance(error, RecursionError)
        else:
            # If reification supports an explicit replacement at all, the result
            # must be reallocated consistently, never a conflicting identity.
            assert clone.identity != r.identity
            assert clone.path == ("CHANGED",)
            assert clone.ports.a.address == ("CHANGED", "a")
            assert clone.ports.a.identity != r.ports.a.identity
        builder.no_connect(r.ports.a)
        builder.no_connect(r.ports.b)
        block = builder.build(ports=())
    assert_well_formed(block.instantiate("ROOT"))


def test_dataclass_replace_cannot_retarget_a_registered_port() -> None:
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        try:
            damaged = replace(r.ports.a, address=r.ports.b.address)
        except VALIDATION_ERRORS as error:
            assert not isinstance(error, RecursionError)
        else:
            assert_rejected(lambda: builder.net("forged", damaged))
        builder.no_connect(r.ports.a)
        builder.no_connect(r.ports.b)
        block = builder.build(ports=())
    assert_well_formed(block.instantiate("ROOT"))


def test_cached_occurrence_from_definition_hook_is_never_registered_twice() -> None:
    spec = c.ResistorSpec(10 * kOhm)

    class CachingDefinition:
        cached: c.Resistor | None = None

        def instantiate(self, name: str) -> c.Resistor:
            if self.cached is None:
                self.cached = spec.instantiate(name)
            return self.cached

    definition = CachingDefinition()
    with c.BlockBuilder() as builder:
        try:
            first = builder.instantiate("FIRST", definition)
        except VALIDATION_ERRORS as error:
            assert not isinstance(error, RecursionError)
        else:
            assert_rejected(lambda: builder.instantiate("SECOND", definition))
            builder.no_connect(first.ports.a)
            builder.no_connect(first.ports.b)
            try:
                block = builder.build(ports=())
                root = block.instantiate("ROOT")
            except VALIDATION_ERRORS as error:
                # Detecting a cached, stale scope at finalization/materialization
                # is also valid; the builder must not publish stale endpoints.
                assert not isinstance(error, RecursionError)
            else:
                assert_well_formed(root)


@pytest.mark.parametrize("change", ["shape", "nominal_value"])
def test_mutating_a_custom_definition_cannot_invalidate_a_finalized_block(change: str) -> None:
    """Review regression: live child definition created a new unassigned port."""

    class MutableDefinition:
        def __init__(self) -> None:
            self.width = 1
            self.resistance = 10 * kOhm

        def instantiate(self, name: str) -> c.BlockInstance[tuple[c.Port, ...]]:
            with c.BlockBuilder() as nested:
                ports = []
                for i in range(self.width):
                    r = nested.instantiate(f"R{i}", c.ResistorSpec(self.resistance))
                    n = nested.net(f"bit{i}", r.ports.a)
                    nested.no_connect(r.ports.b)
                    ports.append(nested.expose(n))
                block = nested.build(ports=tuple(ports))
            return block.instantiate(name)

    mutable = MutableDefinition()
    # A definition may explicitly be rejected if its state cannot be frozen.
    # Once a block is returned it must either preserve the finalized snapshot
    # or explicitly reject materialization of an incompatible changed definition.
    with c.BlockBuilder() as builder:
        try:
            child = builder.instantiate("CHILD", mutable)
            net = builder.net("public", child.ports[0])
            block = builder.build(ports=OnePort(builder.expose(net)))
        except VALIDATION_ERRORS as error:
            assert not isinstance(error, RecursionError)
            return

    original = block.instantiate("ROOT")
    assert_well_formed(original)
    before = topology_snapshot(original)
    if change == "shape":
        mutable.width = 2
    else:
        mutable.resistance = 20 * kOhm
    try:
        rebuilt = block.instantiate("ROOT")
    except VALIDATION_ERRORS as error:
        assert not isinstance(error, RecursionError)
        return
    assert_well_formed(rebuilt)
    assert topology_snapshot(rebuilt) == before
    resistor_nodes = [node for node in walk(rebuilt) if isinstance(node.definition, c.ResistorSpec)]
    assert len(resistor_nodes) == 1
    assert resistor_nodes[0].definition.resistance == 10 * kOhm


@pytest.mark.parametrize("component", ["comparator", "timer"])
def test_abstract_component_is_a_legal_definition_without_backend_model(component: str) -> None:
    spec = {
        "comparator": c.IdealComparatorSpec,
        "timer": c.NE555Spec,
    }[component]()
    with c.BlockBuilder() as builder:
        instance = builder.instantiate("ABSTRACT", spec)
        assert instance.definition == spec
        for _, endpoint in instance.local_ports:
            builder.no_connect(endpoint)
        block = builder.build(ports=())
    root = block.instantiate("ROOT")
    assert root.children[0].definition == spec
    assert len(root.opens) == (5 if component == "comparator" else 8)
    assert_well_formed(root)


@st.composite
def terminal_partitions(draw: st.DrawFn) -> list[int]:
    """Each pair of entries describes one resistor; -1 denotes an open."""
    count = draw(st.integers(min_value=1, max_value=12))
    return draw(
        st.lists(st.integers(min_value=-1, max_value=5), min_size=2 * count, max_size=2 * count)
    )


@settings(derandomize=True, max_examples=40, deadline=None)
@given(partition=terminal_partitions())
def test_generated_disjoint_junctions_preserve_exact_endpoint_partition(
    partition: list[int],
) -> None:
    """Build arbitrary branching with explicit opens in either declaration order."""
    count = len(partition) // 2
    group_names = sorted(set(partition) - {-1})
    expected_nets: dict[str, frozenset[Address]] = {}
    expected_groups: set[frozenset[Address]] = set()
    expected_opens: set[Address] = set()
    addresses = [("ROOT", f"R{i}", name) for i in range(count) for name in ("a", "b")]
    for export_index, group in enumerate(group_names):
        members = frozenset(
            address for address, label in zip(addresses, partition, strict=True) if label == group
        )
        expected_nets[f"N{group}"] = members
        expected_groups.add(members | {("ROOT", export_index)})
    for address, group in zip(addresses, partition, strict=True):
        if group == -1:
            expected_opens.add(address)
            expected_groups.add(frozenset({address}))

    def build(reverse: bool) -> c.Block[tuple[c.Port, ...]]:
        order = list(range(count))
        if reverse:
            order.reverse()
        with c.BlockBuilder() as builder:
            occurrences = {
                i: builder.instantiate(f"R{i}", c.ResistorSpec(10 * kOhm)) for i in order
            }
            endpoints = [
                p for i in range(count) for p in (occurrences[i].ports.a, occurrences[i].ports.b)
            ]
            nets = {}
            for group in reversed(group_names) if reverse else group_names:
                members = [
                    endpoint
                    for endpoint, label in zip(endpoints, partition, strict=True)
                    if label == group
                ]
                if reverse:
                    members.reverse()
                nets[group] = builder.net(f"N{group}", *members)
            for endpoint, label in zip(endpoints, partition, strict=True):
                if label == -1:
                    builder.no_connect(endpoint)
            return builder.build(ports=tuple(builder.expose(nets[group]) for group in group_names))

    first = build(False).instantiate("ROOT")
    second = build(True).instantiate("ROOT")
    for root in (first, second):
        assert_well_formed(root)
        assert net_membership(root) == expected_nets
        assert {p.address for p in root.opens} == expected_opens
        assert equivalence_groups(root) == expected_groups
        assert dict(root.port_bindings) == {
            (index,): f"N{group}" for index, group in enumerate(group_names)
        }
    assert all_endpoint_identities(first).isdisjoint(all_endpoint_identities(second))
    assert all_occurrence_identities(first).isdisjoint(all_occurrence_identities(second))
