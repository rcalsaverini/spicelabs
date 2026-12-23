"""Asserted runtime conformance probe for T07.

Every expected value for the reference circuits and scope rules is specified
independently from the specification text and the electrical topology, not by
snapshotting whatever the prototype happens to emit.  Run with:

    UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
    PYTHONPATH=circuit/src:dimensional/src:docs/experiments/T07-runtime-graph \
    uv run python docs/experiments/T07-runtime-graph/runtime_probe.py
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import FrozenInstanceError, dataclass
from typing import Iterator

import runtime_model as model

# ---------------------------------------------------------------------------
# Probe accounting and small assertion helpers
# ---------------------------------------------------------------------------


class Probe:
    def __init__(self) -> None:
        self.assertions = 0
        self.rejections: list[tuple[str, str, str]] = []
        self.sections: list[tuple[str, int, int]] = []

    def check(self, condition: bool, message: str) -> None:
        self.assertions += 1
        assert condition, message

    def equal(self, actual: object, expected: object, message: str) -> None:
        self.assertions += 1
        assert actual == expected, f"{message}: {actual!r} != {expected!r}"

    @contextmanager
    def section(self, name: str) -> Iterator[None]:
        before_assertions = self.assertions
        before_rejections = len(self.rejections)
        yield
        self.sections.append(
            (
                name,
                self.assertions - before_assertions,
                len(self.rejections) - before_rejections,
            )
        )

    def expect[E: Exception](
        self,
        error_type: type[E],
        action: Callable[[], object],
        *,
        context: str,
        contains: tuple[str, ...] = (),
    ) -> E:
        try:
            action()
        except error_type as error:
            self.assertions += 1
            text = str(error)
            for needle in contains:
                self.check(
                    needle in text,
                    f"{context}: {type(error).__name__} message missing "
                    f"{needle!r}: {text}",
                )
            self.rejections.append((context, type(error).__name__, text))
            return error
        except Exception as error:  # noqa: BLE001 - probe must report wrong type
            raise AssertionError(
                f"{context}: expected {error_type.__name__}, got "
                f"{type(error).__name__}: {error}"
            ) from error
        raise AssertionError(
            f"{context}: expected {error_type.__name__}, but nothing was raised"
        )


PROBE = Probe()
expect = PROBE.expect
check = PROBE.check
equal = PROBE.equal


# ---------------------------------------------------------------------------
# Fixtures local to the probe
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class NodePorts:
    node: model.Port


@dataclass(frozen=True)
class OrderedPairPorts:
    first: model.Port
    second: model.Port


@dataclass
class MutablePorts:
    node: model.Port


class UnsupportedModelError(RuntimeError):
    pass


def require_supported_model(definition: object) -> str:
    """Probe-local stand-in for a consumer's explicit model-support check."""
    if isinstance(definition, model.ResistorSpec):
        return "supported: resistor"
    if isinstance(definition, (model.IdealComparatorSpec, model.Timer555Spec)):
        raise UnsupportedModelError(
            f"unsupported abstract definition {type(definition).__name__}: "
            "no physical or simulation model supplied by this consumer"
        )
    raise UnsupportedModelError(
        f"unsupported definition {type(definition).__name__}"
    )


def endpoint_keys(root: model.OccurrenceNode) -> set[tuple[object, tuple[str | int, ...]]]:
    return {
        port.endpoint_key for node in root.walk() for _path, port in node.local_ports
    }


def endpoint_identities(root: model.OccurrenceNode) -> set[object]:
    return {
        port.identity for node in root.walk() for _path, port in node.local_ports
    }


def occurrence_identities(root: model.OccurrenceNode) -> set[object]:
    return {node.identity for node in root.walk()}


def net_identities(root: model.OccurrenceNode) -> set[object]:
    return {local_net.identity for node in root.walk() for local_net in node.nets}


def leaf_port_renders(root: model.OccurrenceNode) -> set[str]:
    result: set[str] = set()
    for node in root.walk():
        is_leaf = not node.children and not node.nets and not node.port_bindings
        if is_leaf:
            result.update(port.render() for _path, port in node.local_ports)
    return result


def sample_ports(count: int) -> tuple[model.Port, ...]:
    ports: list[model.Port] = []
    index = 0
    while len(ports) < count:
        occurrence = model.ResistorSpec(1.0).instantiate(f"S{index}")
        ports.extend((occurrence.ports.a, occurrence.ports.b))
        index += 1
    return tuple(ports[:count])


# ---------------------------------------------------------------------------
# §15.3 row 1: one ResistorSpec instantiated twice
# ---------------------------------------------------------------------------


def check_primitive_identity() -> None:
    with PROBE.section("§15.3 row 1: instantiate one ResistorSpec twice"):
        spec = model.ResistorSpec(10.0)
        with model.BlockBuilder(label="row1") as builder:
            r1 = builder.instantiate("R1", spec)
            r2 = builder.instantiate("R2", spec)
            equal(builder.state, "active", "builder active before exit")
        equal(builder.state, "closed", "leaving context without build closes it")

        check(r1 is not r2, "repeated instantiations are distinct objects")
        check(
            r1.identity is not r2.identity,
            "repeated instantiations have distinct occurrence identities",
        )
        check(r1.definition is spec, "R1 retains the same definition value")
        check(r2.definition is spec, "R2 retains the same definition value")
        equal(r1.definition, r2.definition, "equal nominal specification")
        equal(r1.definition, model.ResistorSpec(10.0), "nominal value 10 ohm")
        equal(r1.path, ("R1",), "R1 contextual path")
        equal(r2.path, ("R2",), "R2 contextual path")
        equal(r1.ports.a.address, ("R1", "a"), "R1.a address")
        equal(r1.ports.b.address, ("R1", "b"), "R1.b address")
        equal(r2.ports.a.address, ("R2", "a"), "R2.a address")
        equal(r2.ports.b.address, ("R2", "b"), "R2.b address")
        check(r1.ports.a is not r2.ports.a, "R1.a and R2.a are distinct handles")
        check(
            r1.ports.a.identity is not r2.ports.a.identity,
            "R1.a and R2.a have distinct endpoint identities",
        )
        check(
            r1.ports.a.endpoint_key != r2.ports.a.endpoint_key,
            "R1.a and R2.a have distinct scoped keys",
        )
        check(
            r1.ports.b.endpoint_key != r1.ports.a.endpoint_key,
            "terminals of one occurrence are distinct endpoints",
        )

        spec_a = model.ResistorSpec(10.0)
        spec_b = model.ResistorSpec(10.0)
        check(spec_a is not spec_b, "fixture specs are distinct Python values")
        with model.BlockBuilder(label="row1-value-equality") as other:
            x = other.instantiate("X", spec_a)
            y = other.instantiate("Y", spec_b)
        equal(x.definition, y.definition, "equal specs remain equal values")
        check(x.definition is not y.definition, "equal specs need not be identical")
        check(x.identity is not y.identity, "equal specs do not share occurrences")


# ---------------------------------------------------------------------------
# §15.3 row 2: one composite instantiated twice
# ---------------------------------------------------------------------------


def check_composite_identity() -> None:
    with PROBE.section("§15.3 row 2: instantiate same composite twice"):
        top = model.ResistorSpec(10.0)
        bottom = model.ResistorSpec(22.0)
        divider = model.voltage_divider(top, bottom)
        with model.BlockBuilder(label="row2") as builder:
            left = builder.instantiate("LEFT", divider)
            right = builder.instantiate("RIGHT", divider)

        check(left is not right, "LEFT and RIGHT are distinct occurrences")
        check(
            left.identity is not right.identity,
            "LEFT and RIGHT have distinct occurrence identities",
        )
        check(left.definition is divider, "LEFT retains the block definition")
        check(right.definition is divider, "RIGHT retains the block definition")
        equal(left.path, ("LEFT",), "LEFT contextual path")
        equal(right.path, ("RIGHT",), "RIGHT contextual path")
        equal(
            [child.name for child in left.children],
            ["R1", "R2"],
            "LEFT stable local child names",
        )
        equal(
            [child.name for child in right.children],
            ["R1", "R2"],
            "RIGHT stable local child names",
        )
        equal(
            [child.path for child in left.children],
            [("LEFT", "R1"), ("LEFT", "R2")],
            "LEFT descendant paths",
        )
        equal(
            [child.path for child in right.children],
            [("RIGHT", "R1"), ("RIGHT", "R2")],
            "RIGHT descendant paths",
        )
        for left_child, right_child in zip(left.children, right.children, strict=True):
            check(
                left_child.identity is not right_child.identity,
                f"descendant {left_child.name} identities differ across instances",
            )
            check(
                left_child.path != right_child.path,
                f"descendant {left_child.name} paths differ across instances",
            )
        equal(
            [child.definition for child in left.children],
            [top, bottom],
            "LEFT descendants preserve top/bottom definitions",
        )
        equal(
            [child.definition for child in right.children],
            [top, bottom],
            "RIGHT descendants preserve top/bottom definitions",
        )
        for name in ("vin", "out", "gnd"):
            left_net = left.net(name)
            right_net = right.net(name)
            check(
                left_net.identity is not right_net.identity,
                f"local net {name!r} identity differs across instances",
            )
            equal(left_net.scoped_name, f"LEFT.net.{name}", f"LEFT net {name}")
            equal(right_net.scoped_name, f"RIGHT.net.{name}", f"RIGHT net {name}")
        equal(
            [child.path for child in right.children],
            [("RIGHT", "R1"), ("RIGHT", "R2")],
            "RIGHT descendant paths remain deterministic",
        )
        equal(
            [port.address for _path, port in left.local_ports],
            [("LEFT", "vin"), ("LEFT", "out"), ("LEFT", "gnd")],
            "LEFT public endpoint addresses",
        )
        equal(
            [port.address for _path, port in right.local_ports],
            [("RIGHT", "vin"), ("RIGHT", "out"), ("RIGHT", "gnd")],
            "RIGHT public endpoint addresses",
        )
        check(
            left.ports.vin.identity is not right.ports.vin.identity,
            "fresh exposed endpoint identities on repeated instantiation",
        )
        check(
            left.ports.vin.endpoint_key != right.ports.vin.endpoint_key,
            "fresh exposed endpoint keys on repeated instantiation",
        )


# ---------------------------------------------------------------------------
# §15.3 row 3: equivalent blocks constructed independently
# ---------------------------------------------------------------------------


