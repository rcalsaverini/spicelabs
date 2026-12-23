# T07 — Runtime graph, identity, scope, and builder lifecycle validation

Read specification §§3, 4, 5.2–5.3, 6, 7, 10, 11, 14, 15.3 and 16.1–16.2.
Own only `docs/experiments/T07-runtime-graph/`.

This task is actual Python runtime validation with a minimal disposable graph
model, not a static type inference task. Still expose the proposed typed public
surface and run it through all six checkers as an API sanity check, but do not
claim static tools prove graph invariants.

Implement just enough frozen/public data and scoped construction state to run
every applicable §15.3 row:
- Fresh identities for repeated primitive/composite instantiation, independent
  builds, stable contextual paths, and no global name/net connectivity.
- Local occurrence/net namespaces; duplicate occurrence/net names, repeated
  endpoint, endpoint on two nets, foreign/descendant endpoint, export handle as
  local child endpoint, empty vs singleton net, no-connect plus wired, and
  unfinished vs intentionally open terminals.
- Export singleton/aliased public entries; child aliases joining parent local
  groups remain local equivalences. Same names in children remain independent;
  ground names have no semantics. Preserve occurrence hierarchy and inspectable
  private endpoints while preventing external wiring.
- Finite electrical feedback vs infinite/cyclic structural containment. The
  latter should be rejected without recursive crash/hang; explain construction
  vs finalization detection. Immutable reusable Block values; repeated build
  equivalence without shared identity; failed build state cleanup/context exit.
- Reference graph count/topology for voltage_divider and minimal r2r n=1/4/8 if
  practical. Independently specify expected edges/counts, not snapshots from
  the prototype. Test all cases in isolation and useful exception context.

Explicitly identify anything not testable without further design choices. Run
`runtime_probe.py` (or pytest inside this directory) with real Python 3.14.
Record assertions/counts and exceptions. Do not integrate adapters or simulator
behavior. Write `report.md` mapping all §15.3 rows to pass/fail/not-owned,
runtime design recommendations, and any specification contradictions.
