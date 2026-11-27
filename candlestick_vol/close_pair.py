"""Section 0 - The bar, the estimator, and what efficiency means.

Plain idea: a daily candlestick has four prices - open, high, low, close.
Close-to-close estimation uses only two closes and throws away the high
and the low. This module has the basic quantities used everywhere else.
All prices are positive price levels. All returns are log returns.
"""
import numpy as np


def day_range(open_, high, low, close):
    """Return the log range of each day, log(high / low).

    The range is the full distance the price travelled inside the day,
    from its lowest point to its highest point. It is always zero or
    positive. Inputs can be single values or arrays.
    """
    o, h, l, c = [np.asarray(x, dtype=float) for x in (open_, high, low, close)]
    return np.log(h) - np.log(l)


def open_close_var(open_, close):
    """Return the open-to-close variance estimate for a set of days.

    This is the mean of squared log(open-to-close) moves. It is the part
    of the daily move that happens while the market is open. The result
    is a variance per day, not yet annualised.
    """
    o = np.asarray(open_, dtype=float)
    c = np.asarray(close, dtype=float)
    moves = np.log(c) - np.log(o)
    return float(np.mean(moves ** 2))


def deceptive_day_mask(open_, high, low, close, tol=1e-12):
    """Return True for days whose range hides the actual move.

    A day is flagged when its high equals its low (zero range) but the
    close differs from the open. A continuous price path cannot do
    this, so a flagged day points to a jump, a data problem, or a
    market that did not trade and then reopened at a new price.
    Range-based estimators see nothing on such a day, while the
    close-to-close estimator sees the full move.
    """
    o, h, l, c = [np.asarray(x, dtype=float) for x in (open_, high, low, close)]
    rng = np.log(h) - np.log(l)
    body = np.abs(np.log(c) - np.log(o))
    return (rng <= tol) & (body > tol)