def check_independent_builds() -> None:
    with PROBE.section("§15.3 row 3: construct equivalent blocks independently"):
        spec = model.ResistorSpec(10.0)
        first = model.voltage_divider(spec, spec)
        second = model.voltage_divider(spec, spec)
        check(first is not second, "independent builds are distinct objects")
        equal(first, second, "independent builds are equivalent block values")
        equal(
            first.topology(),
            second.topology(),
            "independent builds share a canonical topology signature",
        )
        equal(hash(first), hash(second), "equivalent blocks hash equally")

        with model.BlockBuilder(label="independent-one") as one:
            occurrence_one = one.instantiate("VD", first)
        with model.BlockBuilder(label="independent-two") as two:
            occurrence_two = two.instantiate("VD", second)

        equal(occurrence_one.path, ("VD",), "first root occurrence path")
        equal(occurrence_two.path, ("VD",), "second root occurrence path")
        equal(
            [child.path for child in occurrence_one.children],
            [("VD", "R1"), ("VD", "R2")],
            "first deterministic descendant addresses",
        )
        equal(
            [child.path for child in occurrence_two.children],
            [("VD", "R1"), ("VD", "R2")],
            "second deterministic descendant addresses",
        )
        equal(
            [port.address for _path, port in occurrence_one.local_ports],
            [port.address for _path, port in occurrence_two.local_ports],
            "same contextual public endpoint addresses",
        )
        equal(
            [local_net.scoped_name for local_net in occurrence_one.nets],
            [local_net.scoped_name for local_net in occurrence_two.nets],
            "same deterministic local net addresses",
        )
        equal(
            occurrence_one.port_bindings,
            occurrence_two.port_bindings,
            "same public bindings",
        )
        check(
            occurrence_one.identity is not occurrence_two.identity,
            "independent builds have distinct root occurrence identities",
        )
        check(
            endpoint_keys(occurrence_one).isdisjoint(endpoint_keys(occurrence_two)),
            "independent builds share no connectable endpoint identity",
        )
        check(
            endpoint_identities(occurrence_one).isdisjoint(
                endpoint_identities(occurrence_two)
            ),
            "independent builds share no endpoint identity token",
        )
        check(
            occurrence_identities(occurrence_one).isdisjoint(
                occurrence_identities(occurrence_two)
            ),
            "independent builds share no occurrence identity",
        )
        check(
            net_identities(occurrence_one).isdisjoint(net_identities(occurrence_two)),
            "independent builds share no local net identity",
        )


# ---------------------------------------------------------------------------
# §15.3 row 4: duplicate occurrence or net names and separate namespaces
# ---------------------------------------------------------------------------


def check_local_namespaces() -> None:
    with PROBE.section("§15.3 row 4: duplicate occurrence/net names; namespaces"):
        spec = model.ResistorSpec(10.0)
        with model.BlockBuilder(label="duplicate-occurrence") as builder:
            first = builder.instantiate("R1", spec)
            expect(
                model.DuplicateOccurrenceNameError,
                lambda: builder.instantiate("R1", spec),
                context="row4 duplicate occurrence",
                contains=("R1", "duplicate-occurrence", "occurrence names"),
            )
            equal(
                builder.state,
                "active",
                "rejected duplicate occurrence leaves builder usable",
            )
            second = builder.instantiate("R2", spec)
            r1_net = builder.net("r1_a", first.ports.a)
            r1_b_net = builder.net("r1_b", first.ports.b)
            r2_a_net = builder.net("r2_a", second.ports.a)
            builder.net("r2_b", second.ports.b)
            block = builder.build(
                ports=model.PassThroughPorts(
                    vin=builder.expose(r1_net),
                    vout=builder.expose(r1_b_net),
                    gnd=builder.expose(r2_a_net),
                )
            )
        check(block.topology() is not None, "builder built after duplicate rejection")

        with model.BlockBuilder(label="duplicate-net") as builder:
            resistor = builder.instantiate("R1", spec)
            shared = builder.net("shared", resistor.ports.a)
            expect(
                model.DuplicateNetNameError,
                lambda: builder.net("shared", resistor.ports.b),
                context="row4 duplicate net",
                contains=("shared", "duplicate-net", "net names"),
            )
            equal(
                builder.state,
                "active",
                "rejected duplicate net leaves builder usable",
            )
            second_net = builder.net("other", resistor.ports.b)
            block = builder.build(
                ports=model.NonPolarizedPorts(
                    a=builder.expose(shared),
                    b=builder.expose(second_net),
                )
            )
        check(block.topology() is not None, "builder built after duplicate net rejection")

        # Occurrence, net and interface-member namespaces are independent.
        with model.BlockBuilder(label="namespaces") as builder:
            occurrence = builder.instantiate("node", spec)
            local_net = builder.net("node", occurrence.ports.a)
            builder.no_connect(occurrence.ports.b)
            block = builder.build(
                ports=NodePorts(node=builder.expose(local_net))
            )
        with model.BlockBuilder(label="namespaces-root") as root:
            occurrence = root.instantiate("N", block)
        equal(
            [child.name for child in occurrence.children],
            ["node"],
            "occurrence named 'node' coexists with net and interface field 'node'",
        )
        equal(
            [local_net.name for local_net in occurrence.nets],
            ["node"],
            "local net named 'node' preserved in its own namespace",
        )
        equal(
            [path for path, _port in occurrence.local_ports],
            [("node",)],
            "interface member named 'node' preserved in its own namespace",
        )
        equal(
            occurrence.endpoint_for(("node",)).address,
            ("N", "node"),
            "interface member address distinct from public occurrence path",
        )


# ---------------------------------------------------------------------------
# §15.3 rows 5 and 6: repeated and cross-net endpoints
# ---------------------------------------------------------------------------


def check_endpoint_membership() -> None:
    with PROBE.section("§15.3 rows 5-6: repeated endpoint / endpoint on two nets"):
        spec = model.ResistorSpec(10.0)
        with model.BlockBuilder(label="membership") as builder:
            r1 = builder.instantiate("R1", spec)
            r2 = builder.instantiate("R2", spec)
            expect(
                model.RepeatedEndpointError,
                lambda: builder.net("dup", r1.ports.a, r1.ports.a),
                context="row5 repeated endpoint",
                contains=("R1.a", "dup", "membership", "more than once"),
            )
            equal(builder.state, "active", "repeated endpoint rejection is recoverable")
            n1 = builder.net("n1", r1.ports.a)
            expect(
                model.EndpointAlreadyOnNetError,
                lambda: builder.net("n2", r1.ports.a, r2.ports.a),
                context="row6 endpoint on two nets",
                contains=("R1.a", "n1", "n2", "membership"),
            )
            # Neither failed declaration reserved a net name or consumed R2.a.
            n2 = builder.net("n2", r2.ports.a)
            n3 = builder.net("n3", r1.ports.b)
            n4 = builder.net("dup", r2.ports.b)
            block = builder.build(
                ports=model.PassThroughPorts(
                    vin=builder.expose(n1),
                    vout=builder.expose(n2),
                    gnd=builder.expose(n3),
                )
            )
        with model.BlockBuilder(label="membership-root") as root:
            occurrence = root.instantiate("M", block)
        expected_nets = {
            "n1": {"M.R1.a"},
            "n2": {"M.R2.a"},
            "n3": {"M.R1.b"},
            "dup": {"M.R2.b"},
        }
        equal(
            {
                local_net.name: {port.render() for port in local_net.endpoints}
                for local_net in occurrence.nets
            },
            expected_nets,
            "failed declarations did not corrupt local net membership",
        )
        equal(occurrence.opens, (), "no unintended opens")


# ---------------------------------------------------------------------------
# §15.3 rows 7, 8, 25: foreign, descendant and export-role endpoints
# ---------------------------------------------------------------------------


def check_scope_and_role_errors() -> None:
    with PROBE.section("§15.3 rows 7-8, 25: foreign / descendant / export endpoints"):
        spec = model.ResistorSpec(10.0)
        with model.BlockBuilder(label="foreign-source") as other:
            foreign_r = other.instantiate("FR", spec)
            foreign_divider = other.instantiate(
                "FD", model.voltage_divider(spec, spec)
            )
            foreign_net = other.net("fn", foreign_r.ports.a)
            foreign_export = other.expose(foreign_net)
        detached = model.ResistorSpec(10.0).instantiate("DET")
        detached_divider = model.voltage_divider(spec, spec).instantiate("DETD")

        with model.BlockBuilder(label="scope") as builder:
            resistor = builder.instantiate("R1", spec)
            child = builder.instantiate("LEFT", model.voltage_divider(spec, spec))
            private_r1 = child.children[0]
            equal(
                private_r1.path,
                ("LEFT", "R1"),
                "private child occurrence is inspectable",
            )
            equal(
                private_r1.ports.a.address,
                ("LEFT", "R1", "a"),
                "private child endpoint address is inspectable",
            )
            equal(
                private_r1.definition,
                spec,
                "private child definition is inspectable",
            )
            equal(
                [port.render() for port in child.nets[0].endpoints],
                ["LEFT.R1.a"],
                "child internal net membership is inspectable",
            )
            equal(
                child.port_bindings,
                (
                    (("vin",), "vin"),
                    (("out",), "out"),
                    (("gnd",), "gnd"),
                ),
                "child public bindings are inspectable",
            )

            expect(
                model.ForeignEndpointError,
                lambda: builder.net("foreign_builder", foreign_r.ports.a),
                context="row7 endpoint from another builder",
                contains=("FR.a", "scope", "does not belong"),
            )
            expect(
                model.ForeignEndpointError,
                lambda: builder.net("detached_endpoint", detached.ports.a),
                context="row7 detached definition-hook endpoint",
                contains=("DET.a", "scope", "does not belong"),
            )
            expect(
                model.ForeignEndpointError,
                lambda: builder.net("detached_composite", detached_divider.ports.vin),
                context="row7 detached composite endpoint",
                contains=("DETD.vin", "scope"),
            )
            expect(
                model.DescendantEndpointError,
                lambda: builder.net("private_child", private_r1.ports.a),
                context="row25 inspected private descendant endpoint",
                contains=("LEFT.R1.a", "scope", "private descendant"),
            )
            expect(
                model.DescendantEndpointError,
                lambda: builder.no_connect(private_r1.ports.b),
                context="row25 private descendant no-connect",
                contains=("LEFT.R1.b", "scope", "private descendant"),
            )

            local_net = builder.net("local_net", resistor.ports.a)
            export_handle = builder.expose(local_net)
            expect(
                model.ExportHandleError,
                lambda: builder.net("export_as_endpoint", export_handle),
                context="row8 export handle as local endpoint",
                contains=("export", "scope", "not a local child endpoint"),
            )
            expect(
                model.ExportHandleError,
                lambda: builder.no_connect(export_handle),
                context="row8 export handle in no_connect",
                contains=("export", "scope"),
            )
            expect(
                model.InvalidEndpointError,
                lambda: builder.net("net_object", local_net),
                context="row7 Net object as endpoint",
                contains=("Net", "scope"),
            )
            expect(
                model.InvalidEndpointError,
                lambda: builder.net("block_object", model.voltage_divider(spec, spec)),
                context="row7 Block as endpoint",
                contains=("Block", "scope"),
            )
            expect(
                model.InvalidEndpointError,
                lambda: builder.net("spec_object", spec),
                context="row7 specification as endpoint",
                contains=("ResistorSpec", "scope"),
            )
            expect(
                model.InvalidExportError,
                lambda: builder.expose(resistor.ports.a),
                context="expose occurrence endpoint",
                contains=("Port", "scope", "local Net"),
            )
            expect(
                model.ForeignNetError,
                lambda: builder.expose(foreign_net),
                context="expose foreign net",
                contains=("fn", "scope"),
            )
            expect(
                model.DescendantNetError,
                lambda: builder.expose(child.nets[0]),
                context="expose private descendant net",
                contains=("LEFT.net.vin", "scope"),
            )

            # Rejections leave the active builder intact; finish it normally.
            builder.no_connect(resistor.ports.b)
            child_vin = builder.net("child_vin", child.ports.vin)
            child_out = builder.net("child_out", child.ports.out)
            child_gnd = builder.net("child_gnd", child.ports.gnd)
            block = builder.build(
                ports=model.PassThroughPorts(
                    vin=export_handle,
                    vout=builder.expose(child_vin),
                    gnd=builder.expose(child_out),
                )
            )
        with model.BlockBuilder(label="scope-root") as root:
            occurrence = root.instantiate("S", block)
        equal(
            [local_net.name for local_net in occurrence.nets],
            ["local_net", "child_vin", "child_out", "child_gnd"],
            "scope-error builder finalized with all terminals assigned",
        )
        with model.BlockBuilder(label="foreign-export-interface") as foreign_builder:
            resistor = foreign_builder.instantiate("R1", spec)
            node = foreign_builder.net("n", resistor.ports.a)
            foreign_builder.no_connect(resistor.ports.b)
            expect(
                model.InvalidExportError,
                lambda: foreign_builder.build(
                    ports=model.SingletonPorts(only=foreign_export)
                ),
                context="export handle from another builder in interface",
                contains=("another builder scope", "foreign-export-interface"),
            )
            equal(
                foreign_builder.state,
                "failed",
                "foreign export interface binding poisons builder",
            )


