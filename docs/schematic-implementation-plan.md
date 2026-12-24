# Spicelab Schematic Implementation Plan

**Status:** Implementation and verification record for the v0.1 milestone stack

**Companion:** [Schematic specification v0.1](schematic-spec-v0.1.md)  
**Authority:** [Constitution](../CONSTITUTION.md), [Circuit DSL specification](circuit-dsl-spec-v0.1.md)

This plan combines the overall implementation sequence and implementation-level milestone plans in one document. Each milestone follows the structure of [DSL milestone 2A](circuit-dsl-milestone-2a-plan.md): baseline and deliverable, contract, invariants, implementation design, TDD sequence and exit gate. Do not advance a milestone by weakening its tests. Record actual results, commit, tool versions and unresolved failures at each exit.

## 1. Baseline and dependency graph

The inspected `circuit/README.md` reports phases 1–4 implemented/verified, with consumer integration next. Public materialized inspection includes `children`, `nets`, `opens`, `local_ports`, `port_bindings`. The inspected `spicelab/app/usecases.py` contains placeholder use cases. This planning pass did not execute the repository suite or inspect every source module. Establish the exact baseline commit and current import rules before changing code. The user's cascade divider is a useful acceptance fixture; confirm its current repository location and API before importing it.

| Milestone | Depends on | Deliverable |
|---|---|---|
| M0 | DSL baseline | Contract fixtures, topology projection and oracle |
| M1 | M0 | Symbol resolution and transforms |
| M2 | M1 | Explicitly placed, manually wired SVG vertical slice |
| M3 | M2 | Independent geometry validator and automatic routing |
| M4 | M3 | Automatic placement for documented subset |
| M5 | M4 | Hierarchical documents and sheet links |
| M6 | M5 | Release conformance and bounded general-layout evaluation |

KiCad, PDF, flattened views and global optimization are follow-on projects, not release gates. M2 is the first useful output; do not delay it for general layout. M3 validation must also protect M2 manual output: implement its basic extractor in M2, then extend it in M3.

### 1.1 Proposed module ownership

```text
spicelab/src/spicelab/
  domain/schematic/
    graph.py           # topology projection values
    geometry.py        # grid, transforms, intersections
    symbols.py         # symbol contracts and terminal mapping
    document.py        # validated positioned sheets
    validation.py      # independent geometry checks
  app/schematic.py     # use cases and required backend contracts
  adapters/schematic/
    circuit_projection.py
    svg.py
    layout.py          # optional external backend translation
  schematic.py         # public convenience API/composition root
spicelab/tests/schematic/
  unit/ integration/ typing/ fixtures/
electronics/           # concrete example scripts and electrical fixtures
```

These paths are proposed, not a mandate to create every file immediately. Inspect existing package boundaries and adapt without weakening the constitution. Projection may be a pure domain service if direct dependence on the upstream circuit model is appropriate; do not create an interface merely to wrap a function. Keep generic algorithms separate from schematic policies. No database, DI framework, repository or aggregate is needed.

### 1.2 Common gates

At baseline and every exit run the repository's existing CI commands (verify exact configuration), including `uv run --locked pytest circuit/tests`, relevant new tests, mypy, Pyright and Ruff. Add new tests to the actual CI collection. Use the locked checker versions, not arbitrary upgrades. For incomplete phases use documented strict pytest markers, never broad xfails; remove each marker when its capability lands. Run all completed tests without exclusions. Add positive and negative typing fixtures where the contract has a meaningful static distinction. Report test counts and unexpected diagnostics. No claim of current passes is made here.

## 2. M0 — Projection and topology oracle

### 2.1 Baseline and deliverable

Start from materialized blocks, not builders or definitions. At exit `project(instance)` yields a geometry-free root sheet and enough scoped topology data to support later hierarchy. No SVG or placement yet.

### 2.2 Public contract and invariants

```python
# Proposed API; names subject to baseline review.
type Path = tuple[str | int, ...]
@dataclass(frozen=True)
class TerminalRef:
    occurrence: tuple[str, ...]
    interface: Path

@dataclass(frozen=True)
class NetRef:
    scope: tuple[str, ...]
    name: str

def project[P](root: BlockInstance[P]) -> SchematicGraph: ...
```

