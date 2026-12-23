from typing import assert_type

from prototype import (
    Definition,
    DerivedOccurrence,
    accept_explicit_definition,
)


def positive_covariance(value: Definition[DerivedOccurrence]) -> None:
    accept_explicit_definition(value)
    assert_type(value.instantiate("derived"), DerivedOccurrence)
