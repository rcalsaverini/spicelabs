# Working in spicelabs

- `spicelab/` is the reusable library and CLI. `electronics/` owns the
  circuits, component models, experiments, and electrical tests.
- Keep `spicelab/domain/` independent of I/O and vendor libraries.
  Application use cases depend on domain types and ports. Implement the ports
  in `adapters/` and connect them in `bootstrap.py`. Keep circuit-specific
  behavior in `electronics/`, which consumes the public library API.
- Within the library, isolate SKiDL, InSpice/ngspice, bblayout, and Matplotlib
  in adapters. Electronics benches may use SKiDL to define connectivity.
  Reuse the public simulation, measurement, plotting, and reporting APIs.

## Setup and validation

Install native ngspice and the shared library using the [README](README.md).
For Debian 13 amd64 Codex Cloud, run `bash scripts/setup-codex-cloud.sh` and
source `scripts/setup-codex-cloud.sh --env` in each working shell.

```sh
uv sync --locked --all-packages
export MPLBACKEND=Agg
uv run --locked spicelab doctor
uv run --locked spicelab check
uv run --locked spicelab test --slow
uv run --locked pytest -q
uv run --locked spicelab run capacitor_charging
uv run --locked spicelab run comparator_response
```

Keep `uv.lock` committed and update it deliberately when changing dependencies.
Experiment outputs belong under the ignored `electronics/out/` directory.
Use a graphical session and an interactive backend for `--live`.

## Tests and electrical changes

- Put domain and adapter unit tests in `spicelab/tests/unit/`. Exercise the
  real simulator in `spicelab/tests/integration/` and check circuit behavior
  in `electronics/tests/`. Mark expensive cases `slow` and use a seed for
  Monte Carlo. Run the full suite after changing simulator infrastructure.
- Diagnose setup and native loading with `doctor`. Confirm electrical failures
  against the generated netlist, model, and expected operating conditions.
  Keep ngspice in integration tests and preserve meaningful assertions.
- Use SI units and document component models, supply and load conditions,
  sweep or transient resolution, and the physical basis for tolerances.
  Explain approximations and validity limits in circuit or experiment docs.
  Review changes to regression baselines against the expected electrical behavior.
- Keep environment fixes at the setup or adapter boundary. For circuit changes,
  update the associated bench and electrical tests when expected behavior
  changes and explain the reason.
