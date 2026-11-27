"""Section 1 - Simulating an honest price bar.

A naive simulator takes the high and low from a coarse grid of prices.
That understates the true high and low, because the price also moved
between grid points. The exact simulator fixes this: for each step of
the grid it draws the true maximum and minimum of the Brownian bridge
that connects the two grid prices. The bridge maximum has a known
closed-form distribution, so each draw is exact for that step.

Formulas used (Brownian bridge from 0 to x, volatility s, one step):
  P(max > b) = exp(-2 * b * (b - x) / s^2)   for b >= max(0, x)
Inverting this gives, for U uniform on (0, 1):
  max = (x + sqrt(x^2 - 2 * s^2 * log(U))) / 2
  min = (x - sqrt(x^2 - 2 * s^2 * log(U'))) / 2   (by symmetry)
Bars are returned as log prices starting at 0 for a single day.
Use exp() on the returned values to get price levels.
"""
import numpy as np


def bridge_max(start, end, sigma, rng):
    """Draw the exact maximum of a Brownian bridge for one or many steps.

    start and end are log price levels, sigma is the volatility over
    the step (not annualised), and rng is a numpy random Generator.
    Returns the maximum log price level reached inside the step.
    Works with scalars or arrays.
    """
    start = np.asarray(start, dtype=float)
    end = np.asarray(end, dtype=float)
    x = end - start
    u = rng.uniform(size=np.shape(x))
    u = np.clip(u, 1e-300, 1.0 - 1e-16)
    rel = (x + np.sqrt(x ** 2 - 2.0 * sigma ** 2 * np.log(u))) / 2.0
    return start + rel


def _bridge_min(start, end, sigma, rng):
    """Draw the exact minimum of a Brownian bridge (helper)."""
    start = np.asarray(start, dtype=float)
    end = np.asarray(end, dtype=float)
    x = end - start
    u = rng.uniform(size=np.shape(x))
    u = np.clip(u, 1e-300, 1.0 - 1e-16)
    rel = (x - np.sqrt(x ** 2 - 2.0 * sigma ** 2 * np.log(u))) / 2.0
    return start + rel


def naive_bar(rng, sigma_daily, m=78, drift=0.0):
    """Simulate one day on a coarse grid and take the grid high and low.

    Returns (open, high, low, close) as log prices with open = 0.
    The high and low are biased down in range terms, because moves
    between grid points are missed. This is the honest baseline that
    shows why the exact bar is needed.
    """
    steps = rng.normal(loc=drift / m, scale=sigma_daily / np.sqrt(m), size=m)
    path = np.concatenate([[0.0], np.cumsum(steps)])
    return 0.0, float(path.max()), float(path.min()), float(path[-1])


def exact_bar(rng, sigma_daily, m=78, drift=0.0, n=1):
    """Simulate n exact daily bars from the conditional law of extremes.

    For each day: draw the close from its normal distribution through
    a grid of m steps, then replace each step's grid high and low with
    exact Brownian bridge extremes for that step. Returns four arrays
    (open, high, low, close) of log prices, each of length n, with
    open = 0 for every day.
    """
    steps = rng.normal(loc=drift / m, scale=sigma_daily / np.sqrt(m), size=(n, m))
    path = np.concatenate([np.zeros((n, 1)), np.cumsum(steps, axis=1)], axis=1)
    sigma_step = sigma_daily / np.sqrt(m)
    starts = path[:, :-1]
    ends = path[:, 1:]
    highs = bridge_max(starts, ends, sigma_step, rng)
    lows = _bridge_min(starts, ends, sigma_step, rng)
    high = np.maximum(np.max(highs, axis=1), np.maximum(path.max(axis=1), 0.0))
    low = np.minimum(np.min(lows, axis=1), np.minimum(path.min(axis=1), 0.0))
    close = path[:, -1]
    open_ = np.zeros(n)
    return open_, high, low, close
