"""Section 5 - The frontier: what a wick knows.

The wicks are the parts of the range outside the open-close body:
upper wick = high to the higher of open and close, lower wick = low
to the lower of open and close. Wicks record how far the price went
and came back. This module measures wick balance, builds a wick-only
variance estimate, simulates bars with jumps, compares bar estimates
with realised variance from intraday steps, and defines a combined
estimator that is then tested honestly like the others.
"""
import numpy as np

from .estimators import gk_var, rs_var, yz_var
from .simulator import bridge_max, _bridge_min

# Calibrated constant for the wick-only estimator. Under driftless
# Brownian motion, E[(total wick length)^2] = WICK_K * sigma^2 per
# day, with WICK_K measured by a large Monte Carlo calibration run
# (seed 42, 200,000 exact bars) in the project notebook. The value is
# updated to the calibrated figure produced by the run script.
WICK_K = 0.769


def wick_lambda(open_, high, low, close):
    """Return wick balance for each day, between -1 and 1.

    lambda = (upper wick - lower wick) / range, using log prices.
    A value near 1 means the day reached far above its body and did
    not reach far below it. A value near -1 is the mirror case. Days
    with zero range return 0.
    """
    o, h, l, c = [np.log(np.asarray(x, dtype=float)) for x in (open_, high, low, close)]
    upper = h - np.maximum(o, c)
    lower = np.minimum(o, c) - l
    rng = h - l
    out = np.where(rng > 0, (upper - lower) / np.where(rng > 0, rng, 1.0), 0.0)
    return out


def wick_var(open_, high, low, close):
    """Return a wick-only variance estimate per day.

    Uses only the total wick length W = range - |close - open| in
    log terms: variance = mean(W^2) / WICK_K. The body move itself
    is ignored on purpose, to measure how much volatility
    information the wicks alone carry. It is less efficient than the
    full-range estimators; the scoreboard in the report shows by
    how much. W is clipped at zero: a negative value can only occur
    on an invalid bar (close outside the recorded range), where the
    recorded wick is treated as zero rather than as information.
    """
    o, h, l, c = [np.log(np.asarray(x, dtype=float)) for x in (open_, high, low, close)]
    w = np.maximum((h - l) - np.abs(c - o), 0.0)
    return float(np.mean(w ** 2) / WICK_K)


def exact_bar_with_jump(rng, sigma_daily, m=78, jump_sigma=0.02,
                        jump_prob=0.10, overnight_sigma=0.0, n=1):
    """Simulate n exact bars that can contain an intraday jump and a gap.

    Each day, with probability jump_prob, one intraday step receives
    an extra move drawn from Normal(0, jump_sigma). The day's open is
    also shifted by an overnight move drawn from
    Normal(0, overnight_sigma). Returns (open, high, low, close) as
    log prices for n days, with the pre-gap level set to 0.
    Note: on the jump step the bridge draw treats the jump as a very
    fast continuous move, which slightly smooths the jump's extremes.
    The size of the jump in the close is exact.
    """
    steps = rng.normal(loc=0.0, scale=sigma_daily / np.sqrt(m), size=(n, m))
    has_jump = rng.uniform(size=n) < jump_prob
    jump_pos = rng.integers(0, m, size=n)
    jump_size = rng.normal(loc=0.0, scale=jump_sigma, size=n) * has_jump
    steps[np.arange(n), jump_pos] += jump_size
    gaps = rng.normal(loc=0.0, scale=overnight_sigma, size=n) if overnight_sigma > 0 else np.zeros(n)
    path = np.concatenate([np.zeros((n, 1)), np.cumsum(steps, axis=1)], axis=1)
    sigma_step = sigma_daily / np.sqrt(m)
    highs = bridge_max(path[:, :-1], path[:, 1:], sigma_step, rng)
    lows = _bridge_min(path[:, :-1], path[:, 1:], sigma_step, rng)
    high = np.maximum(np.max(highs, axis=1), path.max(axis=1))
    low = np.minimum(np.min(lows, axis=1), path.min(axis=1))
    close = path[:, -1]
    open_ = np.zeros(n)
    # Apply the overnight gap as a level shift of the whole day.
    return open_ + gaps, high + gaps, low + gaps, close + gaps


def realized_estimates(open_, high, low, close, intraday_returns=None):
    """Return bar-based estimates plus realised variance when available.

    Always returns annualised volatility (%) for close-to-close,
    Parkinson, Garman-Klass, Rogers-Satchell and Yang-Zhang. If
    intraday_returns (a 2D array, days by steps, of log returns) is
    given, also returns 'realized': the volatility from summing
    squared intraday returns, which uses the full intraday path and
    is the benchmark the bar estimators are judged against.
    """
    from .estimators import all_variances
    out = {k: float(np.sqrt(max(v, 0.0) * 252.0) * 100.0)
           for k, v in all_variances(open_, high, low, close).items()}
    if intraday_returns is not None:
        r = np.asarray(intraday_returns, dtype=float)
        rv = float(np.mean(np.sum(r ** 2, axis=1)))
        out["realized"] = float(np.sqrt(rv * 252.0) * 100.0)
    return out


def design_estimator(open_, high, low, close):
    """Return the combined variance estimate designed in this project.

    Design: 0.50 * Garman-Klass + 0.30 * Rogers-Satchell
    + 0.20 * Yang-Zhang, clipped at zero. Garman-Klass carries the
    largest weight because it is the most efficient on clean data.
    Rogers-Satchell adds drift protection. Yang-Zhang adds overnight
    gap protection. The weights were fixed before the stress tests
    were run, and the combined estimator is scored on the same tests
    as the others, with no later adjustment.
    """
    v = 0.50 * gk_var(open_, high, low, close) \
        + 0.30 * rs_var(open_, high, low, close) \
        + 0.20 * yz_var(open_, high, low, close)
    return float(max(v, 0.0))
