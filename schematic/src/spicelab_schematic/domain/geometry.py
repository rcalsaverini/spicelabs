"""Integer geometry with x increasing right and y increasing down."""

from dataclasses import dataclass
from enum import Enum, IntEnum


@dataclass(frozen=True, slots=True, order=True)
class Point:
    x: int
    y: int

    def __post_init__(self) -> None:
        if type(self.x) is not int or type(self.y) is not int:
            raise TypeError("Schematic coordinates must be integers")


@dataclass(frozen=True, slots=True)
class Bounds:
    minimum: Point
    maximum: Point

    def __post_init__(self) -> None:
        if self.minimum.x > self.maximum.x or self.minimum.y > self.maximum.y:
            raise ValueError("Bounds must be ordered on both axes")

    def inflated(self, amount: int) -> "Bounds":
        return Bounds(
            Point(self.minimum.x - amount, self.minimum.y - amount),
            Point(self.maximum.x + amount, self.maximum.y + amount),
        )

    def contains(self, point: Point) -> bool:
        return (
            self.minimum.x <= point.x <= self.maximum.x
            and self.minimum.y <= point.y <= self.maximum.y
        )


class Direction(Enum):
    RIGHT = Point(1, 0)
    DOWN = Point(0, 1)
    LEFT = Point(-1, 0)
    UP = Point(0, -1)

    def step(self, origin: Point) -> Point:
        return Point(origin.x + self.value.x, origin.y + self.value.y)


class Rotation(IntEnum):
    ZERO = 0
    CLOCKWISE_90 = 1
    CLOCKWISE_180 = 2
    CLOCKWISE_270 = 3


@dataclass(frozen=True, slots=True)
class Placement:
    position: Point
    rotation: Rotation = Rotation.ZERO
    reflected: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.position, Point) or not isinstance(self.rotation, Rotation):
            raise TypeError("A placement requires a Point and a Rotation")
        if type(self.reflected) is not bool:
            raise TypeError("Placement reflection must be boolean")

    def point(self, point: Point) -> Point:
        offset = self._offset(point)
        return Point(offset.x + self.position.x, offset.y + self.position.y)

    def direction(self, direction: Direction) -> Direction:
        return Direction(self._offset(direction.value))

    def bounds(self, bounds: Bounds) -> Bounds:
        a, b = self.point(bounds.minimum), self.point(bounds.maximum)
        return Bounds(Point(min(a.x, b.x), min(a.y, b.y)), Point(max(a.x, b.x), max(a.y, b.y)))

    def _offset(self, point: Point) -> Point:
        x, y = (-point.x if self.reflected else point.x), point.y
        return (Point(x, y), Point(-y, x), Point(-x, -y), Point(y, -x))[self.rotation]


@dataclass(frozen=True, slots=True)
class WireSegment:
    start: Point
    end: Point

    def __post_init__(self) -> None:
        if (self.start.x == self.end.x) == (self.start.y == self.end.y):
            raise ValueError("A wire segment must be nonzero and orthogonal")

    @property
    def bounds(self) -> Bounds:
        return Bounds(
            Point(min(self.start.x, self.end.x), min(self.start.y, self.end.y)),
            Point(max(self.start.x, self.end.x), max(self.start.y, self.end.y)),
        )


def intersection(a: Bounds, b: Bounds) -> Bounds | None:
    left, right = max(a.minimum.x, b.minimum.x), min(a.maximum.x, b.maximum.x)
    top, bottom = max(a.minimum.y, b.minimum.y), min(a.maximum.y, b.maximum.y)
    if left <= right and top <= bottom:
        return Bounds(Point(left, top), Point(right, bottom))
    return None
