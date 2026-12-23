"""Local declaration contracts independent of block finalization."""

from concurrent.futures import ThreadPoolExecutor
from copy import copy, deepcopy
from dataclasses import FrozenInstanceError, replace
from threading import Barrier

import pytest
from dimensional import kOhm

import circuit as c

pytestmark = pytest.mark.requires_wiring


@pytest.fixture
def spec():
    return c.ResistorSpec(10 * kOhm)


def test_divider_membership_and_distinct_exports(spec):
    with c.BlockBuilder() as b:
        r1 = b.instantiate("R1", spec)
        r2 = b.instantiate("R2", spec)
        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, r2.ports.a)
        gnd = b.net("gnd", r2.ports.b)
        assert type(vin) is c.Net
        assert vin.name == "vin"
        assert vin.endpoints == (r1.ports.a,)
        assert out.endpoints == (r1.ports.b, r2.ports.a)
        assert gnd.endpoints == (r2.ports.b,)
        assert len({vin.identity, out.identity, gnd.identity}) == 3
        first, second = b.expose(out), b.expose(out)
        assert first is not second
        assert first.identity is not second.identity
        assert b._exports[first.identity].net is out
        assert b._exports[second.identity].net is out
        assert set(b._assignments) == {p.identity for r in (r1, r2) for p in r.ports.terminals}
    assert out.endpoints == (r1.ports.b, r2.ports.a)
    assert not b._nets
    assert not b._exports
    assert not b._assignments


def test_separate_namespaces_and_open_assignment(spec):
    with c.BlockBuilder() as b:
        r = b.instantiate("node", spec)
        n = b.net("node", r.ports.a)
        b.no_connect(r.ports.b)
        p = b.expose(n)
        assert n.name == r.name
        assert b._assignments == {r.ports.a.identity: n, r.ports.b.identity: None}
        assert b._exports[p.identity].port is p


@pytest.mark.parametrize("name", ["", None, 42, True, "node.invalid"])
def test_invalid_net_name_remains_atomic(spec, name):
    with c.BlockBuilder() as b:
        r = b.instantiate("R", spec)
        with pytest.raises(ValueError):
            b.net(name, r.ports.a)
        assert not b._nets and not b._assignments
        assert b.net("valid", r.ports.a).endpoints == (r.ports.a,)


def test_empty_duplicate_and_repeated_endpoint_are_atomic(spec):
    with c.BlockBuilder() as b:
        r = b.instantiate("R", spec)
        with pytest.raises(ValueError, match="shared"):
            b.net("shared")
        with pytest.raises(ValueError, match="shared"):
            b.net("shared", r.ports.a, r.ports.a)
        assert not b._nets and not b._assignments
        first = b.net("shared", r.ports.a)
        with pytest.raises(ValueError, match="shared"):
            b.net("shared", r.ports.b)
        assert b._assignments == {r.ports.a.identity: first}
        assert b.net("other", r.ports.b).endpoints == (r.ports.b,)


@pytest.mark.parametrize("first", ["net", "open"])
def test_conflicting_assignment_does_not_consume_earlier_free_ports(spec, first):
    with c.BlockBuilder() as b:
        r = b.instantiate("R", spec)
        if first == "net":
            n = b.net("existing", r.ports.a)
            with pytest.raises(ValueError, match="existing"):
                b.no_connect(r.ports.a)
            expected = n
        else:
            b.no_connect(r.ports.a)
            with pytest.raises(ValueError, match="open"):
                b.no_connect(r.ports.a)
            expected = None
        with pytest.raises(ValueError, match="new"):
            b.net("new", r.ports.b, r.ports.a)
        assert b._assignments == {r.ports.a.identity: expected}
        assert b.net("new", r.ports.b).endpoints == (r.ports.b,)


