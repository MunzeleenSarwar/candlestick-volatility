"""Candlestick volatility toolkit.

Twenty-three public functions across seven modules, one per project
section. See README.md for the full map.
"""
from .close_pair import day_range, open_close_var, deceptive_day_mask
from .simulator import naive_bar, bridge_max, exact_bar
from .estimators import parkinson_var, gk_var, rs_var, yz_var
from .scoreboard import estimator_stats, crossover_days
from .alarm import detector_report, days_until_alarm, days_to_confirm
from .wick import wick_lambda, wick_var, exact_bar_with_jump, realized_estimates, design_estimator
from .desk import bar_quantities, asset_profile, recommend_estimator

__all__ = [
    "day_range", "open_close_var", "deceptive_day_mask",
    "naive_bar", "bridge_max", "exact_bar",
    "parkinson_var", "gk_var", "rs_var", "yz_var",
    "estimator_stats", "crossover_days",
    "detector_report", "days_until_alarm", "days_to_confirm",
    "wick_lambda", "wick_var", "exact_bar_with_jump",
    "realized_estimates", "design_estimator",
    "bar_quantities", "asset_profile", "recommend_estimator",
]
