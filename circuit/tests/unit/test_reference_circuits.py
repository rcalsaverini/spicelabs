"""Independent topology oracles for the reference declarations (§§7, 10–11, 14).

The expected graphs are specified as circuit facts, independently of the
declaration fixture code and of any production flattening/equality algorithm.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from importlib import import_module
from itertools import combinations

import pytest
from dimensional import Ohm, kOhm, mH, nF, uF

import circuit

pytestmark = pytest.mark.requires_local_block

type Address = tuple[str | int, ...]


@dataclass(frozen=True)
class ExpectedBlock:
    interface: str
    # The leaf values name the exact concrete component specification classes.
    children: dict[str, str | ExpectedBlock]
    nets: dict[str, tuple[str, ...]]
    bindings: dict[str, str]


PRIMITIVE_INTERFACES = {
    "ResistorSpec": "NonPolarizedPorts",
    "InductorSpec": "NonPolarizedPorts",
    "CeramicCapacitorSpec": "NonPolarizedPorts",
    "FilmCapacitorSpec": "NonPolarizedPorts",
    "BipolarElectrolyticCapacitorSpec": "NonPolarizedPorts",
    "PolarizedElectrolyticCapacitorSpec": "PolarizedPorts",
    "DiodeSpec": "DiodePorts",
    "NPNTransistorSpec": "BJTPorts",
    "IdealOpAmpSpec": "OpAmpPorts",
    "OpAmpSpec": "OpAmpPorts",
    "IncandescentLampSpec": "NonPolarizedPorts",
    "IdealComparatorSpec": "ComparatorPorts",
    "ComparatorSpec": "ComparatorPorts",
    "TimerLatchSpec": "TimerLatchPorts",
    "OutputBufferSpec": "BufferPorts",
    "ControlledSinkSpec": "ControlledSinkPorts",
    "NE555Spec": "Timer555Ports",
}


def address(path: str) -> Address:
    """Translate the oracle's dotted field paths to structured addresses."""
    return tuple(int(part) if part.isdecimal() else part for part in path.split("."))


def dotted(path: Address) -> str:
    return ".".join(map(str, path))


def at_path(value, path: Address):
    for part in path:
        if isinstance(part, int):
            value = value.ports[part]
        else:
            value = getattr(value, part)
    return value


def children_by_name(node):
    children = {child.path[-1]: child for child in node.children}
    assert len(children) == len(node.children), "duplicate child occurrence address"
    return children


def assert_ports(node, expected: set[Address]) -> None:
    entries = dict(node.local_ports)
    assert len(entries) == len(node.local_ports), "duplicate interface path"
    assert set(entries) == expected
    assert len({port.identity for port in entries.values()}) == len(entries)
    for path, port in entries.items():
        actual_field = at_path(node.ports, path)
        assert actual_field is port
        assert actual_field.identity == port.identity
        assert actual_field.address == port.address == (*node.path, *path)


def assert_topology(node, expected: ExpectedBlock, path: Address) -> None:
    assert node.path == path
    assert isinstance(node.definition, circuit.Block)
    module_name, interface_name = expected.interface.rsplit(".", 1)
    assert type(node.ports) is getattr(import_module(module_name), interface_name)
    assert_ports(node, {address(field) for field in expected.bindings})
    assert dict(node.port_bindings) == {
        address(field): net_name for field, net_name in expected.bindings.items()
    }
    assert len(node.port_bindings) == len(expected.bindings)
    assert node.opens == (), "reference circuits intentionally wire every terminal"

    children = children_by_name(node)
    assert set(children) == set(expected.children)
    expected_endpoints = {
        (*path, *address(endpoint)) for net in expected.nets.values() for endpoint in net
    }

    child_terminals = set()
    for name, child_expected in expected.children.items():
        child = children[name]
        child_path = (*path, name)
        assert child.path == child_path
        if isinstance(child_expected, ExpectedBlock):
            assert_topology(child, child_expected, child_path)
        else:
            assert type(child.definition) is getattr(circuit, child_expected)
            assert type(child.ports) is getattr(circuit, PRIMITIVE_INTERFACES[child_expected])
            assert child.children == ()
            assert child.nets == ()
            assert child.port_bindings == ()
            assert child.opens == ()
            assert_ports(
                child,
                {
                    endpoint[len(child_path) :]
                    for endpoint in expected_endpoints
                    if endpoint[: len(child_path)] == child_path
                },
            )
        child_terminals.update(port.address for _, port in child.local_ports)

    assert child_terminals == expected_endpoints

    actual_nets = {net.name: net for net in node.nets}
    assert len(actual_nets) == len(node.nets)
    assert actual_nets.keys() == expected.nets.keys()
    all_endpoints = Counter()
    for name, endpoints in expected.nets.items():
        actual_members = actual_nets[name].endpoints
        expected_members = Counter((*path, *address(endpoint)) for endpoint in endpoints)
        assert Counter(port.address for port in actual_members) == expected_members
        all_endpoints.update(port.address for port in actual_members)
        # Membership must refer to the actual occurrence endpoint, not a copy
        # with the same rendered address and a different semantic identity.
        for port in actual_members:
            child_name = port.address[len(path)]
            local_path = port.address[len(path) + 1 :]
            registered = dict(children[child_name].local_ports)[local_path]
            assert port.identity == registered.identity
    assert all_endpoints == Counter({terminal: 1 for terminal in child_terminals})


