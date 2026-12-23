# T02 — Interface nominality, structural protocols, and variance

Read specification §§5.1–5.2, 7, 8.1, 8.4–8.6, 15.1–15.4 and 16.1(8).
Own only `docs/experiments/T02-interfaces-protocols/`.

Static experiments:
- Implement frozen nominal `NonPolarizedPorts`, `PolarizedPorts`, `DiodePorts`,
  `VoltageRegulatorPorts` and structurally identical but nominally distinct
  interfaces. Show `TwoTerminalPorts` structural acceptance via a read-only
  `terminals` property and nominal rejection for specific interfaces.
- Implement `PoweredSignalSource`, `SignalSourcePorts`, and a third-party
  vin/out/gnd interface without inheritance. Test structural success, missing
  members, wrong member types, mutable attributes vs read-only properties, and
  third-party covariance. Ensure occurrence aliases and generic factory returns
  satisfy `Connectable[P]` structurally.
- Prove covariance for `Connectable[P]`; test `Definition[I]` and `Reified[D,P]`
  explicitly enough to compare automatic PEP 695 variance to explicit covariant
  TypeVars. Record unsafe covariance diagnostics for mutable fields and
  read-only/property alternatives. Do not claim covariance if checkers infer
  invariance even when runtime values are frozen.
- Test one TypeVar appearing in two arguments and whether inference widens to a
  common supertype. Show why it cannot establish identical implementation or
  behavior. Test independent constraints on D and P, especially a definition
  bound and an interface upper bound; state whether conditional bounds can
  couple D's produced instance to P.
- Test the likely `Connectable[object]` builder bound with a ports-covariant
  protocol. Find a sound alternative if it blocks valid third-party interfaces.

Runtime experiments are limited to confirming frozen interfaces, independent
nominal identity, and structural `isinstance` behavior only if runtime-checkable
protocols are proposed. Static assignability is the main experiment; do not
claim runtime protocol inspection proves valid electrical semantics.

Use `../README.md` for all six checkers and required location-sensitive
fixtures. Write `report.md` with a variance table, checker disagreements, and
recommended exact declarations. Separate actual impossible typing requirements
from checker bugs/limitations.
