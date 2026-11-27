"""Section 6 - Build the volatility desk.

The desk turns the earlier sections into a routine for a real asset:
measure the bar quantities, profile the asset, and recommend one
estimator with a stated reason that follows from the profile. The
recommendation is a measurement choice, not trading advice.
"""
import numpy as np
import pandas as pd

from .close_pair import day_range, deceptive_day_mask
from .estimators import all_variances


def bar_quantities(open_, high, low, close):
    """Return a DataFrame of per-day bar quantities in log terms.

    Columns: range, body (close minus open), abs_body, upper_wick,
    lower_wick, total_wick, overnight_gap (open minus previous
    close, first day is 0), and deceptive (zero range with a move).
    """
    o, h, l, c = [np.log(np.asarray(x, dtype=float)) for x in (open_, high, low, close)]
    prev_c = np.concatenate([[o[0]], c[:-1]])
    df = pd.DataFrame({
        "range": h - l,
        "body": c - o,
        "abs_body": np.abs(c - o),
        "upper_wick": h - np.maximum(o, c),
        "lower_wick": np.minimum(o, c) - l,
        "overnight_gap": o - prev_c,
    })
    df["total_wick"] = df["upper_wick"] + df["lower_wick"]
    df["deceptive"] = deceptive_day_mask(open_, high, low, close)
    return df


def asset_profile(symbol, open_, high, low, close):
    """Return a profile dict for one asset from its daily bars.

    Includes the number of days, annualised volatility (%) from each
    estimator, the overnight share of total variance, the share of
    zero-range days, the share of deceptive days, the average drift
    per day, and the wick share of the average range.
    """
    o = np.asarray(open_, dtype=float)
    c = np.asarray(close, dtype=float)
    variances = all_variances(open_, high, low, close)
    vols = {k: float(np.sqrt(max(v, 0.0) * 252.0) * 100.0) for k, v in variances.items()}
    bq = bar_quantities(open_, high, low, close)
    # Overnight share: overnight variance divided by overnight plus
    # open-to-close variance, using raw squared moves.
    oc_var = float(np.mean(bq["body"] ** 2))
    on_var = float(np.mean(bq["overnight_gap"].iloc[1:] ** 2)) if len(bq) > 1 else 0.0
    total = on_var + oc_var
    overnight_share = float(on_var / total) if total > 0 else 0.0
    zero_range_share = float(np.mean(bq["range"] <= 1e-12))
    avg_range = float(np.mean(bq["range"])) if len(bq) else 0.0
    wick_share = float(np.mean(bq["total_wick"]) / avg_range) if avg_range > 0 else 0.0
    return {
        "symbol": symbol,
        "n_days": int(len(o)),
        "vols_pct": vols,
        "overnight_share": overnight_share,
        "zero_range_share": zero_range_share,
        "deceptive_share": float(np.mean(bq["deceptive"])) if len(bq) else 0.0,
        "mean_daily_drift": float(np.mean(np.diff(np.log(c)))) if len(c) > 1 else 0.0,
        "wick_share_of_range": wick_share,
        "avg_range_pct": float(avg_range * 100.0),
    }


def recommend_estimator(profile):
    """Return (estimator_name, reason) for a profile from asset_profile.

    Rules, in order:
    1. If zero-range days are more than 5% of days, range data are
       unreliable, so use Yang-Zhang, which also uses overnight and
       open-close moves.
    2. If the overnight share of variance is above 25%, use
       Yang-Zhang, the only estimator here built for overnight gaps.
    3. If average daily drift is large relative to daily volatility
       (above 20%), use Rogers-Satchell, which is drift-proof by
       construction.
    4. Otherwise use Garman-Klass, the most efficient estimator on
       clean, continuous data.
    """
    if profile["zero_range_share"] > 0.05:
        return ("yang_zhang",
                "Zero-range days are {:.1f}% of the sample, above the 5% limit, "
                "so the range alone is not reliable. Yang-Zhang also uses overnight "
                "and open-to-close moves.".format(profile["zero_range_share"] * 100))
    if profile["overnight_share"] > 0.25:
        return ("yang_zhang",
                "Overnight moves are {:.1f}% of total variance, above the 25% limit. "
                "Yang-Zhang is the only estimator in this set built to include "
                "overnight moves.".format(profile["overnight_share"] * 100))
    daily_vol = profile["vols_pct"]["close_to_close"] / 100.0 / np.sqrt(252.0)
    if daily_vol > 0 and abs(profile["mean_daily_drift"]) / daily_vol > 0.20:
        return ("rogers_satchell",
                "Average daily drift is {:.1f}% of daily volatility, above the 20% "
                "limit. Rogers-Satchell stays correct under drift.".format(
                    abs(profile["mean_daily_drift"]) / daily_vol * 100))
    return ("garman_klass",
            "Overnight share, zero-range share, and drift are all within clean-data "
            "limits, so Garman-Klass is used: it was the most efficient estimator "
            "in the simulation scoreboard.")
