# T01 — Definition, occurrence, Reified, and composite inference

Read specification §§3.1, 4.1–4.2, 8.1–8.3, 14.1, 15.1–15.2, 15.4 and 16.2.
Own only `docs/experiments/T01-core-occurrences/`.

Build the smallest ordinary-Python 3.14 model of `Connectable[P]`,
`Definition[I]`, `Reified[D,P]`, `Block[P]`, `BlockInstance[P]`, builder
`instantiate`, `extract_ports`, and `build(ports=...)`. Use two simple immutable
interfaces and one resistor-like spec. Prefer PEP 695; compare explicit variance
only when inference fails. Do not erase inference with `Any` or casts.

Static experiments:
- Infer the complete `Resistor = Reified[ResistorSpec, NonPolarizedPorts]` from
  `Definition[Resistor]`, including both `.definition` and `.ports` fields.
- Preserve `Block[DividerPorts]` through instantiation and `extract_ports`;
  reject use of the uninstantiated block as a connectable or `.ports` access.
- Prove definitions/specifications are not endpoints, wrong component aliases
  are not accepted by exact consumers, and same-type repeated calls retain exact
  occurrence types. Test abstract third-party `Definition[Connectable[P]]` with
  concrete implementation erased.
- Compare method `Definition.instantiate` against a generic factory/protocol
  strategy. Exercise frozen dataclass and explicit-property covariance. Check
  recursive `type BlockInstance[P] = Reified[Block[P], P]`; a nominal alternative
  is allowed if required by mypy/Pyright. Test nominal subclassing/inference of
  Block itself and independently typed factory returns.
- Test invalid `Reified[ResistorSpec, BJTPorts]` as an annotation. Establish
  whether static typing can forbid all inconsistent D/P pairs without a plugin;
  if not, test a trusted private construction hook/runtime pairing validation.

Runtime experiments:
- Two instantiations of one spec and two of one block have fresh occurrence and
  endpoint identities and retain equal nominal definitions; independent builds
  do not share identity. Show why alias names are not runtime constructors and
  what discrimination mechanism works. Test deterministic paths separately from
  identity. Test construction rejection for forged D/P if proposed.

Use the common checker contract in `../README.md`; include at least one passing
and multiple independent negative files, and write `report.md` with all six
results and an implementation recommendation. Clearly separate your evidence
from untested implementation assumptions.
