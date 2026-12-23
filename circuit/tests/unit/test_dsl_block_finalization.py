"""Local block declaration snapshots and detached materialization."""

from dataclasses import dataclass, replace

import pytest
from dimensional import kOhm

import circuit as c

pytestmark = pytest.mark.requires_local_block


@dataclass(frozen=True)
class DividerPorts:
    vin: c.Port
    out: c.Port
    gnd: c.Port


def test_finalized_divider_retains_topology_and_fresh_identities():
    spec = c.ResistorSpec(10 * kOhm)
    with c.BlockBuilder() as b:
        r1 = b.instantiate("R1", spec)
        r2 = b.instantiate("R2", spec)
        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, r2.ports.a)
        gnd = b.net("gnd", r2.ports.b)
        interface = DividerPorts(b.expose(vin), b.expose(out), b.expose(gnd))
        block = b.build(ports=interface)
        with pytest.raises(RuntimeError):
            b.instantiate("R3", spec)
    assert not hasattr(block, "ports")
    roots = [block.instantiate("VD") for _ in range(2)]
    for root in roots:
        assert root.definition is block
        assert root.path == ("VD",)
        assert tuple(child.path for child in root.children) == (("VD", "R1"), ("VD", "R2"))
        first, second = root.children
        assert first.definition == second.definition == spec
        assert dict(root.port_bindings) == {("vin",): "vin", ("out",): "out", ("gnd",): "gnd"}
        assert dict(root.local_ports) == {
            ("vin",): root.ports.vin,
            ("out",): root.ports.out,
            ("gnd",): root.ports.gnd,
        }
        assert {net.name: tuple(p.address for p in net.endpoints) for net in root.nets} == {
            "vin": (("VD", "R1", "a"),),
            "out": (("VD", "R1", "b"), ("VD", "R2", "a")),
            "gnd": (("VD", "R2", "b"),),
        }
        assert not root.opens

    def identities(root):
        occurrences = (root, *root.children)
        return (
            {node.identity for node in occurrences}
            | {p.identity for node in occurrences for _, p in node.local_ports}
            | {net.identity for net in root.nets}
        )

    assert identities(roots[0]).isdisjoint(identities(roots[1]))
    assert r1.identity not in identities(roots[0])
    assert out.identity not in identities(roots[0])


def test_failed_finalization_can_be_repaired_and_consumes_only_on_success():
    with c.BlockBuilder() as b:
        r = b.instantiate("R", c.ResistorSpec(10 * kOhm))
        n = b.net("n", r.ports.a)
        p = b.expose(n)
        with pytest.raises(ValueError, match="R"):
            b.build(ports=p)
        b.no_connect(r.ports.b)
        with pytest.raises(ValueError):
            b.build(ports=r.ports.a)
        block = b.build(ports=p)
        with pytest.raises(RuntimeError):
            b.build(ports=p)
    instance = block.instantiate("ROOT")
    assert instance.ports.address == ("ROOT",)
    assert instance.opens[0].address == ("ROOT", "R", "b")


def test_export_reuse_preserves_every_path_and_separate_identity():
    @dataclass(frozen=True)
    class Pair:
        a: c.Port
        b: c.Port

    with c.BlockBuilder() as b:
        r = b.instantiate("R", c.ResistorSpec(10 * kOhm))
        n = b.net("n", r.ports.a)
        b.no_connect(r.ports.b)
        export = b.expose(n)
        block = b.build(ports=Pair(export, export))
    instance = block.instantiate("ROOT")
    assert instance.ports.a.address == ("ROOT", "a")
    assert instance.ports.b.address == ("ROOT", "b")
    assert instance.ports.a.identity is not instance.ports.b.identity
    assert dict(instance.port_bindings) == {("a",): "n", ("b",): "n"}