# ---------------------------------------------------------------------------
# §15.3 row 9 and row 13: empty and singleton nets
# ---------------------------------------------------------------------------


def check_empty_and_singleton_nets() -> None:
    with PROBE.section("§15.3 rows 9, 13: empty net rejected; singleton accepted/exposed"):
        spec = model.ResistorSpec(10.0)
        with model.BlockBuilder(label="singleton") as builder:
            resistor = builder.instantiate("R1", spec)
            expect(
                model.EmptyNetError,
                lambda: builder.net("empty"),
                context="row9 empty net",
                contains=("empty", "singleton", "at least one", "v0.1"),
            )
            equal(builder.state, "active", "empty net rejection leaves builder usable")
            only = builder.net("only", resistor.ports.a)
            builder.no_connect(resistor.ports.b)
            block = builder.build(
                ports=model.SingletonPorts(only=builder.expose(only))
            )
        with model.BlockBuilder(label="singleton-root") as root:
            occurrence = root.instantiate("S", block)
        equal([local_net.name for local_net in occurrence.nets], ["only"], "one net")
        equal(
            [port.render() for port in occurrence.nets[0].endpoints],
            ["S.R1.a"],
            "singleton net contains exactly one endpoint",
        )
        equal(
            [path for path, _port in occurrence.local_ports],
            [("only",)],
            "public interface exposes the singleton net",
        )
        equal(occurrence.port_bindings, ((("only",), "only"),), "singleton binding")
        equal(
            [port.render() for port in occurrence.opens],
            ["S.R1.b"],
            "intentionally open terminal preserved",
        )
        groups = model.flatten_connectivity(occurrence)
        equal(len(groups), 2, "singleton wired endpoint and open endpoint groups")
        check(
            model.effective_net_of(groups, occurrence.ports.only).contains(
                occurrence.child("R1").ports.a
            ),
            "exposed singleton remains its own effective net",
        )
        check(
            not model.effective_net_of(groups, occurrence.ports.only).contains(
                occurrence.child("R1").ports.b
            ),
            "open terminal is not merged into the exposed singleton",
        )


# ---------------------------------------------------------------------------
# §15.3 rows 10, 11, 12: no-connect conflicts, unfinished vs open terminals
# ---------------------------------------------------------------------------


def check_no_connect_and_finalization() -> None:
    with PROBE.section("§15.3 rows 10, 12: no-connect conflict and intentional open"):
        spec = model.ResistorSpec(10.0)
        with model.BlockBuilder(label="no-connect-wired-first") as builder:
            resistor = builder.instantiate("R1", spec)
            wired = builder.net("n", resistor.ports.a)
            expect(
                model.NoConnectConflictError,
                lambda: builder.no_connect(resistor.ports.a),
                context="row10 wired then no_connect",
                contains=("R1.a", "n", "no-connect", "no-connect-wired-first"),
            )
            builder.no_connect(resistor.ports.b)
            block = builder.build(
                ports=model.SingletonPorts(only=builder.expose(wired))
            )
        with model.BlockBuilder(label="row10-root") as root:
            occurrence = root.instantiate("X", block)
        equal(
            [port.render() for port in occurrence.opens],
            ["X.R1.b"],
            "row10 builder recovered and finalized intentional open",
        )

        with model.BlockBuilder(label="no-connect-first") as builder:
            resistor = builder.instantiate("R1", spec)
            builder.no_connect(resistor.ports.a)
            expect(
                model.NoConnectConflictError,
                lambda: builder.net("n", resistor.ports.a),
                context="row10 no_connect then wire",
                contains=("R1.a", "no-connect", "n", "no-connect-first"),
            )
            expect(
                model.DuplicateNoConnectError,
                lambda: builder.no_connect(resistor.ports.a),
                context="duplicate no-connect",
                contains=("R1.a", "already marked no-connect"),
            )
            wired = builder.net("n2", resistor.ports.b)
            block = builder.build(
                ports=model.SingletonPorts(only=builder.expose(wired))
            )
        with model.BlockBuilder(label="row10-root2") as root:
            occurrence = root.instantiate("Y", block)
        equal(
            [port.render() for port in occurrence.opens],
            ["Y.R1.a"],
            "row12 intentionally open endpoint accepted on finalization",
        )
        groups = model.flatten_connectivity(occurrence)
        check(
            model.effective_net_of(groups, occurrence.child("R1").ports.a).contains(
                occurrence.child("R1").ports.a
            ),
            "open endpoint still has singleton effective net",
        )
        check(
            not model.effective_net_of(groups, occurrence.child("R1").ports.a).contains(
                occurrence.child("R1").ports.b
            ),
            "open endpoint is not connected to wired endpoint",
        )

    with PROBE.section("§15.3 row 11: finalize with unassigned terminal rejected"):
        spec = model.ResistorSpec(10.0)
        with model.BlockBuilder(label="unassigned-primitive") as builder:
            resistor = builder.instantiate("R1", spec)
            wired = builder.net("n", resistor.ports.a)
            expect(
                model.UnassignedTerminalError,
                lambda: builder.build(
                    ports=model.SingletonPorts(only=builder.expose(wired))
                ),
                context="row11 primitive unassigned",
                contains=("unassigned", "R1.b", "unassigned-primitive"),
            )
            equal(builder.state, "failed", "failed finalization poisons builder")
            expect(
                model.BuilderStateError,
                lambda: builder.instantiate("R2", spec),
                context="operations after failed build",
                contains=("not active", "failed"),
            )
            expect(
                model.BuilderStateError,
                lambda: builder.build(ports=model.SingletonPorts(only=wired)),
                context="rebuild after failed build",
                contains=("not active", "failed"),
            )

        with model.BlockBuilder(label="unassigned-composite") as builder:
            child = builder.instantiate(
                "D", model.voltage_divider(spec, spec)
            )
            wired = builder.net("n", child.ports.vin)
            expect(
                model.UnassignedTerminalError,
                lambda: builder.build(
                    ports=model.SingletonPorts(only=builder.expose(wired))
                ),
                context="row11 composite unassigned",
                contains=("D.out", "D.gnd", "unassigned-composite"),
            )
            equal(builder.state, "failed", "composite failed finalization state")

        # A failed builder does not leak into a later independent builder.
        with model.BlockBuilder(label="after-failure") as clean:
            resistor = clean.instantiate("R1", spec)
            wire = clean.net("n", resistor.ports.a)
            clean.no_connect(resistor.ports.b)
            block = clean.build(
                ports=model.SingletonPorts(only=clean.expose(wire))
            )
        check(block.topology() is not None, "independent builder unaffected")


# ---------------------------------------------------------------------------
# §15.3 rows 13-15: aliases, singleton exposure, child alias collapse
# ---------------------------------------------------------------------------


def check_public_aliases() -> None:
    with PROBE.section("§15.3 rows 13-14: public aliases and exposed singleton"):
        block = model.pass_through_resistor()
        with model.BlockBuilder(label="aliases-root") as root:
            occurrence = root.instantiate("P", block)
        equal(
            [child.name for child in occurrence.children],
            ["R1"],
            "pass-through has one internal occurrence",
        )
        equal(
            [local_net.name for local_net in occurrence.nets],
            ["power", "gnd"],
            "pass-through has exactly two local nets",
        )
        power = occurrence.net("power")
        ground = occurrence.net("gnd")
        equal(
            [port.render() for port in power.endpoints],
            ["P.R1.a"],
            "power is a singleton local net",
        )
        equal(
            [port.render() for port in ground.endpoints],
            ["P.R1.b"],
            "gnd is a singleton local net",
        )
        equal(
            occurrence.port_bindings,
            ((("vin",), "power"), (("vout",), "power"), (("gnd",), "gnd")),
            "both vin and vout bindings preserved to the same local net",
        )
        equal(
            [path for path, _port in occurrence.local_ports],
            [("vin",), ("vout",), ("gnd",)],
            "interface entry order preserved",
        )
        check(
            occurrence.ports.vin is not occurrence.ports.vout,
            "distinct public entries have distinct endpoint handles",
        )
        check(
            occurrence.ports.vin.identity is not occurrence.ports.vout.identity,
            "distinct public entries have distinct endpoint identities",
        )
        equal(
            occurrence.ports.vin.address,
            ("P", "vin"),
            "vin contextual address",
        )
        equal(
            occurrence.ports.vout.address,
            ("P", "vout"),
            "vout contextual address",
        )
        groups = model.flatten_connectivity(occurrence)
        check(
            model.same_effective_net(
                groups, occurrence.ports.vin, occurrence.ports.vout
            ),
            "two public entries bound to one net are electrically equivalent",
        )
        check(
            model.effective_net_of(groups, occurrence.ports.vin).contains(
                occurrence.child("R1").ports.a
            ),
            "vin alias reaches the internal endpoint",
        )
        check(
            not model.same_effective_net(
                groups, occurrence.ports.vin, occurrence.ports.gnd
            ),
            "aliases do not collapse distinct local nets",
        )
        equal(len(groups), 2, "two effective nets for pass-through")
        # Building and instantiating the alias block twice gives fresh endpoints.
        with model.BlockBuilder(label="aliases-root-2") as root2:
            occurrence2 = root2.instantiate("P", block)
        check(
            occurrence.ports.vin.identity is not occurrence2.ports.vin.identity,
            "alias handles are fresh on each instantiation",
        )