Use a tagged boundary-terminal reference or separate type so root interface and child terminal roles cannot be confused. Each sheet includes child occurrences, visible terminal refs, net membership, boundary binding and explicit opens. Keep source scope contextual; do not compare cross-document refs as if globally unique. Every visible terminal belongs to exactly one local net or open, except boundary terminals which bind to exactly one net. Preserve ordered vector paths, aliases and singleton nets.

### 2.3 Proposed implementation

1. Inspect actual public types for `local_ports` and `port_bindings`, occurrence path, net endpoints and open records. Write a small adapter test before choosing accessors. Never infer ports from dataclass field names when public enumeration exists.
2. Traverse immediate children and materialized endpoint addresses. Build a checked mapping from actual endpoint identity to structured reference. Reject duplicate or unknown identities; never join by local name.
3. Translate local nets and opens. Add sheet boundary terminals by public binding path. Validate totality, uniqueness and exact membership. Retain actual component definition or immutable symbol request metadata; avoid leaking mutable state.
4. For hierarchy use an explicit stack. Record parent endpoint to child boundary link. Build a union-find index for electrical classes if needed, but do not collapse local nets. An independent oracle uses adjacency traversal, not the same union-find or projection routine.
5. Canonical ordering uses tagged path segments so mixed ints and strings never raise ordering errors. Preserve semantic vector order separately. Use maps for lookup, tuples for stable immutable records.

### 2.4 TDD sequence

Step 0: capture baseline commit and test counts; create fixture helpers with independently enumerated expected nets. Step 1: red divider test, including all three boundary bindings. Step 2: implement root projection; test cascade N=1 and N=3. Step 3: test singleton, explicit open, repeated alias and two same-named sibling nets. Step 4: implement hierarchy traversal/link records and independent partition comparison. Step 5: test repeated instances, deep finite nesting, vector path 0 versus string '0', and same address in independent roots. Step 6: verify generic acceptance of literal and dynamic block interfaces with both checkers.

### 2.5 Exit

Exact local membership and open equality plus global partition equality on reference fixtures. No source mutation; no private allocation imports; deterministic canonical projection. Fail unsupported inspection explicitly rather than silently dropping data. E2 below is preliminary evidence for the relation model, not integration evidence.

## 3. M1 — Symbol catalog and geometry

### 3.1 Deliverable and contract

Resolve a projected occurrence into a symbol with exact terminal anchors, bounds, labels and allowed transforms. Proposed `SymbolResolver.resolve(request) -> SymbolDefinition`; a plain function is sufficient initially. `Point`, `Direction`, `Rotation`, `Anchor`, `Bounds` are immutable values. Symbol primitives initially line, polyline, rectangle, circle, arc if required, text. Define integer grid units and coordinate origin; use local geometry transformed by placement.

### 3.2 Invariants and design

Every visible path has exactly one anchor. No duplicate anchor coordinates; outward direction rotates with anchor. Body bounds include all body primitives; terminal leads have documented exceptions. Text remains upright. Define rotation as quarter-turn integer transform around local origin; reflection disabled by default. For asymmetric BJT and polarized devices, mapping follows terminal identity rather than geometric order. Label formatter uses actual dimensional values; document prefix and precision policy. Do not infer ground from names. Child block symbols are generated from interface paths with enough spacing for labels; M5 validates parent-child correspondence.

Evaluate Schemdraw and native minimal vector symbols using the same five primitive fixtures. Record package version, license, installation compatibility with Python 3.14, ability to access exact anchors, transforms, SVG output and whether labels can be controlled. Do not copy third-party symbol assets without license review. Native simple geometry is a provisional fallback for the limited symbol set, not a commitment to build a full drawing library. Keep external types outside domain.

### 3.3 TDD sequence and exit

Step 0: enumerate actual primitive classes and terminal paths. Step 1: red tests for missing/extra/duplicate anchors and unsupported definitions. Step 2: implement resistor and capacitor; test all allowed rotations and inverse transform. Step 3: add diode, polarized capacitor and BJT variants confirmed present; test semantic terminal mapping with asymmetric fixtures. Step 4: test unit labels and escaping inputs. Step 5: compare dependency spike and record decision. Exit: every advertised symbol passes anchor bijection and geometry checks; unsupported symbols raise path-rich diagnostics; visual inspection of reference glyphs against documented conventions. No claim of IEC certification.

## 4. M2 — Explicit schematic vertical slice

