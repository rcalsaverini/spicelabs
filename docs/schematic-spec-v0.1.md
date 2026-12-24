# Spicelab Schematic Specification

**Version:** 0.1 (design specification)  
**Status:** Proposed semantic decisions; subject to owner approval and conformance prototypes  
**Target:** Python 3.14; existing `circuit` and `dimensional` packages  
**Scope:** Read-only schematic interpretation, placement, routing, validation and SVG output. No simulator, physical realization or interactive editor.

The [repository constitution](../CONSTITUTION.md) remains authoritative. This specification follows the [Circuit DSL specification](circuit-dsl-spec-v0.1.md), especially its separation of topology from downstream interpretations. MUST, MUST NOT, SHOULD and MAY denote requirements, prohibitions, recommendations and permissions. API fragments are proposed acceptance contracts, not claims of existing implementation. Algorithms and dependencies are selected in the companion [implementation plan](schematic-implementation-plan.md).

## 1. Purpose and non-goals

A schematic is a graphical interpretation of a materialized circuit, intended for human inspection and communication. The same declaration can produce multiple valid schematics. A valid circuit need not have a supported symbol or a feasible layout under a particular set of constraints.

The consumer MUST preserve declared terminal connectivity, occurrence identity, explicit opens, component semantics and public interface paths. It MUST distinguish an unsupported interpretation from an invalid declaration and from layout failure. It MUST NOT mutate the circuit, add electrically active components, infer physical pin numbers, or imply that a drawn circuit is operational or safe.

The first release MUST support explicit placement, automatic placement for a documented subset, orthogonal routing, hierarchical sheets and SVG. General optimal layout, KiCad export, PDF, buses as bundled graphical objects, interactive editing, PCB and breadboard geometry are deferred. The system is not a general CAD engine.

## 2. Domain vocabulary

| Term | Meaning |
|---|---|
| Projection | Read-only translation from a materialized occurrence tree into schematic semantics |
| Sheet | A view of one block's immediate children and its external interface |
| Symbol | Local geometry and terminal anchors representing a component or child block |
| Symbol occurrence | A symbol associated with exactly one visible circuit occurrence |
| Anchor | Named point and outward direction at which a wire can attach |
| Terminal reference | Structured occurrence and interface path identifying an endpoint within a projection |
| Local net | A circuit net in one block scope; not a global name |
| Electrical class | Equivalence class induced by net membership and public bindings across hierarchy |
| Boundary terminal | Sheet-visible representation of one public interface entry |
| Placement | Symbol position and allowed orientation |
| Wire segment | Nonzero horizontal or vertical connection in sheet coordinates |
| Junction | Explicit connection of intersecting tracks |
| Crossing | Intersection without electrical connection |
| Open marker | Graphical indication of an explicitly open endpoint |
| Layout constraint | User-supplied requirement or preference on presentation |
| Schematic graph | Geometry-independent sheet connectivity and symbol requirements |
| Schematic document | Immutable validated positioned sheets and their presentation data |
| Renderer | Translation of a document into an output format |

Do not use net, wire and electrical class interchangeably. An electrical class can span sheets; a wire is local to a sheet.

## 3. Context boundaries and public surface

`circuit` owns topology, `dimensional` owns physical quantities, and `spicelab-schematic` owns schematic interpretation. `spicelab` owns the executable entry point. Concrete examples belong in `electronics/`. Layout coordinates are graphical units, never physical lengths. The schematic domain MUST NOT import SVG, ELK, Schemdraw or KiCad types. Use cases coordinate projection, symbol resolution, layout, validation and rendering. External dependencies are adapters only where an actual substitution boundary exists.

```python
from spicelab_schematic import draw, LayoutConstraints, Point

instance = divider.instantiate("VD")
result = draw(instance, constraints=LayoutConstraints(
    placements={
        ("VD", "R1"): Point(0, 0),
        ("VD", "R2"): Point(0, 8),
    },
))
result.save("divider.svg")
```

The convenience API SHOULD accept a `BlockInstance[P]` without erasing or modifying its interface. The result need not be generic in P: rendering is an interpretation, not a new connectable occurrence. The low-level API MUST expose projection and validation independently of file output. Saving a multi-sheet result MUST require an explicit sheet or a separate bundle operation; no silent sheet omission. Default `draw` uses automatic placement where supported and reports failure otherwise.

## 4. Projection and identity

The projection is rooted in one materialized block instance. Paths MUST be structured tuples, not dotted strings or Python object IDs. Interface path segments may include integers; distinguish integer `0` from string `"0"`. Preserve exact names, ordered vector entries and repeated public aliases. Scope keys MUST include the owning block path. Separate projections of equal-address instances remain separate; cross-document references are invalid unless explicitly translated.

