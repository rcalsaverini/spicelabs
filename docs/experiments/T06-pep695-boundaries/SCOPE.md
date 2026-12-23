# T06 — PEP 695 syntax, defaults, bounds, and recursive aliases

Read specification §§3.1, 8.1–8.3, 8.5–8.7, 14.9, 15.1–15.4 and 16.2–16.3.
Own only `docs/experiments/T06-pep695-boundaries/`.

This is a focused language/checker interoperability experiment, not another full
DSL model. Test actual Python 3.14.10 runtime syntax and runtime introspection
alongside all six static checkers.

Experiments:
- PEP 695 generic class/protocol/function/type alias syntax, lazy recursive
  `BlockInstance[P]`, aliases with definition and port parameters, and runtime
  `TypeAliasType`/generic behavior relevant to the proposed public declarations.
- `class DACPorts[N: int = Literal[8]]`: omitted parameter, explicit unknown int,
  explicit literals, wrong type/default, and defaults on specialized aliases.
  Distinguish class generic defaults from runtime constructor argument defaults.
  If omitted-parameter behavior differs by checker, capture exact diagnostics;
  do not mistake support for syntax with correct specialization.
- The candidate `[I: Connectable[object]]` builder bound and alternative upper
  bounds. Test generic bounds involving `PoweredSignalSource`, independent
  D/P parameters, and whether Python can express a bound conditional on another
  TypeVar or a same-type argument relationship. Attempt only small examples;
  report unsupported dependent constraints explicitly.
- Automatic variance under PEP 695 versus explicit `Generic` covariant TypeVars
  for immutable/read-only classes and Protocol properties. Check recursive
  aliases and property-based alternatives when automatic inference is not the
  intended covariance. Note `typing` runtime variance/default introspection.
- Investigate whether generic defaults are uniformly supported by mypy/Pyright
  and informational checkers. Record unsupported-version/feature issues exactly.
  A fallback with no default is acceptable if it preserves explicit literal
  widths; propose the smallest spec adjustment.

Use isolated cases per feature so one unsupported syntax does not hide other
results. If the common runner cannot isolate parser crashes, document direct
commands and outputs as well as adapting the fixture layout. Write `report.md`
with support matrix and recommended Python 3.14 declarations. No `Any`, casts,
plugins, or blanket ignores.
