"""Native graphical interpretations of the initial circuit component profile."""

from spicelab.domain.schematic.geometry import Bounds, Direction, Point
from spicelab.domain.schematic.graph import Occurrence
from spicelab.domain.schematic.symbols import (
    Anchor,
    GlyphText,
    SymbolDefinition,
    UnsupportedSymbolError,
)

from circuit import (
    BipolarElectrolyticCapacitorSpec,
    CeramicCapacitorSpec,
    DiodeSpec,
    FilmCapacitorSpec,
    NPNTransistorSpec,
    PNPTransistorSpec,
    PolarizedElectrolyticCapacitorSpec,
    ResistorSpec,
)


def _stroke(*points: tuple[int, int]) -> tuple[Point, ...]:
    return tuple(Point(x, y) for x, y in points)


def _rectangle(left: int, top: int, right: int, bottom: int) -> tuple[Point, ...]:
    return _stroke((left, top), (right, top), (right, bottom), (left, bottom), (left, top))


def _block_symbol(occurrence: Occurrence) -> SymbolDefinition:
    names = tuple("/".join(map(str, terminal.interface)) for terminal in occurrence.terminals)
    right = max(8, 4 * max(map(len, names), default=0) + 2)
    bottom = max(3, 3 * ((len(names) + 1) // 2))
    anchors = tuple(
        Anchor(
            terminal.interface,
            Point(right + 1 if i % 2 else -1, 2 + (i // 2) * 3),
            Direction.RIGHT if i % 2 else Direction.LEFT,
        )
        for i, terminal in enumerate(occurrence.terminals)
    )
    return SymbolDefinition(
        Bounds(Point(0, 0), Point(right, bottom)),
        (_rectangle(0, 0, right, bottom),)
        + tuple(
            (anchor.position, Point(right if i % 2 else 0, anchor.position.y))
            for i, anchor in enumerate(anchors)
        ),
        anchors,
        (GlyphText(Point(right // 2, -1), occurrence.path[-1]),)
        + tuple(
            GlyphText(Point(3 * right // 4 if i % 2 else right // 4, anchor.position.y), name)
            for i, (anchor, name) in enumerate(zip(anchors, names))
        ),
    )


def resolve_symbol(occurrence: Occurrence) -> SymbolDefinition:
    """Resolve a primitive or child block and check its anchor paths."""
    if occurrence.composite:
        result = _block_symbol(occurrence)
    else:
        result = _primitive_symbol(occurrence)
    result.validate_for(occurrence)
    return result


def _primitive_symbol(occurrence: Occurrence) -> SymbolDefinition:
    definition = occurrence.definition
    if isinstance(definition, (NPNTransistorSpec, PNPTransistorSpec)):
        return _transistor(occurrence, definition)
    paths = ("a", "b")
    detail = ""
    marks: tuple[tuple[Point, ...], ...] = ()
    strokes: tuple[tuple[Point, ...], ...]
    if isinstance(definition, ResistorSpec):
        width = 2
        strokes = (_rectangle(-2, -1, 2, 1),)
        detail = repr(definition.resistance.value) + " " + definition.resistance.symbol
    elif isinstance(
        definition,
        (
            CeramicCapacitorSpec,
            FilmCapacitorSpec,
            BipolarElectrolyticCapacitorSpec,
            PolarizedElectrolyticCapacitorSpec,
        ),
    ):
        width = 1
        strokes = (_stroke((-1, -2), (-1, 2)), _stroke((1, -2), (1, 2)))
        detail = repr(definition.capacitance.value) + " " + definition.capacitance.symbol
        if isinstance(definition, PolarizedElectrolyticCapacitorSpec):
            paths = ("positive", "negative")
            marks = (_stroke((-3, -3), (-1, -3)), _stroke((-2, -4), (-2, -2)))
    elif isinstance(definition, DiodeSpec):
        width = 2
        paths = ("anode", "cathode")
        strokes = (_stroke((-2, -2), (2, 0), (-2, 2), (-2, -2)), _stroke((2, -2), (2, 2)))
        detail = definition.part or ""
    else:
        raise UnsupportedSymbolError(f"{occurrence.path!r}: {type(definition).__name__}")
    body = (
        Bounds(Point(-3, -4), Point(2, 2)) if marks else Bounds(Point(-width, -2), Point(width, 2))
    )
    return SymbolDefinition(
        body,
        strokes + marks + (_stroke((-4, 0), (-width, 0)), _stroke((width, 0), (4, 0))),
        (
            Anchor((paths[0],), Point(-4, 0), Direction.LEFT),
            Anchor((paths[1],), Point(4, 0), Direction.RIGHT),
        ),
        _labels(occurrence, detail),
    )


def _labels(occurrence: Occurrence, detail: str) -> tuple[GlyphText, ...]:
    name = GlyphText(Point(0, -5), occurrence.path[-1])
    return (name, GlyphText(Point(0, 5), detail)) if detail else (name,)


def _transistor(
    occurrence: Occurrence, definition: NPNTransistorSpec | PNPTransistorSpec
) -> SymbolDefinition:
    arrow = (
        _stroke((2, 3), (3, 5), (1, 4))
        if isinstance(definition, NPNTransistorSpec)
        else _stroke((1, 4), (0, 2), (2, 3))
    )
    return SymbolDefinition(
        Bounds(Point(-1, -5), Point(3, 5)),
        (
            _stroke((-4, 0), (-1, 0)),
            _stroke((-1, -3), (-1, 3)),
            _stroke((-1, -2), (3, -5), (3, -7)),
            _stroke((-1, 2), (3, 5), (3, 7)),
            arrow,
        ),
        (
            Anchor(("base",), Point(-4, 0), Direction.LEFT),
            Anchor(("collector",), Point(3, -7), Direction.UP),
            Anchor(("emitter",), Point(3, 7), Direction.DOWN),
        ),
        (GlyphText(Point(-4, -4), occurrence.path[-1]),)
        + ((GlyphText(Point(-5, 5), definition.part),) if definition.part else ()),
    )