Use public inspection (`children`, `nets`, `opens`, `local_ports`, `port_bindings`) rather than private allocation machinery. A primitive is identified by its actual materialized definition, not by a caller's delegating wrapper. Each immediate child has one visible symbol on its parent sheet. Each public interface path has one boundary terminal on its own sheet. Every boundary terminal attaches to its bound local net, even when several entries alias one net.

A local net with one terminal MUST remain represented. If it has no boundary or other terminal, a labeled stub is sufficient; it MUST NOT become an open marker. A child endpoint explicitly open in its parent sheet MUST have an open marker there even if it binds to internal circuitry in the child sheet. Root boundary terminals are external connections, not declared opens.

### 4.1 Electrical equivalence

Let V contain all primitive terminals and block interface endpoints. Construct a relation from local net memberships and public binding pairs. Its reflexive, symmetric and transitive closure defines electrical classes. Net names never imply equivalence. An independent oracle MUST compare the partition of terminal references before and after projection. It MUST additionally compare local membership and explicit opens; a global partition alone can conceal a missing local connection when another path joins the same class.

Example: two sibling blocks each exposing `a` and `b` from their own `n` have distinct local nets. Connecting left.b to right.a merges the classes transitively; equal names alone do not. Repeated aliases of a child may make two distinct parent local nets globally equivalent. Preserve their local identities regardless.

## 5. Symbols and terminal correspondence

A symbol definition contains immutable vector primitives, body bounds, anchor paths, anchor positions, outward directions, allowed rotations/reflections and label regions. Each supported occurrence MUST resolve to a symbol with a bijection between its visible terminal paths and anchors. Missing, duplicate or extra anchors are errors. Polarized terminals and BJT emitter/collector/base MUST retain their logical identities under transforms. Reflection is opt-in per symbol; text remains upright.

Initial profile: IEC-style resistor rectangle, nonpolarized capacitor, polarized capacitor, diode and BJT variants actually present in `circuit`. Add source/inductor/other symbols only after confirming their public definitions. A child block uses a generated rectangle with one labeled anchor per public path. Unsupported primitives MUST fail with occurrence path and definition type; an explicitly requested generic placeholder MAY be added later, visibly identified as such.

Labels MUST preserve nominal physical values and units, not derive ratings or pinouts. Formatting may choose engineering prefixes; rounding policy MUST be documented and never modify underlying values. A net called `gnd` does not authorize a ground glyph or a global ground connection. Ground/power decoration requires explicit presentation intent and cannot change connectivity.

## 6. Geometry and document invariants

Use a finite integer orthogonal grid with an explicit coordinate convention (x right, y down). A placement transforms symbol geometry and anchors consistently. Wire segments are nonzero and axis-aligned. The document records symbol placements, terminal anchors, wire geometry, junctions, opens, labels and sheet links. It is immutable after validation. Builders may use mutable working state privately.

- Every connected visible terminal MUST attach to its own net geometry exactly at its anchor; every explicit open MUST have a marker and no attached wire in that sheet.
- Distinct net tracks MUST NOT share a collinear interval, endpoint, or T contact. A perpendicular crossing where both tracks continue straight through the intersection MAY be unconnected; it MUST have no junction dot and must remain visually distinguishable. A same-net branch MUST have an explicit junction. Bends are connected and need no dot.
- Normalize segments at bends, branches, terminal contacts and crossings. Crossing eligibility refers to the continuous tracks, including when normalization splits both tracks at the crossing. Coincident terminal anchors are prohibited. Reject accidental junctions even when the involved local nets happen to be globally equivalent.
- No wire may enter an unrelated symbol body or run through a label reserved as a hard obstacle. Terminal lead access is permitted only along its defined outward direction. Symbol bodies MUST NOT overlap. Clearance is a configurable nonnegative grid distance.
- Every wire component MUST belong to a declared net and reach at least one intended terminal. No stray geometry, dangling branches (except intentional labeled singleton stubs), missing terminal or spurious wire connection.
- The independent geometry extractor MUST reconstruct connected groups from coordinates, anchor attachments and junction/crossing conventions without trusting net IDs assigned by the router. Compare groups to expected local nets. Check declared net IDs separately for provenance.

## 7. Placement and routing

Hard constraints include fixed placements/orientations, bounds if supplied, body clearance and electrical fidelity. Soft preferences include short wires, few bends/crossings, compact area, aligned series/parallel components and readable labels. No weighted objective may trade away a hard invariant. Layout failure MUST report stage, relevant paths and whether a search budget was exhausted. Exhaustion is not proof of infeasibility.

Explicit placement MUST be respected exactly or rejected. Partial placement MAY be completed automatically in supported cases. Automatic layout MUST be deterministic for fixed input, configuration and backend version. Tie-breaking SHOULD use stable structured path order. No requirement for global optimality or arbitrary graph support. The supported automatic subset initially includes chains and simple passive branches, with a bounded general-layout experiment before expanding it.