def check_child_alias_resolution() -> None:
    with PROBE.section("§15.3 row 15: child aliases join parent local groups"):
        with model.BlockBuilder(label="aliased-parent") as builder:
            decoupler = builder.instantiate(
                "D", model.pass_through_resistor()
            )
            source = builder.instantiate("SRC", model.ResistorSpec(1.0))
            load = builder.instantiate("LOAD", model.ResistorSpec(1.0))
            supply = builder.net(
                "supply_side", source.ports.a, decoupler.ports.vin
            )
            load_side = builder.net(
                "load_side", decoupler.ports.vout, load.ports.a
            )
            return_side = builder.net(
                "return_side",
                source.ports.b,
                decoupler.ports.gnd,
                load.ports.b,
            )
            parent = builder.build(
                ports=model.DividerPorts(
                    vin=builder.expose(supply),
                    out=builder.expose(load_side),
                    gnd=builder.expose(return_side),
                )
            )
        with model.BlockBuilder(label="aliased-parent-root") as root:
            occurrence = root.instantiate("P", parent)
        equal(
            [local_net.name for local_net in occurrence.nets],
            ["supply_side", "load_side", "return_side"],
            "parent retains its distinct local nets",
        )
        equal(
            {
                local_net.name: {port.render() for port in local_net.endpoints}
                for local_net in occurrence.nets
            },
            {
                "supply_side": {"P.SRC.a", "P.D.vin"},
                "load_side": {"P.D.vout", "P.LOAD.a"},
                "return_side": {"P.SRC.b", "P.D.gnd", "P.LOAD.b"},
            },
            "raw parent local groups remain separate in the declaration",
        )
        groups = model.flatten_connectivity(occurrence)
        equal(len(groups), 2, "consumer flattening resolves the child alias")
        check(
            model.same_effective_net(
                groups, occurrence.ports.vin, occurrence.ports.out
            ),
            "parent groups on both sides of the child alias are equivalent",
        )
        check(
            model.same_effective_net(
                groups,
                occurrence.child("D").ports.vin,
                occurrence.child("D").ports.vout,
            ),
            "child alias joins through its local net",
        )
        check(
            not model.same_effective_net(
                groups, occurrence.ports.vin, occurrence.ports.gnd
            ),
            "alias does not join the return side",
        )
        leaf_groups = {
            frozenset(
                port.render()
                for port in group.endpoints
                if port.render() in leaf_port_renders(occurrence)
            )
            for group in groups
        }
        equal(
            leaf_groups,
            {
                frozenset({"P.SRC.a", "P.D.R1.a", "P.LOAD.a"}),
                frozenset({"P.SRC.b", "P.D.R1.b", "P.LOAD.b"}),
            },
            "independently expected flattened terminal groups",
        )


# ---------------------------------------------------------------------------
# §15.3 rows 16-17: child namespace isolation and no implicit ground
# ---------------------------------------------------------------------------


def _build_two_divider_parent(wire_grounds: bool) -> model.Block[model.DividerPorts]:
    top = model.ResistorSpec(10.0)
    bottom = model.ResistorSpec(22.0)
    divider = model.voltage_divider(top, bottom)
    with model.BlockBuilder(label="two-dividers") as builder:
        left = builder.instantiate("A", divider)
        right = builder.instantiate("B", divider)
        left_vin = builder.net("a_vin", left.ports.vin)
        left_out = builder.net("a_out", left.ports.out)
        right_vin = builder.net("b_vin", right.ports.vin)
        right_out = builder.net("b_out", right.ports.out)
        if wire_grounds:
            return_net = builder.net(
                "common_return", left.ports.gnd, right.ports.gnd
            )
            return builder.build(
                ports=model.DividerPorts(
                    vin=builder.expose(left_vin),
                    out=builder.expose(right_out),
                    gnd=builder.expose(return_net),
                )
            )
        left_gnd = builder.net("a_gnd", left.ports.gnd)
        right_gnd = builder.net("b_gnd", right.ports.gnd)
        return builder.build(
            ports=model.DividerPorts(
                vin=builder.expose(left_vin),
                out=builder.expose(right_out),
                gnd=builder.expose(left_gnd),
            )
        )


def check_child_namespaces_and_ground() -> None:
    with PROBE.section("§15.3 row 16: same local names in separate children"):
        parent = _build_two_divider_parent(wire_grounds=False)
        with model.BlockBuilder(label="two-dividers-root") as root:
            occurrence = root.instantiate("P", parent)
        left, right = occurrence.child("A"), occurrence.child("B")
        equal(
            [local_net.name for local_net in left.nets],
            ["vin", "out", "gnd"],
            "A internal net names",
        )
        equal(
            [local_net.name for local_net in right.nets],
            ["vin", "out", "gnd"],
            "B internal net names",
        )
        equal(left.child("R1").path, ("P", "A", "R1"), "A.R1 path")
        equal(right.child("R1").path, ("P", "B", "R1"), "B.R1 path")
        check(
            left.child("R1").identity is not right.child("R1").identity,
            "same local name in separate child blocks does not share identity",
        )
        equal(
            left.child("R1").definition,
            right.child("R1").definition,
            "same local name retains equal nominal spec only",
        )
        equal(
            occurrence.port_bindings,
            ((("vin",), "a_vin"), (("out",), "b_out"), (("gnd",), "a_gnd")),
            "parent interface bindings preserved",
        )
        groups = model.flatten_connectivity(occurrence)
        equal(len(groups), 6, "six separate effective nets across two children")
        for group in groups:
            rendered = {port.render() for port in group.endpoints}
            has_a = any(address.startswith("P.A.") for address in rendered)
            has_b = any(address.startswith("P.B.") for address in rendered)
            check(
                not (has_a and has_b),
                f"no implicit connectivity between A and B: {rendered}",
            )
        check(
            not model.same_effective_net(
                groups, left.ports.gnd, right.ports.gnd
            ),
            "same-name gnd ports in separate children stay separate",
        )

    with PROBE.section("§15.3 row 17: same-name grounds not implicitly wired"):
        parent = _build_two_divider_parent(wire_grounds=False)
        with model.BlockBuilder(label="grounds-root") as root:
            occurrence = root.instantiate("P", parent)
        left, right = occurrence.child("A"), occurrence.child("B")
        groups = model.flatten_connectivity(occurrence)
        check(
            not model.same_effective_net(
                groups, left.ports.gnd, right.ports.gnd
            ),
            "unwired gnd ports are not electrically connected",
        )
        check(
            not any(
                {port.render() for port in group.endpoints}
                >= {"P.A.gnd", "P.B.gnd"}
                for group in groups
            ),
            "no effective net joins the two unwired gnd ports",
        )
        equal(
            [local_net.name for local_net in left.nets],
            ["vin", "out", "gnd"],
            "child gnd local name has no global meaning",
        )

        wired_parent = _build_two_divider_parent(wire_grounds=True)
        with model.BlockBuilder(label="grounds-wired-root") as root:
            wired = root.instantiate("P", wired_parent)
        wired_groups = model.flatten_connectivity(wired)
        check(
            model.same_effective_net(
                wired_groups,
                wired.child("A").ports.gnd,
                wired.child("B").ports.gnd,
            ),
            "explicit parent wiring joins the two gnd ports",
        )
        equal(
            [local_net.name for local_net in wired.nets],
            ["a_vin", "a_out", "b_vin", "b_out", "common_return"],
            "explicit common_return net appears only when wired",
        )


# ---------------------------------------------------------------------------
# §15.3 rows 18-19: finite feedback vs cyclic structural containment
# ---------------------------------------------------------------------------


def check_finite_feedback() -> None:
    with PROBE.section("§15.3 row 18: finite feedback cycle accepted"):
        block = model.feedback_loop()
        with model.BlockBuilder(label="feedback-root") as root:
            occurrence = root.instantiate("FB", block)
        equal(
            {
                local_net.name: {port.render() for port in local_net.endpoints}
                for local_net in occurrence.nets
            },
            {
                "loop_in": {"FB.A.inp", "FB.B.out"},
                "loop_out": {"FB.A.out", "FB.B.inp"},
                "gnd": {"FB.A.gnd", "FB.B.gnd"},
            },
            "independently expected feedback loop nets",
        )
        equal(
            occurrence.port_bindings,
            ((("inp",), "loop_in"), (("out",), "loop_out"), (("gnd",), "gnd")),
            "feedback ports keep their local nets",
        )
        groups = model.flatten_connectivity(occurrence)
        check(
            model.same_effective_net(
                groups, occurrence.child("A").ports.inp, occurrence.child("B").ports.out
            ),
            "A input and B output share the loop input net",
        )
        check(
            model.same_effective_net(
                groups, occurrence.child("A").ports.out, occurrence.child("B").ports.inp
            ),
            "A output and B input share the loop output net",
        )
        check(
            model.connectivity_has_cycle(occurrence),
            "finite feedback loop is a cycle in flattened connectivity",
        )

        # Finite hierarchical reuse and acyclic generated structures are legal.
        with model.BlockBuilder(label="feedback-parent") as builder:
            child = builder.instantiate("FB", block)
            loop_in = builder.net("loop_in", child.ports.inp)
            loop_out = builder.net("loop_out", child.ports.out)
            gnd = builder.net("gnd", child.ports.gnd)
            parent = builder.build(
                ports=model.AmplifierPorts(
                    inp=builder.expose(loop_in),
                    out=builder.expose(loop_out),
                    gnd=builder.expose(gnd),
                )
            )
        with model.BlockBuilder(label="feedback-parent-root") as root:
            nested = root.instantiate("N", parent)
        check(
            model.connectivity_has_cycle(nested),
            "feedback loop nested in a finite parent remains a valid cycle",
        )
        with model.BlockBuilder(label="cascade") as builder:
            first = builder.instantiate("A", model.voltage_divider(model.ResistorSpec(10.0), model.ResistorSpec(10.0)))
            second = builder.instantiate("B", model.voltage_divider(model.ResistorSpec(10.0), model.ResistorSpec(10.0)))
            vin = builder.net("vin", first.ports.vin)
            middle = builder.net("middle", first.ports.out, second.ports.vin)
            out = builder.net("out", second.ports.out)
            gnd = builder.net("gnd", first.ports.gnd, second.ports.gnd)
            cascade = builder.build(
                ports=model.DividerPorts(
                    vin=builder.expose(vin),
                    out=builder.expose(out),
                    gnd=builder.expose(gnd),
                )
            )
        with model.BlockBuilder(label="cascade-root") as root:
            cascaded = root.instantiate("C", cascade)
        equal(len(cascaded.children), 2, "finite cascaded block has two children")
        cascaded_leaf_count = sum(
            1
            for node in cascaded.walk()
            if not node.children and not node.nets and not node.port_bindings
        )
        equal(cascaded_leaf_count, 4, "finite cascade expands to four resistors")
        equal(
            len(model.flatten_connectivity(cascaded)),
            4,
            "cascaded divider with shared return has four effective nets",
        )
        # Sharing the return path between both dividers creates an electrical
        # loop (middle->return->out->middle); it is finite and therefore legal.
        check(
            model.connectivity_has_cycle(cascaded),
            "finite cascaded return loop is accepted as a cycle",
        )


