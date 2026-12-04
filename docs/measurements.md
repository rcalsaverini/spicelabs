# Electrical measurements

Import `measure` from `spicelab` and pass a `SimulationResult` to each function.
Signal names follow the case-insensitive result lookup. Coordinates come from
`metadata["axis"]` when present. Older tables can use the canonical coordinate
for their analysis (`time`, `sweep`, or `frequency`) or the legacy explicit
`x` column. Transient and AC coordinates increase strictly. A DC sweep may
decrease, and its edge direction follows acquisition order. Duplicate
coordinates make linear interpolation ambiguous and raise `ValueError`.

A `window=(start, stop)` limits the measurement to a closed interval within
the captured coordinates, with `start < stop`. An omitted window uses the
full capture. Choose a steady-state window explicitly when a transient has
startup behavior. A crossing can use samples outside the window to
establish its direction or hysteresis confirmation. Its interpolated
coordinate must lie inside the window. For integration and extrema, the
signal is interpolated at both window boundaries. No extrapolation is used.

## Thresholds and timing

| API | Definition |
| --- | --- |
| `crossings(result, node, level=…, direction="rising")` | All interpolated coordinates in acquisition order. Direction can also be `"falling"`. Output is in seconds for a transient and in sweep units for DC. |
| `crossing(..., occurrence=1)` | One crossing by one-based occurrence, rising by default. |
| `propagation_delay(result, trigger, target, trigger_level=…, target_level=…)` | Time from the selected trigger to the first qualifying target at or after it and strictly before the next qualifying trigger. Use `trigger_direction`, `target_direction`, `trigger_hysteresis`, and `target_hysteresis` independently. `occurrence` selects the trigger. |
| `rise_time(result, node, low=…, high=…)`, `fall_time(...)` | Time between the two thresholds on one completed edge. Returning across the starting threshold before reaching the ending threshold invalidates that attempt. `occurrence` counts completed transitions. |
| `pulse_width(result, node, level=…, direction="rising")` | Time from a rising to the next falling crossing for a high pulse. Use `direction="falling"` for a low pulse. `occurrence` counts completed pulses. |
| `period(result, node, level=…)`, `frequency(...)` | Mean of consecutive same-direction crossing intervals and its reciprocal. Rising by default. The window must contain at least two selected edges. |
| `duty_cycle(result, node, low=…, high=…)` | Total high time divided by total elapsed time over complete rising–falling–rising cycles at the midpoint of the specified rails. Returns a fraction from 0 to 1. |
| `time_constant(result, node, initial=…, final=…, start=…)` | Elapsed time after the supplied step to the first crossing of `initial + (final - initial) * threshold_frac` toward the final value. The default fraction is $1-e^{-1}$, giving one time constant for a first-order exponential. Defaults for `initial` and `start` are zero. |

A crossing requires samples strictly on either side of the threshold.
Between adjacent bracketing samples use linear interpolation in the physical
coordinate. A run exactly at the threshold with opposite signs on either side
counts once at its first contact. A touch followed by a return to the same
side, or an equality at the capture boundary without samples on both sides,
does not establish a crossing.

Set `hysteresis=h` (in signal units) to require that the waveform reach
`level - h` and `level + h` in the appropriate order. The reported event is
the last nominal-level crossing before confirmation. This suppresses
threshold chatter while preserving the nominal timestamp. Choose the
half-band from the noise amplitude and available swing. A larger band can
suppress actual edges that fail to reach it. Pulse and cycle measurements
drop incomplete intervals at the ends of the window. Timing functions
other than the two crossing functions require transient data and report
seconds or Hz as applicable.

`time_constant` is a threshold measurement for a response with known initial
and final values and a known step time. It does not fit an exponential or
verify that a higher-order or ringing response is first order. An explicit
alternative `threshold_frac` measures the elapsed time to that fraction.

## Transient statistics

For the piecewise-linear interpolant $y(t)$ on a window of duration $T$:

- `mean` and `dc_offset` return $\int y(t)\,dt/T$. The trapezoid rule
  integrates each linear segment exactly. The offset is the mean of the
  selected window, so use whole periods to estimate the DC component of a
  periodic signal.
- `rms` returns $\sqrt{\int y(t)^2\,dt/T}$, including any DC offset. For
  segment endpoints $a,b$, its mean square is $(a^2+ab+b^2)/3$. Weight
  these segment averages by the physical timestep; adaptive sampling must
  not give more weight to locations with many samples.
