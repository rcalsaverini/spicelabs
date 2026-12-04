"""Comparator block using a behavioral source (slice-friendly)."""

from __future__ import annotations

from skidl.pyspice import B, R, node

from spicelab import SimulationRole, circuit_block, simulation_part, tol


def comparator(inp, inn, out, vcc, gnd, *, name=None, r_load=10e3, vout_high=None):
    """Idealized comparator: *out* swings toward *vcc* or *gnd*."""
    with circuit_block(name, default="comparator") as block:
        vhi = vout_high if vout_high is not None else 5.0
        rload = R(value=tol(r_load, 0.05))
        rload.ref = block.ref("RLOAD")
        rload[1] += out
        rload[2] += vcc
        bout = simulation_part(B(), SimulationRole.BEHAVIORAL)
        bout.ref = block.ref("BCMP")
        bout["p"] += out
        bout["n"] += gnd
        inp_n = node(inp)
        inn_n = node(inn)
        bout.voltage_expression = f"{{V({inp_n})>V({inn_n}) ? {vhi} : 0.05}}"
