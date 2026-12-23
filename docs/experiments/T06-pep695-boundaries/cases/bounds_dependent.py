"""A bound may not refer to another type parameter in Python's type system.

Python 3.14 compiles and executes both signatures (see runtime_probe.py), but
the typing specification requires a concrete bound. Each checker reports the
signature line with a different diagnostic reason; see report.md.
"""

from typing import Protocol


class Ports:
    pass


class Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...


class Spec:
    @property
    def ports(self) -> Ports:
        return Ports()


def expose[P, I: Connectable[P]](instance: I, ports: P) -> tuple[I, P]:  # expect-error
    return instance, ports


def expose_quoted[P, I: "Connectable[P]"](instance: I, ports: P) -> tuple[I, P]:  # expect-error
    return instance, ports
