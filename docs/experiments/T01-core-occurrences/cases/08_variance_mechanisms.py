"""Which variance mechanisms agree across all six checkers.

PEP 695 automatic variance works for protocols and for classes that expose a
read-only property.  It does NOT agree across checkers for frozen dataclass
fields: mypy/Pyrefly/Zuban infer covariance from the frozen field while
Pyright/ty/basedpyright treat the field as mutable and invariant.  Explicit
covariant TypeVars work everywhere, including on frozen dataclasses.  The
divergent frozen-dataclass case is exercised separately in
``probes/variance_inference.py``; only universally accepted mechanisms appear
in this passing fixture.
"""

from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar, assert_type

from t01_model import NonPolarizedPorts


P_co = TypeVar("P_co", covariant=True)


class Pep695Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...


class Pep695Property[P]:
    @property
    def ports(self) -> P:
        raise NotImplementedError


@dataclass(frozen=True)
class ExplicitFrozen(Generic[P_co]):
    ports: P_co


class ExplicitProperty(Generic[P_co]):
    @property
    def ports(self) -> P_co:
        raise NotImplementedError


def widen_pep695_protocol(value: Pep695Connectable[NonPolarizedPorts]) -> Pep695Connectable[object]:
    return value


def widen_pep695_property(value: Pep695Property[NonPolarizedPorts]) -> Pep695Property[object]:
    return value


def widen_explicit_frozen(value: ExplicitFrozen[NonPolarizedPorts]) -> ExplicitFrozen[object]:
    return value


def widen_explicit_property(
    value: ExplicitProperty[NonPolarizedPorts],
) -> ExplicitProperty[object]:
    return value


def exercise(
    protocol: Pep695Connectable[NonPolarizedPorts],
    pep695_property: Pep695Property[NonPolarizedPorts],
    frozen: ExplicitFrozen[NonPolarizedPorts],
    explicit_property: ExplicitProperty[NonPolarizedPorts],
) -> None:
    assert_type(widen_pep695_protocol(protocol).ports, object)
    assert_type(widen_pep695_property(pep695_property).ports, object)
    assert_type(widen_explicit_frozen(frozen).ports, object)
    assert_type(widen_explicit_property(explicit_property).ports, object)
