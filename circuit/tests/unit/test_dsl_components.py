"""Component specification contracts from DSL §§4, 5, 8, 9 and 12."""

from __future__ import annotations

from copy import copy, deepcopy
from dataclasses import FrozenInstanceError, replace

import pytest
from dimensional import Ohm, V, kOhm, mA, mH, mW, nF, uF

import circuit as c

# Factory names are resolved at test execution so this suite can be collected
# before the DSL public surface is implemented.
COMPONENTS = [
    ("ResistorSpec", (10 * kOhm,), "NonPolarizedPorts", ("a", "b")),
    ("InductorSpec", (10 * mH,), "NonPolarizedPorts", ("a", "b")),
    ("CeramicCapacitorSpec", (100 * nF,), "NonPolarizedPorts", ("a", "b")),
    ("FilmCapacitorSpec", (1 * uF,), "NonPolarizedPorts", ("a", "b")),
    ("BipolarElectrolyticCapacitorSpec", (10 * uF,), "NonPolarizedPorts", ("a", "b")),
    (
        "PolarizedElectrolyticCapacitorSpec",
        (10 * uF,),
        "PolarizedPorts",
        ("positive", "negative"),
    ),
    ("DiodeSpec", (), "DiodePorts", ("anode", "cathode")),
    ("NPNTransistorSpec", (), "BJTPorts", ("base", "collector", "emitter")),
    ("PNPTransistorSpec", (), "BJTPorts", ("base", "collector", "emitter")),
    ("IncandescentLampSpec", (), "NonPolarizedPorts", ("a", "b")),
    (
        "IdealOpAmpSpec", (), "OpAmpPorts",
        ("non_inverting", "inverting", "out", "vplus", "vminus"),
    ),
    (
        "OpAmpSpec", ("TL072",), "OpAmpPorts",
        ("non_inverting", "inverting", "out", "vplus", "vminus"),
    ),
    (
        "IdealComparatorSpec", (), "ComparatorPorts",
        ("non_inverting", "inverting", "out", "vcc", "gnd"),
    ),
    (
        "ComparatorSpec", ("LM393",), "ComparatorPorts",
        ("non_inverting", "inverting", "out", "vcc", "gnd"),
    ),
    (
        "NE555Spec", (), "Timer555Ports",
        ("vcc", "gnd", "trigger", "threshold", "reset", "control", "discharge", "out"),
    ),
    (
        "TimerLatchSpec", (), "TimerLatchPorts",
        ("trigger_set", "threshold_reset", "reset_n", "q", "qbar", "vcc", "gnd"),
    ),
    ("OutputBufferSpec", (), "BufferPorts", ("inp", "out", "vcc", "gnd")),
    ("ControlledSinkSpec", (), "ControlledSinkPorts", ("control", "drain", "gnd")),
]


@pytest.mark.parametrize(
    "spec_name,args,interface_name,terminal_names", COMPONENTS,
    ids=[row[0] for row in COMPONENTS],
)
def test_detached_primitive_occurrences_preserve_exact_type_and_fresh_identity(
    spec_name, args, interface_name, terminal_names,
) -> None:
    specification = getattr(c, spec_name)(*args)
    first = specification.instantiate("DEVICE")
    second = specification.instantiate("DEVICE")
    assert first.definition is specification
    assert type(first.ports) is getattr(c, interface_name)
    assert first.path == second.path == ("DEVICE",)
    assert first != second
    assert first.identity != second.identity
    assert tuple(path for path, _ in first.local_ports) == tuple(
        (name,) for name in terminal_names
    )
    for path, port in first.local_ports:
        assert port is getattr(first.ports, path[0])
        assert port.address == ("DEVICE", *path)
        assert isinstance(port, c.Port)
    assert len({port.identity for _, port in first.local_ports}) == len(terminal_names)
    assert {port.identity for _, port in first.local_ports}.isdisjoint(
        port.identity for _, port in second.local_ports
    )
    if len(terminal_names) == 2:
        assert first.ports.terminals == tuple(
            getattr(first.ports, name) for name in terminal_names
        )