### 4.1 Deliverable and public contract

A user can place two resistor symbols and boundary terminals, supply orthogonal wire paths, validate the result and save a standalone SVG. This is intentionally manual routing at first.

```python
# Proposed low-level API
layout = ExplicitLayout(placements=..., boundary_positions=..., wires=...)
document = build_document(graph, layout=layout)
validate_document(graph, document)
render_svg(document, sheet=root_path)
```

The convenience API may expose `draw` after routing lands. Use explicit paths and typed coordinate values, not strings interpreted as code. `SchematicDocument` is immutable and only validated documents reach the public renderer. Validation is also callable on candidate geometry for testing.

### 4.2 Design and invariants

Transform local symbol geometry to sheet coordinates. Normalize wire paths into segments. Start with no unrelated crossings in M2; reject them explicitly until M3 supports the full convention. Implement independent coordinate connectivity extraction for endpoints, bends and T junctions. Do not trust router net tags. Compare terminal partition to graph, verify exact opens and provenance. Detect body overlap, anchor mismatch, nonorthogonal/zero-length segments, unrelated contact and stray geometry. Singleton net gets a labeled stub; open marker remains distinct.

Use XML element construction for SVG, not interpolated raw markup. Compute viewBox from all rendered geometry and label bounds; use a conservative documented text metric initially and test long labels. Stable element order, no timestamps, no external fonts/resources. File output stays outside domain; write temporary file then replace if atomic save is promised. No silent partial save.

### 4.3 TDD sequence and exit

Step 0: hand-author expected divider placements and paths independent of implementation. Step 1: red geometry tests for missing terminal, extra contact, body collision and wrong anchor. Step 2: implement transforms and manual wire validation. Step 3: implement SVG output; parse XML in tests and verify text escaping, viewBox and visible primitives. Step 4: render divider and cascade fixture, inspect actual output at normal scale; record visual flaws. Step 5: test repeated byte output and I/O failure. Exit: two real reference circuits render without manual SVG editing; mutation tests reject bad geometry; no changes to circuit DSL. Snapshot alone is insufficient.

## 5. M3 — Orthogonal routing and independent validation

### 5.1 Deliverable and contract

Given fixed placements and boundary anchors, route all local nets or return a structured failure. `route(graph, placements, config) -> CandidateGeometry`. Config includes finite bounds or expansion limit, clearance, deterministic search budget and crossing policy. `validate_document` is independent of routing implementation.

### 5.2 Design

Use grid routing as baseline, then compare existing orthogonal routing mechanisms before committing to a production engine. Model obstacles as body/label rectangles inflated by clearance; permit anchor escape only along outward direction. Search state includes point and incoming direction so bends can carry cost. A* with Manhattan lower bound is a candidate; Dijkstra is a reference for small grids. Cost is nonnegative; crossings and bends penalized but hard contacts forbidden. Avoid a global unit-grid representation for huge coordinates; enforce bounded area and evaluate sparse visibility graph if needed.

For a multi-terminal net, start at stable first terminal and connect remaining terminals to the current tree using multi-goal search. A singleton receives a short legal stub. Reserve tracks after each net. Distinct nets may cross only perpendicular at interiors; no shared interval, endpoint or T contact. A crossing cannot be used as a turn or branch by either net. Same-net branch points receive junction markers. Route order can block later nets: try a bounded deterministic set of orderings or rip-up/reroute. Failure reports exhausted search, not infeasibility. Never relax clearance or electrical constraints silently.

Independent extractor: split segments at geometric intersections, endpoints and anchors. Represent horizontal and vertical tracks separately at unmarked interior crossings. Join at bends and valid junctions according to the document convention. Reject missing dots at branches, false dots at unrelated crossings, collinear overlap between nets, isolated wire components and unintended dangling ends. Derive connected terminal sets without net IDs, then compare expected local membership and separately verify tags. Use interval/intersection algorithms rather than unit expansion in production where practical.

### 5.3 TDD sequence

Step 0: implement small exhaustive grid oracle and adversarial geometry fixtures. Step 1: test one-net straight, bend, obstacle detour, blocked anchor and no-path cases. Step 2: implement deterministic search and path compression. Step 3: test multi-terminal branch and singleton stub. Step 4: add crossing policy and independent extractor mutations (dot added/removed, shifted endpoint, extra segment). Step 5: implement bounded net ordering retries; construct case where first order fails but another succeeds. Step 6: property tests on generated small grids and terminal partitions; compare shortest path to independent Dijkstra only where objectives match. Step 7: integrate SVG and inspect crossing readability.

