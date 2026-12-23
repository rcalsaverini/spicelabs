"""Composite allocation provenance and hierarchy snapshot regressions."""

import sys
from contextvars import copy_context
from dataclasses import dataclass

import pytest
from dimensional import kOhm

import circuit as c

pytestmark = pytest.mark.requires_hierarchy


@dataclass(frozen=True)
class Interface:
    pin: c.Port


def leaf_block():
    with c.BlockBuilder() as b:
        r = b.instantiate("R", c.ResistorSpec(10 * kOhm))
        n = b.net("n", r.ports.a)
        b.no_connect(r.ports.b)
        return b.build(ports=Interface(b.expose(n)))


def wrapper(child):
    with c.BlockBuilder() as b:
        r = b.instantiate("CHILD", child)
        n = b.net("n", r.ports.pin)
        return b.build(ports=Interface(b.expose(n)))


def test_cached_composite_with_same_name_is_rejected_and_name_remains_free():
    block = leaf_block()

    class Cache:
        def __init__(self):
            self.occurrence = None

        def instantiate(self, name):
            if self.occurrence is None:
                self.occurrence = block.instantiate(name)
            return self.occurrence

    cache = Cache()
    with c.BlockBuilder() as first, c.BlockBuilder() as second:
        r = first.instantiate("X", cache)
        with pytest.raises(ValueError, match="allocation"):
            second.instantiate("X", cache)
        s = second.instantiate("X", block)
        assert s.path == r.path
        assert s.identity is not r.identity
        assert s.children[0].identity is not r.children[0].identity


@pytest.mark.parametrize("change", ["descendant", "net", "opens", "binding", "interface"])
def test_corrupted_composite_is_rejected_atomically(change):
    block = leaf_block()

    class Corrupt:
        def instantiate(self, name):
            occurrence = block.instantiate(name)
            match change:
                case "descendant":
                    object.__setattr__(occurrence.children[0], "path", ("wrong",))
                case "net":
                    object.__setattr__(occurrence.nets[0], "endpoints", ())
                case "opens":
                    object.__setattr__(occurrence, "opens", ())
                case "binding":
                    object.__setattr__(occurrence, "port_bindings", ((("pin",), "missing"),))
                case "interface":
                    object.__setattr__(occurrence.ports, "pin", occurrence.children[0].ports.a)
            return occurrence

    with c.BlockBuilder() as b:
        with pytest.raises(ValueError):
            b.instantiate("X", Corrupt())
        valid = b.instantiate("X", block)
        b.no_connect(valid.ports.pin)
        parent = b.build(ports=())
    assert parent.instantiate("ROOT").children[0].children[0].path == ("ROOT", "X", "R")


def test_materialized_descendant_is_not_a_fresh_immediate_allocation():
    block = leaf_block()

    class Descendant:
        def instantiate(self, name):
            return block.instantiate("PARENT").children[0]

    with c.BlockBuilder() as b:
        with pytest.raises(ValueError, match="allocation"):
            b.instantiate("R", Descendant())
        r = b.instantiate("R", c.ResistorSpec(10 * kOhm))
        assert r.path == ("R",)


def test_shared_child_definition_rematerializes_each_branch():
    block = leaf_block()
    with c.BlockBuilder() as b:
        for name in ("A", "B"):
            occurrence = b.instantiate(name, block)
            b.no_connect(occurrence.ports.pin)
        parent = b.build(ports=())
    first, second = parent.instantiate("ROOT").children
    assert first.definition is second.definition is block
    assert first.children[0].path == ("ROOT", "A", "R")
    assert second.children[0].path == ("ROOT", "B", "R")
    assert first.children[0].ports.a.identity is not second.children[0].ports.a.identity


def test_mutable_composite_factory_is_not_reinvoked():
    class Factory:
        calls = 0
        block = leaf_block()

        def instantiate(self, name):
            self.calls += 1
            return self.block.instantiate(name)

    factory = Factory()
    with c.BlockBuilder() as b:
        instance = b.instantiate("X", factory)
        b.no_connect(instance.ports.pin)
        parent = b.build(ports=())
    factory.block = wrapper(leaf_block())
    for _ in range(2):
        r = parent.instantiate("ROOT").children[0]
        assert r.definition is instance.definition
        assert r.children[0].path == ("ROOT", "X", "R")
    assert factory.calls == 1