def check_cyclic_containment() -> None:
    with PROBE.section("§15.3 row 19: cyclic structural containment rejected"):
        class SelfRecursiveDefinition:
            def __init__(self) -> None:
                self.calls = 0

            def instantiate(self, name: str) -> object:
                self.calls += 1
                with model.BlockBuilder(label="self-recursive-child"):
                    pass
                # The builder above only exists to prove nested construction;
                # the recursive expansion happens through this builder call.
                with model.BlockBuilder(label="self-recursive-inner") as inner:
                    inner.instantiate("CHILD", self)
                raise AssertionError("recursive definition unexpectedly returned")

        recursive = SelfRecursiveDefinition()
        with model.BlockBuilder(label="self-recursive-root") as outer:
            error = expect(
                model.CyclicContainmentError,
                lambda: outer.instantiate("TOP", recursive),
                context="row19 self-recursive definition",
                contains=(
                    "cyclic",
                    "SelfRecursiveDefinition",
                    "TOP",
                    "CHILD",
                ),
            )
            equal(recursive.calls, 1, "recursive definition entered only once")
            check(
                not isinstance(error, RecursionError),
                "cycle is reported without Python RecursionError",
            )
            equal(
                outer.state,
                "active",
                "cycle rejection leaves outer builder usable",
            )
            resistor = outer.instantiate("R1", model.ResistorSpec(10.0))
            node = outer.net("n", resistor.ports.a)
            outer.no_connect(resistor.ports.b)
            block = outer.build(
                ports=model.SingletonPorts(only=outer.expose(node))
            )
        check(block.topology() is not None, "outer builder finalized after rejection")

        class MutualDefinition:
            def __init__(self, label: str) -> None:
                self.label = label
                self.other: MutualDefinition | None = None
                self.calls = 0

            def instantiate(self, name: str) -> object:
                self.calls += 1
                assert self.other is not None
                with model.BlockBuilder(label=f"mutual-{self.label}") as inner:
                    inner.instantiate("NEXT", self.other)
                raise AssertionError("mutual definition unexpectedly returned")

        first = MutualDefinition("A")
        second = MutualDefinition("B")
        first.other = second
        second.other = first
        with model.BlockBuilder(label="mutual-root") as outer:
            expect(
                model.CyclicContainmentError,
                lambda: outer.instantiate("TOP", first),
                context="row19 mutual containment cycle",
                contains=("cyclic", "MutualDefinition", "TOP", "NEXT"),
            )
            equal(first.calls, 1, "mutual definition A entered once")
            equal(second.calls, 1, "mutual definition B entered once")
            equal(outer.state, "active", "mutual cycle rejection recoverable")
        equal(outer.state, "closed", "mutual cycle outer exits cleanly")

        class FreshRecursiveDefinition:
            total_calls = 0

            def instantiate(self, name: str) -> object:
                FreshRecursiveDefinition.total_calls += 1
                with model.BlockBuilder(label="fresh-recursive") as inner:
                    inner.instantiate("NEXT", FreshRecursiveDefinition())
                raise AssertionError("fresh recursive definition returned")

        FreshRecursiveDefinition.total_calls = 0
        with model.BlockBuilder(label="fresh-recursive-root") as outer:
            error = expect(
                model.StructuralExpansionError,
                lambda: outer.instantiate("TOP", FreshRecursiveDefinition()),
                context="row19 unbounded fresh-definition expansion",
                contains=(
                    "structural expansion",
                    "containment depth",
                    "128",
                    "FreshRecursiveDefinition",
                ),
            )
            check(
                not isinstance(error, RecursionError),
                "fresh expansion is reported without Python RecursionError",
            )
            equal(
                FreshRecursiveDefinition.total_calls,
                128,
                "fresh expansion stops at the containment depth bound",
            )
            equal(
                outer.state,
                "active",
                "fresh expansion rejection leaves outer builder usable",
            )

        # A finite chain of distinct composite definitions is not a cycle.
        with model.BlockBuilder(label="finite-chain") as builder:
            child = builder.instantiate(
                "D", model.voltage_divider(model.ResistorSpec(10.0), model.ResistorSpec(10.0))
            )
            vin = builder.net("vin", child.ports.vin)
            out = builder.net("out", child.ports.out)
            gnd = builder.net("gnd", child.ports.gnd)
            finite = builder.build(
                ports=model.DividerPorts(
                    vin=builder.expose(vin),
                    out=builder.expose(out),
                    gnd=builder.expose(gnd),
                )
            )
        with model.BlockBuilder(label="finite-chain-root") as root:
            finite_occ = root.instantiate("F", finite)
        equal(
            [node.path for node in finite_occ.walk()],
            [("F",), ("F", "D"), ("F", "D", "R1"), ("F", "D", "R2")],
            "finite hierarchy materializes all addresses deterministically",
        )

        # Repeatedly nesting distinct finite block definitions remains legal.
        spec = model.ResistorSpec(10.0)
        with model.BlockBuilder(label="nest-base") as builder:
            resistor = builder.instantiate("R", spec)
            node = builder.net("n", resistor.ports.a)
            builder.no_connect(resistor.ports.b)
            nested_block = builder.build(
                ports=model.SingletonPorts(only=builder.expose(node))
            )
        for depth in range(10):
            with model.BlockBuilder(label=f"nest-{depth}") as builder:
                child = builder.instantiate("C", nested_block)
                node = builder.net("n", child.ports.only)
                nested_block = builder.build(
                    ports=model.SingletonPorts(only=builder.expose(node))
                )
        with model.BlockBuilder(label="nest-root") as root:
            nested_occ = root.instantiate("N", nested_block)
        deepest = nested_occ
        while deepest.children:
            deepest = deepest.children[0]
        equal(
            len(deepest.path),
            12,
            "ten nested finite block levels materialize (root + 10 children + R)",
        )
        equal(
            deepest.ports.a.address,
            (*deepest.path, "a"),
            "deepest private endpoint address is deterministic",
        )


# ---------------------------------------------------------------------------
# §15.3 rows 20-22: PortVector validation and ordered preservation
# ---------------------------------------------------------------------------


def check_port_vector_validation() -> None:
    with PROBE.section("§15.3 rows 20-21: PortVector cardinality and width rejection"):
        ports = sample_ports(8)
        vector = model.PortVector(width=8, ports=ports)
        equal(vector.width, 8, "valid PortVector width")
        equal(vector.ports, ports, "valid PortVector preserves tuple order")

        expect(
            model.PortVectorError,
            lambda: model.PortVector(width=8, ports=ports[:7]),
            context="row20 width 8 with 7 endpoints",
            contains=("cardinality", "width=8", "ports=7"),
        )
        for bad_width in (0, -1, True, False):
            expect(
                model.PortVectorError,
                lambda bad_width=bad_width: model.PortVector(
                    width=bad_width, ports=()
                ),
                context=f"row21 width {bad_width!r}",
                contains=("Width", "positive integer"),
            )
        expect(
            model.PortVectorError,
            lambda: model.PortVector(width=-3, ports=ports[:3]),
            context="row21 negative width with matching length",
            contains=("Width", "positive integer"),
        )

        for bad_bits in (0, -1, True, False):
            expect(
                model.ConstructionError,
                lambda bad_bits=bad_bits: model.r2r_ladder(bad_bits, 10.0),
                context=f"§14.9 invalid r2r width {bad_bits!r}",
                contains=("At least one bit is required",),
            )


def check_port_vector_preservation() -> None:
    with PROBE.section("§15.3 row 22: ordered immutable vector preserved"):
        spec = model.ResistorSpec(10.0)
        with model.BlockBuilder(label="ordered-pair") as builder:
            resistor = builder.instantiate("R", spec)
            first = builder.net("first_net", resistor.ports.a)
            second = builder.net("second_net", resistor.ports.b)
            block = builder.build(
                ports=OrderedPairPorts(
                    first=builder.expose(first),
                    second=builder.expose(second),
                )
            )
        with model.BlockBuilder(label="ordered-pair-root") as root:
            occurrence = root.instantiate("ORD", block)
        equal(
            occurrence.port_bindings,
            ((("first",), "first_net"), (("second",), "second_net")),
            "ordered interface fields preserve declaration and binding order",
        )
        equal(
            [path for path, _port in occurrence.local_ports],
            [("first",), ("second",)],
            "traversal order matches interface field order",
        )
        equal(occurrence.ports.first.address, ("ORD", "first"), "first address")
        equal(occurrence.ports.second.address, ("ORD", "second"), "second address")
        check(
            occurrence.ports.first.identity is not occurrence.ports.second.identity,
            "each ordered entry gets a fresh endpoint identity",
        )
        groups = model.flatten_connectivity(occurrence)
        check(
            model.effective_net_of(groups, occurrence.ports.first).contains(
                occurrence.child("R").ports.a
            ),
            "first public entry binds to R.a",
        )
        check(
            model.effective_net_of(groups, occurrence.ports.second).contains(
                occurrence.child("R").ports.b
            ),
            "second public entry binds to R.b",
        )
        expect(
            FrozenInstanceError,
            lambda: setattr(occurrence.ports, "first", occurrence.ports.second),
            context="PortVector interface dataclass immutability",
        )
        expect(
            FrozenInstanceError,
            lambda: setattr(occurrence.ports.first, "owner", object()),
            context="Port handle immutability",
        )
        expect(
            FrozenInstanceError,
            lambda: setattr(model.PortVector(width=2, ports=(occurrence.ports.first, occurrence.ports.second)), "width", 3),
            context="PortVector immutability",
        )


