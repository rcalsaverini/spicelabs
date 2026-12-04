# Agent instructions

## Mandatory reading

Before changing anything, read [CONSTITUTION.md](CONSTITUTION.md) in full. It defines the durable architectural, domain and scientific decision rules for this repository. Apply it when designing, implementing, testing and reviewing changes.

Read the current [README.md](README.md), relevant source files, tests and any applicable local instructions. Do not assume that an earlier task description reflects the current implementation.

## Repository layout

- `spicelab/`: reusable toolkit, domain, application use cases, ports, adapters, bootstrap and CLI.
- `electronics/`: concrete circuit blocks, component models, experiments and electrical tests.
- Root `pyproject.toml`: workspace configuration, lint rules and test configuration.
- `uv.lock`: committed dependency resolution.

The toolkit must remain independent of particular circuits. Follow the existing Ruff import boundaries. Keep external simulator, layout and GUI integrations in their adapters; use SKiDL directly in circuit scripts as appropriate.

## Working procedure

1. Inspect the existing behavior and tests; identify the domain contract and affected boundaries.
2. Implement the smallest complete change that addresses the task, using existing libraries where appropriate.
3. Add or update tests for changed behavior and actual invariants.
4. Run relevant checks, including real simulator integration when the change affects simulation. Use a headless Matplotlib backend for noninteractive cloud execution.
5. Update affected documentation and record consequential decisions. Keep unrelated changes out of the patch.
6. Report changed behavior, verification commands and outcomes, assumptions, unresolved issues and any checks that could not run.

Do not change circuit designs unrelated to the task, weaken tests, invent physical component data or amend the constitution to make a patch pass. Surface constitutional conflicts for owner review.

## Development commands

Consult the README for prerequisites and platform-specific setup. The project requires Python 3.12 or later and a compatible ngspice shared library.

```sh
uv sync --all-packages
uv run spicelab doctor
uv run spicelab check
uv run spicelab test --slow
uv run pytest -q
```

Run applicable experiments with `uv run spicelab run <experiment>`. Use `uv run spicelab list` to discover available circuits and experiments. For headless plotting, set `MPLBACKEND=Agg`; do not use the interactive live scope as a headless acceptance check.

Generated experiment artifacts normally belong under the gitignored `electronics/out/`. Do not commit secrets, local environments, temporary output or unrequested generated files.

A passing lint check is not evidence of electrical correctness. A passing simulation is not evidence of physical assembly or measurement. Report each kind of validation separately.
