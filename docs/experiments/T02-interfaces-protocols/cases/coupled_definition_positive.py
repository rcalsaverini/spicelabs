"""A consumer-side structural protocol can observe D and P together."""

from typing import assert_type

from prototype import (
    Resistor,
    ResistorSpec,
    ThirdPartyOccurrence,
    ThirdPartySpec,
    instantiate_coupled,
    requires_nonpolarized_coupled,
    requires_powered,
    requires_third_party_coupled,
    requires_two_terminal_resistive,
)


def positive_coupled() -> None:
    resistor = instantiate_coupled(ResistorSpec(10_000.0))
    assert_type(resistor, Resistor)
    requires_two_terminal_resistive(resistor)
    requires_nonpolarized_coupled(ResistorSpec(10_000.0))

    third_party = instantiate_coupled(ThirdPartySpec())
    assert_type(third_party, ThirdPartyOccurrence)
    requires_powered(third_party)
    requires_third_party_coupled(ThirdPartySpec())