def walk(node):
    yield node
    for child in node.children:
        yield from walk(child)


def primitive_terminals_and_exports(root) -> set[Address]:
    """Keep external ports and electrical primitive terminals in the comparison."""
    nodes = [root, *(node for node in walk(root) if not node.children and node is not root)]
    return {port.address for node in nodes for _, port in node.local_ports}


def effective_groups(root) -> set[frozenset[str]]:
    """Consumer-side interpretation from local declarations, using plain BFS.

    The test computes electrical equivalence itself. The expected groups below
    are stated by their actual primitive terminals and root interface entries.
    No dependency on a production flattening algorithm or topology digest.
    """
    adjacency: dict[Address, set[Address]] = {}

    def connect(group: list[Address]) -> None:
        assert group
        for endpoint in group:
            adjacency.setdefault(endpoint, set())
        for endpoint in group[1:]:
            adjacency[group[0]].add(endpoint)
            adjacency[endpoint].add(group[0])

    for node in walk(root):
        ports = dict(node.local_ports)
        for port in ports.values():
            adjacency.setdefault(port.address, set())
        nets = {net.name: net for net in node.nets}
        for net in nets.values():
            connect([port.address for port in net.endpoints])
        for port_path, net_name in node.port_bindings:
            connect([ports[port_path].address, nets[net_name].endpoints[0].address])

    endpoints = primitive_terminals_and_exports(root)
    remaining = set(adjacency)
    groups = set()
    while remaining:
        pending = [remaining.pop()]
        visited = set()
        while pending:
            endpoint = pending.pop()
            if endpoint in visited:
                continue
            visited.add(endpoint)
            remaining.discard(endpoint)
            pending.extend(adjacency[endpoint] - visited)
        projected = visited & endpoints
        if projected:
            groups.add(frozenset(dotted(path[len(root.path) :]) for path in projected))
    return groups


def flat_groups(expected: ExpectedBlock) -> set[frozenset[str]]:
    """For a flat reference, each independent junction is one effective net."""
    return {
        frozenset(
            (*members, *(field for field, bound in expected.bindings.items() if bound == name))
        )
        for name, members in expected.nets.items()
    }


def identity_sets(root):
    nodes = tuple(walk(root))
    occurrence_ids = {node.identity for node in nodes}
    ports = [port for node in nodes for _, port in node.local_ports]
    port_ids = {port.identity for port in ports}
    nets = [net for node in nodes for net in node.nets]
    net_ids = {net.identity for net in nets}
    assert len(occurrence_ids) == len(nodes)
    assert len(port_ids) == len(ports)
    assert len(net_ids) == len(nets)
    return occurrence_ids, port_ids, net_ids


def assert_reference(make_block, expected: ExpectedBlock, groups=None):
    # Exercise two materializations of one definition and an independently
    # reconstructed definition, all with the same contextual root name.
    block = make_block()
    independent_block = make_block()
    instances = (
        block.instantiate("DUT"),
        block.instantiate("DUT"),
        independent_block.instantiate("DUT"),
    )
    expected_groups = flat_groups(expected) if groups is None else groups
    for instance in instances:
        assert_topology(instance, expected, ("DUT",))
        assert effective_groups(instance) == expected_groups

    for left, right in combinations(instances, 2):
        left_occurrences, left_ports, left_nets = identity_sets(left)
        right_occurrences, right_ports, right_nets = identity_sets(right)
        assert left_occurrences.isdisjoint(right_occurrences)
        assert left_ports.isdisjoint(right_ports)
        assert left_nets.isdisjoint(right_nets)

    return instances[0]


def refs():
    # Keep runtime tests collectable while the package is a skeleton. The
    # missing public DSL raises in the test body until its implementation exists.
    return import_module("reference_circuits")


def assert_definitions(root, expected: dict[str, object]) -> None:
    nodes = {dotted(node.path[len(root.path) :]): node for node in walk(root)}
    for path, definition in expected.items():
        actual = nodes[path].definition
        assert type(actual) is type(definition)
        assert actual == definition


DIVIDER = ExpectedBlock(
    interface="reference_circuits.DividerPorts",
    children={"R1": "ResistorSpec", "R2": "ResistorSpec"},
    nets={"vin": ("R1.a",), "out": ("R1.b", "R2.a"), "gnd": ("R2.b",)},
    bindings={"vin": "vin", "out": "out", "gnd": "gnd"},
)


def test_voltage_divider():
    spec = circuit.ResistorSpec(10 * kOhm, tolerance=0.01)
    root = assert_reference(lambda: refs().voltage_divider(spec, spec), DIVIDER)
    assert_definitions(root, {"R1": spec, "R2": spec})


def test_parameterized_divider_preserves_distinct_nominal_values():
    root = assert_reference(lambda: refs().divider_for_values(10 * kOhm, 22 * kOhm), DIVIDER)
    assert_definitions(
        root,
        {"R1": circuit.ResistorSpec(10 * kOhm), "R2": circuit.ResistorSpec(22 * kOhm)},
    )