### 5.4 Exit

All explicit-placement reference circuits in scope route or produce documented unsupported/budget failure; divider and cascade must succeed. No accepted geometry mutation that changes connectivity. Report success rate, crossings, bends, length and search expansions on fixed corpus, including failures. E1 and E3 are feasibility evidence only; neither establishes multi-net routing correctness.

## 6. M4 — Automatic placement

### 6.1 Deliverable and contract

`place(graph, constraints, config) -> Placements` supports chains and simple passive branches, with fixed positions/orientations honored. `draw(root, constraints=...)` now orchestrates projection, symbols, placement, routing, validation and rendering. Unsupported cases return diagnostics or accept explicit placement; no silent random layout.

### 6.2 Design

Construct a bipartite incidence graph of symbols and nets; boundary anchors are nodes. Avoid treating hyperedges as all-pairs directed edges. Recognize series chains from connectivity, not resistor names; use boundary hints for direction, otherwise stable ordering. Place chain vertically or horizontally with consistent tap direction. Branch patterns use simple ranks and aligned components. Preserve explicit constraints, detect collisions early. Power/ground roles are explicit hints only. Feedback is valid but outside chain recognizer unless supported by a later backend.

Compare three candidates on same fixtures: deterministic chain/branch heuristic, external port-aware layered layout (ELK candidate), and simple generic graph placement baseline. Check dependency installation, license, process/runtime requirements, port constraints, hyperedge translation and deterministic output. Graphviz or netlistsvg may serve as comparison, not automatically selected dependencies. Do not force a digital DAG interpretation onto analog circuits. External layout returns candidate geometry; validate independently.

Score feasible candidates lexicographically or with documented weights: crossings, bends, length, area, label collisions, alignment penalties. Hard validity is a separate gate. Record metrics and human readability review; do not claim optimality. Bound retries between placement and routing; preserve fixed constraints across attempts.

### 6.3 TDD sequence and exit

Step 0: independent expected chain order and branch fixtures. Step 1: test fixed constraints, unknown path and impossible overlap. Step 2: implement chain recognizer and placement; test N=1,3,8 and reversed orientation. Step 3: implement supported passive branch pattern; test RC and bridge if recognized, otherwise explicit fallback. Step 4: integrate router and candidate retry. Step 5: run dependency comparison and record decision. Step 6: review generated SVG with owner; record acceptance criteria and failures. Exit: default draw succeeds on divider, cascade and RC reference; deterministic reruns; fixed constraints unchanged; unsupported graph diagnostic tested. Do not expand scope merely to improve benchmark score.

## 7. M5 — Hierarchical documents

### 7.1 Deliverable and contract

Root-only view collapses child blocks; hierarchical mode generates one sheet per composite occurrence with explicit links. Proposed `HierarchyMode.ROOT_ONLY` and `HierarchyMode.SHEETS`. Multi-sheet `save` requires selected sheet; `save_bundle` may produce deterministic SVG filenames and a manifest. No flattening in v0.1.

### 7.2 Design and invariants

Reuse M0 link records and M1 generated block symbols. Parent symbol anchors correspond bijectively to child public interface paths. Child sheet boundary anchors preserve ordered vector paths and repeated aliases. Parent explicit open remains visible on parent even if child connects internally. Local nets remain distinct across scopes. Iterate through hierarchy; use explicit rendering resource limits without changing DSL validity. Generate safe filenames from stable encoded paths or numbered manifest entries, never raw occurrence names; prevent path traversal and collisions. Manifest records root, sheet IDs and links. A failed child sheet means no successful complete bundle; staging directory if atomic publication required.

### 7.3 TDD sequence and exit

Step 0: build repeated divider fixture from existing circuit examples. Step 1: red parent-child anchor correspondence and alias tests. Step 2: implement collapsed symbols and root-only view. Step 3: implement iterative sheet generation and per-sheet validation. Step 4: independent global partition comparison through links; test two same-named local nets and globally equivalent but locally distinct parent nets. Step 5: test deep finite hierarchy, feedback, resource exhaustion, malicious names and bundle failures. Step 6: inspect rendered root and child sheets. Exit: repeated blocks have distinct sheet IDs, all links valid, no lost opens or aliases, deterministic output; complete bundle validated before publication.

