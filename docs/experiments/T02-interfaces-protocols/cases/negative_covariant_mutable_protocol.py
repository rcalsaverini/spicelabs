from typing import Protocol, TypeVar

T_co = TypeVar("T_co", covariant=True)


class MutableBoxProtocol(Protocol[T_co]):  # expect-error
    value: T_co
