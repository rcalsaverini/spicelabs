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

- `dimensional/` is an independent workspace library for physical quantities,
  SI units, dimensional algebra, and generated typing. It has no dependency on
  Spicelab or electronics. Spicelab consumes it and preserves the legacy unit
  imports from its domain API.
- `circuit/` is the typed, backend-independent circuit declaration DSL library
  specified in `docs/circuit-dsl-spec-v0.1.md`. It may depend on `dimensional`
  but not on Spicelab, electronics or downstream simulator/layout adapters.
- `schematic/` is the independent schematic library (`spicelab-schematic`).
  It consumes `circuit` and owns projection, drawing primitives, layout,
  validation, and rendering. Spicelab consumes it and owns `spicelab-draw`.
- `simulation/` is the independent simulation library (`spicelab-simulation`).
  It consumes `circuit` and `dimensional` and owns test benches, netlist
  compilation, backend adapters, and typed results.
- `instrumentation/` owns sampled signal captures and plotting. Its simulation
  conversion and Matplotlib rendering are independent optional dependencies.
- `spicelab/` is the reusable library and CLI. `electronics/` owns the
  circuits, component models, experiments, and electrical tests.
- Keep `spicelab/domain/` independent of I/O and vendor libraries.
  Application use cases depend on domain types and ports. Implement the ports
  in `adapters/` and connect them in `bootstrap.py`. Keep circuit-specific
  behavior in `electronics/`, which consumes the public library API.
- Within the library, isolate SKiDL, InSpice/ngspice, bblayout, and Matplotlib
  in adapters. Electronics benches may use SKiDL to define connectivity.
  Reuse the public simulation, measurement, plotting, and reporting APIs.

Keep `uv.lock` committed and update it deliberately when changing dependencies.