## 8. M6 — Release conformance and general-layout evaluation

### 8.1 Deliverable

Documented v0.1 public API, supported symbols/topologies, failure modes, examples and reproducible tests. General layout evaluation is a decision gate for future work, not a promise to support arbitrary graphs.

### 8.2 Design and test sequence

Step 0: inventory all specification MUST requirements and map each to tests or explicit review evidence. Step 1: run full circuit and schematic suites plus both checker gates; verify no `Any` leakage, no forbidden imports, no changed circuit semantics. Step 2: property tests for independently generated topology and geometry, mutation coverage and deep hierarchy. Step 3: run benchmark corpus (divider widths 1,3,8,32; RC; bridge; BJT; repeated blocks; feedback; unsupported primitives). Record runtime, memory if available, success/failure, route expansions, crossings, bends, area and wire length. Report exact environment and versions; no fabricated targets. Step 4: inspect SVG at normal scale, long labels and crossing/junction distinctions. Step 5: evaluate external general layout on difficult cases; decide whether to adopt, defer or restrict. Step 6: add README examples, public errors, supported profiles and limitations; record release results.

Exit: every normative requirement covered; mandatory reference subset succeeds; unsupported cases explicit; no unresolved connectivity defect. Performance targets set from baseline evidence with owner approval. KiCad/PDF follow-on requires separate format-specific round-trip tests and license/dependency review.

## 9. Executed feasibility probes

Standalone Python standard-library script `schematic_experiments.py` accompanies this plan. Run `python schematic_experiments.py`. These probes use synthetic geometry and graph data, not the SpiceLabs implementation. They do not establish external library compatibility or production correctness.

| Probe | Method | Observed result | Consequence |
|---|---|---|---|
| E1 | Split two crossing orthogonal segments into axis-specific tracks; compare connected terminal sets with/without junction | 2/2 assertions passed | Explicit crossing/junction semantics can be extracted independently of net tags |
| E2 | Adjacency traversal on scoped alias graph; add parent connection | 2/2 assertions passed | Preserve local scope and compute transitive electrical classes separately |
| E3 | Deterministic BFS on 200 seeded 12×12 grids, obstacle probability 0.22, opposite-corner terminals | 150 routes, 50 no path; all returned paths passed obstacle, adjacency and determinism assertions | Bounded grid search is feasible as a small reference; failure is a normal result |

E1 uses unit expansion and only an interior crossing; it does not test bends, T junctions, overlaps or symbol anchors. E2 uses synthetic strings, not actual materialized endpoints. E3 is single-net BFS, no bend cost, clearance, terminal direction, multi-net interaction or independent no-path oracle. Its 75% success rate is not a forecast of schematic routing success. No timing benchmark was performed. The production experiments in M1/M3/M4/M6 remain pending.

## 10. Implementation results template

For each milestone append a record with baseline and final commit, approved deviations, exact commands and versions, test counts, fixture outputs, experiment results, dependency/license decisions, unresolved issues and next gate. Distinguish proposed API from implemented API. Never label a milestone verified solely because its plan exists.

## 11. Decisions requiring approval

The plan assumes SVG first, integer grid, strict symbol support, no implicit ground, explicit placement before automatic layout, sheet-per-occurrence hierarchy, and a limited automatic subset. It also assumes the existing public circuit inspection is sufficient; M0 must verify this. If a new public inspection contract is required, propose the smallest upstream change separately. Do not add presentation metadata to the circuit model merely for renderer convenience. External library selection, exact module layout and performance targets remain open until evidence is collected.

### M0 definition of done

- The public `project` accepts materialized blocks with literal or dynamic
  interfaces and uses the public circuit inspection API.
- The projection preserves occurrence paths, local net membership, explicit
  opens, ordered public bindings and links between parent and child sheets.
  Independent projections with the same addresses have distinct references.
- An independent connectivity oracle checks real block fixtures, including
  aliasing, opens, singleton nets and repeated instances. The variable-width
  tap fixture and the cascade of composite dividers exercise separate contracts.
- Deep finite hierarchy projects iteratively. The source is unchanged, both
  type checkers pass, and the full locked workspace suite passes.

### M1 definition of done

