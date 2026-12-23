from typing import assert_type

from prototype import (
    AutoDefinition,
    DerivedOccurrence,
    accept_auto_definition,
    auto_make_instance,
)


def positive_covariance(value: AutoDefinition[DerivedOccurrence]) -> None:
    accept_auto_definition(value)
    assert_type(auto_make_instance("derived", value), DerivedOccurrence)
