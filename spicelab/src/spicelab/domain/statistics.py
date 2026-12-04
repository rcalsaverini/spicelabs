"""Inference and descriptive statistics for recorded Monte Carlo trials."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def _successful(trials: pd.DataFrame) -> pd.Series:
    return trials["status"].eq("ok")


def summarize(trials: pd.DataFrame, *, quantiles=(0.05, 0.5, 0.95)) -> dict:
    """Describe successfully measured trials and report every outcome count."""
    probabilities = tuple(quantiles)
    if any(not 0 <= q <= 1 for q in probabilities):
        raise ValueError("Quantiles must be within [0, 1]")
    values = trials.loc[_successful(trials), "measurement"]
    return {
        "trials": len(trials),
        "measured": len(values),
        "outcomes": trials["status"].value_counts().to_dict(),
        "mean": float(values.mean()) if len(values) else None,
        "sample_std": float(values.std(ddof=1)) if len(values) > 1 else None,
        "min": float(values.min()) if len(values) else None,
        "max": float(values.max()) if len(values) else None,
        "quantiles": values.quantile(list(probabilities)).to_dict() if len(values) else {},
    }


def empirical_yield(
    trials: pd.DataFrame, *, low: float, high: float, confidence: float = 0.95
) -> dict:
    """Verified in-spec fraction of all trials and exact binomial interval."""
    if np.isnan([low, high]).any() or low > high or not 0 < confidence < 1:
        raise ValueError("Expected ordered yield bounds and confidence strictly within (0, 1)")
    if trials.empty:
        raise ValueError("Yield requires at least one trial")
    successful = _successful(trials)
    passed = int((successful & trials["measurement"].between(low, high)).sum())
    interval = stats.binomtest(passed, len(trials)).proportion_ci(confidence, method="exact")
    return {
        "passed": passed,
        "out_of_spec": int(successful.sum()) - passed,
        "unverified": int((~successful).sum()),
        "trials": len(trials),
        "yield": passed / len(trials),
        "confidence": confidence,
        "interval": (interval.low, interval.high),
    }


def sensitivity(trials: pd.DataFrame, *, method: str = "spearman") -> pd.DataFrame:
    """Marginal correlations with the measurement, conditional on successful trials."""
    if method not in ("pearson", "spearman"):
        raise ValueError("Sensitivity method must be pearson or spearman")
    selected = trials.loc[_successful(trials)]
    response = selected["measurement"].to_numpy(dtype=float)
    columns = trials.attrs["configuration"]["variables"]
    samples = pd.DataFrame(selected["samples"].tolist(), columns=list(columns))
    coefficient = stats.pearsonr if method == "pearson" else stats.spearmanr
    rows = []
    for name in columns:
        values = samples[name].to_numpy(dtype=float)
        identifiable = len(values) >= 3 and np.ptp(values) > 0 and np.ptp(response) > 0
        rows.append(
            {
                "variable": name,
                "correlation": float(coefficient(values, response).statistic)
                if identifiable
                else None,
                "measured": len(values),
                "excluded": len(trials) - len(values),
            }
        )
    return pd.DataFrame(rows, columns=["variable", "correlation", "measured", "excluded"])