- Resolve the resistor, nonpolarized and polarized capacitors, diode, and both
  BJT polarities from materialized definitions. Generate child block symbols
  with one anchor per public path. Report unsupported definitions with paths.
- Validate the anchor bijection and apply quarter turns to positions and
  outward directions. Text stays upright and reflection requires opt-in.
  Numeric labels use the round-trippable decimal representation of the stored
  value and its SI unit, with no engineering-prefix rounding.
- Compare native geometry with Schemdraw 0.23 (MIT) using Python 3.14.10.
  The isolated probe produced labeled SVG and exposed anchors for the IEC
  resistor, capacitor, diode and both BJT polarities. A quarter turn produced
  floating-point anchor coordinates, and mapping terminal names, units and
  lead directions would require adapter logic. The initial profile uses
  native integer geometry. Schemdraw remains outside the workspace lockfile.
- Pass the locked workspace suite, both type checkers on schematic source and
  Ruff on Spicelab. Visual checks continue with the M2 SVG slice.

### M2 definition of done

- Build a standalone validated sheet from exact symbol placements, boundary
  directions, orthogonal wires and explicit junctions. Reject foreign paths,
  accidental contacts, bad attachments, omissions and stray wires.
- Recover local net membership from coordinates. Use a visible open marker
  and a distinct labeled singleton stub. The manual slice explicitly rejects
  crossings between unrelated tracks until M3.
- Render and save deterministic SVG. Exercise XML escaping, the viewBox,
  rendering at normal scale and output I/O errors.
- Hand place and wire the divider and a three-tap chain. Both type checkers,
  Spicelab Ruff and the full locked test suite pass.

### M3 definition of done

- Route fixed placements with bounded deterministic grid search, net-order
  retries, bend and crossing costs, and separate budget diagnostics. Preserve
  multi-terminal trees and singleton stubs.
- Extract connectivity independently from segment coordinates. At a declared
  crossing the two continuous axes remain separate after normalization.
  Check both the junction convention and every local terminal partition.
- Verify a fixed divider, a forced perpendicular crossing, mutation failures,
  and budget exhaustion. Inspect crossing output and run the complete locked
  suite, both checker gates on schematic source, and Spicelab Ruff.
