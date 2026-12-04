# Reproducible statistical experiments

`monte_carlo` runs an analysis repeatedly and gives the measurement callback the
same `SimulationResult` as `simulate`. Supply a callback that returns one finite
real scalar, and use the [measurement APIs](measurements.md) to control windows,
thresholds and units.

## Specify the uncertainty

This example measures the two-resistor divider output. The bench takes
`r_top` and `r_bottom` in ohms and applies a 5 V input. The distributions
are hypothetical and chosen for the example.

```python
from spicelab import OperatingPoint, monte_carlo, statistics, tolerance

model = tolerance.Uncertainty(
    variables={
        "top": tolerance.Uniform(9500, 10500, "Hypothetical uniform study"),
        "bottom": tolerance.Normal(10000, 200, "Hypothetical process model", bounds=(9500, 10500)),
    },
    bench={"r_top": "top", "r_bottom": "bottom"},
)
trials = monte_carlo(
    divider_bench,
    OperatingPoint(),
    lambda result: result["out"].iloc[0],
    trials=100,
    seed=42,
    uncertainty=model,
)
summary = statistics.summarize(trials)
yield_estimate = statistics.empirical_yield(trials, low=2.4, high=2.6)
correlations = statistics.sensitivity(trials)
```

Use `Fixed(value, provenance)` for a constant, `Uniform(low, high, provenance)`
for equal density over a finite interval, or `Normal(mean, sigma, provenance)`
for an unbounded normal. Supplying `bounds=(low, high)` to `Normal` conditions
the distribution on the interval. Draws are truncated without clipping
observations to the endpoints. The input mean and sigma describe the
untruncated parent distribution. Choose a distribution and provenance for each
variable. A datasheet tolerance can inform a bound, but supplies no density,
standard deviation, or dependence model. The caller is responsible for the
physical range of bench arguments. Supported electrical device parameters
require strictly positive support.

Independent component mismatch uses different variable names even if the
distribution objects are identical. For perfectly shared batch variation,
assign the same named draw to multiple targets. Each trial represents a new
joint draw, so shared variation applies within a trial, across those targets.
For partial dependence, keep the variables distinct and use
`correlations=(tolerance.Correlation(("top", "bottom"), ((1, .6), (.6, 1))),)`.
The matrix is the correlation of the underlying standard-normal coordinates
in a Gaussian copula. The inverse CDF of each specified marginal maps those
coordinates to physical samples. The physical sample Pearson correlation need
not equal the input coefficient for non-normal or truncated marginals.
Correlation matrices must be symmetric with unit diagonal and positive
semidefinite. Groups must be disjoint and contain only nonconstant variables.

## Apply samples to circuit devices

A binding in `Uncertainty.devices` targets a case-insensitive SPICE device
reference, including its [stable block identity](../README.md#composing-circuit-blocks):

```python
DeviceParameter = tolerance.DeviceParameter
devices = {
    DeviceParameter("Q1__left", "bf"): "gain_left",
    DeviceParameter("Q1__right", "bf"): "gain_right",
}
```

With separate distributions for `gain_left` and `gain_right`, the two BJT
models receive independent values. Map both to a single declared variable
for a shared value. The resulting collector-current gain also depends on
the bias point and other model parameters.

Supported device targets are ideal R, C and L values (`resistance` in ohms,
`capacitance` in farads, `inductance` in henries), and BJT model parameters
`bf`, `br` (dimensionless) and `is` (amperes). For each targeted BJT,
the adapter uses an independent ngspice `.model` declaration copied from
the original top-level NPN or PNP declaration, substitutes only the specified
parameters, and points that instance at the new model. The original
declaration and include stay available to other devices. This supports
inline declarations and directly included model cards parsed by InSpice.
Models found only inside subcircuits or indirectly through nested libraries
are outside this binding API. Unsupported targets and ambiguous base models
produce visible failed trials. Where the declaration name, type and resolved file path match a
[component catalog](component-catalog.md) entry, the trial records the
catalog model provenance. The catalog supplies no sampling defaults.

## Record and reproduce results

The DataFrame contains one row per attempted trial, including the zero-based
trial ID, root seed, spawn key, named draws, actual bench and device samples,
measurement, status, convergence indicator, diagnostics, and error details.
`simulation_metadata` retains the analysis metadata and model configuration
when available, including directly included model file hashes and generated
instance declarations. Run configuration is in `trials.attrs["configuration"]`
and records the distributions, provenance, dependence, bindings, fixed inputs,
solver settings, measurement identity, and NumPy/SciPy versions. Pandas CSV
does not retain attrs or structured cell types. Preserve the configuration
and structured rows together for archival use.

The root seed and each trial's spawn key initialize a dedicated PCG64 stream.
Increasing the trial count preserves the existing prefix under the same
configuration. Reproduction requires the same uncertainty specification
(including the ordering of correlation groups and their variables), software
versions, circuit, model files, solver settings, and measurement code and
arguments. A callable's name does not capture its implementation, closure or
external state. Preserve the source revision and any external inputs.
Repeatability does not imply bitwise-identical solver outputs across platforms.

A completed simulation with an undefined or invalid measurement is
`measurement_failed` with `converged=True`. Solver failure or incomplete
coverage is `simulation_failed` with `converged=False`. Setup problems
or unusable results whose convergence is unknown also use
`simulation_failed`, with an unknown convergence indicator. The error
type and message distinguish these cases, and ngspice diagnostics are
retained when available. Missing measurements remain missing. The next
trial runs with its own seed and fresh circuit construction.

A call without uncertainty performs repeated nominal runs. Existing
`simulate` and nominal circuit values retain their semantics. Migrate
former `tol(nominal, relative)` calls to nominal values and declare
distribution and bounds at the experiment boundary. Replace the old
`bf_range` keyword with explicit BJT bindings.

## Interpret statistics and yield

- `summarize` reports counts by outcome, plus the mean, sample standard
  deviation (using N−1), extrema and linearly interpolated quantiles of
  successful measurements. The standard deviation is undefined for fewer
  than two successes.
- `empirical_yield` uses inclusive specification limits and divides the
  verified pass count by **all attempted trials**. It reports observed
  out-of-spec and unverified counts separately. Its two-sided exact
  Clopper–Pearson interval estimates the verified pass probability under
  independent, identically distributed trial attempts. It includes failure
  to verify in the nonpass outcome. Simulation failures are not evidence
  of physical defects. The interval only quantifies finite-trial sampling
  uncertainty given the modeled process.
- `sensitivity` reports marginal Spearman rank correlation by default, or
  Pearson linear correlation with `method="pearson"`, between sampled inputs
  and successful measurements. It reports included and excluded counts,
  leaving coefficients undefined for constant inputs or responses or fewer
  than three measurements. Correlated inputs and selective failures limit
  interpretation. These coefficients do not isolate causal effects or
  interactions.