def test_mutable_delegating_hook_and_original_interface_do_not_change_snapshot():
    @dataclass(frozen=True)
    class Interface:
        pin: c.Port

    class Delegate:
        calls = 0
        spec = c.ResistorSpec(10 * kOhm)

        def instantiate(self, name):
            self.calls += 1
            return self.spec.instantiate(name)

    hook = Delegate()
    with c.BlockBuilder() as b:
        r = b.instantiate("R", hook)
        n = b.net("n", r.ports.a)
        b.no_connect(r.ports.b)
        interface = Interface(b.expose(n))
        block = b.build(ports=interface)
    hook.spec = c.ResistorSpec(20 * kOhm)
    object.__setattr__(interface, "pin", object())
    # Even a deliberately bypassed frozen specification must not rewrite the template.
    object.__setattr__(r.definition, "resistance", 30 * kOhm)
    root = block.instantiate("ROOT")
    assert hook.calls == 1
    assert root.children[0].definition.resistance == 10 * kOhm
    assert root.ports.pin.address == ("ROOT", "pin")
    object.__setattr__(root.children[0].definition, "resistance", 40 * kOhm)
    assert block.instantiate("ROOT").children[0].definition.resistance == 10 * kOhm


@pytest.mark.parametrize("kind", ["endpoint", "net", "export"])
def test_finalization_revalidates_trusted_records(kind):
    with c.BlockBuilder() as b:
        r = b.instantiate("R", c.ResistorSpec(10 * kOhm))
        n = b.net("n", r.ports.a)
        b.no_connect(r.ports.b)
        p = b.expose(n)
        if kind == "endpoint":
            object.__setattr__(r.ports.a, "address", ("R", "b"))
        elif kind == "net":
            object.__setattr__(n, "endpoints", (r.ports.b,))
        else:
            object.__setattr__(p, "identity", object())
        with pytest.raises(ValueError):
            b.build(ports=p)


def test_block_constructor_authority_cannot_be_forwarded():
    with c.BlockBuilder() as b:
        block = b.build(ports=())
    with pytest.raises((ValueError, TypeError)):
        replace(block)


def test_custom_instance_allocation_cannot_reuse_published_interface():
    @dataclass(frozen=True)
    class Cached:
        pin: c.Port

        def __new__(cls, *args, **kwargs):
            if not hasattr(cls, "cached"):
                cls.cached = object.__new__(cls)
            return cls.cached

    with c.BlockBuilder() as b:
        r = b.instantiate("R", c.ResistorSpec(10 * kOhm))
        n = b.net("n", r.ports.a)
        b.no_connect(r.ports.b)
        p = b.expose(n)
        with pytest.raises(TypeError, match="allocation"):
            b.build(ports=Cached(p))
        # Failure leaves the valid declaration available for repair.
        assert b.build(ports=p).instantiate("ROOT").ports.address == ("ROOT",)


def test_reentrant_interface_constructor_cannot_change_builder_state():
    with c.BlockBuilder() as b:
        r = b.instantiate("R", c.ResistorSpec(10 * kOhm))
        n = b.net("n", r.ports.a)
        b.no_connect(r.ports.b)
        p = b.expose(n)

        @dataclass(frozen=True)
        class Reentrant:
            pin: c.Port

            def __post_init__(self):
                if self.pin.address[:1] == ("$validation",):
                    b.instantiate("NEW", c.ResistorSpec(10 * kOhm))

        with pytest.raises(ValueError, match="constructor"):
            b.build(ports=Reentrant(p))
        assert b.build(ports=p).instantiate("ROOT").children[0].name == "R"


def test_snapshot_rejects_unknown_primitive_subclass_and_mutable_metadata():
    class CustomResistor(c.ResistorSpec):
        pass

    for spec in (CustomResistor(10 * kOhm), c.DiodeSpec(part=["mutable"])):
        with c.BlockBuilder() as b:
            r = b.instantiate("R", spec)
            for _, port in r.local_ports:
                b.no_connect(port)
            with pytest.raises(TypeError, match="Unsupported"):
                b.build(ports=())