# ---------------------------------------------------------------------------
# Reference fixture: voltage_divider
# ---------------------------------------------------------------------------


def check_voltage_divider_reference() -> None:
    with PROBE.section("§14.1 voltage_divider: independent counts and topology"):
        top = model.ResistorSpec(10.0)
        bottom = model.ResistorSpec(22.0)
        block = model.voltage_divider(top, bottom)
        with model.BlockBuilder(label="divider-root") as root:
            occurrence = root.instantiate("VD", block)

        children = {child.name: child for child in occurrence.children}
        equal(set(children), {"R1", "R2"}, "exactly R1 and R2 occurrences")
        equal(len(occurrence.children), 2, "two occurrence count")
        equal(children["R1"].definition, top, "R1 carries top spec")
        equal(children["R2"].definition, bottom, "R2 carries bottom spec")
        equal(children["R1"].path, ("VD", "R1"), "R1 path")
        equal(children["R2"].path, ("VD", "R2"), "R2 path")
        equal(children["R1"].ports.a.address, ("VD", "R1", "a"), "R1.a")
        equal(children["R1"].ports.b.address, ("VD", "R1", "b"), "R1.b")
        equal(children["R2"].ports.a.address, ("VD", "R2", "a"), "R2.a")
        equal(children["R2"].ports.b.address, ("VD", "R2", "b"), "R2.b")

        expected_nets = {
            "vin": {"VD.R1.a"},
            "out": {"VD.R1.b", "VD.R2.a"},
            "gnd": {"VD.R2.b"},
        }
        actual_nets = {
            local_net.name: {port.render() for port in local_net.endpoints}
            for local_net in occurrence.nets
        }
        equal(len(occurrence.nets), 3, "three local nets")
        equal(actual_nets, expected_nets, "expected local net membership")
        equal(
            {local_net.scoped_name for local_net in occurrence.nets},
            {"VD.net.vin", "VD.net.out", "VD.net.gnd"},
            "deterministic net addresses",
        )
        all_terminals = [
            port.render()
            for local_net in occurrence.nets
            for port in local_net.endpoints
        ]
        equal(len(all_terminals), 4, "2 occurrences * 2 terminals = 4 assignments")
        equal(len(set(all_terminals)), 4, "every terminal assigned exactly once")
        equal(
            set(all_terminals),
            {"VD.R1.a", "VD.R1.b", "VD.R2.a", "VD.R2.b"},
            "complete terminal coverage",
        )
        equal(occurrence.opens, (), "no opens in voltage divider")
        equal(
            occurrence.port_bindings,
            ((("vin",), "vin"), (("out",), "out"), (("gnd",), "gnd")),
            "three public entries in interface order",
        )
        equal(
            [path for path, _port in occurrence.local_ports],
            [("vin",), ("out",), ("gnd",)],
            "interface leaf order",
        )
        equal(
            [port.address for _path, port in occurrence.local_ports],
            [("VD", "vin"), ("VD", "out"), ("VD", "gnd")],
            "public endpoint addresses",
        )
        check(
            len(
                {
                    occurrence.ports.vin.identity,
                    occurrence.ports.out.identity,
                    occurrence.ports.gnd.identity,
                }
            )
            == 3,
            "three distinct public endpoint identities",
        )

        groups = model.flatten_connectivity(occurrence)
        equal(len(groups), 3, "three effective nets")
        equal(
            model.effective_net_of(groups, occurrence.ports.vin).contains(
                children["R1"].ports.a
            ),
            True,
            "vin public net reaches R1.a",
        )
        check(
            model.effective_net_of(groups, occurrence.ports.out).contains(
                children["R1"].ports.b
            )
            and model.effective_net_of(groups, occurrence.ports.out).contains(
                children["R2"].ports.a
            ),
            "out public net joins R1.b and R2.a",
        )
        check(
            model.effective_net_of(groups, occurrence.ports.gnd).contains(
                children["R2"].ports.b
            ),
            "gnd public net reaches R2.b",
        )
        check(
            not model.connectivity_has_cycle(occurrence),
            "series divider is an acyclic connectivity graph",
        )
        equal(
            {
                frozenset(
                    port.render()
                    for port in group.endpoints
                    if port.render() in leaf_port_renders(occurrence)
                )
                for group in groups
            },
            {
                frozenset({"VD.R1.a"}),
                frozenset({"VD.R1.b", "VD.R2.a"}),
                frozenset({"VD.R2.b"}),
            },
            "independently expected flattened terminal groups",
        )


# ---------------------------------------------------------------------------
# §15.3 row 23: R-2R ladder n=1, 4, 8
# ---------------------------------------------------------------------------


def _check_r2r_one(n_bits: int, resistance: float) -> None:
    block = model.r2r_ladder(n_bits, resistance)
    with model.BlockBuilder(label=f"r2r-{n_bits}-root") as root:
        occurrence = root.instantiate("DAC", block)

    children = {child.name: child for child in occurrence.children}
    expected_names = (
        {f"R_{i}" for i in range(n_bits - 1)}
        | {f"2R_{i}" for i in range(n_bits)}
        | {"TERM"}
    )
    equal(len(occurrence.children), 2 * n_bits, f"n={n_bits}: 2n occurrences")
    equal(set(children), expected_names, f"n={n_bits}: occurrence names")
    equal(
        sum(1 for name in children if name.startswith("2R_")),
        n_bits,
        f"n={n_bits}: n vertical 2R branches",
    )
    equal(
        sum(1 for name in children if name.startswith("R_")),
        n_bits - 1,
        f"n={n_bits}: n-1 horizontal R resistors",
    )
    equal(
        sum(1 for name in children if name == "TERM"),
        1,
        f"n={n_bits}: one terminating 2R",
    )
    for name, child in children.items():
        expected_resistance = (
            2 * resistance if name.startswith("2R_") or name == "TERM" else resistance
        )
        equal(
            child.definition,
            model.ResistorSpec(expected_resistance),
            f"n={n_bits}: {name} resistance",
        )
        equal(child.path, ("DAC", name), f"n={n_bits}: {name} path")
        equal(
            child.ports.a.address,
            ("DAC", name, "a"),
            f"n={n_bits}: {name}.a address",
        )
        equal(
            child.ports.b.address,
            ("DAC", name, "b"),
            f"n={n_bits}: {name}.b address",
        )

    expected_nets: dict[str, set[str]] = {}
    for index in range(n_bits):
        endpoints = {f"DAC.2R_{index}.a"}
        if index > 0:
            endpoints.add(f"DAC.R_{index - 1}.b")
        if index < n_bits - 1:
            endpoints.add(f"DAC.R_{index}.a")
        if index == n_bits - 1:
            endpoints.add("DAC.TERM.a")
        expected_nets[f"LADDER_{index}"] = endpoints
        expected_nets[f"BIT_{index}"] = {f"DAC.2R_{index}.b"}
    expected_nets["gnd"] = {"DAC.TERM.b"}

    actual_nets = {
        local_net.name: {port.render() for port in local_net.endpoints}
        for local_net in occurrence.nets
    }
    equal(len(occurrence.nets), 2 * n_bits + 1, f"n={n_bits}: 2n+1 local nets")
    equal(set(actual_nets), set(expected_nets), f"n={n_bits}: net names")
    for name, expected in expected_nets.items():
        equal(actual_nets[name], expected, f"n={n_bits}: net {name} endpoints")
    equal(
        {local_net.scoped_name for local_net in occurrence.nets},
        {f"DAC.net.{name}" for name in expected_nets},
        f"n={n_bits}: deterministic net addresses",
    )
    all_terminals = [
        port.render()
        for local_net in occurrence.nets
        for port in local_net.endpoints
    ]
    expected_terminals = {
        f"DAC.{name}.{terminal}"
        for name in expected_names
        for terminal in ("a", "b")
    }
    equal(len(all_terminals), 4 * n_bits, f"n={n_bits}: 4n terminal assignments")
    equal(len(set(all_terminals)), 4 * n_bits, f"n={n_bits}: unique assignments")
    equal(set(all_terminals), expected_terminals, f"n={n_bits}: terminal coverage")
    equal(occurrence.opens, (), f"n={n_bits}: no opens")

    bits = occurrence.ports.bits
    equal(bits.width, n_bits, f"n={n_bits}: literal width preserved at runtime")
    check(type(bits.width) is int, f"n={n_bits}: runtime width is int")
    check(
        isinstance(bits.ports, tuple) and len(bits.ports) == n_bits,
        f"n={n_bits}: ordered bits tuple length",
    )
    expected_bindings = tuple(
        (("bits", index), f"BIT_{index}") for index in range(n_bits)
    ) + ((("out",), "LADDER_0"), (("gnd",), "gnd"))
    equal(
        occurrence.port_bindings,
        expected_bindings,
        f"n={n_bits}: public bit/out/gnd binding order",
    )
    equal(
        [port.address for port in bits.ports],
        [("DAC", "bits", index) for index in range(n_bits)],
        f"n={n_bits}: bit endpoint order and addresses",
    )
    equal(
        occurrence.ports.out.address,
        ("DAC", "out"),
        f"n={n_bits}: out endpoint address",
    )
    equal(
        occurrence.ports.gnd.address,
        ("DAC", "gnd"),
        f"n={n_bits}: gnd endpoint address",
    )
    equal(
        len({port.identity for port in bits.ports}),
        n_bits,
        f"n={n_bits}: fresh bit endpoint identities",
    )

    leaf_expected: dict[str, str] = {}
    for index in range(n_bits):
        leaf_expected[f"DAC.2R_{index}.a"] = f"LADDER_{index}"
        leaf_expected[f"DAC.2R_{index}.b"] = f"BIT_{index}"
    for index in range(n_bits - 1):
        leaf_expected[f"DAC.R_{index}.a"] = f"LADDER_{index}"
        leaf_expected[f"DAC.R_{index}.b"] = f"LADDER_{index + 1}"
    leaf_expected["DAC.TERM.a"] = f"LADDER_{n_bits - 1}"
    leaf_expected["DAC.TERM.b"] = "gnd"
    equal(
        set(leaf_expected),
        expected_terminals,
        f"n={n_bits}: expected terminal partition covers all terminals",
    )
    expected_leaf_groups: dict[str, set[str]] = {}
    for terminal, net_name in leaf_expected.items():
        expected_leaf_groups.setdefault(net_name, set()).add(terminal)

    groups = model.flatten_connectivity(occurrence)
    equal(len(groups), 2 * n_bits + 1, f"n={n_bits}: 2n+1 effective nets")
    actual_group_sets = {
        frozenset(
            port.render()
            for port in group.endpoints
            if port.render() in expected_terminals
        )
        for group in groups
    }
    equal(
        actual_group_sets,
        {frozenset(members) for members in expected_leaf_groups.values()},
        f"n={n_bits}: independently expected flattened terminal partition",
    )
    for index in range(n_bits):
        check(
            model.effective_net_of(groups, bits.ports[index]).contains(
                children[f"2R_{index}"].ports.b
            ),
            f"n={n_bits}: bit {index} binds in MSB-first order to BIT_{index}",
        )
    check(
        model.effective_net_of(groups, occurrence.ports.out).contains(
            children["2R_0"].ports.a
        ),
        f"n={n_bits}: out is the first ladder junction",
    )
    if n_bits > 1:
        check(
            model.effective_net_of(groups, occurrence.ports.out).contains(
                children["R_0"].ports.a
            ),
            f"n={n_bits}: out reaches the first horizontal resistor",
        )
    check(
        model.effective_net_of(groups, occurrence.ports.gnd).contains(
            children["TERM"].ports.b
        ),
        f"n={n_bits}: gnd reaches termination return",
    )
    check(
        not model.connectivity_has_cycle(occurrence),
        f"n={n_bits}: ladder connectivity graph is a tree",
    )


