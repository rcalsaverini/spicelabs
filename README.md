# SPICE sandbox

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

- Blocks: `voltage_divider`, `comparator`, `logic_nand` (DTL NAND with BC547 + 1N4148)
- Experiments: `capacitor_charging`, `comparator_response` (includes breadboard layout), `logic_nand_squares` (square inputs 0°/90°/180° apart)
- Tests: unit, integration, property, Monte Carlo, regression examples

Unwritten 555-related files are intentionally absent (no empty stubs).

## Monte Carlo and transistor gain

Resistor values use `tol(nominal, tolerance)` during trials. For per-trial **BC547** gain, `bc547.lib` defines `.param BC547_BF=350` and `Bf=BC547_BF`. During Monte Carlo, spicelab sets `BC547_BF` on the InSpice circuit via `.param` before each run. Blocks that do not instantiate `BC547` are unaffected; gain sweeps apply when you add those devices and include `bc547.lib`.

## Licensing note

**InSpice is GPL-3.0.** This repo is a personal sandbox; redistribution or product use requires complying with GPL obligations.

## Workspace path

Keep the checkout in a directory whose path is ASCII without spaces. InSpice emits absolute paths in `.include` lines, so spaces or non-ASCII characters in the path can make simulations fail to find model files.

The virtualenv bakes the absolute path into its scripts. After moving or renaming the folder, recreate it with `rm -rf .venv && uv sync`.