@pytest.mark.requires_scope
@pytest.mark.parametrize(
    "spec_name,args,interface_name,terminal_names", COMPONENTS,
    ids=[row[0] for row in COMPONENTS],
)
def test_every_primitive_registers_its_exact_interface(
    spec_name, args, interface_name, terminal_names,
) -> None:
    specification = getattr(c, spec_name)(*args)
    with c.BlockBuilder() as builder:
        occurrence = builder.instantiate("PART", specification)
        assert occurrence.definition is specification
        assert type(occurrence.ports) is getattr(c, interface_name)
        assert occurrence.path == ("PART",)
        assert tuple(path for path, _ in occurrence.local_ports) == tuple(
            (name,) for name in terminal_names
        )
        for path, port in occurrence.local_ports:
            assert port is getattr(occurrence.ports, path[0])
            assert port.address == ("PART", *path)
        assert len({port.identity for _, port in occurrence.local_ports}) == len(terminal_names)


@pytest.mark.parametrize("operation", [copy, deepcopy])
def test_copying_an_immutable_occurrence_does_not_allocate_another_identity(operation) -> None:
    occurrence = c.ResistorSpec(10 * kOhm).instantiate("R")
    assert operation(occurrence) is occurrence
    assert operation(occurrence.ports.a) is occurrence.ports.a


def test_detached_occurrences_and_ports_reject_untrusted_reconstruction() -> None:
    occurrence = c.ResistorSpec(10 * kOhm).instantiate("R")
    with pytest.raises((TypeError, ValueError)):
        replace(occurrence, name="OTHER")
    with pytest.raises((TypeError, ValueError)):
        replace(occurrence, definition=c.IdealComparatorSpec())
    with pytest.raises((TypeError, ValueError)):
        replace(occurrence.ports.a, address=("OTHER", "a"))
    with pytest.raises((TypeError, ValueError)):
        c.Reified(
            name=occurrence.name,
            definition=occurrence.definition,
            ports=occurrence.ports,
            path=occurrence.path,
            local_ports=occurrence.local_ports,
        )
    with pytest.raises((TypeError, ValueError)):
        c.Port(("R", "a"))


@pytest.mark.parametrize("name", ["", "R.child", 1, None])
def test_detached_occurrence_requires_valid_local_name(name) -> None:
    specification = c.ResistorSpec(10 * kOhm)
    with pytest.raises((TypeError, ValueError), match="name"):
        specification.instantiate(name)


@pytest.mark.requires_local_block
@pytest.mark.parametrize(
    "spec_name,args,interface_name,terminal_names", COMPONENTS,
    ids=[row[0] for row in COMPONENTS],
)
def test_primitive_definition_reifies_exact_interface(
    spec_name, args, interface_name, terminal_names,
) -> None:
    spec = getattr(c, spec_name)(*args)
    equivalent_spec = getattr(c, spec_name)(*args)
    assert spec == equivalent_spec
    assert not hasattr(spec, "ports")

    with c.BlockBuilder() as builder:
        first = builder.instantiate("FIRST", spec)
        second = builder.instantiate("SECOND", spec)
        for occurrence in (first, second):
            assert occurrence.definition == spec
            assert type(occurrence.definition) is type(spec)
            assert type(occurrence.ports) is getattr(c, interface_name)
            assert {path for path, _ in occurrence.local_ports} == {
                (name,) for name in terminal_names
            }
            for terminal in terminal_names:
                port = getattr(occurrence.ports, terminal)
                assert isinstance(port, c.Port)
                assert dict(occurrence.local_ports)[(terminal,)] is port
                builder.no_connect(port)
        block = builder.build(ports=())

    assert first.identity != second.identity
    assert len({p.identity for o in (first, second) for _, p in o.local_ports}) == (
        2 * len(terminal_names)
    )
    root = block.instantiate("ROOT")
    assert len(root.children) == 2
    assert len(root.opens) == 2 * len(terminal_names)
    assert not root.nets