def check_r2r_reference() -> None:
    with PROBE.section("§15.3 row 23: r2r_ladder n=1"):
        _check_r2r_one(1, 10.0)
    with PROBE.section("§15.3 row 23: r2r_ladder n=4"):
        _check_r2r_one(4, 10.0)
    with PROBE.section("§15.3 row 23: r2r_ladder n=8"):
        _check_r2r_one(8, 10.0)


# ---------------------------------------------------------------------------
# §15.3 row 24: abstract comparator/timer definitions
# ---------------------------------------------------------------------------


def check_abstract_definitions() -> None:
    with PROBE.section("§15.3 row 24: abstract comparator and timer"):
        with model.BlockBuilder(label="abstract-block") as builder:
            comparator = builder.instantiate(
                "COMP", model.IdealComparatorSpec()
            )
            timer = builder.instantiate("TIMER", model.Timer555Spec())
            check(
                isinstance(comparator.definition, model.IdealComparatorSpec),
                "comparator occurrence preserves abstract definition",
            )
            check(
                isinstance(timer.definition, model.Timer555Spec),
                "timer occurrence preserves abstract definition",
            )
            supply = builder.net("supply", comparator.ports.vcc, timer.ports.vcc)
            ground = builder.net("ground", comparator.ports.gnd, timer.ports.gnd)
            threshold = builder.net(
                "threshold", comparator.ports.non_inverting, timer.ports.threshold
            )
            trigger = builder.net(
                "trigger", comparator.ports.inverting, timer.ports.trigger
            )
            comparator_out = builder.net(
                "comparator_out", comparator.ports.out, timer.ports.reset
            )
            control = builder.net("control", timer.ports.control)
            discharge = builder.net("discharge", timer.ports.discharge)
            out = builder.net("out", timer.ports.out)
            block = builder.build(
                ports=model.Timer555Ports(
                    vcc=builder.expose(supply),
                    gnd=builder.expose(ground),
                    trigger=builder.expose(trigger),
                    threshold=builder.expose(threshold),
                    reset=builder.expose(comparator_out),
                    control=builder.expose(control),
                    discharge=builder.expose(discharge),
                    out=builder.expose(out),
                )
            )
        with model.BlockBuilder(label="abstract-root") as root:
            occurrence = root.instantiate("U", block)
        equal(
            [child.name for child in occurrence.children],
            ["COMP", "TIMER"],
            "abstract definitions materialize as ordinary occurrences",
        )
        comparator_occ, timer_occ = occurrence.children
        check(
            isinstance(comparator_occ.definition, model.IdealComparatorSpec),
            "COMP keeps IdealComparatorSpec",
        )
        check(
            isinstance(timer_occ.definition, model.Timer555Spec),
            "TIMER keeps Timer555Spec",
        )
        equal(
            [local_net.name for local_net in occurrence.nets],
            [
                "supply",
                "ground",
                "threshold",
                "trigger",
                "comparator_out",
                "control",
                "discharge",
                "out",
            ],
            "abstract block local nets",
        )
        equal(
            len(
                [
                    port
                    for local_net in occurrence.nets
                    for port in local_net.endpoints
                ]
            ),
            13,
            "5 comparator + 8 timer terminals all assigned",
        )
        equal(
            occurrence.port_bindings,
            (
                (("vcc",), "supply"),
                (("gnd",), "ground"),
                (("trigger",), "trigger"),
                (("threshold",), "threshold"),
                (("reset",), "comparator_out"),
                (("control",), "control"),
                (("discharge",), "discharge"),
                (("out",), "out"),
            ),
            "abstract block interface bindings preserve field order",
        )

        # The DSL accepts these abstract definitions; a consumer that cannot
        # model them must fail explicitly rather than dropping them silently.
        expect(
            UnsupportedModelError,
            lambda: require_supported_model(comparator_occ.definition),
            context="row24 comparator unsupported consumer",
            contains=("IdealComparatorSpec", "unsupported", "no physical"),
        )
        expect(
            UnsupportedModelError,
            lambda: require_supported_model(timer_occ.definition),
            context="row24 timer unsupported consumer",
            contains=("Timer555Spec", "unsupported", "no physical"),
        )
        equal(
            require_supported_model(model.ResistorSpec(10.0)),
            "supported: resistor",
            "consumer support check accepts a concrete resistor spec",
        )

        # Abstract definitions obey exactly the same finalization rules.
        with model.BlockBuilder(label="abstract-unassigned") as builder:
            timer = builder.instantiate("TIMER", model.Timer555Spec())
            wired = builder.net("vcc", timer.ports.vcc)
            expect(
                model.UnassignedTerminalError,
                lambda: builder.build(
                    ports=model.SingletonPorts(only=builder.expose(wired))
                ),
                context="row24 abstract unassigned terminals",
                contains=("unassigned", "TIMER.gnd", "TIMER.trigger"),
            )
            equal(builder.state, "failed", "abstract finalization failure state")


# ---------------------------------------------------------------------------
# §15.3 row 26 and builder/block immutability and lifecycle
# ---------------------------------------------------------------------------


def check_rebuild_reference_fixtures() -> None:
    with PROBE.section("§15.3 row 26: deterministic rebuild of reference fixtures"):
        spec = model.ResistorSpec(10.0)
        divider_one = model.voltage_divider(spec, spec)
        divider_two = model.voltage_divider(spec, spec)
        check(divider_one is not divider_two, "rebuilt dividers are distinct values")
        equal(divider_one, divider_two, "rebuilt dividers are equivalent values")
        equal(
            divider_one.topology(),
            divider_two.topology(),
            "rebuilt divider topology identical",
        )
        with model.BlockBuilder(label="rebuild-divider-1") as one:
            occurrence_one = one.instantiate("VD", divider_one)
        with model.BlockBuilder(label="rebuild-divider-2") as two:
            occurrence_two = two.instantiate("VD", divider_two)
        equal(
            [node.path for node in occurrence_one.walk()],
            [node.path for node in occurrence_two.walk()],
            "rebuilt divider occurrence addresses identical",
        )
        equal(
            [
                (local_net.name, local_net.scoped_name)
                for node in occurrence_one.walk()
                for local_net in node.nets
            ],
            [
                (local_net.name, local_net.scoped_name)
                for node in occurrence_two.walk()
                for local_net in node.nets
            ],
            "rebuilt divider scoped net names identical",
        )
        equal(
            [port.address for node in occurrence_one.walk() for _p, port in node.local_ports],
            [port.address for node in occurrence_two.walk() for _p, port in node.local_ports],
            "rebuilt divider scoped endpoint addresses identical",
        )
        check(
            endpoint_keys(occurrence_one).isdisjoint(endpoint_keys(occurrence_two)),
            "rebuilt divider shares no endpoint identity",
        )

        # Construction order is semantically irrelevant; interface order is not.
        top = model.ResistorSpec(10.0)
        bottom = model.ResistorSpec(22.0)
        reference = model.voltage_divider(top, bottom)
        with model.BlockBuilder(label="reordered-divider") as builder:
            r2 = builder.instantiate("R2", bottom)
            r1 = builder.instantiate("R1", top)
            gnd = builder.net("gnd", r2.ports.b)
            out = builder.net("out", r2.ports.a, r1.ports.b)
            vin = builder.net("vin", r1.ports.a)
            reordered = builder.build(
                ports=model.DividerPorts(
                    vin=builder.expose(vin),
                    out=builder.expose(out),
                    gnd=builder.expose(gnd),
                )
            )
        equal(
            reordered.topology(),
            reference.topology(),
            "equivalent topology independent of declaration order",
        )
        equal(reordered, reference, "reordered equivalent block compares equal")

        ladder_one = model.r2r_ladder(4, 10.0)
        ladder_two = model.r2r_ladder(4, 10.0)
        check(ladder_one is not ladder_two, "rebuilt ladders are distinct values")
        equal(ladder_one.topology(), ladder_two.topology(), "rebuilt ladder topology")
        with model.BlockBuilder(label="rebuild-ladder-1") as one:
            ladder_occ_one = one.instantiate("DAC", ladder_one)
        with model.BlockBuilder(label="rebuild-ladder-2") as two:
            ladder_occ_two = two.instantiate("DAC", ladder_two)
        equal(
            [node.path for node in ladder_occ_one.walk()],
            [node.path for node in ladder_occ_two.walk()],
            "rebuilt ladder occurrence addresses identical",
        )
        equal(
            ladder_occ_one.port_bindings,
            ladder_occ_two.port_bindings,
            "rebuilt ladder public bindings identical",
        )
        check(
            endpoint_keys(ladder_occ_one).isdisjoint(endpoint_keys(ladder_occ_two)),
            "rebuilt ladder shares no endpoint identity",
        )

        feedback_one = model.feedback_loop()
        feedback_two = model.feedback_loop()
        check(feedback_one is not feedback_two, "rebuilt feedback blocks distinct")
        equal(
            feedback_one.topology(),
            feedback_two.topology(),
            "rebuilt feedback topology identical",
        )