@pytest.mark.parametrize(
    "capacitor_class",
    ["CeramicCapacitorSpec", "FilmCapacitorSpec", "BipolarElectrolyticCapacitorSpec"],
)
def test_rc_lowpass(capacitor_class):
    resistor = circuit.ResistorSpec(10 * kOhm)
    capacitor = getattr(circuit, capacitor_class)(100 * nF)
    expected = ExpectedBlock(
        interface="reference_circuits.FilterPorts",
        children={"R1": "ResistorSpec", "C1": capacitor_class},
        nets={"vin": ("R1.a",), "out": ("R1.b", "C1.a"), "gnd": ("C1.b",)},
        bindings=DIVIDER.bindings,
    )
    root = assert_reference(lambda: refs().rc_lowpass(resistor, capacitor), expected)
    assert_definitions(root, {"R1": resistor, "C1": capacitor})


def test_rlc_lowpass():
    resistor = circuit.ResistorSpec(100 * Ohm)
    inductor = circuit.InductorSpec(10 * mH)
    capacitor = circuit.CeramicCapacitorSpec(100 * nF)
    expected = ExpectedBlock(
        interface="reference_circuits.FilterPorts",
        children={"R1": "ResistorSpec", "L1": "InductorSpec", "C1": "CeramicCapacitorSpec"},
        nets={
            "vin": ("R1.a",),
            "rl_junction": ("R1.b", "L1.a"),
            "out": ("L1.b", "C1.a"),
            "gnd": ("C1.b",),
        },
        bindings=DIVIDER.bindings,
    )
    root = assert_reference(lambda: refs().rlc_lowpass(resistor, inductor, capacitor), expected)
    assert_definitions(root, {"R1": resistor, "L1": inductor, "C1": capacitor})
    assert type(root.ports) is refs().FilterPorts
    assert not hasattr(root.ports, "rl_junction")


@pytest.mark.requires_hierarchy
def test_wheatstone_bridge_preserves_differential_pairs():
    a, b, c, d = (circuit.ResistorSpec(value * kOhm) for value in (1, 2, 3, 4))
    expected = ExpectedBlock(
        interface="reference_circuits.BridgePorts",
        children={"LEFT": DIVIDER, "RIGHT": DIVIDER},
        nets={
            "exc_positive": ("LEFT.vin", "RIGHT.vin"),
            "exc_negative": ("LEFT.gnd", "RIGHT.gnd"),
            "sense_positive": ("LEFT.out",),
            "sense_negative": ("RIGHT.out",),
        },
        bindings={
            "excitation_positive": "exc_positive",
            "excitation_negative": "exc_negative",
            "sense_positive": "sense_positive",
            "sense_negative": "sense_negative",
        },
    )
    groups = {
        frozenset(("excitation_positive", "LEFT.R1.a", "RIGHT.R1.a")),
        frozenset(("excitation_negative", "LEFT.R2.b", "RIGHT.R2.b")),
        frozenset(("sense_positive", "LEFT.R1.b", "LEFT.R2.a")),
        frozenset(("sense_negative", "RIGHT.R1.b", "RIGHT.R2.a")),
    }
    root = assert_reference(lambda: refs().wheatstone_bridge(a, b, c, d), expected, groups)
    assert_definitions(root, {"LEFT.R1": a, "LEFT.R2": b, "RIGHT.R1": c, "RIGHT.R2": d})


@pytest.mark.requires_hierarchy
def test_cascaded_dividers():
    a, b, c, d = (circuit.ResistorSpec(value * kOhm) for value in (1, 2, 3, 4))
    expected = ExpectedBlock(
        interface="reference_circuits.DividerPorts",
        children={"A": DIVIDER, "B": DIVIDER},
        nets={
            "vin": ("A.vin",),
            "middle": ("A.out", "B.vin"),
            "out": ("B.out",),
            "gnd": ("A.gnd", "B.gnd"),
        },
        bindings=DIVIDER.bindings,
    )
    groups = {
        frozenset(("vin", "A.R1.a")),
        frozenset(("A.R1.b", "A.R2.a", "B.R1.a")),
        frozenset(("out", "B.R1.b", "B.R2.a")),
        frozenset(("gnd", "A.R2.b", "B.R2.b")),
    }
    root = assert_reference(
        lambda: refs().cascaded_dividers(
            refs().voltage_divider(a, b), refs().voltage_divider(c, d)
        ),
        expected,
        groups,
    )
    assert_definitions(root, {"A.R1": a, "A.R2": b, "B.R1": c, "B.R2": d})


HALF_WAVE = ExpectedBlock(
    interface="reference_circuits.RectifierPorts",
    children={
        "D1": "DiodeSpec",
        "C1": "PolarizedElectrolyticCapacitorSpec",
        "RL": "ResistorSpec",
    },
    nets={
        "ac1": ("D1.anode",),
        "positive": ("D1.cathode", "C1.positive", "RL.a"),
        "negative": ("C1.negative", "RL.b"),
    },
    bindings={
        "ac1": "ac1",
        "ac2": "negative",
        "dc_positive": "positive",
        "dc_negative": "negative",
    },
)

FULL_WAVE = ExpectedBlock(
    interface="reference_circuits.RectifierPorts",
    children={
        "D1": "DiodeSpec",
        "D2": "DiodeSpec",
        "D3": "DiodeSpec",
        "D4": "DiodeSpec",
        "C1": "PolarizedElectrolyticCapacitorSpec",
        "RL": "ResistorSpec",
    },
    nets={
        "ac1": ("D1.anode", "D3.cathode"),
        "ac2": ("D2.anode", "D4.cathode"),
        "positive": ("D1.cathode", "D2.cathode", "C1.positive", "RL.a"),
        "negative": ("D3.anode", "D4.anode", "C1.negative", "RL.b"),
    },
    bindings={"ac1": "ac1", "ac2": "ac2", "dc_positive": "positive", "dc_negative": "negative"},
)


