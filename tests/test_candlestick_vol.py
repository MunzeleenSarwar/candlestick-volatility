"""Unit tests for the candlestick volatility package. Seed 42."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from candlestick_vol.close_pair import day_range, open_close_var, deceptive_day_mask
from candlestick_vol.simulator import naive_bar, bridge_max, exact_bar
from candlestick_vol.estimators import (parkinson_var, gk_var, rs_var, yz_var,
                                        close_to_close_var)
from candlestick_vol.scoreboard import estimator_stats, crossover_days
from candlestick_vol.alarm import days_until_alarm, days_to_confirm, detector_report
from candlestick_vol.wick import wick_lambda, wick_var, exact_bar_with_jump, design_estimator
from candlestick_vol.desk import bar_quantities, asset_profile, recommend_estimator

SIGMA_D = 0.20 / np.sqrt(252)


def test_day_range_known():
    r = day_range(100.0, 110.0, 90.0, 105.0)
    assert float(r) == pytest.approx(np.log(110 / 90), rel=1e-12)


def test_open_close_var_known():
    v = open_close_var([100.0, 100.0], [110.0, 90.0])
    expected = (np.log(1.1) ** 2 + np.log(0.9) ** 2) / 2
    assert v == pytest.approx(expected, rel=1e-9)


def test_deceptive_day_mask():
    m = deceptive_day_mask([100.0, 100.0], [100.0, 105.0], [100.0, 95.0], [102.0, 100.0])
    assert list(m) == [True, False]


def test_parkinson_known_bar():
    # One day, range log(110/90): variance = range^2 / (4 log 2)
    v = parkinson_var(100.0, 110.0, 90.0, 100.0)
    assert v == pytest.approx(np.log(110 / 90) ** 2 / (4 * np.log(2)), rel=1e-12)


def test_gk_known_bar():
    v = gk_var(100.0, 110.0, 90.0, 100.0)
    expected = 0.5 * np.log(110 / 90) ** 2  # close = open, second term is zero
    assert v == pytest.approx(expected, rel=1e-12)


def test_rs_zero_when_close_at_high_open_at_low():
    # h=c and l=o gives log(h/c)=0 and log(l/o)=0, so RS day value is 0
    v = rs_var(90.0, 110.0, 90.0, 110.0)
    assert v == pytest.approx(0.0, abs=1e-15)


def test_close_to_close_var_known():
    v = close_to_close_var([100.0, 110.0, 121.0])
    assert v == pytest.approx(np.log(1.1) ** 2, rel=1e-9)


def test_yz_reduces_without_gaps():
    rng = np.random.default_rng(42)
    o, h, l, c = exact_bar(rng, SIGMA_D, n=500)
    O, H, L, C = [], [], [], []
    level = 0.0
    for i in range(500):
        O.append(level); H.append(level + h[i]); L.append(level + l[i]); C.append(level + c[i])
        level = C[-1]
    v = yz_var(np.exp(O), np.exp(H), np.exp(L), np.exp(C))
    assert np.sqrt(v * 252) == pytest.approx(0.20, rel=0.15)


def test_bridge_max_at_least_endpoints():
    rng = np.random.default_rng(42)
    m = bridge_max(0.0, 0.01, 0.005, rng)
    assert float(m) >= 0.01


def test_bridge_max_moment():
    # For a Brownian bridge from 0 to 0, the known mean of the maximum
    # is sigma * sqrt(pi / 8) = 0.6267 * sigma. With sigma = 0.01 the
    # mean draw should sit near 0.00627.
    rng = np.random.default_rng(42)
    draws = bridge_max(np.zeros(20000), np.zeros(20000), 0.01, rng)
    assert 0.0055 < float(np.mean(draws)) < 0.0070


def test_exact_bar_valid_ordering():
    rng = np.random.default_rng(42)
    o, h, l, c = exact_bar(rng, SIGMA_D, n=200)
    assert np.all(h >= np.maximum(o, c) - 1e-12)
    assert np.all(l <= np.minimum(o, c) + 1e-12)
    assert np.all(h >= l)


def test_simulator_range_moment_certification():
    rng = np.random.default_rng(42)
    o, h, l, c = exact_bar(rng, SIGMA_D, m=78, n=20000)
    mean_sq = float(np.mean((h - l) ** 2))
    theory = 4 * np.log(2) * SIGMA_D ** 2
    assert abs(mean_sq / theory - 1.0) < 0.02  # within 2 percent in the test


def test_naive_bar_valid():
    rng = np.random.default_rng(42)
    o, h, l, c = naive_bar(rng, SIGMA_D)
    assert h >= max(o, c) and l <= min(o, c)


def test_estimator_stats_and_crossover():
    rng = np.random.default_rng(42)
    samples = {"close_to_close": rng.normal(20, 3, 500), "parkinson": rng.normal(20, 1, 500)}
    df = estimator_stats(samples, 20.0)
    assert df.loc["parkinson", "relative_efficiency"] > 4
    assert crossover_days(5.0) == pytest.approx(40.0)
    assert crossover_days(8.0) == pytest.approx(25.0)


def test_alarm_functions():
    s = np.array([0.15, 0.15, 0.16, 0.22, 0.25, 0.26, 0.27])
    assert days_until_alarm(s, shift_index=2, threshold=0.20) == 1
    assert days_to_confirm(s, alarm_index=3, threshold=0.20) == 2
    rep = detector_report({"a": s}, 2, 0.20)
    assert rep["a"]["days_until_alarm"] == 1
    assert days_until_alarm(s, 2, 0.99) is None


def test_wick_lambda_bounds():
    rng = np.random.default_rng(42)
    o, h, l, c = exact_bar(rng, SIGMA_D, n=300)
    lam = wick_lambda(np.exp(o), np.exp(h), np.exp(l), np.exp(c))
    assert np.all(lam >= -1.0001) and np.all(lam <= 1.0001)


def test_wick_var_and_design_positive():
    rng = np.random.default_rng(42)
    o, h, l, c = exact_bar(rng, SIGMA_D, n=1000)
    O, H, L, C = np.exp(o), np.exp(h), np.exp(l), np.exp(c)
    assert wick_var(O, H, L, C) > 0
    assert design_estimator(O, H, L, C) > 0


def test_exact_bar_with_jump_shapes():
    rng = np.random.default_rng(42)
    o, h, l, c = exact_bar_with_jump(rng, SIGMA_D, jump_sigma=0.02, jump_prob=0.5, n=50)
    assert len(o) == 50 and np.all(h >= l)


def test_desk_profile_and_recommendation():
    rng = np.random.default_rng(42)
    o, h, l, c = exact_bar(rng, SIGMA_D, n=300)
    O, H, L, C = [], [], [], []
    level = 0.0
    for i in range(300):
        O.append(level); H.append(level + h[i]); L.append(level + l[i]); C.append(level + c[i])
        level = C[-1]
    prof = asset_profile("TEST", np.exp(O), np.exp(H), np.exp(L), np.exp(C))
    assert prof["n_days"] == 300
    name, reason = recommend_estimator(prof)
    assert name in ("garman_klass", "yang_zhang", "rogers_satchell")
    assert len(reason) > 20
    bq = bar_quantities(np.exp(O), np.exp(H), np.exp(L), np.exp(C))
    assert len(bq) == 300 and "total_wick" in bq.columns
