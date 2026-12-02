"""Comparator block using a behavioral source (slice-friendly)."""

from __future__ import annotations

from skidl.pyspice import B, R

from spicelab import tol


def comparator(inp, inn, out, vcc, gnd, *, r_load=10e3, vout_high=None):
    """Idealized comparator: *out* swings toward *vcc* or *gnd*."""
    vhi = vout_high if vout_high is not None else 5.0
    rload = R(value=tol(r_load, 0.05))
    rload.ref = "RLOAD"
    rload[1] += out
    rload[2] += vcc
    bout = B()
    bout.ref = "BCMP"
    bout["p"] += out
    bout["n"] += gnd
    inp_n = inp.name.replace("-", "_")
    inn_n = inn.name.replace("-", "_")
    bout.voltage_expression = f"{{V({inp_n})>V({inn_n}) ? {vhi} : 0.05}}"
