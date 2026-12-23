"""Lead synthesis probe: combine explicit covariance, frozen dataclasses, and defaults.

T01/T02/T03 establish that explicit covariant TypeVars are portable across all
six checkers for frozen generic dataclasses, while T06 establishes that a
class-level PEP 695 generic default is portable. This fixture checks the
combination used in the centralized recommendation: a legacy ``Generic`` class
whose ``TypeVar`` carries both ``covariant=True`` and ``default=Literal[8]``.
It also isolates the unsupported bare PEP 695 alias default in comments.
"""

from dataclasses import dataclass
from typing import Generic, Literal, TypeVar, assert_type


P_co = TypeVar("P_co", covariant=True)
N_co = TypeVar("N_co", bound=int, covariant=True, default=Literal[8])


@dataclass(frozen=True)
class PortVector(Generic[P_co, N_co]):
    width: N_co
    ports: tuple[P_co, ...]


@dataclass(frozen=True)
class DACPorts(Generic[N_co]):
    bits: PortVector[object, N_co]
    out: object
    gnd: object


# A plain PEP 695 alias preserves the class default consistently across all six.
type DACAlias = DACPorts


def widen(d: DACPorts[Literal[8]]) -> DACPorts[int]:
    return d


def default_class(d: DACPorts) -> None:
    assert_type(d, DACPorts[Literal[8]])


def default_alias(d: DACAlias) -> None:
    assert_type(d, DACPorts[Literal[8]])


def take8(d: DACPorts[Literal[8]]) -> None:
    pass


def literal_input(width8: Literal[8]) -> None:
    vector = PortVector[object, Literal[8]](width=width8, ports=())
    dac = DACPorts(bits=vector, out=object(), gnd=object())
    assert_type(dac, DACPorts[Literal[8]])
    take8(dac)


# Observed separately (not part of this passing fixture):
#   type DACAliasP[N: int = Literal[8]] = DACPorts[N]
# Pyright 1.1.414 and basedpyright 1.40.2 substitute the bound ``int`` for an
# omitted PEP 695 alias default. Prefer ``type DACAlias = DACPorts`` (which uses
# the class TypeVar default) or always specialize the alias explicitly.
