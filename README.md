# SPICE sandbox

A Python electronics workbench for describing circuits, running SPICE analyses and inspecting electrical waveforms and measurements.

**Maturity: Experimental.** Research and learning tools, not a replacement for validated circuit design or measurement equipment.

Start with the [voltage-divider circuit](electronics/circuits/voltage_divider.py), [capacitor-charging experiment](electronics/experiments/capacitor_charging.py) and the working slice below. The reusable simulator lives separately from the circuit and experiment definitions.

Two-package [uv](https://docs.astral.sh/uv/) workspace:

- **`spicelab/`** — ports-and-adapters library and Typer CLI (`spicelab`). It does not embed your circuits.
- **`electronics/`** — models, reusable blocks, experiments (runnable scripts), and tests.

## Development setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/). The Python pin is
in `.python-version` (3.12). The committed `uv.lock` pins SKiDL, InSpice, bblayout,
and the development tools. Native ngspice comes from your platform's package manager.

**Debian or Ubuntu**

```sh
sudo apt-get update
sudo apt-get install -y ngspice libngspice0
```

**macOS**

```sh
brew install ngspice
```

Homebrew installs `libngspice` as a dependency. Keep Homebrew, Python, and the
dynamic library on the same architecture, especially when using Rosetta.

From the repository root on either platform:

```sh
uv sync --locked --all-packages
uv run --locked spicelab doctor
```

On Linux, the adapter looks in the Python toolchain's multiarch directories and
standard library directories for `libngspice.so.0` or `libngspice.so`.
On macOS it checks the Homebrew prefixes for `libngspice` and `ngspice`.
For a custom installation, export `NGSPICE_LIBRARY_PATH` with the absolute path
to the library. A stale override is reported by `doctor`. Check for an
`OP check: ok (V(N1)=1.0000 V)` line to confirm the shared library actually runs
a simulation.

### Codex Cloud

For Debian 13 amd64 Cloud images with `uv` and no `sudo`, use the repository's
[scripts/setup-codex-cloud.sh](scripts/setup-codex-cloud.sh). It downloads
verified Debian packages and extracts them next to the checkout under
`.spicelabs-cloud/`. It installs the locked workspace and runs `doctor`.
The script needs access to `deb.debian.org`, PyPI, and its package file host.
With the default checkout path, use this as the Cloud install script:

```bash
bash /workspace/spicelabs/scripts/setup-codex-cloud.sh
```

Use these startup commands in each Cloud development shell:

```bash
cd /workspace/spicelabs
source scripts/setup-codex-cloud.sh --env
```

This selects the local ngspice binary, shared library, and init script, sets
`MPLBACKEND=Agg`, and places the SKiDL data and caches in writable directories.
Set `SPICELABS_CLOUD_DIR` to the same absolute writable path at install and
startup if you need a different location. On other Linux distributions, use
their native packages and the standard setup above.

### Validation and headless reports

```sh
export MPLBACKEND=Agg
uv run --locked spicelab check
uv run --locked spicelab test --slow
uv run --locked pytest -q
uv run --locked spicelab run capacitor_charging
uv run --locked spicelab run comparator_response
```

`check` runs Ruff lint and format checks plus the library unit and real ngspice
integration tests. `test --slow` runs the electronics tests, including
Hypothesis, Monte Carlo, and regression coverage. The top-level pytest
command runs both suites. GitHub Actions runs these checks by suite on Linux
and macOS and checks that the headless experiments produce nonempty files.

Look for `waveform.csv` and `charging.png` under
`electronics/out/capacitor_charging/`, and `dc_response.png` and
`breadboard.txt` under `electronics/out/comparator_response/`. The comparator
also writes `breadboard.svg` when supported by the layout backend.
Unset `MPLBACKEND` in a graphical session to use the interactive scope.

## CLI

| Command | Purpose |
|--------|---------|
| `uv run spicelab doctor` | Environment check + one-resistor OP |
| `uv run spicelab list` | Circuits and experiments |
| `uv run spicelab run <experiment>` | Run `electronics/experiments/<experiment>.py` |
| `uv run spicelab run <experiment> --live` | Same, with a live scope during transient analyses |
| `uv run spicelab test` | Circuit tests (add `--slow` for property / Monte Carlo) |
| `uv run spicelab check` | Ruff + spicelab tests |

Experiments write under `electronics/out/<name>/` (gitignored).

## Live view

For transient simulations, open a matplotlib scope that draws traces as ngspice solves them:

```bash
uv run spicelab run capacitor_charging --live
uv run spicelab run capacitor_charging --live --live-seconds 10 --signals vout,vin
```

- Default playback stretches the run over **5 s** (`--live-seconds`; use `0` for full speed).
- Node voltages are shown by default; `--signals` limits the traces.
- Close the window when done; the experiment then writes CSV/PNG as usual. Closing early skips pacing only—the simulation still finishes and results stay complete.

## Working slice

- Blocks: `voltage_divider`, `comparator`, `logic_nand` (DTL NAND with BC547 + 1N4148), `ne555_astable` (NE555 clock, transistor-level model in `electronics/models/ne555.lib`)
- Experiments: `capacitor_charging`, `comparator_response` (includes breadboard layout), `logic_nand_squares` (square inputs 0°/90°/180° apart), `ne555_clock_1hz` (astable clock at about 1 Hz)
- Tests: unit, integration, property, Monte Carlo, regression examples

## Composing circuit blocks

Create the bench's SKiDL parts and nets inside the bench function. Resolve
SPICE ground with `Net.fetch("0", fixed_name=True)` inside each bench. If an
existing bench imports `skidl.pyspice.gnd`, replace that import with the
local lookup. The global ground object belongs to the circuit that was
active when SKiDL loaded it.

The divider, behavioral comparator and NAND accept an optional keyword
`name`. Pass a SKiDL net for every external terminal. Pass the same net
object wherever you intend to share a connection.

```python
from circuits.voltage_divider import voltage_divider
from skidl.pyspice import Net, V

from spicelab import OperatingPoint, circuit_block, simulate


def bench():
    ground = Net.fetch("0", fixed_name=True)
    supply = Net("SUPPLY")
    source = V(value=6)
    source["p"] += supply
    source["n"] += ground

    with circuit_block("left"):
        voltage_divider(supply, Net("LEFT_OUT"), ground, name="stage")
    with circuit_block("right"):
        voltage_divider(supply, Net("RIGHT_OUT"), ground, name="stage", r_top=30e3, r_bottom=10e3)


result = simulate(bench, OperatingPoint())
print(result["left_out"].iloc[0], result["right_out"].iloc[0])  # 3.0, 1.5
```

To define a reusable block, put ordinary SKiDL code inside
`with circuit_block(name, default="my_block") as block`. Use
`block.ref("R1")` for the instance's resistor reference and
`block.net("feedback")` for an internal net. Name siblings distinctly
(case-insensitive). Use ASCII letters, digits and single underscores in
names and local roles, starting with a letter. Reserve `__` for generated
names. Allocate each local reference and net role once per block.
Duplicate roles are rejected case-insensitively. The build also rejects
distinct nets that map to the same SPICE node after punctuation normalization
and case folding. Reuse a net object or connect net segments explicitly to
share a connection.

Hierarchy uses SKiDL groups. The simulator receives a flat circuit with
qualified references such as `RDIV_TOP__left__stage` and internal net
names such as `left__stage__feedback`. The same names are available to the
netlist reader and to simulation probes, for example
`save_signals=("@rdiv_top__left__stage[i]",)`. With explicit names, those
identities are independent of sibling construction order. When you omit
`name`, SKiDL numbers groups in construction order (for example,
`divider1`, `divider2`). Update any probes that used the old fixed
component references or NAND internal net names.

Simulation and connectivity inspection each invoke the bench in a fresh
SKiDL circuit. Treat net and part objects as local to that build, and
retain stable names when referring to components across builds. These
operations are intended for sequential use because SKiDL and ngspice
maintain process-wide state.

## Simulation results and signals

`simulate(bench, analysis, **bench_params)` returns a `SimulationResult` with a
pandas DataFrame in `data`. Transient, AC, and DC results use ngspice's actual
sample coordinates under `time` (s), `frequency` (Hz), and `sweep` (the
swept quantity's unit). Adaptive transient samples remain nonuniform. An
operating point contains one row with no independent variable.
`result.metadata["axis"]` names that column or is `None`.
`result.metadata["units"]` maps column names to units, with `None` for unknown
units. DC results also record `sweep_source`.

- Node voltages keep their case-insensitive names. Use
  `result.differential_voltage("vin", "out")` for **V(vin) − V(out)** and
  `"0"` for ground.
- Voltage-source and inductor branch currents use `i(v1)` and `i(l1)` names.
  The sign follows SPICE's positive-to-negative terminal convention, so a
  supply delivering current typically reads negative.
- Request device parameters alongside the default vectors with
  `save_signals=("@r1[i]", "@r1[p]")`. For a resistor, these are current
  from the first terminal to the second (A) and absorbed power (W).
  Availability depends on the device and analysis. For AC current, use a
  branch current or a zero-volt series sense source. The adapter rejects AC
  `@device[param]` requests because ngspice can return DC bias quantities
  there. Missing or empty requested signals raise an error.
- AC samples are complex phasors. Use `abs(result["out"])` for magnitude,
  `numpy.angle(result["out"])` for phase in radians, and the array's
  `.real` and `.imag` for its components. To plot a transfer function, use
  the ratio of output to input phasors. `plots.bode_plot` displays
  `20 log10(|signal|)` for the selected column. A zero magnitude is −∞ dB.
- `save_csv(..., result.data, ...)` stores complex samples in Python's
  complex-number text format. Read them back with, for example,
  `pandas.read_csv(path, converters={"out": complex})`. CSV stores the
  waveform table and leaves metadata in the in-memory result.

Use `SolverOptions(relative_tolerance=..., current_tolerance_a=...,
voltage_tolerance_v=...)` via the `solver_options` argument to override
ngspice's RELTOL, ABSTOL and VNTOL. Unset fields leave backend defaults in
effect. `Transient(start_s=..., max_step_s=..., ...)` configures the output
start and the maximum integration step in seconds for both batch and live
runs. A transient must cover its capture window and reach its requested end
time. With a nonzero capture start, the first sample may follow that start
by up to the maximum step. The normal ngspice default is the smaller of
the requested step and one fiftieth of the capture window. DC and AC sweeps must
cover their requested sample grid. When a sweep stop falls between grid
points, the last point inside the requested range is expected. Some
ngspice versions return only one sample for a two-point linear AC sweep.
The adapter reports such a result as incomplete.

`time_plot`, `stacked_time_plot` and the live scope are voltage views.
The static helpers reject current and device vectors and require callers
to project complex voltages explicitly before plotting. Use a real-valued
voltage projection in the voltage view and a plot with the appropriate
units for phase, current or power. The live scope omits non-voltage vectors.

Result metadata records the analysis, requested solver options,
ngspice version and captured diagnostics. Missing model includes and
solver failures raise with diagnostic context. These results describe
the simulated circuit under its model assumptions.

## Electrical measurements

Use `spicelab.measure` for threshold timing, transient statistics, AC response,
and signed power and energy. See [Electrical measurements](docs/measurements.md)
for API examples, units, windowing rules and conditions for valid results.

## Component catalog

See the [component catalog contract](docs/component-catalog.md) for model provenance,
physical variants, and pin metadata.

## Monte Carlo and transistor gain

Resistor values use `tol(nominal, tolerance)` during trials. For per-trial **BC547** gain, `bc547.lib` defines `.param BC547_BF=350` and `Bf=BC547_BF`. During Monte Carlo, spicelab sets `BC547_BF` on the InSpice circuit via `.param` before each run. Blocks that do not instantiate `BC547` are unaffected; gain sweeps apply when you add those devices and include `bc547.lib`.

## Licensing note

**InSpice is GPL-3.0.** This repo is a personal sandbox; redistribution or product use requires complying with GPL obligations.

## Workspace path

Keep the checkout in a directory whose path is ASCII without spaces. InSpice emits absolute paths in `.include` lines, so spaces or non-ASCII characters in the path can make simulations fail to find model files.

The virtualenv bakes the absolute path into its scripts. After moving or renaming the folder, recreate it with `rm -rf .venv && uv sync`.
