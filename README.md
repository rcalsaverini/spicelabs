# SPICE sandbox

Two-package [uv](https://docs.astral.sh/uv/) workspace:

- **`spicelab/`** — ports-and-adapters library and Typer CLI (`spicelab`). It does not embed your circuits.
- **`electronics/`** — models, reusable blocks, experiments (runnable scripts), and tests.

## Requirements

- Python **3.12+** (InSpice 1.7 requires it)
- **ngspice** with **libngspice** (`brew install ngspice` on macOS)

On macOS, InSpice often fails to load ngspice until `NGSPICE_LIBRARY_PATH` points at Homebrew’s dylib. `spicelab doctor` sets this automatically when possible (typically `/opt/homebrew/opt/libngspice/lib/libngspice.dylib`).

## Setup

```bash
uv sync --all-packages
uv run spicelab doctor
```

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