@pytest.mark.parametrize("source", ["foreign", "abandoned", "detached", "export"])
@pytest.mark.parametrize("operation", ["net", "open"])
def test_nonlocal_endpoint_roles_rejected_without_consuming_local_port(spec, source, operation):
    with c.BlockBuilder() as foreign, c.BlockBuilder() as local:
        foreign_r = foreign.instantiate("R", spec)
        r = local.instantiate("R", spec)
        if source == "foreign":
            bad = foreign_r.ports.a
            assert bad.address == r.ports.a.address
        elif source == "abandoned":
            with c.BlockBuilder() as abandoned:
                bad = abandoned.instantiate("R", spec).ports.a
        elif source == "detached":
            bad = spec.instantiate("R").ports.a
        else:
            bad = local.expose(local.net("exported", r.ports.a))
        before = local._assignments.copy()
        if operation == "net":
            with pytest.raises(ValueError):
                local.net("new", r.ports.b, bad)
        else:
            with pytest.raises(ValueError):
                local.no_connect(bad)
        assert local._assignments == before
        assert local.net("new", r.ports.b).endpoints == (r.ports.b,)


@pytest.mark.parametrize("kind", ["spec", "occurrence", "net", "object", "none", "interface"])
def test_non_port_values_rejected(spec, kind):
    with c.BlockBuilder() as b:
        r = b.instantiate("R", spec)
        n = b.net("existing", r.ports.a)
        bad = {
            "spec": spec,
            "occurrence": r,
            "net": n,
            "object": object(),
            "none": None,
            "interface": r.ports,
        }[kind]
        with pytest.raises(TypeError):
            b.net("new", r.ports.b, bad)
        with pytest.raises(TypeError):
            b.no_connect(bad)
        assert b.net("new", r.ports.b).endpoints == (r.ports.b,)


def test_only_exact_local_net_can_be_exposed(spec):
    with c.BlockBuilder() as first:
        r = first.instantiate("R", spec)
        net = first.net("same", r.ports.a)
        with c.BlockBuilder() as second:
            s = second.instantiate("R", spec)
            own = second.net("same", s.ports.a)
            assert own.identity is not net.identity
            with pytest.raises(ValueError):
                second.expose(net)
            with pytest.raises(TypeError):
                second.expose(s.ports.a)
            assert not second._exports
            assert second._exports[second.expose(own).identity].net is own
    with c.BlockBuilder() as third:
        t = third.instantiate("R", spec)
        third.net("same", t.ports.a)
        with pytest.raises(ValueError):
            third.expose(net)
        assert not third._exports


def test_net_and_exports_are_immutable_and_copy_preserves_identity(spec):
    with c.BlockBuilder() as b:
        r = b.instantiate("R", spec)
        n = b.net("n", r.ports.a)
        p = b.expose(n)
        for obj, field, value in [
            (n, "name", "other"),
            (n, "endpoints", (r.ports.b,)),
            (p, "address", ("wrong",)),
        ]:
            with pytest.raises((FrozenInstanceError, AttributeError)):
                setattr(obj, field, value)
        assert copy(n) is n
        assert deepcopy(n) is n
        with pytest.raises((TypeError, ValueError)):
            replace(n, name="other")
        assert b._exports[p.identity].net is n


@pytest.mark.parametrize("mutation", ["identity", "address"])
def test_corrupted_endpoint_cannot_enter_wiring_registry(spec, mutation):
    with c.BlockBuilder() as b:
        r = b.instantiate("R", spec)
        original = getattr(r.ports.a, mutation)
        object.__setattr__(r.ports.a, mutation, getattr(r.ports.b, mutation))
        with pytest.raises(ValueError):
            b.net("n", r.ports.b, r.ports.a)
        with pytest.raises(ValueError):
            b.no_connect(r.ports.a)
        assert not b._assignments
        object.__setattr__(r.ports.a, mutation, original)
        assert b.net("n", r.ports.a, r.ports.b).endpoints == r.ports.terminals


@pytest.mark.parametrize("mutation", ["identity", "name", "endpoints"])
def test_corrupted_net_cannot_be_exposed(spec, mutation):
    with c.BlockBuilder() as b:
        r = b.instantiate("R", spec)
        n = b.net("n", r.ports.a)
        original = getattr(n, mutation)
        object.__setattr__(
            n, mutation, {"identity": object(), "name": "bad", "endpoints": (r.ports.b,)}[mutation]
        )
        with pytest.raises(ValueError):
            b.expose(n)
        assert not b._exports
        object.__setattr__(n, mutation, original)
        assert b._exports[b.expose(n).identity].net is n


