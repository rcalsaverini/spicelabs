from typing import Final

from .prefixes import (
    femto,
    giga,
    kilo,
    mega,
    micro,
    milli,
    nano,
    pico,
)
from .quantities import (
    Capacitance,
    Charge,
    Conductance,
    Current,
    Energy,
    Frequency,
    Inductance,
    MagneticFlux,
    MagneticFluxDensity,
    Power,
    Resistance,
    Temperature,
    Time,
    Voltage,
)

# Resistance

Ohm: Final = Resistance(1)

uOhm: Final = micro * Ohm
mOhm: Final = milli * Ohm
kOhm: Final = kilo * Ohm
MOhm: Final = mega * Ohm
GOhm: Final = giga * Ohm


# Conductance

S: Final = Conductance(1)

nS: Final = nano * S
uS: Final = micro * S
mS: Final = milli * S


# Voltage

V: Final = Voltage(1)

nV: Final = nano * V
uV: Final = micro * V
mV: Final = milli * V
kV: Final = kilo * V


# Current

A: Final = Current(1)

fA: Final = femto * A
pA: Final = pico * A
nA: Final = nano * A
uA: Final = micro * A
mA: Final = milli * A
kA: Final = kilo * A


# Capacitance

F: Final = Capacitance(1)

fF: Final = femto * F
pF: Final = pico * F
nF: Final = nano * F
uF: Final = micro * F
mF: Final = milli * F


# Inductance

H: Final = Inductance(1)

nH: Final = nano * H
uH: Final = micro * H
mH: Final = milli * H


# Power

W: Final = Power(1)

pW: Final = pico * W
nW: Final = nano * W
uW: Final = micro * W
mW: Final = milli * W
kW: Final = kilo * W
MW: Final = mega * W


# Energy

J: Final = Energy(1)

nJ: Final = nano * J
uJ: Final = micro * J
mJ: Final = milli * J
kJ: Final = kilo * J


# Time

s: Final = Time(1)

ps: Final = pico * s
ns: Final = nano * s
us: Final = micro * s
ms: Final = milli * s

minute: Final = 60 * s
hour: Final = 60 * minute


# Frequency

Hz: Final = Frequency(1)

mHz: Final = milli * Hz
kHz: Final = kilo * Hz
MHz: Final = mega * Hz
GHz: Final = giga * Hz


# Charge

C: Final = Charge(1)

pC: Final = pico * C
nC: Final = nano * C
uC: Final = micro * C
mC: Final = milli * C

Ah: Final = Charge(3600)
mAh: Final = milli * Ah


# Temperature

K: Final = Temperature(1)


# Magnetic flux

Wb: Final = MagneticFlux(1)

uWb: Final = micro * Wb
mWb: Final = milli * Wb


# Magnetic flux density

T: Final = MagneticFluxDensity(1)

uT: Final = micro * T
mT: Final = milli * T