@pytest.mark.parametrize(
    ("factory", "expected"),
    [
        ("half_wave_rectifier", HALF_WAVE),
        ("full_wave_rectifier", FULL_WAVE),
    ],
)
def test_rectifiers_preserve_diode_and_capacitor_orientation(factory, expected):
    diode = circuit.DiodeSpec()
    reservoir = circuit.PolarizedElectrolyticCapacitorSpec(100 * uF)
    load = circuit.ResistorSpec(10 * kOhm)
    root = assert_reference(lambda: getattr(refs(), factory)(diode, reservoir, load), expected)
    specs = {name: diode for name, kind in expected.children.items() if kind == "DiodeSpec"}
    assert_definitions(root, {**specs, "C1": reservoir, "RL": load})
    assert type(root.ports) is refs().RectifierPorts
    assert root.ports.ac2.identity != root.ports.dc_negative.identity
    # For the half-wave topology the return terminals are two aliases of one
    # internal junction; full-wave bridge rectification keeps them separate.
    connected = any({"ac2", "dc_negative"} <= group for group in effective_groups(root))
    assert connected is (factory == "half_wave_rectifier")


@pytest.mark.requires_hierarchy
@pytest.mark.parametrize(
    ("factory", "rectifier"),
    [
        ("half_wave_rectifier", HALF_WAVE),
        ("full_wave_rectifier", FULL_WAVE),
    ],
)
def test_rectifier_aliases_propagate_through_host_block(factory, rectifier):
    def make():
        f = refs()
        definition = getattr(f, factory)(
            circuit.DiodeSpec(),
            circuit.PolarizedElectrolyticCapacitorSpec(100 * uF),
            circuit.ResistorSpec(10 * kOhm),
        )
        with circuit.BlockBuilder() as b:
            occurrence = b.instantiate("RECT", definition)
            ac1 = b.net("AC1", occurrence.ports.ac1)
            ac2 = b.net("AC2", occurrence.ports.ac2)
            positive = b.net("POS", occurrence.ports.dc_positive)
            negative = b.net("NEG", occurrence.ports.dc_negative)
            return b.build(
                ports=f.RectifierPorts(
                    b.expose(ac1), b.expose(ac2), b.expose(positive), b.expose(negative)
                )
            )

    expected = ExpectedBlock(
        interface="reference_circuits.RectifierPorts",
        children={"RECT": rectifier},
        nets={
            "AC1": ("RECT.ac1",),
            "AC2": ("RECT.ac2",),
            "POS": ("RECT.dc_positive",),
            "NEG": ("RECT.dc_negative",),
        },
        bindings={"ac1": "AC1", "ac2": "AC2", "dc_positive": "POS", "dc_negative": "NEG"},
    )
    if factory == "half_wave_rectifier":
        groups = {
            frozenset(("ac1", "RECT.D1.anode")),
            frozenset(("dc_positive", "RECT.D1.cathode", "RECT.C1.positive", "RECT.RL.a")),
            frozenset(("ac2", "dc_negative", "RECT.C1.negative", "RECT.RL.b")),
        }
    else:
        groups = {
            frozenset(("ac1", "RECT.D1.anode", "RECT.D3.cathode")),
            frozenset(("ac2", "RECT.D2.anode", "RECT.D4.cathode")),
            frozenset(
                (
                    "dc_positive",
                    "RECT.D1.cathode",
                    "RECT.D2.cathode",
                    "RECT.C1.positive",
                    "RECT.RL.a",
                )
            ),
            frozenset(
                ("dc_negative", "RECT.D3.anode", "RECT.D4.anode", "RECT.C1.negative", "RECT.RL.b")
            ),
        }
    assert_reference(make, expected, groups)


@pytest.mark.requires_hierarchy
def test_common_emitter_has_private_bias_and_signal_nodes():
    transistor = circuit.NPNTransistorSpec(part="BC547A")
    top, bottom, collector, emitter = (
        circuit.ResistorSpec(value * kOhm) for value in (47, 10, 4.7, 1)
    )
    cin, cout = (circuit.FilmCapacitorSpec(1 * uF) for _ in range(2))
    expected = ExpectedBlock(
        interface="reference_circuits.AmplifierPorts",
        children={
            "BIAS": DIVIDER,
            "Q1": "NPNTransistorSpec",
            "RC": "ResistorSpec",
            "RE": "ResistorSpec",
            "CIN": "FilmCapacitorSpec",
            "COUT": "FilmCapacitorSpec",
        },
        nets={
            "vcc": ("BIAS.vin", "RC.a"),
            "gnd": ("BIAS.gnd", "RE.b"),
            "base": ("BIAS.out", "Q1.base", "CIN.b"),
            "collector": ("RC.b", "Q1.collector", "COUT.a"),
            "emitter": ("Q1.emitter", "RE.a"),
            "vin": ("CIN.a",),
            "out": ("COUT.b",),
        },
        bindings={"vin": "vin", "out": "out", "vcc": "vcc", "gnd": "gnd"},
    )
    groups = {
        frozenset(("vcc", "BIAS.R1.a", "RC.a")),
        frozenset(("gnd", "BIAS.R2.b", "RE.b")),
        frozenset(("BIAS.R1.b", "BIAS.R2.a", "Q1.base", "CIN.b")),
        frozenset(("RC.b", "Q1.collector", "COUT.a")),
        frozenset(("Q1.emitter", "RE.a")),
        frozenset(("vin", "CIN.a")),
        frozenset(("out", "COUT.b")),
    }
    root = assert_reference(
        lambda: refs().common_emitter(transistor, top, bottom, collector, emitter, cin, cout),
        expected,
        groups,
    )
    assert_definitions(
        root,
        {
            "BIAS.R1": top,
            "BIAS.R2": bottom,
            "Q1": transistor,
            "RC": collector,
            "RE": emitter,
            "CIN": cin,
            "COUT": cout,
        },
    )
    for private in ("base", "collector", "emitter"):
        assert not hasattr(root.ports, private)