Routing MUST support multi-terminal nets, singleton stubs, bends and junctions. A net is a hyperedge, not an arbitrary directed edge. A router MAY use a tree, but the document need not preserve the router's internal graph. Feedback and cyclic circuit topology are valid; signal flow is a presentation hint, not electrical direction. An unsupported topology or exhausted routing attempt MUST NOT produce a successful partial schematic.

## 8. Hierarchy

Default view is one sheet for the root, with immediate child blocks collapsed to symbols; a hierarchical document additionally includes a sheet for each composite occurrence, linked by exact occurrence path. Primitive descendants are drawn on their owning sheet. Reused definitions have separate occurrence sheets in v0.1; deduplication is deferred. Sheet interface anchors and parent symbol anchors MUST have the same public path set and preserve aliases through the child binding relation.

Traversal MUST be iterative or otherwise handle deep finite hierarchy without imposing a new arbitrary semantic depth limit. Resource budgets MAY stop rendering with explicit diagnostics. Electrical feedback is not containment recursion. A flattened view is deferred until a projection that preserves scoped identities and explicit open semantics is specified.

## 9. Rendering and output

SVG is the first output format. Render only validated documents. Use an explicit viewBox including symbol bodies, labels, wires and markers; avoid clipping and text rotation. Escape arbitrary user names and values as XML text and display characters forbidden by XML 1.0 using printable escapes; do not inject raw markup, scripts or external resources. Output SHOULD be byte-deterministic under a fixed renderer version and configuration. SVG metadata MAY contain stable structured references for inspection, but metadata is not an independent connectivity proof.

A renderer MUST preserve visible geometry and connection conventions. Test SVG structure and representative visual output separately from document validation. No claim that arbitrary SVG can be reverse-engineered electrically is required. Future KiCad export must independently establish its file-format semantics and round-trip connectivity; SVG is not an editable electrical netlist.

## 10. Failure and validation contracts

| Failure | Required behavior |
|---|---|
| Unsupported definition or symbol profile | Explicit unsupported diagnostic with path |
| Invalid constraint or unknown path | Reject before layout |
| Collision or impossible fixed placement | Reject; identify conflicting geometry |
| Routing budget exhausted | Report exhaustion, not proven infeasibility |
| Geometry connectivity mismatch | Reject document; no render/save success |
| Backend unavailable | Explicit dependency error |
| Output I/O error | Propagate or wrap with cause; do not claim success |

Proposed typed errors: `UnsupportedSymbolError`, `InvalidLayoutConstraintError`, `LayoutFailure`, `SchematicValidationError`. Exact inheritance is implementation-level. Failures must not alter source topology or publish a partially validated document.

## 11. Reference examples and conformance

Use existing reference circuits where available; do not invent unrelated circuits merely to exercise the renderer. Synthetic graphs are appropriate for geometry edge cases. Electrical performance is outside this suite.

| Fixture | Required evidence |
|---|---|
| Voltage divider | Two symbols, three local nets, three boundary anchors, value labels |
| Cascade divider N=1,3, dynamic | N+1 resistor symbols, N taps, ordered output paths |
| RC low-pass | Distinct resistor/capacitor symbols and branch connectivity |
| Wheatstone bridge | Multi-path topology, no accidental crossing joins |
| BJT amplifier | Terminal identity survives orientation |
| Repeated child divider | Scoped identities and linked sheets |
| Aliased interface | Distinct anchors, same internal net |
| Explicit opens and singleton net | Different visible semantics |
| Feedback circuit | No directed-acyclic assumption |
| Unsupported primitive | Explicit failure, no silently dropped symbol |

Static fixtures: generic draw accepts literal and dynamic interfaces; public model rejects invalid point/terminal types; no `Any` leakage from adapters. Runtime fixtures: compare independent partition oracle; adversarial geometry mutations (missing wire, extra wire, false junction, missing junction, wrong anchor, overlap); deterministic reruns; source immutability; SVG escaping. Property tests MUST generate valid and invalid cases independently of production algorithms. Snapshot tests supplement, never replace, connectivity tests.

## 12. Decisions and deferred features

Proposed for owner approval: sheet-local geometry; explicit junction convention; strict unsupported-symbol policy; immutable validated document; integer grid; explicit placement first; SVG first; no implicit ground; occurrence-based hierarchical sheets. These decisions protect correctness and constrain implementation scope.

Open implementation decisions: exact package paths and public names, symbol library selection/licensing, font metrics, placement backend, routing search budget, serialization and bundle API. The implementation plan defines experiments and gates before selecting dependencies.

Deferred: arbitrary automatic layout guarantees, flattened hierarchy, bus bundling, global label connectivity, KiCad/PDF export, interactive editing, physical realization, optimization beyond bounded heuristic search. Any expansion requires a concrete use case and independent verification.
