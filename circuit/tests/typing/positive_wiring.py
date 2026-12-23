"""Typed local net, open and export authoring without finalization."""

from typing import assert_type

from dimensional import kOhm

from circuit import BlockBuilder, Net, NonPolarizedPorts, Port, ResistorSpec


def local_wiring() -> None:
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", ResistorSpec(10 * kOhm))
        r2 = b.instantiate("R2", r1.definition)
        n = b.net("out", r1.ports.b, r2.ports.a)
        assert_type(n, Net)
        assert_type(n.name, str)
        assert_type(n.identity, object)
        assert_type(n.endpoints, tuple[Port, ...])
        assert_type(b.no_connect(r1.ports.a), None)
        b.no_connect(r2.ports.b)
        exported = b.expose(n)
        assert_type(exported, Port)
        assert_type(NonPolarizedPorts(exported, b.expose(n)), NonPolarizedPorts)