WIEN = ExpectedBlock(
    interface="reference_circuits.DualSupplyOscillatorPorts",
    children={
        "U1": "IdealOpAmpSpec",
        "RS": "ResistorSpec",
        "RP": "ResistorSpec",
        "CS": "CeramicCapacitorSpec",
        "CP": "CeramicCapacitorSpec",
        "RF": "ResistorSpec",
        "LAMP": "IncandescentLampSpec",
    },
    nets={
        "out": ("U1.out", "RS.a", "RF.a"),
        "series_rc": ("RS.b", "CS.a"),
        "positive_feedback": ("CS.b", "RP.a", "CP.a", "U1.non_inverting"),
        "negative_feedback": ("RF.b", "LAMP.a", "U1.inverting"),
        "ref": ("RP.b", "CP.b", "LAMP.b"),
        "vplus": ("U1.vplus",),
        "vminus": ("U1.vminus",),
    },
    bindings={"vplus": "vplus", "vminus": "vminus", "ref": "ref", "out": "out"},
)


def wrapped(child: str, kind: str, fields: tuple[str, ...]) -> ExpectedBlock:
    # Interface-preserving wrapper has one local singleton net per terminal.
    return ExpectedBlock(
        interface=f"circuit.{PRIMITIVE_INTERFACES[kind]}",
        children={child: kind},
        nets={field: (f"{child}.{field}",) for field in fields},
        bindings={field: field for field in fields},
    )


@pytest.mark.parametrize("opamp_class", ["IdealOpAmpSpec", "OpAmpSpec"])
def test_wien_bridge_oscillator_has_feedback_and_distinct_supply_reference_nets(opamp_class):
    opamp_type = getattr(circuit, opamp_class)
    opamp = opamp_type() if opamp_class == "IdealOpAmpSpec" else opamp_type(part="TL071")
    frequency_r = circuit.ResistorSpec(10 * kOhm)
    frequency_c = circuit.CeramicCapacitorSpec(10 * nF)
    feedback_r = circuit.ResistorSpec(1 * kOhm)
    lamp = circuit.IncandescentLampSpec()
    root = assert_reference(
        lambda: refs().wien_bridge_oscillator(opamp, frequency_r, frequency_c, feedback_r, lamp),
        ExpectedBlock(
            interface=WIEN.interface,
            children={**WIEN.children, "U1": opamp_class},
            nets=WIEN.nets,
            bindings=WIEN.bindings,
        ),
    )
    assert_definitions(
        root,
        {
            "U1": opamp,
            "RS": frequency_r,
            "RP": frequency_r,
            "CS": frequency_c,
            "CP": frequency_c,
            "RF": feedback_r,
            "LAMP": lamp,
        },
    )
    groups = effective_groups(root)
    assert all(sum(name in group for name in ("vplus", "vminus", "ref")) <= 1 for group in groups)


@pytest.mark.requires_hierarchy
def test_wien_bridge_accepts_composite_opamp():
    expected = ExpectedBlock(
        interface="reference_circuits.DualSupplyOscillatorPorts",
        children={
            **WIEN.children,
            "U1": wrapped(
                "OA", "IdealOpAmpSpec", ("non_inverting", "inverting", "out", "vplus", "vminus")
            ),
        },
        nets=WIEN.nets,
        bindings=WIEN.bindings,
    )
    groups = {
        frozenset(("out", "U1.OA.out", "RS.a", "RF.a")),
        frozenset(("RS.b", "CS.a")),
        frozenset(("CS.b", "RP.a", "CP.a", "U1.OA.non_inverting")),
        frozenset(("RF.b", "LAMP.a", "U1.OA.inverting")),
        frozenset(("ref", "RP.b", "CP.b", "LAMP.b")),
        frozenset(("vplus", "U1.OA.vplus")),
        frozenset(("vminus", "U1.OA.vminus")),
    }
    assert_reference(
        lambda: refs().wien_bridge_oscillator(
            refs().opamp_block(),
            circuit.ResistorSpec(10 * kOhm),
            circuit.CeramicCapacitorSpec(10 * nF),
            circuit.ResistorSpec(1 * kOhm),
            circuit.IncandescentLampSpec(),
        ),
        expected,
        groups,
    )


