"""T03 observation: static tools do not prove tuple length from Literal width.

These constructs are accepted by all six checkers and rejected at runtime by
PortVector.__post_init__ (see runtime_probe.py). This file is a static-only
record of that boundary, not a lawful runtime circuit declaration.
"""

from typing import Literal, assert_type

from t03_widths import (
    Port,
    PortVector,
    make_checked_port_vector,
    make_port_vector,
)


def static_tuple_length_limit(p: Port, width8: Literal[8]) -> None:
    ports7 = (p, p, p, p, p, p, p)
    ports2 = (p, p)

    # Width 8 with 7 and 2 ports is accepted statically.
    wrong7: PortVector[Port, Literal[8]] = PortVector(width=width8, ports=ports7)
    wrong2: PortVector[Port, Literal[8]] = PortVector(width=width8, ports=ports2)
    assert_type(wrong7, PortVector[Port, Literal[8]])
    assert_type(wrong2, PortVector[Port, Literal[8]])

    # Overloaded and plain helpers also accept a mismatched count; the generic
    # fallback keeps dynamic widths possible and defeats length rejection.
    _ = make_checked_port_vector(width8, ports7)
    _ = make_port_vector(width8, ports7)

    # A matching 8-tuple is accepted as well.
    right8: PortVector[Port, Literal[8]] = PortVector(
        width=width8,
        ports=(p, p, p, p, p, p, p, p),
    )
    assert_type(right8, PortVector[Port, Literal[8]])