@pytest.mark.requires_local_block
@pytest.mark.parametrize(
    "spec_name,args,terminal_names",
    [
        ("ResistorSpec", (10 * kOhm,), ("a", "b")),
        ("InductorSpec", (1 * mH,), ("a", "b")),
        ("CeramicCapacitorSpec", (100 * nF,), ("a", "b")),
        ("FilmCapacitorSpec", (1 * uF,), ("a", "b")),
        ("BipolarElectrolyticCapacitorSpec", (10 * uF,), ("a", "b")),
        ("PolarizedElectrolyticCapacitorSpec", (10 * uF,), ("positive", "negative")),
        ("DiodeSpec", (), ("anode", "cathode")),
        ("IncandescentLampSpec", (), ("a", "b")),
    ],
)
def test_structural_two_terminal_accessor_preserves_terminal_order(
    spec_name, args, terminal_names,
) -> None:
    with c.BlockBuilder() as builder:
        occurrence = builder.instantiate("DUT", getattr(c, spec_name)(*args))
        assert occurrence.ports.terminals == tuple(
            getattr(occurrence.ports, name) for name in terminal_names
        )
        for port in occurrence.ports.terminals:
            builder.no_connect(port)
        builder.build(ports=())


@pytest.mark.requires_scope
@pytest.mark.parametrize("name", ["CapacitorSpec", "ElectrolyticCapacitorSpec"])
def test_capacitor_family_base_has_metadata_but_no_occurrence_interface(name) -> None:
    spec = getattr(c, name)(10 * uF)
    assert spec.capacitance == 10 * uF
    assert not hasattr(spec, "ports")
    assert not callable(getattr(spec, "instantiate", None))
    with c.BlockBuilder() as builder:
        with pytest.raises((TypeError, ValueError)):
            builder.instantiate("INVALID", spec)


@pytest.mark.requires_local_block
@pytest.mark.parametrize(
    "name,technology,polarized",
    [
        ("CeramicCapacitorSpec", "CapacitorSpec", False),
        ("FilmCapacitorSpec", "CapacitorSpec", False),
        ("BipolarElectrolyticCapacitorSpec", "ElectrolyticCapacitorSpec", False),
        ("PolarizedElectrolyticCapacitorSpec", "ElectrolyticCapacitorSpec", True),
    ],
)
def test_capacitor_technology_and_polarity_are_independent(name, technology, polarized):
    spec = getattr(c, name)(10 * uF, rated_voltage=50 * V, tolerance=0.05)
    unknown_ratings = getattr(c, name)(10 * uF)
    assert unknown_ratings.rated_voltage is None
    assert unknown_ratings.tolerance is None
    assert isinstance(spec, c.CapacitorSpec)
    assert isinstance(spec, getattr(c, technology))
    assert isinstance(spec, c.ElectrolyticCapacitorSpec) == ("Electrolytic" in name)
    with c.BlockBuilder() as builder:
        occurrence = builder.instantiate("C1", spec)
        assert isinstance(occurrence.ports, c.PolarizedPorts) == polarized
        assert isinstance(occurrence.ports, c.NonPolarizedPorts) == (not polarized)
        assert occurrence.definition.rated_voltage == 50 * V
        assert occurrence.definition.tolerance == 0.05
        for port in occurrence.ports.terminals:
            builder.no_connect(port)
        builder.build(ports=())


@pytest.mark.parametrize(
    "name,kwargs,expected",
    [
        ("ResistorSpec", {"resistance": 10 * kOhm}, {"tolerance": None, "rated_power": None}),
        ("InductorSpec", {"inductance": 10 * mH}, {"tolerance": None}),
        (
            "CeramicCapacitorSpec", {"capacitance": 100 * nF},
            {"rated_voltage": None, "tolerance": None, "dielectric": None},
        ),
        (
            "DiodeSpec", {},
            {"part": None, "max_reverse_voltage": None, "max_forward_current": None},
        ),
        ("IncandescentLampSpec", {}, {"part": None, "rated_voltage": None}),
    ],
)
def test_unknown_component_properties_remain_unknown(name, kwargs, expected) -> None:
    spec = getattr(c, name)(**kwargs)
    for field, value in expected.items():
        assert getattr(spec, field) is value


