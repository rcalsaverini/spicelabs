from typing import Final

from spicelab.domain.quantity import (
    Capacitance,
    Charge,
    Conductance,
    Current,
    Energy,
    Frequency,
    Inductance,
    Power,
    Resistance,
    Time,
    Voltage,
)

# SI prefixes

pico: Final = 1e-12
nano: Final = 1e-9
micro: Final = 1e-6
milli: Final = 1e-3
kilo: Final = 1e3
mega: Final = 1e6
giga: Final = 1e9


# Resistance

Ohm: Final = Resistance(1.0)

mOhm: Final = milli * Ohm
kOhm: Final = kilo * Ohm
MOhm: Final = mega * Ohm
GOhm: Final = giga * Ohm


# Capacitance

F: Final = Capacitance(1.0)

pF: Final = pico * F
nF: Final = nano * F
uF: Final = micro * F
mF: Final = milli * F


# Inductance

H: Final = Inductance(1.0)

nH: Final = nano * H
uH: Final = micro * H
mH: Final = milli * H


# Voltage

V: Final = Voltage(1.0)

uV: Final = micro * V
mV: Final = milli * V
kV: Final = kilo * V


# Current

A: Final = Current(1.0)

pA: Final = pico * A
nA: Final = nano * A
uA: Final = micro * A
mA: Final = milli * A
kA: Final = kilo * A


# Power

W: Final = Power(1.0)

nW: Final = nano * W
uW: Final = micro * W
mW: Final = milli * W
kW: Final = kilo * W


# Time

s: Final = Time(1.0)

ps: Final = pico * s
ns: Final = nano * s
us: Final = micro * s
ms: Final = milli * s


# Frequency

Hz: Final = Frequency(1.0)

kHz: Final = kilo * Hz
MHz: Final = mega * Hz
GHz: Final = giga * Hz


# Energy

J: Final = Energy(1.0)

uJ: Final = micro * J
mJ: Final = milli * J
kJ: Final = kilo * J


# Charge

C: Final = Charge(1.0)

pC: Final = pico * C
nC: Final = nano * C
uC: Final = micro * C
mC: Final = milli * C


# Conductance

S: Final = Conductance(1.0)

uS: Final = micro * S
mS: Final = milli * S
