"""Explicit PEP 695 function type arguments are not supported.

Python 3.14 raises TypeError at runtime (see runtime_probe.py); all six
checkers reject subscripting a generic function here. Generic functions rely on
inference or contextual typing.
"""


def identity[T](value: T) -> T:
    return value


identity[int](1)
