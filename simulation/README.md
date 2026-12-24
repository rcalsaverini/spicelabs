# Spicelab Simulation

`spicelab-simulation` compiles materialized [Circuit](../circuit/README.md)
instances into ngspice decks. The Python package is `spicelab_simulation`.
Circuit topology and the test bench are separate. The bench supplies the
reference node and stimulus, and the analysis specifies what to solve.

## Run a circuit

Install the ngspice executable and make it available on `PATH`. From the
workspace root, run the [passive experiment](../electronics/experiments/passive_simulation.py):

```sh
uv run --locked python electronics/experiments/passive_simulation.py
```

The example accepts `SPICELAB_NGSPICE` as a path override. The library accepts
the path directly through `executable=`. Compiling a deck does not require
ngspice.

```python
from circuit import ResistorSpec
from circuits.voltage_divider import voltage_divider
from dimensional import V, kOhm
from spicelab_simulation import (
    Bench,
    DcVoltage,
    OperatingPoint,
    SourceCurrent,
    VoltageProbe,
    simulate,
)

divider = voltage_divider(ResistorSpec(10 * kOhm)).instantiate("VD")
p = divider.ports
result = simulate(
    divider,
    bench=Bench(p.gnd, (DcVoltage("supply", p.vin, p.gnd, 5 * V),)),
    analysis=OperatingPoint(),
    probes=(VoltageProbe("out", p.out), SourceCurrent("input", "supply")),
)
print(result.voltage("out"))  # 2.5 V
print(result.current("input"))  # -250 µA, positive into the source's + terminal
```

The reference and source connections use ports on the root instance. A voltage
probe can also observe a descendant occurrence's materialized port. Specify
its negative port for a differential measurement. Otherwise voltage is
relative to the bench reference.

## Analyses and artifacts

- `OperatingPoint` returns dimensional voltage and current scalars.
- `AcSweep` returns a frequency axis and complex voltage and current samples.
  Linear sweeps take a total point count. Decade sweeps take points per decade
  and end at the last grid point at or below the requested stop.
- `Transient` returns the actual simulator time samples and real voltage and
  current traces, starting at zero. A step source uses a finite linear rise.

The release supports ideal resistors, nonpolarized capacitors, inductors,
and bench voltage sources. The solver uses nominal component values, and the
simulation does not check ratings or predict manufacturing variation.
Unsupported component definitions are rejected with their occurrence paths.

`compile_netlist` returns the deterministic deck and scoped node and element
maps. A completed result or backend error carries the deck, solver version
when available, and both output streams. Pass `artifacts_dir=Path(...)` to
retain the deck, raw plot, and logs in a new directory. The default solver
timeout is 30 seconds. Set `timeout=` to change it.

## Verification

Run the simulation tests from the workspace root. Set
`SPICELAB_REQUIRE_NGSPICE=1` to require the real solver rather than skip
its integration tests when the executable is absent.

```sh
SPICELAB_REQUIRE_NGSPICE=1 uv run --locked pytest --strict-markers simulation/tests
```