@pytest.mark.parametrize("width", [1, 2, 4, 7, 8, 16])
def test_r2r_ladder_topology_width_and_orientation(width):
    resistance = 10 * kOhm
    children = {f"R_{i}": "ResistorSpec" for i in range(width - 1)}
    children.update({f"2R_{i}": "ResistorSpec" for i in range(width)})
    children["TERM"] = "ResistorSpec"

    # Independent incidence formula: assign each of the 2n resistors' two
    # endpoints by its electrical role, rather than reconstructing factory
    # branch traversal or relying on only the occurrence count.
    junctions = {f"LADDER_{i}": [f"2R_{i}.a"] for i in range(width)}
    for i in range(width - 1):
        junctions[f"LADDER_{i}"].append(f"R_{i}.a")
        junctions[f"LADDER_{i + 1}"].append(f"R_{i}.b")
    junctions[f"LADDER_{width - 1}"].append("TERM.a")
    expected = ExpectedBlock(
        interface="circuit.DACPorts",
        children=children,
        nets={
            **{name: tuple(members) for name, members in junctions.items()},
            **{f"BIT_{i}": (f"2R_{i}.b",) for i in range(width)},
            "gnd": ("TERM.b",),
        },
        bindings={
            **{f"bits.{i}": f"BIT_{i}" for i in range(width)},
            "out": "LADDER_0",
            "gnd": "gnd",
        },
    )
    root = assert_reference(lambda: refs().r2r_ladder(width, resistance), expected)
    assert len(root.children) == 2 * width
    assert len(root.nets) == 2 * width + 1
    assert type(root.ports.bits.width) is int and root.ports.bits.width == width
    assert isinstance(root.ports.bits.ports, tuple)
    assert tuple(port.address for port in root.ports.bits.ports) == tuple(
        ("DUT", "bits", i) for i in range(width)
    )
    assert_definitions(
        root,
        {
            **{f"R_{i}": circuit.ResistorSpec(resistance) for i in range(width - 1)},
            **{f"2R_{i}": circuit.ResistorSpec(2 * resistance) for i in range(width)},
            "TERM": circuit.ResistorSpec(2 * resistance),
        },
    )


@pytest.mark.parametrize("width", [0, -1, False, True, 4.0])
def test_r2r_ladder_rejects_runtime_invalid_width(width):
    with pytest.raises((TypeError, ValueError)):
        refs().r2r_ladder(width, 10 * kOhm)


def test_positive_voltage_doubler_distinguishes_clock_and_supply():
    diode = circuit.DiodeSpec()
    flying = circuit.CeramicCapacitorSpec(1 * uF)
    reservoir = circuit.PolarizedElectrolyticCapacitorSpec(10 * uF)
    expected = ExpectedBlock(
        interface="reference_circuits.ChargePumpPorts",
        children={
            "D1": "DiodeSpec",
            "D2": "DiodeSpec",
            "CFLY": "CeramicCapacitorSpec",
            "COUT": "PolarizedElectrolyticCapacitorSpec",
        },
        nets={
            "vin": ("D1.anode",),
            "pump": ("D1.cathode", "D2.anode", "CFLY.a"),
            "clock": ("CFLY.b",),
            "out": ("D2.cathode", "COUT.positive"),
            "gnd": ("COUT.negative",),
        },
        bindings={"vin": "vin", "clock": "clock", "out": "out", "gnd": "gnd"},
    )
    root = assert_reference(lambda: refs().voltage_doubler(diode, flying, reservoir), expected)
    assert_definitions(root, {"D1": diode, "D2": diode, "CFLY": flying, "COUT": reservoir})
    assert not hasattr(root.ports, "pump")


TIMER = ExpectedBlock(
    interface="circuit.Timer555Ports",
    children={
        "R1": "ResistorSpec",
        "R2": "ResistorSpec",
        "R3": "ResistorSpec",
        "UPPER": "IdealComparatorSpec",
        "LOWER": "IdealComparatorSpec",
        "LATCH": "TimerLatchSpec",
        "BUFFER": "OutputBufferSpec",
        "DISCHARGE": "ControlledSinkSpec",
    },
    nets={
        "vcc": ("R1.a", "UPPER.vcc", "LOWER.vcc", "LATCH.vcc", "BUFFER.vcc"),
        "gnd": ("R3.b", "UPPER.gnd", "LOWER.gnd", "LATCH.gnd", "BUFFER.gnd", "DISCHARGE.gnd"),
        "reference_upper": ("R1.b", "R2.a", "UPPER.inverting"),
        "reference_lower": ("R2.b", "R3.a", "LOWER.non_inverting"),
        "threshold": ("UPPER.non_inverting",),
        "trigger": ("LOWER.inverting",),
        "threshold_reset": ("UPPER.out", "LATCH.threshold_reset"),
        "trigger_set": ("LOWER.out", "LATCH.trigger_set"),
        "reset": ("LATCH.reset_n",),
        "output_state": ("LATCH.q", "BUFFER.inp"),
        "discharge_state": ("LATCH.qbar", "DISCHARGE.control"),
        "out": ("BUFFER.out",),
        "discharge": ("DISCHARGE.drain",),
    },
    bindings={
        "vcc": "vcc",
        "gnd": "gnd",
        "trigger": "trigger",
        "threshold": "threshold",
        "reset": "reset",
        "control": "reference_upper",
        "discharge": "discharge",
        "out": "out",
    },
)


