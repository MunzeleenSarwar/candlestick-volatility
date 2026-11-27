"""Section 4 - Efficiency is time.

A more efficient estimator does not just give a tighter number. It
also detects a volatility change sooner, because fewer new days are
needed before the estimate moves clear of the old level. This module
measures detection time on a rolling volatility series.
"""
import numpy as np


def days_until_alarm(vol_series, shift_index, threshold, start=None):
    """Return days from a volatility shift until the series crosses a threshold.

    vol_series is a 1D array of rolling volatility estimates aligned
    with days. The alarm day is the first index at or after
    shift_index (or start, if given) where the series is at or above
    threshold. Returns the count of days after the shift, or None if
    the threshold is never crossed.
    """
    s = np.asarray(vol_series, dtype=float)
    lo = int(start if start is not None else shift_index)
    for i in range(lo, len(s)):
        if np.isfinite(s[i]) and s[i] >= threshold:
            return int(i - shift_index)
    return None


def days_to_confirm(vol_series, alarm_index, threshold, confirm_days=3):
    """Return extra days until an alarm is confirmed.

    Confirmation means the series stays at or above threshold for
    confirm_days consecutive days starting at or after alarm_index.
    Returns the number of days after alarm_index when confirmation
    completes, or None if it never completes.
    """
    s = np.asarray(vol_series, dtype=float)
    run = 0
    for i in range(int(alarm_index), len(s)):
        if np.isfinite(s[i]) and s[i] >= threshold:
            run += 1
            if run >= confirm_days:
                return int(i - alarm_index)
        else:
            run = 0
    return None


def detector_report(vol_series_by_estimator, shift_index, threshold):
    """Report alarm and confirmation timing for several estimators.

    vol_series_by_estimator maps estimator name to a rolling
    volatility array on the same day index. Returns a dict mapping
    name to a dict with days_until_alarm and days_to_confirm
    (both can be None when the threshold is never crossed).
    """
    out = {}
    for name, series in vol_series_by_estimator.items():
        d = days_until_alarm(series, shift_index, threshold)
        if d is None:
            out[name] = {"days_until_alarm": None, "days_to_confirm": None}
        else:
            alarm_idx = int(shift_index + d)
            out[name] = {
                "days_until_alarm": d,
                "days_to_confirm": days_to_confirm(series, alarm_idx, threshold),
            }
    return out
