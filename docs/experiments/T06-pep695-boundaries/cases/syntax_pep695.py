from typing import Protocol, assert_type


class Marker:
    pass


class Box[T]:
    def __init__(self, value: T) -> None:
        self.value = value


class Reader[T](Protocol):
    @property
    def value(self) -> T: ...


def identity[T](value: T) -> T:
    return value


def read[T](reader: Reader[T]) -> T:
    return reader.value


type Pair[T] = tuple[T, T]


def make_pair[T](value: T) -> Pair[T]:
    return (value, value)


box = Box(Marker())
assert_type(box, Box[Marker])
assert_type(identity(Marker()), Marker)
assert_type(read(box), Marker)
assert_type(make_pair(Marker()), tuple[Marker, Marker])

pair: Pair[Marker] = (Marker(), Marker())
assert_type(pair, tuple[Marker, Marker])

explicit_box = Box[Marker](Marker())
assert_type(explicit_box, Box[Marker])
