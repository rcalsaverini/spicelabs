"""Bare literal inference differs between checkers; see report.md.

mypy, Pyright, basedpyright and Pyrefly widen bare literal arguments to
``str``/``int``. ty and Zuban preserve ``Literal["port"]``/``Literal[8]``.
This file is intentionally a checker-divergence fixture: both required
checkers pass, the informational mismatches are recorded by the runner.
"""

from typing import assert_type


def identity[T](value: T) -> T:
    return value


assert_type(identity("port"), str)
assert_type(identity(8), int)
