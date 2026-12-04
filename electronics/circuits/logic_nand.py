"""DTL two-input NAND (diode AND plus one NPN pull-down)."""

from __future__ import annotations

from skidl.pyspice import D, Q, R

from spicelab import circuit_block, tol


def rtl_nand(in_a, in_b, out, vcc, gnd, *, name=None, r_pullup=4.7e3, r_bus=3.3e3, r_base=15e3):
    """NAND built from a diode AND node and one switching transistor.

    Inputs feed the cathode bus through 1N4148 diodes; a pull-up on that bus
    turns the BC547 on only when both inputs are high.
    """
    with circuit_block(name, default="nand") as block:
        pullup = R(value=tol(r_pullup, 0.05))
        pullup.ref = block.ref("RNAND_PU")
        pullup[1] += vcc
        pullup[2] += out

        and_node = block.net("bus")
        bus_pull = R(value=tol(r_bus, 0.05))
        bus_pull.ref = block.ref("RNAND_BUS")
        bus_pull[1] += vcc
        bus_pull[2] += and_node
        rb = R(value=tol(22e3, 0.05))
        rb.ref = block.ref("RNAND_RB")
        rb[1] += and_node
        rb[2] += gnd

        for ref, inp in (("D1", in_a), ("D2", in_b)):
            diode = D()
            diode.ref = block.ref(ref)
            diode.model = "1N4148"
            diode["n"] += inp
            diode["p"] += and_node

        base = block.net("base")
        bias = R(value=tol(r_base, 0.05))
        bias.ref = block.ref("RQ1_BIAS")
        bias[1] += and_node
        bias[2] += base

        transistor = Q()
        transistor.ref = block.ref("Q1")
        transistor.model = "BC547"
        transistor["C"] += out
        transistor["B"] += base
        transistor["E"] += gnd