@pytest.mark.parametrize(
    "name,kwargs",
    [
        (
            "ResistorSpec",
            {"resistance": 10 * kOhm, "rated_power": 250 * mW, "tolerance": 0.05},
        ),
        ("InductorSpec", {"inductance": 10 * mH, "tolerance": 0.1}),
        (
            "CeramicCapacitorSpec",
            {
                "capacitance": 100 * nF, "rated_voltage": 50 * V,
                "tolerance": 0.1, "dielectric": "X7R",
            },
        ),
        (
            "DiodeSpec",
            {"part": "1N4148", "max_reverse_voltage": 100 * V, "max_forward_current": 200 * mA},
        ),
        ("NPNTransistorSpec", {"part": "BC547A"}),
        ("PNPTransistorSpec", {"part": "BC557A"}),
        ("OpAmpSpec", {"part": "TL072"}),
        ("ComparatorSpec", {"part": "LM393"}),
        ("IncandescentLampSpec", {"part": "lamp", "rated_voltage": 6 * V}),
        ("NE555Spec", {"part": "NE555"}),
    ],
)
def test_declared_component_metadata_is_preserved_and_read_only(name, kwargs) -> None:
    constructor = getattr(c, name)
    spec = constructor(**kwargs)
    assert spec == constructor(**kwargs)
    for field, expected in kwargs.items():
        assert getattr(spec, field) == expected
        with pytest.raises((AttributeError, FrozenInstanceError, TypeError)):
            setattr(spec, field, None)
        assert getattr(spec, field) == expected


CAPACITOR_NAMES = [
    "CapacitorSpec",
    "ElectrolyticCapacitorSpec",
    "CeramicCapacitorSpec",
    "FilmCapacitorSpec",
    "PolarizedElectrolyticCapacitorSpec",
    "BipolarElectrolyticCapacitorSpec",
]


@pytest.mark.parametrize(
    "name,value",
    [
        ("ResistorSpec", 5 * V),
        ("ResistorSpec", 5.0),
        ("ResistorSpec", True),
        ("ResistorSpec", 0 * Ohm),
        ("ResistorSpec", -1 * Ohm),
        ("InductorSpec", 10 * nF),
        ("InductorSpec", 5 * V),
        ("InductorSpec", 0 * mH),
        ("InductorSpec", -1 * mH),
        *[
            (name, value)
            for name in CAPACITOR_NAMES
            for value in (10 * kOhm, 5 * V, 0 * nF, -1 * nF, 1.0)
        ],
    ],
)
def test_component_quantity_dimension_and_positive_magnitude_are_runtime_invariants(
    name, value,
) -> None:
    constructor = getattr(c, name)
    with pytest.raises((TypeError, ValueError)):
        constructor(value)


@pytest.mark.parametrize(
    "name,unit",
    [
        ("ResistorSpec", Ohm),
        ("InductorSpec", mH),
        ("CeramicCapacitorSpec", nF),
        ("PolarizedElectrolyticCapacitorSpec", uF),
    ],
)
@pytest.mark.parametrize("magnitude", [float("nan"), float("inf"), -float("inf")])
def test_nonfinite_physical_magnitude_never_produces_a_component(name, unit, magnitude) -> None:
    constructor = getattr(c, name)
    # The dimensional constructor can reject this before the spec sees it.
    # Either layer must prevent creation of an invalid declared component.
    with pytest.raises((TypeError, ValueError)):
        constructor(magnitude * unit)


@pytest.mark.parametrize(
    "name,kwargs",
    [
        ("ResistorSpec", {"resistance": 10 * kOhm, "rated_power": 5 * V}),
        ("ResistorSpec", {"resistance": 10 * kOhm, "rated_power": 0 * mW}),
        ("ResistorSpec", {"resistance": 10 * kOhm, "rated_power": -1 * mW}),
        *[
            (name, {"capacitance": 100 * nF, "rated_voltage": value})
            for name in CAPACITOR_NAMES
            for value in (5 * Ohm, 0 * V, -1 * V, 50.0)
        ],
        ("DiodeSpec", {"max_reverse_voltage": 5 * Ohm}),
        ("DiodeSpec", {"max_reverse_voltage": -1 * V}),
        ("DiodeSpec", {"max_forward_current": 5 * V}),
        ("DiodeSpec", {"max_forward_current": 0 * mA}),
        ("DiodeSpec", {"max_forward_current": -1 * mA}),
        ("IncandescentLampSpec", {"rated_voltage": 5 * Ohm}),
        ("IncandescentLampSpec", {"rated_voltage": 0 * V}),
    ],
)
def test_known_ratings_have_correct_dimensions_and_positive_magnitude(name, kwargs) -> None:
    constructor = getattr(c, name)
    with pytest.raises((TypeError, ValueError)):
        constructor(**kwargs)


