"""Section 3 - Measure the efficiency yourself, then break it.

Efficiency here means one plain thing: how much the estimate varies
from trial to trial around the true value. An estimator with half
the variance of close-to-close needs half as many days for the same
precision. Relative efficiency = Var(close-to-close) / Var(estimator).
"""
import numpy as np
import pandas as pd


def estimator_stats(samples, true_value):
    """Summarise repeated estimator trials against the true value.

    samples is a dict mapping estimator name to a 1D array of
    estimates (one per Monte Carlo trial, in volatility or variance
    units, as long as true_value uses the same units). Returns a
    DataFrame with bias, standard deviation, variance, RMSE, and
    relative efficiency versus the 'close_to_close' entry if present.
    """
    rows = {}
    for name, arr in samples.items():
        a = np.asarray(arr, dtype=float)
        rows[name] = {
            "bias": float(np.mean(a) - true_value),
            "std": float(np.std(a, ddof=1)),
            "variance": float(np.var(a, ddof=1)),
            "rmse": float(np.sqrt(np.mean((a - true_value) ** 2))),
            "mean_estimate": float(np.mean(a)),
            "n_trials": int(len(a)),
        }
    df = pd.DataFrame(rows).T
    if "close_to_close" in df.index:
        base = df.loc["close_to_close", "variance"]
        df["relative_efficiency"] = base / df["variance"]
    else:
        df["relative_efficiency"] = np.nan
    return df


def crossover_days(relative_efficiency, benchmark_days=200):
    """Return days a range estimator needs to match a benchmark.

    The benchmark idea: close-to-close needs about 200 days to reach
    a given precision. An estimator that is E times as efficient
    needs 200 / E days for the same precision. Accepts a single
    number, a dict, or a Series of efficiency values.
    """
    if np.isscalar(relative_efficiency):
        return float(benchmark_days / relative_efficiency)
    if isinstance(relative_efficiency, dict):
        return {k: float(benchmark_days / v) for k, v in relative_efficiency.items()}
    # pandas Series or array-like with index support in caller
    return benchmark_days / np.asarray(relative_efficiency, dtype=float)
