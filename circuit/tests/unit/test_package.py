"""Package smoke tests for the circuit workspace library."""

import dimensional

import circuit


def test_package_imports() -> None:
    assert circuit.__name__ == "circuit"
    assert dimensional.__name__ == "dimensional"
