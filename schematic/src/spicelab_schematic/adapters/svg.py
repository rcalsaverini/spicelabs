"""Deterministic SVG rendering from validated schematic geometry."""

import re
from math import ceil
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

from spicelab_schematic.domain.document import SchematicDocument
from spicelab_schematic.domain.geometry import Bounds, Direction, Point, intersection

_INVALID_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def _xml_text(value: str) -> str:
    # XML 1.0 cannot encode these characters, even as character references.
    return _INVALID_XML.sub(lambda match: ascii(match[0])[1:-1], value)


def render_svg(document: SchematicDocument) -> str:
    if not isinstance(document, SchematicDocument):
        raise TypeError("SVG rendering requires a validated schematic document")
    geometry = document.geometry
    svg = Element("svg", xmlns="http://www.w3.org/2000/svg", role="img")
    SubElement(svg, "title").text = _xml_text(" / ".join(geometry.path))
    background = SubElement(svg, "rect", fill="white")
    drawing = SubElement(svg, "g", fill="none", stroke="#20252b", attrib={"stroke-width": "0.18"})
    points = [Point(0, 0)]
    occupied_labels: list[Bounds] = []
    wire_bounds = tuple(wire.bounds for wire in geometry.wires)

    def stroke(path: tuple[Point, ...]) -> None:
        points.extend(path)
        SubElement(drawing, "polyline", points=" ".join(f"{p.x},{p.y}" for p in path))

    def circle(point: Point, radius: str, fill: str) -> None:
        points.append(point)
        SubElement(drawing, "circle", cx=str(point.x), cy=str(point.y), r=radius, fill=fill)

    def label(point: Point, text: str) -> None:
        # Move a soft label away from wires when a nearby position is clear.
        half_width = max(1, ceil(len(text) * 0.35))
        for dx, dy in ((0, 0), (0, -2), (0, 2), (-half_width - 2, 0), (half_width + 2, 0)):
            candidate = Point(point.x + dx, point.y + dy)
            area = Bounds(
                Point(candidate.x - half_width, candidate.y - 1),
                Point(candidate.x + half_width, candidate.y),
            )
            if not any(intersection(area, item) for item in (*wire_bounds, *occupied_labels)):
                point = candidate
                occupied_labels.append(area)
                break
        # Reserve a full em per character on both sides and two units above/below.
        width = len(text)
        points.extend((Point(point.x - width, point.y - 2), Point(point.x + width, point.y + 2)))
        node = SubElement(
            drawing,
            "text",
            x=str(point.x),
            y=str(point.y),
            stroke="none",
            fill="#20252b",
            attrib={"font-family": "sans-serif", "font-size": "1", "text-anchor": "middle"},
        )
        node.text = _xml_text(text)

    for wire in geometry.wires:
        if wire.start.x == wire.end.x:
            start_y = wire.start.y + (0.33 if wire.start in geometry.crossings else 0)
            end_y = wire.end.y - (0.33 if wire.end in geometry.crossings else 0)
            if start_y != wire.start.y or end_y != wire.end.y:
                points.extend((wire.start, wire.end))
                SubElement(
                    drawing,
                    "line",
                    x1=str(wire.start.x),
                    y1=str(start_y),
                    x2=str(wire.end.x),
                    y2=str(end_y),
                )
                continue
        stroke((wire.start, wire.end))
    for symbol in geometry.symbols:
        points.extend((symbol.body.minimum, symbol.body.maximum))
        for path in symbol.strokes:
            stroke(path)
        for text in symbol.labels:
            label(text.position, text.text)
    for terminal, placement in geometry.boundary:
        circle(placement.position, "0.28", "white")
        label(
            Point(
                placement.position.x,
                placement.position.y + (2 if placement.outward is Direction.UP else -1),
            ),
            "/".join(map(str, terminal.interface)),
        )
    for junction in sorted(geometry.junctions):
        circle(junction, "0.32", "#20252b")
    for opened in geometry.opens:
        points.append(opened)
        for direction in (-1, 1):
            SubElement(
                drawing,
                "line",
                x1=str(opened.x - 0.55),
                y1=str(opened.y - direction * 0.55),
                x2=str(opened.x + 0.55),
                y2=str(opened.y + direction * 0.55),
            )
    for end, name in geometry.stubs:
        label(Point(end.x, end.y - 1), name)
    left, right = min(p.x for p in points) - 2, max(p.x for p in points) + 2
    top, bottom = min(p.y for p in points) - 2, max(p.y for p in points) + 2
    svg.set("viewBox", f"{left} {top} {right - left} {bottom - top}")
    background.attrib.update(
        {"x": str(left), "y": str(top), "width": str(right - left), "height": str(bottom - top)}
    )
    return tostring(svg, encoding="unicode") + "\n"


def save_svg(document: SchematicDocument, path: str | Path) -> None:
    """Save one validated sheet as a standalone SVG."""
    Path(path).write_text(render_svg(document), encoding="utf-8", newline="")