def test_functional_555_reference_ladder_comparator_orientations_and_latch_connections():
    root = assert_reference(refs().ne555_functional, TIMER)
    assert type(root.ports) is circuit.Timer555Ports
    resistor = circuit.ResistorSpec(5 * kOhm)
    assert_definitions(root, {"R1": resistor, "R2": resistor, "R3": resistor})
    for private in ("reference_lower", "output_state", "discharge_state"):
        assert not hasattr(root.ports, private)


@pytest.mark.requires_hierarchy
@pytest.mark.parametrize(
    "selected",
    [
        pytest.param({"UPPER", "LOWER", "LATCH", "BUFFER", "DISCHARGE"}, id="all-composite"),
        pytest.param({"UPPER", "LATCH", "DISCHARGE"}, id="mixed-upper-latch-sink"),
        pytest.param({"LOWER", "BUFFER"}, id="mixed-lower-buffer"),
    ],
)
def test_functional_555_accepts_composite_definitions_of_all_active_primitives(selected):
    comparator_fields = ("non_inverting", "inverting", "out", "vcc", "gnd")
    composite_children = {
            "UPPER": wrapped("CMP", "IdealComparatorSpec", comparator_fields),
            "LOWER": wrapped("CMP", "IdealComparatorSpec", comparator_fields),
            "LATCH": wrapped(
                "LATCH",
                "TimerLatchSpec",
                (
                    "trigger_set",
                    "threshold_reset",
                    "reset_n",
                    "q",
                    "qbar",
                    "vcc",
                    "gnd",
                ),
            ),
            "BUFFER": wrapped("BUF", "OutputBufferSpec", ("inp", "out", "vcc", "gnd")),
            "DISCHARGE": wrapped("SINK", "ControlledSinkSpec", ("control", "drain", "gnd")),
    }
    expected = ExpectedBlock(
        interface=TIMER.interface,
        children={
            **TIMER.children,
            **{name: child for name, child in composite_children.items() if name in selected},
        },
        nets=TIMER.nets,
        bindings=TIMER.bindings,
    )
    groups = {
        frozenset(
            ("vcc", "R1.a", "UPPER.CMP.vcc", "LOWER.CMP.vcc", "LATCH.LATCH.vcc", "BUFFER.BUF.vcc")
        ),
        frozenset(
            (
                "gnd",
                "R3.b",
                "UPPER.CMP.gnd",
                "LOWER.CMP.gnd",
                "LATCH.LATCH.gnd",
                "BUFFER.BUF.gnd",
                "DISCHARGE.SINK.gnd",
            )
        ),
        frozenset(("control", "R1.b", "R2.a", "UPPER.CMP.inverting")),
        frozenset(("R2.b", "R3.a", "LOWER.CMP.non_inverting")),
        frozenset(("threshold", "UPPER.CMP.non_inverting")),
        frozenset(("trigger", "LOWER.CMP.inverting")),
        frozenset(("UPPER.CMP.out", "LATCH.LATCH.threshold_reset")),
        frozenset(("LOWER.CMP.out", "LATCH.LATCH.trigger_set")),
        frozenset(("reset", "LATCH.LATCH.reset_n")),
        frozenset(("LATCH.LATCH.q", "BUFFER.BUF.inp")),
        frozenset(("LATCH.LATCH.qbar", "DISCHARGE.SINK.control")),
        frozenset(("out", "BUFFER.BUF.out")),
        frozenset(("discharge", "DISCHARGE.SINK.drain")),
    }

    # Express the same independent expected junction memberships using the
    # selected primitive or wrapped terminal address for each active element.
    prefixes = {
        "UPPER": "UPPER.CMP.", "LOWER": "LOWER.CMP.", "LATCH": "LATCH.LATCH.",
        "BUFFER": "BUFFER.BUF.", "DISCHARGE": "DISCHARGE.SINK.",
    }

    def expected_address(endpoint):
        for name, prefix in prefixes.items():
            if name not in selected and endpoint.startswith(prefix):
                return f"{name}.{endpoint[len(prefix):]}"
        return endpoint

    groups = {frozenset(expected_address(endpoint) for endpoint in group) for group in groups}

    def make():
        f = refs()
        comparator = f.comparator_block()
        return f.ne555_functional_from(
            comparator if "UPPER" in selected else circuit.IdealComparatorSpec(),
            comparator if "LOWER" in selected else circuit.IdealComparatorSpec(),
            f.timer_latch_block() if "LATCH" in selected else circuit.TimerLatchSpec(),
            f.output_buffer_block() if "BUFFER" in selected else circuit.OutputBufferSpec(),
            f.controlled_sink_block() if "DISCHARGE" in selected else circuit.ControlledSinkSpec(),
        )

    assert_reference(make, expected, groups)


ASTABLE = ExpectedBlock(
    interface="reference_circuits.AstablePorts",
    children={
        "U1": "NE555Spec",
        "RA": "ResistorSpec",
        "RB": "ResistorSpec",
        "CT": "PolarizedElectrolyticCapacitorSpec",
        "CC": "CeramicCapacitorSpec",
    },
    nets={
        "vcc": ("U1.vcc", "U1.reset", "RA.a"),
        "discharge": ("U1.discharge", "RA.b", "RB.a"),
        "timing": ("RB.b", "CT.positive", "U1.trigger", "U1.threshold"),
        "control": ("U1.control", "CC.a"),
        "gnd": ("U1.gnd", "CT.negative", "CC.b"),
        "out": ("U1.out",),
    },
    bindings={"vcc": "vcc", "gnd": "gnd", "out": "out"},
)


