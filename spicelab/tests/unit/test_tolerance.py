import numpy as np
import pandas as pd
import pytest
from scipy.stats import beta, norm

from spicelab import statistics, tolerance

SOURCE = "hypothetical analytical test distribution"


@pytest.mark.parametrize(
    "build",
    [
        lambda: tolerance.Fixed(np.inf, SOURCE),
        lambda: tolerance.Uniform(2, 1, SOURCE),
        lambda: tolerance.Normal(0, 0, SOURCE),
        lambda: tolerance.Normal(0, 1, SOURCE, bounds=(1, 1)),
        lambda: tolerance.Correlation(("a", "b"), ((1, 1.1), (1.1, 1))),
    ],
)
def test_invalid_distribution_configuration(build):
    with pytest.raises(ValueError):
        build()


def test_normal_and_truncated_normal_quantile():
    assert tolerance.Normal(2, 3, SOURCE).quantile(0.5) == 2
    assert tolerance.Fixed(5, SOURCE).quantile(0.1) == 5
    assert tolerance.Uniform(1, 3, SOURCE).quantile(0.25) == 1.5
    # The truncated median cuts the probability mass between 0 and 2 in half.
    truncated = tolerance.Normal(0, 1, SOURCE, bounds=(0, 2))
    assert truncated.quantile(0.5) == pytest.approx(norm.ppf((norm.cdf(0) + norm.cdf(2)) / 2))


def test_correlation_and_independent_draws():
    group = tolerance.Correlation(("a", "b"), ((1, -0.8), (-0.8, 1)))
    model = tolerance.Uncertainty(
        variables={name: tolerance.Normal(0, 1, SOURCE) for name in ("a", "b", "c")},
        bench={name: name for name in ("a", "b", "c")},
        correlations=(group,),
    )
    model.validate()
    rng = np.random.default_rng(38)
    frame = pd.DataFrame([model.draw(rng) for _ in range(2500)])
    assert frame.corr().loc["a", "b"] == pytest.approx(-0.8, abs=0.035)
    assert abs(frame.corr().loc["a", "c"]) < 0.06
    assert frame["a"].mean() == pytest.approx(0, abs=0.06)


def test_unbounded_support_is_invalid_for_a_device_parameter():
    model = tolerance.Uncertainty(
        variables={"gain": tolerance.Normal(100, 10, SOURCE)},
        devices={tolerance.DeviceParameter("Q1", "BF"): "gain"},
    )
    with pytest.raises(ValueError, match="positive support"):
        model.validate()


def test_yield_denominator_confidence_interval_and_conditional_sensitivity():
    trials = pd.DataFrame(
        {
            "status": ["ok"] * 3 + ["measurement_failed", "simulation_failed"],
            "measurement": [1.0, 2.0, 3.0, np.nan, np.nan],
            "samples": [{"x": i, "fixed": 1} for i in range(5)],
        }
    )
    trials.attrs["configuration"] = {"variables": {"x": {}, "fixed": {}}}
    summary = statistics.summarize(trials, quantiles=(0.25, 0.5, 0.75))
    assert summary["outcomes"] == {"ok": 3, "measurement_failed": 1, "simulation_failed": 1}
    assert summary["mean"] == 2
    assert summary["sample_std"] == 1
    assert summary["quantiles"] == {0.25: 1.5, 0.5: 2.0, 0.75: 2.5}

    estimate = statistics.empirical_yield(trials, low=1, high=2)
    assert estimate["yield"] == 0.4
    assert estimate["unverified"] == 2
    assert estimate["out_of_spec"] == 1
    assert estimate["interval"] == pytest.approx([beta.ppf(0.025, 2, 4), beta.ppf(0.975, 3, 3)])
    for method in ("pearson", "spearman"):
        sensitivity = statistics.sensitivity(trials, method=method).set_index("variable")
        assert sensitivity.loc["x", "correlation"] == pytest.approx(1)
        assert sensitivity.loc["x", "excluded"] == 2
        assert pd.isna(sensitivity.loc["fixed", "correlation"])


def test_all_failed_trials_remain_in_yield_and_summaries():
    frame = pd.DataFrame(
        {"status": ["simulation_failed"], "measurement": [pd.NA], "samples": [{"x": 1}]}
    )
    frame.attrs["configuration"] = {"variables": {"x": {}}}
    assert statistics.summarize(frame)["mean"] is None
    assert statistics.sensitivity(frame).loc[0, "correlation"] is None
    assert statistics.empirical_yield(frame, low=0, high=1)["yield"] == 0