@pytest.mark.parametrize(
    "name,args",
    [
        ("ResistorSpec", (10 * kOhm,)),
        ("InductorSpec", (10 * mH,)),
        *[(name, (100 * nF,)) for name in CAPACITOR_NAMES],
    ],
)
@pytest.mark.parametrize(
    "bad_tolerance",
    [-0.01, 1.0, 1.5, float("nan"), float("inf"), -float("inf"), True, "5%", 5 * V],
)
def test_fractional_tolerance_rejects_invalid_values(name, args, bad_tolerance) -> None:
    constructor = getattr(c, name)
    with pytest.raises((TypeError, ValueError)):
        constructor(*args, tolerance=bad_tolerance)


@pytest.mark.parametrize("tolerance", [None, 0.0, 0.05, 0.999])
def test_valid_fractional_tolerance_values(tolerance) -> None:
    assert c.ResistorSpec(10 * kOhm, tolerance=tolerance).tolerance == tolerance
    assert c.CeramicCapacitorSpec(100 * nF, tolerance=tolerance).tolerance == tolerance


@pytest.mark.requires_scope
@pytest.mark.parametrize(
    "name,alias,args",
    [
        ("ResistorSpec", "Resistor", (10 * kOhm,)),
        ("DiodeSpec", "Diode", ()),
        ("CeramicCapacitorSpec", "CeramicCapacitor", (100 * nF,)),
        ("PolarizedElectrolyticCapacitorSpec", "PolarizedElectrolyticCapacitor", (10 * uF,)),
        ("NPNTransistorSpec", "NPNTransistor", ()),
    ],
)
def test_occurrence_aliases_are_annotations_and_definition_identifies_component(
    name, alias, args,
) -> None:
    spec_type = getattr(c, name)
    occurrence_alias = getattr(c, alias)
    with c.BlockBuilder() as builder:
        occurrence = builder.instantiate("PART", spec_type(*args))
        assert isinstance(occurrence.definition, spec_type)
        with pytest.raises(TypeError):
            isinstance(occurrence, occurrence_alias)
        with pytest.raises(TypeError):
            occurrence_alias("FORGED", occurrence.definition, occurrence.ports)


def test_equal_resistor_specifications_have_value_semantics() -> None:
    nominal = c.ResistorSpec(1 * kOhm)
    independently_constructed = c.ResistorSpec(1000 * Ohm)
    assert nominal == independently_constructed
    assert nominal != c.ResistorSpec(2 * kOhm)
    assert nominal != c.ResistorSpec(1 * kOhm, tolerance=0.05)


@pytest.mark.requires_local_block
@pytest.mark.parametrize("pairing", ["matching", "wrong-interface", "family-base"])
def test_raw_reified_constructor_cannot_publish_untrusted_pairs(pairing) -> None:
    constructor = c.Reified
    with c.BlockBuilder() as builder:
        source = builder.instantiate("R", c.ResistorSpec(10 * kOhm))
        if pairing == "matching":
            definition = source.definition
        elif pairing == "wrong-interface":
            definition = c.IdealComparatorSpec()
        else:
            definition = c.CapacitorSpec(100 * nF)
        with pytest.raises((TypeError, ValueError)):
            constructor(name="FORGED", definition=definition, ports=source.ports)
        # An unsuccessful construction must not affect the real occurrence.
        for port in source.ports.terminals:
            builder.no_connect(port)
        block = builder.build(ports=())
    assert len(block.instantiate("ROOT").opens) == 2


@pytest.mark.requires_local_block
def test_nominal_capacitance_calculation_uses_declared_values_and_dimensions() -> None:
    with c.BlockBuilder() as builder:
        film = builder.instantiate("C1", c.FilmCapacitorSpec(100 * nF))
        electrolytic = builder.instantiate("C2", c.PolarizedElectrolyticCapacitorSpec(10 * uF))
        nominal_total = film.definition.capacitance + electrolytic.definition.capacitance
        assert nominal_total.is_close(10.1 * uF)
        # A nominal calculation neither connects terminals nor changes specs.
        assert film.definition.capacitance == 100 * nF
        assert electrolytic.definition.capacitance == 10 * uF
        for instance in (film, electrolytic):
            for port in instance.ports.terminals:
                builder.no_connect(port)
        root = builder.build(ports=()).instantiate("ROOT")
    assert not root.nets
    assert len(root.opens) == 4