- `minimum`, `maximum` and `peak_to_peak` use the extrema of the linear
  interpolant, including interpolated window boundaries. All three use the
  signal's units. They cannot detect peaks between recorded samples.

## AC measurements

`gain(result, output, reference)` returns $|H|$, where
$H=\text{output}/\text{reference}$ uses complex AC samples. Use `db=True`
for $20\log_{10}|H|$, with a zero magnitude represented by $-\infty$ dB.
For gain in dB, use signals with matching units (for example, V/V or A/A).
If both units are known and differ, `gain(..., db=True)` raises `ValueError`.
If either unit is missing or unknown, the calculation remains available for
legacy tables and the caller must verify that the ratio is dimensionless.
Linear gain supports dimensional ratios such as V/A (ohms) and A/V (siemens).
`phase(result, output, reference=None)` returns principal phase in radians
or degrees with `degrees=True`. Without a reference it uses the output
phasor itself. Both return arrays on the captured frequency grid. A
`frequency_hz` argument returns a scalar from interpolation of the real
and imaginary components of the phasor or ratio against log frequency.
Zero reference magnitude invalidates the ratio and zero response magnitude
invalidates phase. Frequency queries must be inside the sweep.

`db_cutoff_3(result, node, reference=None, passband=None, direction="falling")`
finds the first crossing of `passband / sqrt(2)` in Hz. Use `reference`
for a transfer cutoff or omit it for a signal magnitude cutoff. The default
passband is the interpolated magnitude at the first frequency of the
window for a falling cutoff, or the last for a rising cutoff. Use an
explicit positive `passband` when the default endpoint does not represent
the passband. The cutoff interpolates magnitude against log frequency.
Use `direction`, `window` and one-based `occurrence` to select a cutoff of a
multiband response. A cutoff requires a bracketed threshold crossing.

## Power and energy

Use the voltage terminals and a signed current from the same branch and
orientation. For example, `instantaneous_power(result, "vin", current="i(v1)")`
computes source power at the saved samples, in watts. The voltage is
$V_+-V_-$, with the negative terminal defaulting to ground. Current
must be positive into the positive terminal. Positive power is absorbed,
negative power is delivered. The API verifies V/A units but cannot infer
which terminals correspond to a current column or a sense source. When
the simulator supplies a power column in W, pass it with
`power_signal="@r1[p]"` and omit the voltage and current arguments.

- `instantaneous_power` returns a Series indexed like the input result,
  with pointwise power for transient, DC sweep, or operating-point data.
- `energy` integrates signed transient power over the selected time
  window, in joules. For voltage and current, interpolate each separately
  and integrate their product exactly on each segment (a quadratic).
  For a saved power signal, integrate its linear interpolant.
- `average_power` divides this signed energy by the window duration.
  A cancellation to zero is valid.

AC phasors describe a small-signal frequency sweep. These power APIs require
real signals and do not assume an AC amplitude normalization, reconstruct
large-signal power from phasors, or treat a frequency interval as time.

## Failure behavior and compatibility

`crossings` returns an empty array when there are no qualifying events.
Scalar measurements raise `ValueError` when the event, complete cycle, or
measurement domain is undefined, and signal lookup raises `KeyError` for a
missing column. Complex data are accepted only by the AC APIs. Choose a
finer simulation timestep or frequency sweep where linear interpolation
would miss fast events, narrow features, or phase wraps. No algorithm can
recover a transition that the samples did not bracket.

Existing positional and required keyword arguments continue to work for
compatible analyses. In particular, `crossing(result, node, level=…)` still
finds the first rising crossing, including on a DC sweep. Period now uses
observed threshold cycles. Pass the switching threshold as `level`; a
peak-level argument may no longer yield any cycles. Duty cycle uses complete
cycles and the RC default uses the exact first-order fraction. The cutoff
interpolates between samples. Old arbitrary first-column coordinate inference
and undefined zero duty cycle have been removed.

Experiment, instrumentation, and optimization callers can use the same
functions. Store the signal names, measurement arguments (especially windows
and thresholds), and units alongside results, and preserve exceptions as
failed or undefined observations. A valid numeric zero carries physical
meaning, such as coincident trigger and target or zero net energy.
