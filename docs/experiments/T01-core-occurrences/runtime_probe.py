"""Asserted runtime checks for T01 occurrence identity and construction."""

from typing import TypeAliasType

from t01_model import (
    BJTPorts,
    Block,
    BlockInstance,
    BlockBuilder,
    ConstructionError,
    DividerPorts,
    InductorSpec,
    NonPolarizedPorts,
    PairingError,
    Port,
    Reified,
    Resistor,
    ResistorSpec,
    _make_reified,
    endpoint_path,
    voltage_divider,
)


def main() -> None:
    spec = ResistorSpec(1_000.0)

    # Two instantiations of one specification: fresh occurrences, fresh
    # endpoints, equal nominal definition.
    with BlockBuilder() as first:
        r1 = first.instantiate("R1", spec)
        r2 = first.instantiate("R2", spec)
    assert r1 is not r2
    assert r1.identity is not r2.identity
    assert r1.definition is spec
    assert r1.definition is r2.definition
    assert r1.definition == r2.definition
    assert r1.ports.a is not r2.ports.a
    assert r1.ports.a != r2.ports.a
    assert r1.ports.a.identity is not r2.ports.a.identity
    assert r1.ports.b.identity is not r2.ports.b.identity
    assert r1.path == ("R1",)
    assert r2.path == ("R2",)

    # Two instantiations of one block: fresh occurrence, public endpoints and
    # descendant occurrences while retaining the block definition.
    divider = voltage_divider(spec, spec)
    with BlockBuilder() as second:
        left = second.instantiate("LEFT", divider)
        right = second.instantiate("RIGHT", divider)
    assert left is not right
    assert left.identity is not right.identity
    assert left.definition is divider
    assert left.definition is right.definition
    assert left.definition == right.definition
    assert left.ports.vin.identity is not right.ports.vin.identity
    assert left.ports.out.identity is not right.ports.out.identity
    assert left.ports.gnd.identity is not right.ports.gnd.identity
    assert left.ports.vin != right.ports.vin
    assert type(left.ports) is DividerPorts
    assert left.ports.vin.name == "vin"
    assert left.ports.out.name == "out"
    assert left.ports.gnd.name == "gnd"
    assert left.path == ("LEFT",)
    assert right.path == ("RIGHT",)
    assert len(left.children) == len(right.children) == 2
    left_r1 = left.children[0]
    right_r1 = right.children[0]
    assert isinstance(left.children[1], Reified)
    assert left.children[1].name == "R2"
    assert isinstance(left_r1, Reified)
    assert isinstance(right_r1, Reified)
    assert left_r1.name == right_r1.name == "R1"
    assert left_r1.path == ("LEFT", "R1")
    assert right_r1.path == ("RIGHT", "R1")
    assert left_r1.identity is not right_r1.identity
    assert left_r1.definition == right_r1.definition
    assert endpoint_path(left_r1, left_r1.ports.a) == "LEFT.R1.a"
    assert endpoint_path(right_r1, right_r1.ports.a) == "RIGHT.R1.a"
    assert left_r1.ports.a.identity is not right_r1.ports.a.identity
    assert left_r1.ports.a != right_r1.ports.a

    # Independent builds: deterministic paths, no shared occurrence or endpoint
    # identity. Equality of independently built blocks is not semantic
    # equivalence because Port equality includes its scoped identity token.
    independent_one = voltage_divider(spec, spec)
    independent_two = voltage_divider(spec, spec)
    assert independent_one is not independent_two
    assert independent_one != independent_two
    with BlockBuilder() as third:
        one = third.instantiate("VD", independent_one)
    with BlockBuilder() as fourth:
        two = fourth.instantiate("VD", independent_two)
    assert one.identity is not two.identity
    assert one.definition is independent_one
    assert two.definition is independent_two
    assert one.definition is not two.definition
    assert one.path == two.path == ("VD",)
    one_r1 = one.children[0]
    two_r1 = two.children[0]
    assert isinstance(one_r1, Reified)
    assert isinstance(two_r1, Reified)
    assert one_r1.path == two_r1.path == ("VD", "R1")
    assert one_r1.definition == two_r1.definition
    assert endpoint_path(one_r1, one_r1.ports.a) == "VD.R1.a"
    assert endpoint_path(two_r1, two_r1.ports.a) == "VD.R1.a"
    assert one_r1.identity is not two_r1.identity
    assert one_r1.ports.a.identity is not two_r1.ports.a.identity
    assert one_r1.ports.a != two_r1.ports.a
    assert one.ports.vin.identity is not two.ports.vin.identity
    assert one.ports.vin != two.ports.vin

    # Aliases are typing constructs, not constructors or runtime classes.
    assert isinstance(Resistor, TypeAliasType)
    assert isinstance(BlockInstance, TypeAliasType)
    for alias in (Resistor, BlockInstance):
        try:
            alias()
        except TypeError:
            pass
        else:
            raise AssertionError("type alias unexpectedly callable")
    try:
        isinstance(r1, Resistor)
    except TypeError:
        pass
    else:
        raise AssertionError("type alias unexpectedly usable in isinstance")

    # Discrimination uses the runtime class and the definition's nominal type.
    assert isinstance(r1, Reified)
    assert type(r1) is Reified
    assert isinstance(left, Reified)
    assert isinstance(left.definition, Block)
    inductor = InductorSpec(0.001).instantiate("L1")
    assert isinstance(inductor, Reified)
    assert type(inductor) is type(r1) is Reified
    assert isinstance(inductor.definition, InductorSpec)
    assert not isinstance(inductor.definition, ResistorSpec)
    assert isinstance(r1.definition, ResistorSpec)
    assert not isinstance(r1.definition, InductorSpec)

    # Construction validation: no public unchecked Reified factory, and the
    # trusted private hook rejects a forged D/P pairing.
    forged_ports = BJTPorts(Port("base"), Port("collector"), Port("emitter"))
    good_ports = NonPolarizedPorts(Port("a"), Port("b"))
    try:
        Reified("R1", spec, good_ports)
    except ConstructionError:
        pass
    else:
        raise AssertionError("untrusted Reified construction was accepted")
    try:
        _make_reified("Q1", spec, forged_ports)
    except PairingError as error:
        assert "NonPolarizedPorts" in str(error)
        assert "BJTPorts" in str(error)
    else:
        raise AssertionError("trusted hook accepted a forged D/P pair")
    try:
        _make_reified("BAD", divider, forged_ports)
    except PairingError as error:
        assert "DividerPorts" in str(error)
        assert "BJTPorts" in str(error)
    else:
        raise AssertionError("trusted hook accepted a forged block/port pair")
    try:
        _make_reified("X", object(), good_ports)
    except PairingError:
        pass
    else:
        raise AssertionError("trusted hook accepted a definition without ports")

    print(
        "runtime: identity, path, alias, discrimination, and forged-pair "
        "assertions passed"
    )


if __name__ == "__main__":
    main()
