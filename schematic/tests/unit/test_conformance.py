import subprocess
import sys
from collections import deque
from dataclasses import replace
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from spicelab_schematic import SchematicValidationError, build_document, route, validate_document
from spicelab_schematic.domain.geometry import Bounds, Point
from spicelab_schematic.domain.routing import RoutingConfig, _path, _SearchBudget
from test_explicit_svg import divider as divider  # pytest fixture


def reference_distance(blocked: set[Point]) -> int | None:
    queue = deque([(0, 0, 0)])
    seen = {(0, 0)}
    while queue:
        x, y, distance = queue.popleft()
        if (x, y) == (4, 4):
            return distance
        for u, v in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= u < 5 and 0 <= v < 5 and (u, v) not in seen and Point(u, v) not in blocked:
                seen.add((u, v))
                queue.append((u, v, distance + 1))
    return None


@settings(max_examples=80, derandomize=True)
@given(st.sets(st.tuples(st.integers(0, 4), st.integers(0, 4)), max_size=23))
def test_bounded_search_matches_independent_shortest_path(cells):
    blocked = {Point(x, y) for x, y in cells} - {Point(0, 0), Point(4, 4)}
    expected = reference_distance(blocked)
    path = _path(
        Point(0, 0),
        {Point(4, 4)},
        Bounds(Point(0, 0), Point(4, 4)),
        blocked,
        (),
        {},
        RoutingConfig(bend_cost=0),
        _SearchBudget(1000),
    )
    assert (len(path) - 1 if path is not None else None) == expected
    if path is not None:
        assert blocked.isdisjoint(path)
        assert all(abs(a.x - b.x) + abs(a.y - b.y) == 1 for a, b in zip(path, path[1:]))


def test_hard_label_regions_and_wire_provenance(divider):
    graph, manual = divider
    label = Bounds(Point(12, -1), Point(13, 1))
    with pytest.raises(SchematicValidationError, match="reserved label"):
        build_document(graph, replace(manual, label_obstacles=(label,)))
    document = route(
        graph,
        replace(manual, wires=(), junctions=frozenset(), label_obstacles=(label,)),
    )
    assert document.geometry.search_expansions > 0
    tags = document.geometry.wire_nets
    assert tags is not None and len(set(tags)) == 3
    with pytest.raises(SchematicValidationError, match="provenance"):
        validate_document(graph.root, replace(document.geometry, wire_nets=(tags[0],) * len(tags)))


@pytest.mark.parametrize("checker", ["mypy", "pyright"])
def test_public_typing_contracts(tmp_path, checker):
    fixture = tmp_path / "schematic_typing.py"
    fixture.write_text(
        """from typing import Literal, assert_type
from circuit import BlockInstance, PortVector, Port
from spicelab_schematic import Point, SchematicResult, draw

def literal(root: BlockInstance[PortVector[Port, Literal[3]]]) -> None:
    assert_type(draw(root), SchematicResult)
    assert_type(root.ports, PortVector[Port, Literal[3]])

def dynamic(root: BlockInstance[PortVector[Port, int]]) -> None:
    assert_type(draw(root), SchematicResult)
""",
        encoding="utf-8",
    )
    workspace = Path(__file__).resolve().parents[3]
    command = [sys.executable, "-m", checker, str(fixture)]
    success = subprocess.run(command, cwd=workspace, capture_output=True, text=True, timeout=30)
    assert success.returncode == 0, success.stdout + success.stderr
    with fixture.open("a", encoding="utf-8") as stream:
        stream.write('\nPoint("bad", 0)\n')
    failure = subprocess.run(command, cwd=workspace, capture_output=True, text=True, timeout=30)
    assert failure.returncode == 1 and "schematic_typing.py:12" in failure.stdout, failure.stdout


def test_xml_forbidden_characters_remain_printable():
    from xml.etree import ElementTree

    from circuits.voltage_divider import voltage_divider
    from spicelab_schematic import draw

    from circuit import ResistorSpec
    from dimensional import kOhm

    result = draw(voltage_divider(ResistorSpec(10 * kOhm)).instantiate("A\x01&<B"))
    tree = ElementTree.fromstring(result.svg)
    title = tree.find("{http://www.w3.org/2000/svg}title")
    assert title is not None and title.text == r"A\x01&<B"