def test_wiring_requires_active_scope_and_rejects_reentry(spec):
    b = c.BlockBuilder()
    detached = spec.instantiate("R")
    with pytest.raises(RuntimeError):
        b.net("n", detached.ports.a)
    with pytest.raises(RuntimeError):
        b.no_connect(detached.ports.a)
    with b:
        r = b.instantiate("R", spec)
        n = b.net("n", r.ports.a)

        class Reentrant:
            def instantiate(self, name):
                with pytest.raises(RuntimeError):
                    b.net("bad", r.ports.b)
                with pytest.raises(RuntimeError):
                    b.no_connect(r.ports.b)
                with pytest.raises(RuntimeError):
                    b.expose(n)
                return spec.instantiate(name)

        b.instantiate("S", Reentrant())
        b.no_connect(r.ports.b)
    for action in (
        lambda: b.net("n", r.ports.a),
        lambda: b.no_connect(r.ports.b),
        lambda: b.expose(n),
    ):
        with pytest.raises(RuntimeError):
            action()


def test_forged_handles_with_copied_identity_are_rejected(spec):
    with c.BlockBuilder() as b:
        r = b.instantiate("R", spec)
        duplicate = object.__new__(c.Port)
        object.__setattr__(duplicate, "address", r.ports.a.address)
        object.__setattr__(duplicate, "identity", r.ports.a.identity)
        with pytest.raises(ValueError):
            b.net("n", duplicate)
        with pytest.raises(ValueError):
            b.no_connect(duplicate)
        n = b.net("n", r.ports.a)
        forged = object.__new__(c.Net)
        for field in ("name", "endpoints", "identity"):
            object.__setattr__(forged, field, getattr(n, field))
        with pytest.raises(ValueError):
            b.expose(forged)
        assert not b._exports
        assert b._exports[b.expose(n).identity].net is n


def test_exceptional_exit_abandons_all_wiring_records(spec):
    b = c.BlockBuilder()
    with pytest.raises(LookupError, match="abort"):
        with b:
            r = b.instantiate("R", spec)
            n = b.net("n", r.ports.a)
            exported = b.expose(n)
            b.no_connect(r.ports.b)
            raise LookupError("abort")
    assert not b._nets and not b._assignments and not b._exports
    assert n.endpoints == (r.ports.a,)
    with c.BlockBuilder() as other:
        with pytest.raises(ValueError):
            other.expose(n)
        with pytest.raises(ValueError):
            other.no_connect(exported)


def test_concurrent_same_name_nets_and_exports_have_disjoint_identity(spec):
    barrier = Barrier(2, timeout=5)
    handles = [None, None]

    def construct(index):
        with c.BlockBuilder() as b:
            r = b.instantiate("R", spec)
            n = b.net("n", r.ports.a)
            p = b.expose(n)
            handles[index] = n, p, r.ports.b
            barrier.wait()
            other_net, other_export, other_port = handles[1 - index]
            with pytest.raises(ValueError):
                b.expose(other_net)
            with pytest.raises(ValueError):
                b.no_connect(other_export)
            with pytest.raises(ValueError):
                b.no_connect(other_port)
            b.no_connect(r.ports.b)
            return n, p

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(construct, index) for index in range(2)]
        first, second = [future.result(timeout=10) for future in futures]
    assert first[0].name == second[0].name
    assert first[0].identity is not second[0].identity
    assert first[1].address == second[1].address
    assert first[1].identity is not second[1].identity


@pytest.mark.parametrize(
    "method",
    [
        "instantiate",
        "net",
        "no_connect",
        "expose",
        pytest.param("build", marks=pytest.mark.requires_local_block),
    ],
)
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
    with pytest.raises((ValueError, TypeError, RuntimeError)) as error:
        actions[method]()
    assert not isinstance(error.value, RecursionError)