@pytest.mark.parametrize(
    "functional",
    [
        pytest.param(False, id="IC"),
        pytest.param(True, id="functional", marks=pytest.mark.requires_hierarchy),
    ],
)
def test_555_astable_internal_clock_topology(functional):
    if functional:
        timer = refs().ne555_functional
        expected = ExpectedBlock(
            interface="reference_circuits.AstablePorts",
            children={**ASTABLE.children, "U1": TIMER},
            nets=ASTABLE.nets,
            bindings=ASTABLE.bindings,
        )
        groups = {
            frozenset(
                (
                    "vcc",
                    "RA.a",
                    "U1.R1.a",
                    "U1.UPPER.vcc",
                    "U1.LOWER.vcc",
                    "U1.LATCH.vcc",
                    "U1.BUFFER.vcc",
                    "U1.LATCH.reset_n",
                )
            ),
            frozenset(("RA.b", "RB.a", "U1.DISCHARGE.drain")),
            frozenset(("RB.b", "CT.positive", "U1.UPPER.non_inverting", "U1.LOWER.inverting")),
            frozenset(("CC.a", "U1.R1.b", "U1.R2.a", "U1.UPPER.inverting")),
            frozenset(
                (
                    "gnd",
                    "CT.negative",
                    "CC.b",
                    "U1.R3.b",
                    "U1.UPPER.gnd",
                    "U1.LOWER.gnd",
                    "U1.LATCH.gnd",
                    "U1.BUFFER.gnd",
                    "U1.DISCHARGE.gnd",
                )
            ),
            frozenset(("out", "U1.BUFFER.out")),
            frozenset(("U1.R2.b", "U1.R3.a", "U1.LOWER.non_inverting")),
            frozenset(("U1.UPPER.out", "U1.LATCH.threshold_reset")),
            frozenset(("U1.LOWER.out", "U1.LATCH.trigger_set")),
            frozenset(("U1.LATCH.q", "U1.BUFFER.inp")),
            frozenset(("U1.LATCH.qbar", "U1.DISCHARGE.control")),
        }
    else:
        timer = circuit.NE555Spec
        expected, groups = ASTABLE, flat_groups(ASTABLE)

    ra = circuit.ResistorSpec(1 * kOhm)
    rb = circuit.ResistorSpec(68 * kOhm)
    ct = circuit.PolarizedElectrolyticCapacitorSpec(10 * uF)
    cc = circuit.CeramicCapacitorSpec(10 * nF)
    root = assert_reference(
        lambda: refs().timer555_astable(timer(), ra, rb, ct, cc),
        expected,
        groups,
    )
    assert_definitions(root, {"RA": ra, "RB": rb, "CT": ct, "CC": cc})
    assert type(root.ports) is refs().AstablePorts
    if functional:
        assert_definitions(root, {"U1.R1": circuit.ResistorSpec(5 * kOhm)})
        assert any(node.path == ("DUT", "U1", "LATCH") for node in walk(root))


PASS_THROUGH = ExpectedBlock(
    interface="reference_circuits.PassThroughPorts",
    children={"C1": "CeramicCapacitorSpec"},
    nets={"power": ("C1.a",), "ground": ("C1.b",)},
    bindings={"vin": "power", "vout": "power", "gnd": "ground"},
)


def test_pass_through_decoupler_preserves_public_aliases():
    capacitor = circuit.CeramicCapacitorSpec(100 * nF)
    root = assert_reference(lambda: refs().pass_through_decoupler(capacitor), PASS_THROUGH)
    assert root.ports.vin.identity != root.ports.vout.identity
    assert_definitions(root, {"C1": capacitor})


@pytest.mark.requires_hierarchy
def test_pass_through_child_merges_parent_local_groups_only_when_interpreted():
    capacitor = circuit.CeramicCapacitorSpec(100 * nF)
    resistor = circuit.ResistorSpec(1 * kOhm)

    def make():
        with circuit.BlockBuilder() as builder:
            dc = builder.instantiate("D", refs().pass_through_decoupler(capacitor))
            load = builder.instantiate("RL", resistor)
            supply = builder.net("supply_side", dc.ports.vin)
            builder.net("load_side", dc.ports.vout, load.ports.a)
            gnd = builder.net("return", dc.ports.gnd, load.ports.b)
            return builder.build(
                ports=circuit.NonPolarizedPorts(builder.expose(supply), builder.expose(gnd)),
            )

    expected = ExpectedBlock(
        interface="circuit.NonPolarizedPorts",
        children={"D": PASS_THROUGH, "RL": "ResistorSpec"},
        nets={
            "supply_side": ("D.vin",),
            "load_side": ("D.vout", "RL.a"),
            "return": ("D.gnd", "RL.b"),
        },
        bindings={"a": "supply_side", "b": "return"},
    )
    groups = {
        frozenset(("a", "D.C1.a", "RL.a")),
        frozenset(("b", "D.C1.b", "RL.b")),
    }
    assert_reference(make, expected, groups)
