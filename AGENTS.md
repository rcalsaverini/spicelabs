# Working in spicelabs

## Mandatory reading

Before changing anything, read [CONSTITUTION.md](CONSTITUTION.md) in full.
It defines the durable architectural, domain and scientific decision rules
for this repository. Read the current README, relevant code, tests and local
instructions after synchronizing with the remote.

## Remote synchronization and PR readiness (mandatory)

Multiple agents and humans may update this repository concurrently. Treat
local branches and previously inspected files as potentially stale.

- Before starting any change, resuming work, or making a further change after
  an interruption, run `git fetch --prune origin`. Check the current branch,
  working tree and its relationship to the corresponding remote branch
  (if it exists), and to `origin/main`. Do not rely on a cached remote-tracking
  ref or an earlier checkout.
- Never edit a stale local version of a branch. Incorporate any changes from
  its current remote counterpart before proceeding. Fast-forward when
  possible; if histories have diverged, inspect and reconcile both sides
  without discarding local or remote work. For a new branch, start from
  the freshly fetched intended base.
- At the same checkpoints, determine whether the working branch needs changes
  from `origin/main`. Integrate upstream changes before continuing when
  behind, resolve conflicts deliberately, and re-read affected instructions,
  code and tests. Do not assume that a conflict-free merge preserves behavior.
- Fetch again before committing or pushing completed work and before requesting
  review. If the remote branch or main advanced, reconcile the new changes,
  rerun affected checks and repeat the readiness check. Never force-push,
  reset away work, or overwrite another contributor's changes to bypass
  divergence. Do not silently stash or discard someone else's changes.
- Every PR handed to the owner for approval must be up to date with its
  target base (normally `origin/main`), conflict-free and mergeable. Check
  the actual remote PR mergeability status (for example, via GitHub or
  `gh pr view`), wait for relevant required checks to finish where possible,
  and resolve merge conflicts and failing required checks within scope
  before requesting approval. Do not shift routine integration work to
  the owner. Do not merge the PR without authorization.
- If remote access, branch reconciliation, required checks or mergeability
  verification is blocked, report the exact blocker and do not claim the PR
  is ready. A future upstream change can invalidate a previously verified
  mergeable state; recheck on every resumption or review handoff.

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

## Working procedure and reporting

- Inspect the current behavior and tests; identify the domain contract and
  affected boundaries. Implement the smallest complete change using existing
  libraries where appropriate. Keep unrelated changes out of the patch.
- Update affected documentation and record consequential decisions. Do not
  change unrelated circuit designs, invent physical component data, weaken
  tests or amend the constitution to make a patch pass. Surface constitutional
  conflicts for owner review.
- Report changed behavior, verification commands and actual outcomes,
  assumptions, unresolved issues and checks that could not run. A passing
  lint check is not evidence of electrical correctness; a passing simulation
  is not evidence of physical assembly or measurement.
- Do not commit secrets, local environments, temporary output or unrequested
  generated files.