def check_immutable_reusable_blocks() -> None:
    with PROBE.section("immutable reusable blocks and handles"):
        spec = model.ResistorSpec(10.0)
        block = model.voltage_divider(spec, spec)
        expect(
            FrozenInstanceError,
            lambda: setattr(block, "_interface", None),
            context="Block immutability",
        )
        expect(
            model.ConstructionError,
            lambda: model.Block(
                _interface=(),
                _interface_entries=(),
                _children=(),
                _nets=(),
                _opens=(),
            ),
            context="forged Block constructor",
            contains=("Block values", "BlockBuilder.build()"),
        )

        with model.BlockBuilder(label="reuse-one") as one:
            first = one.instantiate("D", block)
        with model.BlockBuilder(label="reuse-two") as two:
            second = two.instantiate("D", block)
        with model.BlockBuilder(label="reuse-twice") as twice:
            third = twice.instantiate("X", block)
            fourth = twice.instantiate("Y", block)
        check(first.definition is block, "block definition reused by reference")
        check(second.definition is block, "second reuse preserves definition")
        check(third.definition is block and fourth.definition is block, "double reuse")
        check(
            first.identity is not second.identity,
            "reusing a block creates fresh occurrences",
        )
        check(
            endpoint_keys(first).isdisjoint(endpoint_keys(second)),
            "reusing a block creates fresh endpoint identities",
        )
        check(
            endpoint_keys(third).isdisjoint(endpoint_keys(fourth)),
            "two occurrences in one builder have disjoint endpoint identities",
        )
        equal(
            block.topology(),
            model.voltage_divider(spec, spec).topology(),
            "reuse does not mutate the immutable block value",
        )
        # Reusing after another builder built does not alter the block.
        with model.BlockBuilder(label="reuse-builder") as builder:
            child = builder.instantiate("D", block)
            vin = builder.net("vin", child.ports.vin)
            out = builder.net("out", child.ports.out)
            gnd = builder.net("gnd", child.ports.gnd)
            parent = builder.build(
                ports=model.DividerPorts(
                    vin=builder.expose(vin),
                    out=builder.expose(out),
                    gnd=builder.expose(gnd),
                )
            )
        check(
            model.voltage_divider(spec, spec) == block,
            "building a parent does not mutate the shared child definition",
        )
        check(parent is not block, "parent is a distinct definition")

        expect(
            FrozenInstanceError,
            lambda: setattr(first, "name", "CHANGED"),
            context="occurrence immutability",
        )
        expect(
            FrozenInstanceError,
            lambda: setattr(first.ports.vin, "owner", object()),
            context="endpoint immutability",
        )
        expect(
            FrozenInstanceError,
            lambda: setattr(first.nets[0], "name", "CHANGED"),
            context="local net immutability",
        )
        expect(
            FrozenInstanceError,
            lambda: setattr(first.ports.vin, "address", ()),
            context="public endpoint immutability",
        )

        # Trusted construction rejects forged occurrences with mismatched or
        # absent authority; only definition hooks/builder may publish values.
        with model.BlockBuilder(label="forged-source") as builder:
            resistor = builder.instantiate("R1", spec)
        expect(
            model.ConstructionError,
            lambda: model.Reified(
                name="FAKE",
                path=("FAKE",),
                identity=object(),
                definition=spec,
                ports=resistor.ports,
            ),
            context="forged Reified occurrence",
            contains=("trusted construction",),
        )


def check_builder_lifecycle() -> None:
    with PROBE.section("builder lifecycle, failure cleanup, deterministic exit"):
        spec = model.ResistorSpec(10.0)
        builder = model.BlockBuilder(label="lifecycle")
        equal(builder.state, "created", "fresh builder state")
        expect(
            model.BuilderStateError,
            lambda: builder.instantiate("R1", spec),
            context="operation before entering context",
            contains=("not active", "created"),
        )
        expect(
            model.BuilderStateError,
            lambda: builder.build(ports=()),
            context="build before entering context",
            contains=("not active", "created"),
        )
        with builder:
            equal(builder.state, "active", "builder active inside with")
            expect(
                model.BuilderStateError,
                lambda: builder.__enter__(),
                context="re-enter active builder",
                contains=("cannot be re-entered", "active"),
            )
            builder.instantiate("R1", spec)
        equal(builder.state, "closed", "exit without build closes builder")
        expect(
            model.BuilderStateError,
            lambda: builder.instantiate("R1", spec),
            context="operation after context exit",
            contains=("not active", "closed"),
        )
        expect(
            model.BuilderStateError,
            lambda: builder.build(ports=()),
            context="build after context exit",
            contains=("not active", "closed"),
        )
        expect(
            model.BuilderStateError,
            lambda: builder.__enter__(),
            context="re-enter closed builder",
            contains=("cannot be re-entered", "closed"),
        )

        # A successful build snapshots state; no implicit build on exit.
        with model.BlockBuilder(label="build-lifecycle") as good:
            resistor = good.instantiate("R1", spec)
            node = good.net("n", resistor.ports.a)
            good.no_connect(resistor.ports.b)
            built = good.build(
                ports=model.SingletonPorts(only=good.expose(node))
            )
            equal(good.state, "built", "state becomes built immediately")
            expect(
                model.BuilderStateError,
                lambda: good.instantiate("R2", spec),
                context="instantiate after successful build",
                contains=("not active", "built"),
            )
            expect(
                model.BuilderStateError,
                lambda: good.build(ports=()),
                context="second build",
                contains=("not active", "built"),
            )
        equal(good.state, "built", "exit keeps built state; block was returned")
        with model.BlockBuilder(label="after-build") as user:
            occurrence = user.instantiate("S", built)
        equal(occurrence.port_bindings, ((("only",), "n"),), "built block usable")

        # Exceptions inside the context clean state and propagate unchanged.
        try:
            with model.BlockBuilder(label="exception") as failing:
                failing.instantiate("R1", spec)
                raise RuntimeError("boom")
        except RuntimeError as error:
            equal(str(error), "boom", "context exception propagates unchanged")
        else:
            raise AssertionError("expected runtime error to propagate")
        equal(failing.state, "closed", "exception exit closes builder")
        expect(
            model.BuilderStateError,
            lambda: failing.instantiate("R1", spec),
            context="operation after exception close",
            contains=("not active", "closed"),
        )

        # Closed/abandoned handles cannot pollute another builder.
        with model.BlockBuilder(label="abandoned") as abandoned:
            old_resistor = abandoned.instantiate("R1", spec)
            old_net = abandoned.net("n", old_resistor.ports.a)
            old_export = abandoned.expose(old_net)
        equal(abandoned.state, "closed", "abandoned builder closed")
        with model.BlockBuilder(label="clean") as clean:
            new_resistor = clean.instantiate("R2", spec)
            expect(
                model.ForeignEndpointError,
                lambda: clean.net("bad", old_resistor.ports.a),
                context="abandoned endpoint rejected by clean builder",
                contains=("R1.a", "clean"),
            )
            expect(
                model.ForeignNetError,
                lambda: clean.expose(old_net),
                context="abandoned net rejected by clean builder",
                contains=("n", "clean"),
            )
            equal(clean.state, "active", "foreign rejections leave clean builder usable")
            new_net = clean.net("n2", new_resistor.ports.a)
            clean.no_connect(new_resistor.ports.b)
            clean_block = clean.build(
                ports=model.SingletonPorts(only=clean.expose(new_net))
            )
        check(clean_block.topology() is not None, "clean builder still finalized")
        with model.BlockBuilder(label="foreign-export-build") as foreign_builder:
            resistor = foreign_builder.instantiate("R3", spec)
            node = foreign_builder.net("n3", resistor.ports.a)
            foreign_builder.no_connect(resistor.ports.b)
            expect(
                model.InvalidExportError,
                lambda: foreign_builder.build(
                    ports=model.SingletonPorts(only=old_export)
                ),
                context="abandoned export handle in interface",
                contains=("another builder scope", "foreign-export-build"),
            )
            equal(
                foreign_builder.state,
                "failed",
                "interface validation failure poisons builder",
            )


def check_interface_binding_validation() -> None:
    with PROBE.section("interface binding validation and unsupported containers"):
        spec = model.ResistorSpec(10.0)
        with model.BlockBuilder(label="endpoint-as-interface") as builder:
            resistor = builder.instantiate("R1", spec)
            builder.net("n", resistor.ports.a)
            builder.no_connect(resistor.ports.b)
            expect(
                model.InvalidExportError,
                lambda: builder.build(
                    ports=model.SingletonPorts(only=resistor.ports.a)
                ),
                context="endpoint handle offered as public interface entry",
                contains=("interface entry", "must be an export handle", "R1.a"),
            )
            equal(builder.state, "failed", "bad interface binding fails finalization")

        with model.BlockBuilder(label="mutable-interface") as builder:
            resistor = builder.instantiate("R1", spec)
            node = builder.net("n", resistor.ports.a)
            builder.no_connect(resistor.ports.b)
            handle = builder.expose(node)
            expect(
                model.InterfaceError,
                lambda: builder.build(ports=MutablePorts(node=handle)),
                context="mutable interface dataclass rejected",
                contains=("Mutable dataclass", "MutablePorts"),
            )
            equal(builder.state, "failed", "mutable interface fails finalization")

        with model.BlockBuilder(label="unexposed-interface") as builder:
            resistor = builder.instantiate("R1", spec)
            node = builder.net("n", resistor.ports.a)
            builder.no_connect(resistor.ports.b)
            expect(
                model.InvalidExportError,
                lambda: builder.build(
                    ports=model.SingletonPorts(
                        only=model.Port(
                            role="export",
                            owner=object(),
                            identity=object(),
                            net_name="n",
                        )
                    )
                ),
                context="forged export handle rejected",
                contains=("another builder scope", "unexposed-interface"),
            )
            equal(builder.state, "failed", "forged export fails finalization")


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------


def main() -> None:
    check_primitive_identity()
    check_composite_identity()
    check_independent_builds()
    check_local_namespaces()
    check_endpoint_membership()
    check_scope_and_role_errors()
    check_empty_and_singleton_nets()
    check_no_connect_and_finalization()
    check_public_aliases()
    check_child_alias_resolution()
    check_child_namespaces_and_ground()
    check_finite_feedback()
    check_cyclic_containment()
    check_port_vector_validation()
    check_port_vector_preservation()
    check_voltage_divider_reference()
    check_r2r_reference()
    check_abstract_definitions()
    check_rebuild_reference_fixtures()
    check_immutable_reusable_blocks()
    check_builder_lifecycle()
    check_interface_binding_validation()

    print("T07 runtime probe summary")
    print("=========================")
    for name, assertions, rejections in PROBE.sections:
        print(f"  {name}: {assertions} assertions, {rejections} expected rejections")
    print(f"TOTAL assertions: {PROBE.assertions}")
    print(f"TOTAL expected rejection checks: {len(PROBE.rejections)}")
    print("Expected rejection contexts and exception types:")
    for index, (context, error_type, text) in enumerate(PROBE.rejections, 1):
        print(f"  {index:02d}. [{error_type}] {context}: {text}")
    print("runtime_probe: ALL ASSERTIONS PASSED")


if __name__ == "__main__":
    main()
