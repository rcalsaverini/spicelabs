"""NE555 astable clock block, transistor-level model.

The timer itself is the generic transistor-level subcircuit in
``electronics/models/ne555.lib`` (see that file for provenance and
limits). This block wires it as the classic free-running astable:

- TRIGGER (2) and THRESHOLD (6) share the timing-capacitor node.
- The capacitor charges through RA + RB and discharges through RB
  into DISCHARGE (7), between 1/3 and 2/3 of VCC.
- RESET (4) is tied to VCC; CONTROL (5) gets the usual 10 nF
  decoupling capacitor to ground.

Nominal frequency and duty cycle (ideal thresholds, no discharge
saturation or comparator delay):

    f = 1.44 / ((RA + 2*RB) * C)
    duty = (RA + RB) / (RA + 2*RB)   (always above 50%)

The defaults (RA = 1 kohm, RB = 68 kohm, C = 10 uF) give about
1.05 Hz nominal at any supply, since the thresholds are ratiometric.
"""

from __future__ import annotations

from skidl import SKIDL, Part, Pin
from skidl.pin import pin_types
from skidl.pyspice import C, R
from skidl.tools.spice import node

from spicelab import circuit_block, tol

# DIP-8 pin order of the NE555 subcircuit.
PIN_NAMES = ("GND", "TRIG", "OUT", "RESET", "CTRL", "THRES", "DISCH", "VCC")


def _add_ne555(part, circuit):
    """Add the NE555 as a positional X element (InSpice subcircuit)."""
    nodes = [node(part[name]) for name in PIN_NAMES]
    circuit.X(part.ref, "NE555", *nodes)


_NE555_TEMPLATE = Part(
    name="NE555",
    dest="template",
    tool=SKIDL,
    ref_prefix="X",
    pyspice={"name": "X", "kw": {}, "add": _add_ne555},
    pins=[
        Pin(num=str(number), name=name, func=pin_types.PASSIVE)
        for number, name in enumerate(PIN_NAMES, start=1)
    ],
)


def ne555_astable(
    out,
    vcc,
    gnd,
    *,
    name=None,
    r_a=1e3,
    r_b=68e3,
    c_timing=10e-6,
    c_control=10e-9,
):
    """Free-running NE555 clock driving *out* from *vcc*/*gnd*.

    The timing node is internal; probe it as ``<instance>__timing``
    (for example ``clock__timing`` when ``name="clock"``).
    """
    with circuit_block(name, default="ne555") as block:
        timing = block.net("timing")
        discharge = block.net("discharge")
        control = block.net("control")

        timer = _NE555_TEMPLATE()
        timer.ref = block.ref("XU1")
        timer["GND"] += gnd
        timer["TRIG"] += timing
        timer["OUT"] += out
        timer["RESET"] += vcc
        timer["CTRL"] += control
        timer["THRES"] += timing
        timer["DISCH"] += discharge
        timer["VCC"] += vcc

        ra = R(value=tol(r_a, 0.05))
        ra.ref = block.ref("RA")
        ra[1] += vcc
        ra[2] += discharge

        rb = R(value=tol(r_b, 0.05))
        rb.ref = block.ref("RB")
        rb[1] += discharge
        rb[2] += timing

        cap = C(value=c_timing)
        cap.ref = block.ref("CTIMING")
        cap[1] += timing
        cap[2] += gnd

        ctrl_cap = C(value=c_control)
        ctrl_cap.ref = block.ref("CCTRL")
        ctrl_cap[1] += control
        ctrl_cap[2] += gnd