def test_materialization_depth_is_independent_of_python_recursion_limit():
    block = leaf_block()
    depth = 140
    for _ in range(depth):
        block = wrapper(block)
    previous = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(100)
        root = block.instantiate("ROOT")
    finally:
        sys.setrecursionlimit(previous)
    current = root
    for _ in range(depth):
        current = current.children[0]
    assert current.children[0].path == ("ROOT", *("CHILD",) * depth, "R")


def test_changed_nested_nominal_interface_cannot_be_registered():
    @dataclass(frozen=True)
    class Inner:
        pin: c.Port

    @dataclass(frozen=True)
    class Other:
        pin: c.Port

    @dataclass(frozen=True)
    class Outer:
        inner: Inner

    with c.BlockBuilder() as b:
        r = b.instantiate("R", c.ResistorSpec(10 * kOhm))
        n = b.net("n", r.ports.a)
        b.no_connect(r.ports.b)
        block = b.build(ports=Outer(Inner(b.expose(n))))

    class Corrupt:
        def instantiate(self, name):
            r = block.instantiate(name)
            object.__setattr__(r.ports, "inner", Other(r.ports.inner.pin))
            return r

    with c.BlockBuilder() as b:
        with pytest.raises(ValueError):
            b.instantiate("X", Corrupt())
        child = b.instantiate("X", block)
        assert isinstance(child.ports.inner, Inner)


def test_cyclic_finalized_template_rejected_without_recursion():
    inner = leaf_block()
    outer = wrapper(inner)
    declaration = outer._children[0]
    # Deliberately bypass the immutable declaration's guard to model corruption.
    object.__setattr__(declaration, "block", outer)
    with pytest.raises(ValueError, match="Cyclic"):
        outer.instantiate("ROOT")
    assert leaf_block().instantiate("INDEPENDENT").children[0].name == "R"


def test_expand_budget_failure_restores_builder_for_retry():
    class Fresh:
        def instantiate(self, name):
            with c.BlockBuilder() as b:
                child = b.instantiate("NEXT", Fresh())
                b.no_connect(child.ports.pin)
                return b.build(ports=()).instantiate(name)

    with c.BlockBuilder() as b:
        with pytest.raises(ValueError, match="budget"):
            b.instantiate("X", Fresh())
        result = b.instantiate("X", leaf_block())
        b.no_connect(result.ports.pin)
        assert b.build(ports=()).instantiate("ROOT").children[0].name == "X"


@pytest.mark.parametrize("corruption", ["overlap", "missing_endpoint", "duplicate_child"])
def test_invalid_captured_template_explicitly_rejected(corruption):
    block = leaf_block()
    if corruption == "overlap":
        net = block._nets[0]
        object.__setattr__(net, "endpoints", net.endpoints * 2)
    elif corruption == "missing_endpoint":
        object.__setattr__(block, "_opens", (("R", "missing"),))
    else:
        object.__setattr__(block, "_children", block._children * 2)
    with pytest.raises(ValueError):
        block.instantiate("ROOT")


def test_inactive_copied_frame_cannot_hide_an_active_recursive_ancestor():
    block = leaf_block()
    contexts = []

    class CaptureContext:
        def instantiate(self, name):
            contexts.append(copy_context())
            return c.ResistorSpec(10 * kOhm).instantiate(name)

    class Outer:
        def instantiate(self, name):
            with c.BlockBuilder() as inner:
                inner.instantiate("R", CaptureContext())

            def reenter():
                with c.BlockBuilder() as nested:
                    nested.instantiate("X", self)

            with pytest.raises(ValueError, match="recursive definition"):
                contexts[-1].run(reenter)
            return block.instantiate(name)

    with c.BlockBuilder() as b:
        r = b.instantiate("X", Outer())
        b.no_connect(r.ports.pin)
        assert b.build(ports=()).instantiate("ROOT").children[0].name == "X"
