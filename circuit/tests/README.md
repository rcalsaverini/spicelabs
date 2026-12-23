# Circuit DSL conformance suite

The contract is [DSL specification v0.1](../../docs/circuit-dsl-spec-v0.1.md).
The [typing and runtime investigation](../../docs/experiments/REPORT.md)
supplies the experimental evidence. The suite includes acceptance contracts
for the complete public `circuit` package, including capabilities scheduled
for later implementation milestones.

The [implementation plan](../../docs/circuit-dsl-implementation-plan.md)
defines the implemented-contract regression gate and the full
conformance gate, and traces their progression through builder construction,
hierarchical composition and reference circuits.

Run from the workspace root:

```sh
uv run --locked pytest circuit/tests
uv run --locked pytest circuit/tests/unit/test_dsl_typecheck.py
```

The capability markers identify the complete requirements of each test.
The implemented-contract gate includes primitive, scoped registration,
local wiring and detached local block contracts:

```sh
uv run --locked pytest circuit/tests --strict-markers \
  -m "not requires_hierarchy and not requires_full_dsl_typing"
```

For the 2B gate, also exclude `requires_local_block`. For the 2A gate,
additionally exclude `requires_wiring`. For the primitive gate, also exclude
`requires_scope`. To verify all independent checker contracts directly:

```sh
uv run --locked pytest circuit/tests/unit/test_dsl_typecheck.py \
  -k "primitive_typing_contracts or scope_typing_contracts or wiring_typing_contracts or block_typing_contracts or checker_harness"
```

The full suite remains available and includes the outstanding contracts.
The markers describe required capabilities and are registered in both pytest
configurations. Use `--strict-markers` to validate the selection.

## Coverage

| Test | Contract |
|---|---|
| `unit/test_dsl_builder_scope.py` | One-shot lifetime, invocation provenance, exact endpoint registration, atomic rejection, structural delegation, nested and concurrent scope isolation (§§3–4, 8, 12, 15) |
| `unit/test_dsl_local_wiring.py` | Exact local net membership, explicit opens, atomic disjoint assignments, export role and provenance, immutable handles, lifecycle, concurrent scope isolation (§§3–6, 12) |
| `unit/test_dsl_block_finalization.py` | Complete local assignment, repairable finalization, immutable snapshots, fresh materialization, exact export roles and safe custom reconstruction (§§3–8, 12, 15) |
| `unit/test_dsl_graph.py` | Scoped occurrence and net identity, ownership, names, explicit local membership and opens, isolation, alias connectivity, hierarchy, containment, lifecycle, trusted construction and immutable finalization (§§3–8, 10, 12, 15.3) |
| `unit/test_dsl_interfaces.py` | Immutable nominal interfaces, supported containers, cardinality, traversal, reification, constructor contracts, provenance and alias preservation (§§5, 8, 12, 15.3) |
| `unit/test_dsl_components.py` | Concrete primitive interfaces, nominal component identity, capacitor families, physical quantities and ratings, tolerance and trusted pairing (§§4–5, 8–9, 12) |
| `unit/reference_circuits.py` and `unit/test_reference_circuits.py` | Executable authoring fixtures for all twelve §14 examples, hierarchical substitution and independent local/effective connectivity oracles (§§7, 10–11, 14–15) |
| `typing/` and `unit/test_dsl_typecheck.py` | Exact inference, covariance, nominal and structural constraints, definition/occurrence distinction, literal widths, component matrix, dimensions, factory contracts and explicit negative diagnostics (§8–9, 14–15) |
| `unit/test_dsl_boundaries.py` | Independence from concrete circuits, simulation, layout and plotting consumers (§§1, 13 and repository constitution) |

Runtime checks use the real package and the public authoring API. The reference
factories and their circuit-specific interfaces are test fixtures. Their
expected connectivity is specified independently by logical terminal addresses,
net membership and public bindings. Tests resolve electrical equivalence from
those observations without relying on a production flattening algorithm.

The static suite uses the workspace's locked mypy and Pyright versions.
Positive fixtures must have zero errors. Negative fixtures mark the offending
line and expected diagnostic categories. Import failures, checker crashes,
unexpected diagnostics and missing expected diagnostics fail the gate.

## Test contract choices

The specification gives the semantics of inspection and leaves its exact
Python representation open. For the executable tests, use the public surface
demonstrated by T07: a reified occurrence has a contextual `path`, an
independent hashable `identity`, its `definition` and typed `ports`, a
read-only sequence of `children` and local `nets`, `local_ports` as ordered
`(interface_path, Port)` pairs, `port_bindings` as
`(interface_path, local_net_name)` pairs, and explicit `opens`.
A net has a name and its endpoint handles; each port exposes its structured
address and scoped identity. Numeric path segments represent ordered bus
positions. The tests require inspection to agree with ordinary typed field
access and actual connectivity.

The literal-width factory fixture supplies overloads for 1, 4 and 8 and a
generic fallback, as supported by the experiments. Dynamic valid widths must
work. Width preservation for other known literals is checker-dependent.
The tests do not require a default eight-bit generic parameter.

Runtime validation uses the experimental convention of positive finite
component values and ratings, and finite fractional tolerance in `[0, 1)`.
The suite exercises frozen dataclasses, direct immutable port tuples, and
`PortVector`. Arbitrary nested buses and dynamic schemas remain deferred.

An invalid declaration must fail before publication. The exact domain
exception hierarchy and failed-builder recovery policy remain implementation
choices. Identity-sensitive occurrence checks and independent topology
comparisons do not require structural `Block.__eq__` or a particular graph
storage algorithm. Repeated use of the very same export handle may use either
canonical handle identity or independent public endpoint identities, provided
every binding is preserved consistently. Separate export calls must preserve
distinct public endpoint identities.

Regression cases from the independent review exercise swapped or replaced
interface fields, colliding local net names from different scopes, copied
trusted tokens, cached occurrences, mutable vector storage and live child
definitions that change shape or nominal values after finalization.
The tests allow explicit rejection of unsupported custom definitions or
interface constructors. A successfully finalized supported block must retain
its declared topology and binding semantics.

The reference examples establish declaration validity and connectivity.
Simulation behavior, manufacturer model validity, physical ratings and
realization are consumer-level concerns.
