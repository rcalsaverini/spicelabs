# Circuit DSL typing and runtime experiments

These are the self-contained proofs and historical evidence for
[`docs/circuit-dsl-spec-v0.1.md`](../circuit-dsl-spec-v0.1.md). The
[implementation plan](../circuit-dsl-implementation-plan.md) and
[`circuit/tests`](../../circuit/tests/README.md) describe the current
production direction and acceptance contract. No experiment may modify
`circuit/`, `dimensional/`, project dependencies or another experiment's
directory.

## Preserved evidence

The archived material contains the eight scoped reports, prototype models,
positive/negative fixtures, runtime assertion probes, central synthesis
probes and the independent conformance-suite audit. Keep these as evidence
for decisions involving variance, recursive aliases, literal widths, nominal
and structural constraints, quantities, scope identity, interface
reconstruction and runtime validation. Prototype successes and limitations
remain historical observations with their recorded checker versions.

Ten exploratory source files originally written under ignored `results/`
directories in T02 and T03 have been copied byte-for-byte to the respective
`probes/` directories. These sources are part of the reproducible evidence.
Their original locations are retained locally where available.

Each task's `evidence/` directory contains byte-for-byte snapshots of its
final checker JSON, console summaries, exploratory diagnostics and runtime
outputs, where available. The central directory has its own
[`evidence/`](central/evidence/) archive. Original output paths in historical
reports and commands refer to `results/`. Look for the corresponding file
name in `evidence/` when reading a fresh checkout. Some initial failed
development runs were omitted from the archive. The snapshots retain the
original diagnostic paths and commands, which may contain absolute paths
from the original environment.

The tool installation, caches, bytecode, regenerated results and earlier
development outputs remain excluded through `.gitignore`. Future runs
should write to `results/` and leave the historical evidence intact.

## Checker contract

All static fixtures target Python 3.14.10. Required gates are **mypy 2.4.1**
and **Pyright 1.1.414**. Informational gates are **ty 1.5.0**,
**basedpyright 1.40.2**, **Pyrefly 1.5.3**, and **Zuban 0.11.2**.
These tools are installed only in ignored `.tools/`; no repository dependency
was changed. Pin these exact versions when quoting results.

To recreate the isolated tool environment if needed, use Python 3.14 and
install the recorded versions into a separate local environment.

```sh
uv venv --python 3.14 docs/experiments/.tools
uv pip install --python docs/experiments/.tools/bin/python \
  mypy==2.4.1 pyright==1.1.414 ty==1.5.0 basedpyright==1.40.2 \
  pyrefly==1.5.3 zuban==0.11.2
```

Run from the repository root:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs PYTHONPATH=docs/experiments/TASK \
  uv run python docs/experiments/run_checkers.py docs/experiments/TASK/cases/*.py
```

The runner checks all supplied files as one module graph. Put fixture modules in
`cases/`, shared local stubs outside `cases/`, and add the task directory to
`PYTHONPATH` when invoking the runner:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs PYTHONPATH=docs/experiments/TASK \
  uv run python docs/experiments/run_checkers.py \
  docs/experiments/TASK/cases/*.py
```

Every independently rejected expression belongs in its own file or function,
with `# expect-error` on the actual offending source line. Passing files have
no markers. The runner requires exact equality between marked error lines and
diagnostic locations for every tool. A checker crash, inability to resolve an
import, or a diagnostic on another line is not a pass. Do not use `ignore`,
`cast`, `Any`, or a type assertion to force an expected outcome. `assert_type`
is required for positive inference contracts. Compare checker output manually
as well: location equality does not prove that the *reason* is correct.

### Harness self-test

Verify local import resolution, the task-directory `PYTHONPATH`, and
basename-boundary diagnostic extraction with:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs PYTHONPATH=docs/experiments/harness_smoke \
  uv run python docs/experiments/run_checkers.py \
  docs/experiments/harness_smoke/definition.py \
  docs/experiments/harness_smoke/negative_definition.py
```

All six tools must report `PASS`. Do not place Pyright fixtures under a hidden
directory such as `.cache/`: Pyright ignores files there even when passed
explicitly. A task-local module resolved through `PYTHONPATH` needs a
task-directory `py.typed` marker under the strict shared config; this declares
inline typing and is not a diagnostic suppression.

The runner returns failure for required-tool mismatches only; informational
mismatches remain explicit in its console and JSON output. Store raw JSON under
ignored `results/`, and summarize exact commands, versions, all six outcomes,
and important diagnostic codes/reasons in `report.md`.

Run runtime probes with:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs PYTHONPATH=circuit/src:dimensional/src:docs/experiments/TASK \
  uv run python docs/experiments/TASK/runtime_probe.py
```

Runtime probes must use assertions and independent expected values, and print
a summary. Static acceptance cannot prove a runtime invariant. When a target is
not supported, distinguish (a) impossible in ordinary Python typing, (b)
unsupported by a particular checker, (c) an inconsistent specification example,
and (d) a deliberately runtime-only rule. Recommend the smallest sound API or
specification adjustment.

## Reports

The centralized synthesis, requirement-to-evidence matrix, gap classification
and implementation strategy is [`REPORT.md`](REPORT.md).
The audit of the owner-added `circuit/tests` conformance suite (commit
`e1263c7`), including its revised contract and test-quality findings, is
[`CIRCUIT_TEST_SUITE_AUDIT.md`](CIRCUIT_TEST_SUITE_AUDIT.md).

Each task owns exactly one `TT-name/` directory. Its `report.md` must contain:
scope and requirement citations; prototype declarations; positive and negative
experiments; six-checker result table; runtime results where applicable;
unexpected behavior and independently judged conclusions; recommended public
signatures/representation; limitations and unresolved questions. Reports must
say whether required tools passed, not merely whether commands exited zero.
