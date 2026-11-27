"""Section 2 - Four estimators and the assumption each one buys.

Each estimator returns a variance per day from a set of daily bars.
Multiply by 252 and take the square root for annualised volatility.

- Parkinson (1980): uses only the high-low range. Assumes no drift,
  no overnight gap, and continuous trading. Very efficient when true.
- Garman-Klass (1980): range plus open-close move. Same assumptions
  as Parkinson, but uses more of the bar, so it is more efficient.
- Rogers-Satchell (1991): uses all four prices in a form that stays
  correct when there is drift. Still assumes no overnight gap.
- Yang-Zhang (2000): adds the overnight move to Rogers-Satchell and
  the open-close move with a weight k. It is the only one of the four
  that handles overnight gaps and drift together.
- Close-to-close: the baseline. Uses only closes. It handles gaps
  and drift in total, but uses the least information per day.
"""
import numpy as np

LOG2 = np.log(2.0)


def _logs(open_, high, low, close):
    """Convert price arrays to log price arrays (helper)."""
    return [np.log(np.asarray(x, dtype=float)) for x in (open_, high, low, close)]


def close_to_close_var(close, prev_close=None):
    """Return close-to-close variance per day (baseline estimator).

    If prev_close is not given, the closes themselves are differenced,
    so the first close is used only as a starting point.
    """
    c = np.log(np.asarray(close, dtype=float))
    if prev_close is not None:
        pc = np.log(np.asarray(prev_close, dtype=float))
        moves = c - pc
    else:
        moves = np.diff(c)
    return float(np.mean(moves ** 2))


def parkinson_var(open_, high, low, close):
    """Return the Parkinson variance estimate per day.

    Formula per day: (log(high/low))^2 / (4 * log(2)). Averaged over
    days. Buys high efficiency with the assumption of no drift, no
    gaps, and continuous prices.
    """
    o, h, l, c = _logs(open_, high, low, close)
    return float(np.mean((h - l) ** 2 / (4.0 * LOG2)))


def gk_var(open_, high, low, close):
    """Return the Garman-Klass variance estimate per day.

    Formula per day: 0.5 * (log(high/low))^2
                     - (2*log(2) - 1) * (log(close/open))^2.
    Averaged over days. Can be negative for a single day; the average
    over a sample is the estimate.
    """
    o, h, l, c = _logs(open_, high, low, close)
    per_day = 0.5 * (h - l) ** 2 - (2.0 * LOG2 - 1.0) * (c - o) ** 2
    return float(np.mean(per_day))


def rs_var(open_, high, low, close):
    """Return the Rogers-Satchell variance estimate per day.

    Formula per day: log(high/close)*log(high/open)
                     + log(low/close)*log(low/open).
    Averaged over days. The form cancels drift, so the estimate stays
    centred when the price trends during the day.
    """
    o, h, l, c = _logs(open_, high, low, close)
    per_day = (h - c) * (h - o) + (l - c) * (l - o)
    return float(np.mean(per_day))


def yz_var(open_, high, low, close, prev_close=None):
    """Return the Yang-Zhang variance estimate per day.

    Combines three parts: overnight variance (open vs previous
    close), open-to-close variance, and the Rogers-Satchell variance,
    with weight k = 0.34 / (1.34 + (n+1)/(n-1)) on the open-close
    part. If prev_close is not given, the previous day's close in the
    sample is used and the first day has no overnight part.
    """
    o, h, l, c = _logs(open_, high, low, close)
    n = len(o)
    if prev_close is not None:
        pc = np.log(np.asarray(prev_close, dtype=float))
        overnight = o - pc
        rs_days = slice(None)
    else:
        overnight = o[1:] - c[:-1]
        rs_days = slice(1, None)
    var_overnight = float(np.mean(overnight ** 2)) if len(overnight) else 0.0
    var_oc = float(np.mean((c - o) ** 2))
    rs_per_day = (h - c) * (h - o) + (l - c) * (l - o)
    var_rs = float(np.mean(rs_per_day[rs_days])) if n > 1 else float(np.mean(rs_per_day))
    k = 0.34 / (1.34 + (n + 1) / max(n - 1, 1))
    return float(var_overnight + k * var_oc + (1.0 - k) * var_rs)


def all_variances(open_, high, low, close):
    """Return a dict with all five variance estimates per day (helper)."""
    c = np.asarray(close, dtype=float)
    prev = np.concatenate([[c[0]], c[:-1]])
    # For close-to-close on a standalone sample, use differenced closes
    # unless prev_close semantics are needed by the caller.
    return {
        "close_to_close": close_to_close_var(c),
        "parkinson": parkinson_var(open_, high, low, close),
        "garman_klass": gk_var(open_, high, low, close),
        "rogers_satchell": rs_var(open_, high, low, close),
        "yang_zhang": yz_var(open_, high, low, close),
    }
