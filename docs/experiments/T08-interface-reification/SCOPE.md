# T08 — Interface traversal, immutable containers, and endpoint reification

Read specification §§3.1–3.3, 5.1–5.2, 8.5, 8.7, 11, 14.9, 15.3 and 16.2–16.3.
Own only `docs/experiments/T08-interface-reification/`.

Focus on actual runtime traversal and typed construction of public interfaces.
Use frozen dataclasses, `PortVector`, immutable ordered tuples, ordinary scalar
ports, nested interfaces, aliased entries, and unknown/mutable/cyclic containers.
The spec explicitly defers arbitrary nested buses and dynamic schemas: test the
boundary rather than silently expanding scope.

Runtime experiments:
- Deterministically enumerate interface leaves, preserve field names/order and
  nested paths, identify each unique Port exactly once, and reify fresh
  occurrence-scoped endpoint handles into the same public interface type.
  Separate semantic endpoint identity from dataclass value equality and aliases.
- Traverse ordered immutable tuples and PortVector entries without treating
  string/bytes/mappings/arbitrary iterables as buses. Test empty tuple/vector,
  nested frozen dataclasses, repeated object references, distinct aliases to one
  net, and whether reified interface construction needs dataclass metadata or a
  documented constructor contract.
- Reject or explicitly report mutable dataclasses/containers, arbitrary unknown
  containers, non-Port leaves, missing constructor arguments, and cycles. Do not
  recurse forever. Distinguish static interface compatibility from runtime
  concrete-interface reification.
- Verify instantiation preserves vector width/order/cardinality and exact P;
  independently built instances do not share endpoint identities. Test no
  implicit connectivity from field names or equal values. Establish a robust
  minimal construction strategy (rebuild dataclass/vector/tuple vs copied
  instance with controlled internal handle replacement) and limitations.

Expose minimal generic signatures and check them with all six tools according
to `../README.md`. Use `assert_type` where traversal/reification claims exact P;
if generic recursive runtime functions require unchecked casts internally,
isolate and explicitly flag them rather than presenting them as statically
proven. Public APIs must not erase to Any.

Write `report.md` with supported-container table, runtime evidence, static
matrix, recommended interface protocol/constructor contract, and rejected or
deferred cases. Coordinate conceptually with T07 but do not edit its files.
