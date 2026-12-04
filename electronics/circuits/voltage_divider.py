"""Resistive voltage divider block."""

from __future__ import annotations

from skidl.pyspice import R

from spicelab import circuit_block


def voltage_divider(vin, vout, gnd, *, name=None, r_top=10e3, r_bottom=10e3):
    """Drive *vout* with ``r_top:r_bottom`` divider from *vin* to *gnd*."""
    with circuit_block(name, default="divider") as block:
        r1 = R(value=r_top)
        r1.ref = block.ref("RDIV_TOP")
        r1[1] += vin
        r1[2] += vout
        r2 = R(value=r_bottom)
        r2.ref = block.ref("RDIV_BOT")
        r2[1] += vout
        r2[2] += gnd
