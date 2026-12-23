"""Registration contracts independent of wiring and finalization."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from copy import copy, deepcopy
from dataclasses import dataclass, replace
from threading import Barrier

import pytest
from dimensional import kOhm

import circuit as c

pytestmark = pytest.mark.requires_scope


@dataclass(frozen=True)
class Hook[I]:
    factory: Callable[[str], I]

    def instantiate(self, name: str) -> I:
        return self.factory(name)


def assert_registered(builder, *occurrences):
    assert set(builder._occurrences) == {r.name for r in occurrences}
    for r in occurrences:
        assert builder._occurrences[r.name].occurrence is r
    assert set(builder._endpoints) == {p.identity for r in occurrences for _, p in r.local_ports}
    for r in occurrences:
        for path, p in r.local_ports:
            record = builder._endpoints[p.identity]
            assert record.port is p
            assert record.path == path
            assert record.address == p.address


def test_lifetime_and_fresh_identity():
    spec = c.ResistorSpec(10 * kOhm)
    builder = c.BlockBuilder()
    with pytest.raises(RuntimeError):
        builder.instantiate("R", spec)
    with builder as active:
        assert active is builder
        r = builder.instantiate("R", spec)
        with pytest.raises(RuntimeError):
            with builder:
                pytest.fail("reentered")
        s = builder.instantiate("S", c.ResistorSpec(10 * kOhm))
        assert r.definition == s.definition
        assert r.identity is not s.identity
        assert r.path == ("R",)
        assert r.ports.a.address == ("R", "a")
        assert r.ports.a.identity is not s.ports.a.identity
        assert_registered(builder, r, s)
    assert_registered(builder)
    assert r.ports.a.address == ("R", "a")
    with pytest.raises(RuntimeError):
        builder.instantiate("T", spec)
    with pytest.raises(RuntimeError):
        with builder:
            pytest.fail("reopened")


@pytest.mark.parametrize("name", ["", "R.1", None, 1, True])
def test_invalid_name_does_not_call_hook(name):
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as builder:
        with pytest.raises(ValueError):
            builder.instantiate(name, Hook(lambda _: pytest.fail("called invalid hook")))
        assert_registered(builder)
        assert_registered(builder, builder.instantiate("R", spec))


def test_duplicate_name_does_not_call_hook():
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", spec)
        with pytest.raises(ValueError, match="R"):
            builder.instantiate("R", Hook(lambda _: pytest.fail("called duplicate hook")))
        assert_registered(builder, r)


def test_detached_and_cross_scope_cache_rejected():
    spec = c.ResistorSpec(10 * kOhm)
    detached = spec.instantiate("R")
    with c.BlockBuilder() as a, c.BlockBuilder() as b:
        with pytest.raises(ValueError, match="allocation"):
            a.instantiate("R", Hook(lambda _: detached))
        first = a.instantiate("R", spec)
        with pytest.raises(ValueError, match="allocation"):
            a.instantiate("S", Hook(lambda _: first))
        with pytest.raises(ValueError, match="allocation"):
            b.instantiate("R", Hook(lambda _: first))
        second = b.instantiate("R", spec)
        assert first.path == second.path
        assert first.identity is not second.identity
        assert_registered(a, first)
        assert_registered(b, second)
    with c.BlockBuilder() as b:
        with pytest.raises(ValueError, match="allocation"):
            b.instantiate("R", Hook(lambda _: second))


def test_delegation_returns_exact_occurrence_and_only_registers_returned():
    spec = c.ResistorSpec(10 * kOhm)
    allocated = []

    class Delegate:
        def instantiate(self, name):
            allocated.append(spec.instantiate("DISCARDED"))
            allocated.append(spec.instantiate(name))
            return allocated[-1]

    with c.BlockBuilder() as builder:
        r = builder.instantiate("R", Delegate())
        assert r is allocated[-1]
        assert r.definition is spec
        assert_registered(builder, r)
        with pytest.raises(ValueError, match="allocation"):
            builder.instantiate("DISCARDED", Hook(lambda _: allocated[0]))
        assert_registered(builder, r, builder.instantiate("DISCARDED", spec))


@pytest.mark.parametrize("invalid", [None, object(), 42, Hook(lambda _: 42)])
def test_unsupported_hook_or_result(invalid):
    with c.BlockBuilder() as builder:
        with pytest.raises(TypeError):
            builder.instantiate("R", invalid)
        assert_registered(builder)
        assert_registered(builder, builder.instantiate("R", c.ResistorSpec(10 * kOhm)))


def test_independent_structural_occurrence_is_unsupported():
    @dataclass(frozen=True)
    class Other:
        ports: c.NonPolarizedPorts

    with c.BlockBuilder() as builder:
        with pytest.raises(TypeError):
            builder.instantiate(
                "R", Hook(lambda n: Other(c.ResistorSpec(10 * kOhm).instantiate(n).ports))
            )
        assert_registered(builder)


def test_hook_exception_restores_frame_and_exceptional_exit_closes():
    spec = c.ResistorSpec(10 * kOhm)
    escaped = []

    class Aborted(Exception):
        pass

    def abort(name):
        escaped.append(spec.instantiate(name))
        raise Aborted("original")

    builder = c.BlockBuilder()
    with pytest.raises(Aborted, match="original"):
        with builder:
            with pytest.raises(Aborted, match="original"):
                builder.instantiate("R", Hook(abort))
            assert_registered(builder)
            with pytest.raises(ValueError, match="allocation"):
                builder.instantiate("R", Hook(lambda _: escaped[0]))
            assert_registered(builder, builder.instantiate("R", spec))
            raise Aborted("original")
    assert_registered(builder)
    with pytest.raises(RuntimeError):
        builder.instantiate("S", spec)


@pytest.mark.parametrize(
    "attack",
    [
        "name",
        "path",
        "identity",
        "definition",
        "interface",
        "swap",
        "foreign",
        "foreign_and_inspection",
        "invalid_leaf",
        "missing_path",
        "duplicate_path",
        "address",
        "port_identity",
        "children",
        "nets",
        "opens",
        "port_bindings",
    ],
)
def test_mutated_trusted_occurrence_rejected_atomically(attack):
    spec = c.ResistorSpec(10 * kOhm)
    foreign = spec.instantiate("R").ports.a
    returned = []

    def corrupt(name):
        r = spec.instantiate(name)
        match attack:
            case "name":
                object.__setattr__(r, "name", "OTHER")
            case "path":
                object.__setattr__(r, "path", ("OTHER",))
            case "identity":
                object.__setattr__(r, "identity", object())
            case "definition":
                object.__setattr__(r, "definition", c.IdealComparatorSpec())
            case "interface":
                object.__setattr__(r, "ports", c.NonPolarizedPorts(r.ports.a, r.ports.b))
            case "swap":
                a, b = r.ports.a, r.ports.b
                object.__setattr__(r.ports, "a", b)
                object.__setattr__(r.ports, "b", a)
            case "foreign" | "foreign_and_inspection":
                object.__setattr__(r.ports, "a", foreign)
                if attack == "foreign_and_inspection":
                    object.__setattr__(r, "local_ports", ((("a",), foreign), r.local_ports[1]))
            case "invalid_leaf":
                object.__setattr__(r.ports, "a", "not a port")
            case "missing_path":
                object.__setattr__(r, "local_ports", r.local_ports[:1])
            case "duplicate_path":
                object.__setattr__(r, "local_ports", (r.local_ports[0],) * 2)
            case "address":
                object.__setattr__(r.ports.a, "address", (name, "b"))
            case "port_identity":
                object.__setattr__(r.ports.a, "identity", r.ports.b.identity)
            case "children":
                object.__setattr__(r, "children", (spec.instantiate("OTHER"),))
            case "nets":
                object.__setattr__(r, "nets", (object(),))
            case "opens":
                object.__setattr__(r, "opens", (r.ports.a,))
            case "port_bindings":
                object.__setattr__(r, "port_bindings", ((("a",), "net"),))
        returned.append(r)
        return r

    with c.BlockBuilder() as builder:
        existing = builder.instantiate("EXISTING", spec)
        with pytest.raises(ValueError, match="R"):
            builder.instantiate("R", Hook(corrupt))
        assert returned, "hook must reach registration with the malformed occurrence"
        assert_registered(builder, existing)
        assert_registered(builder, existing, builder.instantiate("R", spec))


def test_nested_invocations_and_reentrancy():
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as outer, c.BlockBuilder() as inner:

        def delegate(name):
            with pytest.raises(RuntimeError):
                outer.instantiate("OTHER", spec)
            with pytest.raises(RuntimeError):
                outer.__exit__(None, None, None)
            nested = inner.instantiate(name, spec)
            assert_registered(inner, nested)
            return spec.instantiate(name)

        r = outer.instantiate("R", Hook(delegate))
        assert_registered(outer, r)
        with pytest.raises(ValueError, match="allocation"):
            outer.instantiate("OTHER", Hook(lambda _: inner._occurrences["R"].occurrence))
        assert_registered(outer, r, outer.instantiate("OTHER", spec))


def test_nested_failure_restores_outer_frame():
    spec = c.ResistorSpec(10 * kOhm)

    def fail(name):
        spec.instantiate(name)
        raise LookupError("nested")

    def delegate(name):
        with c.BlockBuilder() as inner:
            with pytest.raises(LookupError, match="nested"):
                inner.instantiate(name, Hook(fail))
            assert_registered(inner)
        return spec.instantiate(name)

    with c.BlockBuilder() as outer:
        assert_registered(outer, outer.instantiate("R", Hook(delegate)))


def test_concurrent_invocations_isolate_allocations():
    spec = c.ResistorSpec(10 * kOhm)
    barrier = Barrier(2, timeout=5)
    allocated = [None, None]

    def construct(i):
        def delegate(name):
            r = spec.instantiate(name)
            allocated[i] = r
            barrier.wait()
            return r

        with c.BlockBuilder() as builder:
            r = builder.instantiate("R", Hook(delegate))
            assert_registered(builder, r)
            with c.BlockBuilder() as other:
                with pytest.raises(ValueError, match="allocation"):
                    other.instantiate("R", Hook(lambda _: allocated[1 - i]))
                assert_registered(other)
            return r

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(construct, i) for i in range(2)]
        r, s = [f.result(timeout=10) for f in futures]
    assert r.path == s.path
    assert r.identity is not s.identity
    assert {p.identity for _, p in r.local_ports}.isdisjoint(p.identity for _, p in s.local_ports)


def test_noncallable_hook_and_occurrence_as_definition():
    class Noncallable:
        instantiate = 42

    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as builder:
        for invalid in (Noncallable(), spec.instantiate("R"), spec.instantiate("R").ports.a):
            with pytest.raises(TypeError):
                builder.instantiate("R", invalid)
            assert_registered(builder)


@pytest.mark.parametrize("copy_occurrence", [copy, deepcopy])
def test_copied_cached_occurrence_has_no_fresh_provenance(copy_occurrence):
    spec = c.ResistorSpec(10 * kOhm)
    detached = spec.instantiate("R")
    with c.BlockBuilder() as builder:
        with pytest.raises(ValueError, match="allocation"):
            builder.instantiate("R", Hook(lambda _: copy_occurrence(detached)))
        assert_registered(builder, builder.instantiate("R", spec))


def test_replace_cannot_forge_occurrence_within_invocation():
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as builder:
        with pytest.raises(TypeError, match="InitVar"):
            builder.instantiate("R", Hook(lambda n: replace(spec.instantiate(n), name="OTHER")))
        assert_registered(builder, builder.instantiate("R", spec))


def test_wrong_requested_name_is_rejected():
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as builder:
        with pytest.raises(ValueError, match="R"):
            builder.instantiate("R", Hook(lambda _: spec.instantiate("OTHER")))
        assert_registered(builder, builder.instantiate("R", spec))


def test_inspection_cannot_use_equality_to_impersonate_exact_endpoint():
    spec = c.ResistorSpec(10 * kOhm)

    class EqualToAnything:
        def __eq__(self, other):
            return True

    def corrupt(name):
        occurrence = spec.instantiate(name)
        object.__setattr__(
            occurrence,
            "local_ports",
            ((("a",), EqualToAnything()), occurrence.local_ports[1]),
        )
        return occurrence

    with c.BlockBuilder() as builder:
        with pytest.raises(ValueError, match="R"):
            builder.instantiate("R", Hook(corrupt))
        assert_registered(builder, builder.instantiate("R", spec))
