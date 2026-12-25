# Spicelab Instrumentation

`spicelab_instrumentation` plots completed signal captures. Time and XY
figures use sampled voltage and current traces. AC figures show absolute
magnitude and wrapped phase from complex samples.

The base package accepts in-memory captures with `dimensional` coordinates.
Install `spicelab-instrumentation[plot]` for Matplotlib rendering. Install
`spicelab-instrumentation[simulation]` to convert existing
[simulation results](../simulation/README.md) to captures. The two extras
can be installed independently.

## Run the RC example

From the workspace root with ngspice on `PATH`, run:

```sh
uv run --locked --group instrumentation-plots python electronics/experiments/rc_plots.py
```

The example writes `rc-time.svg`, `rc-xy.svg`, and `rc-ac.svg` under
`rc-plots/`. The XY figure overlays the charging and discharging traces
from two separate transient runs. Use `--output` to choose a directory or
`--ngspice` to specify the simulator executable.

The simulation adapter exposes `capture_from_transient` and
`capture_from_ac` in `spicelab_instrumentation.simulation`. It preserves
the solver's samples and marks the captures as simulated.

## Plot in-memory measurements

```python
from dimensional import ms
from spicelab_instrumentation import Channel, TimeCapture, plot_time, plot_xy

capture = TimeCapture(
    times=(0 * ms, 1 * ms, 2.5 * ms),
    channels=(
        Channel("Input", "V", (0.0, 1.0, 1.0)),
        Channel("Output", "V", (0.0, 0.55, 0.90)),
    ),
    source="measurement",
)
plot_time(capture).savefig("bench-time.svg")
plot_xy(capture, x="Input", y="Output").savefig("bench-xy.png")
```

Time plots share the time axis and separate voltage and current into
different panels. XY plots use paired samples in acquisition order.
`plot_ac` uses a logarithmic frequency axis and plots magnitude in volts
or amperes and phase in degrees. A zero-magnitude sample has undefined phase
and appears as a gap.

Run the plotting suite with both extras using:

```sh
uv run --locked --group instrumentation-plots pytest --strict-markers instrumentation/tests
```