- Keep bounded grid routing for this profile. Graphviz orthogonal routing
  documents a port limitation, and libavoid offers orthogonal hyperedges but
  would add a C++ integration to this Python workspace. The dependency decision
  is limited to the fixed-placement profile.

  [Graphviz routing](https://graphviz.org/docs/attrs/splines/) ·
  [libavoid](https://www.adaptagrams.org/documentation/libavoid)

### M4 definition of done

- Provide `draw` for connected acyclic two-terminal passive circuits. Recognize
  chains and branches from net incidence, with public boundary paths choosing
  a traversal start where possible. Respect fixed positions and orientations.
- Route and validate every result. Retry with wider spacing after a bounded
  routing failure. Report unsupported topology with a stage and occurrence.
- Demonstrate the divider, tapped chains up to width 32, RC low-pass, one
  passive branch and explicit rejection of a cyclic passive graph.
- Compare with ELK 0.11.0, installed as elkjs outside the workspace under
  EPL-2.0. The layered and generic stress algorithms preserved specified port
  offsets and repeated node positions for two chains and one branch. Layered
  returned integer positions on the probe. Stress returned fractions.
  Keep native placement for the limited profile. The experiment used synthetic
  two-terminal nodes and does not establish electrical equivalence for ELK.
- Pass the locked suite, mypy, Pyright and Spicelab Ruff. Include a rendered
  reference example in the visual review.

### M5 definition of done

- Render a collapsed root by default or one validated sheet for each composite
  occurrence. Preserve exact interface paths, alias links and parent opens.
- Require explicit sheet selection when saving one SVG from a multi-sheet
  result. Publish a staged bundle with deterministic filenames and an
  occurrence-path manifest. An output error leaves the destination absent.
- Verify repeated dividers, distinct aliased paths, a deep finite tree and a
  sheet budget failure. Check names containing path separators and XML
  characters. Visually inspect a root sheet and a descendant sheet.
- Pass the full locked suite, mypy, Pyright and Spicelab Ruff.

### M6 definition of done

- Document the public workflow, supported symbol and layout profiles,
  diagnostic behavior, and reproducible commands.
- Run the complete locked suite, type check schematic source and positive and
  negative consumer fixtures with both checkers, and run Spicelab Ruff.
- Verify path identity, local membership and independent electrical partition
  extraction, geometric crossings and junction mutations, declared wire
  provenance, hard label regions, output escaping and multi-sheet publication.
- Record metrics for the release corpus and review representative SVGs. Keep
  external general placement outside the required v0.1 runtime.

### Release conformance

| Specification area | Evidence |
|---|---|
| §§3–4, projection and identity | Divider membership fixture, repeated alias and open fixture with an independent adjacency oracle, positional tap paths, cross-projection rejection, deep containment |
| §5, symbols and transforms | Catalog fixtures for all profiles, asymmetric BJT anchors in all orientations, unsupported definitions and nominal labels |
| §§6–7, geometry and routing | Manual fixtures and geometry mutations, fixed-route fixtures, independently generated obstacle grids checked against unweighted BFS, routing failure and hard obstacle checks, wire provenance verified separately |
| §8, hierarchy | Collapsed and occurrence sheet fixtures, aliases, explicit opens, exact links, deep hierarchy and sheet budget |
| §§9–10, output and failures | Deterministic SVG parsing, visible output review, standalone save, I/O failure, staged bundle, path-safe manifest |
| §11, type contracts | Locked mypy and Pyright on source and consumer fixtures, exact literal/dynamic interface types and rejected invalid coordinates |

The release corpus runs with Python 3.14.10 using
`PYTHONPATH=circuit/tests/unit:spicelab/tests/schematic uv run --locked python docs/schematic_benchmark.py`.
Area is the sum of sheet extents of wire and body geometry in graphical grid
units squared. Timings are single observations and carry no performance target.

| Fixture | Sheets | Expansions | Crossings | Bends | Length | Area | ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Divider | 1 | 552 | 0 | 0 | 40 | 616 | 6.1 |
| Taps 1 | 1 | 468 | 0 | 0 | 25 | 378 | 5.0 |
| Taps 3 | 1 | 1404 | 0 | 0 | 73 | 938 | 15.4 |
| Taps 8 | 1 | 3744 | 0 | 0 | 193 | 2338 | 53.6 |
| Taps 32 | 1 | 14976 | 0 | 0 | 769 | 9058 | 455.2 |
| RC | 1 | 556 | 0 | 0 | 40 | 616 | 5.7 |
| Bridge | 3 | 29995 | 3 | 8 | 229 | 3041 | 867.0 |
| BJT, fixed placements and boundaries | 2 | 49832 | 1 | 13 | 324 | 6336 | 645.9 |
| Finite feedback | 3 | 12727 | 0 | 8 | 198 | 1648 | 128.3 |

The inductor failed with an explicit unsupported-symbol diagnostic. The first
BJT arrangement using automatic boundary positions exhausted its budget.
The corpus uses explicit boundary directions and arrangement for that fixture.

The general-layout probe used elkjs 0.11.0 and the actual root projections of
the bridge, common-emitter amplifier and finite feedback fixture. It encoded
each undirected net as an intermediate junction node and assigned edge
directions only to satisfy ELK's input model. The layered engine returned 10,
18 and 6 edge sections respectively. Their outputs had 16, 46 and 2
non-integer start, bend or end points. The probe did not establish that
quantizing these routes would preserve connectivity. Keep the native layout
profile for v0.1 and defer an ELK adapter.

### Verified milestone revisions

| Milestone | Base | Verified code | Workspace tests passed |
|---|---|---|---:|
| M0 | `929aa10` | `894e863` | 632 |
| M1 | `894e863` | `ee8cc4a` | 641 |
| M2 | `ee8cc4a` | `7e60e4a` | 649 |
| M3 | `7e60e4a` | `35ba310` | 652 |
| M4 | `35ba310` | `ec5a696` | 659 |
| M5 | `ec5a696` | `14ea156` | 663 |
| M6 | `14ea156` | `e81f3b0` | 668 |

The final command was `uv run --locked pytest --strict-markers -q`. The final
Spicelab source passed mypy 2.4.1 and Pyright 1.1.414. Spicelab and the benchmark
passed Ruff 0.17.8. The repository-wide Ruff scan reported 145 diagnostics
outside the changed paths. The final visual review covered the bridge and BJT
root sheets, including crossing gaps and labels moved clear of nearby wires.
