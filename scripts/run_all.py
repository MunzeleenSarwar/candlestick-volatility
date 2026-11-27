"""Single computation source for the whole project.

Seed 42 throughout. Writes data/results.json and CSV tables.
Every other deliverable (report, workbook, dashboard, notebook,
README) reads numbers from these outputs so they cannot drift apart.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from candlestick_vol.simulator import exact_bar, naive_bar
from candlestick_vol.estimators import (parkinson_var, gk_var, rs_var, yz_var,
                                        close_to_close_var)
from candlestick_vol.wick import wick_var, wick_lambda, design_estimator, exact_bar_with_jump
from candlestick_vol.scoreboard import estimator_stats, crossover_days
from candlestick_vol.alarm import detector_report
from candlestick_vol.desk import asset_profile, recommend_estimator, bar_quantities

SEED = 42
M = 78
SQRT252 = np.sqrt(252.0)
LOG2 = np.log(2.0)
EST_NAMES = ["close_to_close", "parkinson", "garman_klass", "rogers_satchell",
             "yang_zhang", "wick", "designed"]


def chain(rel_bars_list):
    """Chain relative log bars (open=0) into a continuous price series."""
    O, H, L, C = [], [], [], []
    level = 0.0
    for o, h, l, c in rel_bars_list:
        O.append(level + o); H.append(level + h); L.append(level + l); C.append(level + c)
        level = level + c
    return tuple(np.exp(np.array(x)) for x in (O, H, L, C))


def series_from_exact(rng, n_days, sigma_d, drift_d=0.0):
    o, h, l, c = exact_bar(rng, sigma_d, m=M, drift=drift_d, n=n_days)
    # Chain day by day: each day's relative bar starts at previous close.
    O = np.zeros(n_days); H = np.zeros(n_days); L = np.zeros(n_days); C = np.zeros(n_days)
    level = 0.0
    for i in range(n_days):
        O[i] = level; H[i] = level + h[i]; L[i] = level + l[i]; C[i] = level + c[i]
        level = C[i]
    return tuple(np.exp(x) for x in (O, H, L, C))


def series_overnight(rng, n_days, sigma_d, gap_sigma):
    o, h, l, c = exact_bar(rng, sigma_d, m=M, n=n_days)
    O = np.zeros(n_days); H = np.zeros(n_days); L = np.zeros(n_days); C = np.zeros(n_days)
    level = 0.0
    for i in range(n_days):
        gap = rng.normal(0.0, gap_sigma)
        start = level + gap
        O[i] = start; H[i] = start + h[i]; L[i] = start + l[i]; C[i] = start + c[i]
        level = C[i]
    return tuple(np.exp(x) for x in (O, H, L, C))


def series_jump(rng, n_days, sigma_d):
    o, h, l, c = exact_bar_with_jump(rng, sigma_d, m=M, jump_sigma=1.5 * sigma_d,
                                     jump_prob=0.30, overnight_sigma=0.0, n=n_days)
    O = np.zeros(n_days); H = np.zeros(n_days); L = np.zeros(n_days); C = np.zeros(n_days)
    level = 0.0
    for i in range(n_days):
        O[i] = level; H[i] = level + h[i]; L[i] = level + l[i]; C[i] = level + c[i]
        level = C[i]
    return tuple(np.exp(x) for x in (O, H, L, C))


def series_naive(rng, n_days, sigma_d, m_small=5):
    O = np.zeros(n_days); H = np.zeros(n_days); L = np.zeros(n_days); C = np.zeros(n_days)
    level = 0.0
    for i in range(n_days):
        o, h, l, c = naive_bar(rng, sigma_d, m=m_small)
        O[i] = level; H[i] = level + h; L[i] = level + l; C[i] = level + c
        level = C[i]
    return tuple(np.exp(x) for x in (O, H, L, C))


def series_flat(rng, n_days, sigma_d, flat_share=0.20):
    """Thin-trading days: on a share of days the recorded bar has
    high = low = close and open = previous close, as data vendors
    print for days with very little trading. The day's full move sits
    in the open-to-close jump, the recorded range is zero, and the
    deceptive_day_mask flags exactly these days. The latent daily
    variance on those days is still sigma_d^2 (the jump draw)."""
    o, h, l, c = exact_bar(rng, sigma_d, m=M, n=n_days)
    mask = rng.uniform(size=n_days) < flat_share
    jump = rng.normal(0.0, sigma_d, size=n_days)
    h = np.where(mask, jump, h)
    l = np.where(mask, jump, l)
    c = np.where(mask, jump, c)
    O = np.zeros(n_days); H = np.zeros(n_days); L = np.zeros(n_days); C = np.zeros(n_days)
    level = 0.0
    for i in range(n_days):
        O[i] = level; H[i] = level + h[i]; L[i] = level + l[i]; C[i] = level + c[i]
        level = C[i]
    return tuple(np.exp(x) for x in (O, H, L, C))


def estimate_vols(O, H, L, C):
    """Annualised vol (decimal) for every estimator on one sample."""
    out = {}
    out["close_to_close"] = np.sqrt(max(close_to_close_var(C), 0) * 252)
    out["parkinson"] = np.sqrt(max(parkinson_var(O, H, L, C), 0) * 252)
    out["garman_klass"] = np.sqrt(max(gk_var(O, H, L, C), 0) * 252)
    out["rogers_satchell"] = np.sqrt(max(rs_var(O, H, L, C), 0) * 252)
    out["yang_zhang"] = np.sqrt(max(yz_var(O, H, L, C), 0) * 252)
    out["wick"] = np.sqrt(max(wick_var(O, H, L, C), 0) * 252)
    out["designed"] = np.sqrt(max(design_estimator(O, H, L, C), 0) * 252)
    return out


# ---------------------------------------------------------------- certify
def certify():
    rng = np.random.default_rng(SEED)
    sigma_a = 0.20
    sigma_d = sigma_a / SQRT252
    o, h, l, c = exact_bar(rng, sigma_d, m=M, n=50000)
    sq_range = (h - l) ** 2
    theory = 4 * LOG2 * sigma_d ** 2
    err = float(np.mean(sq_range) / theory - 1.0)
    # Naive bar comparison on the same settings
    rng2 = np.random.default_rng(SEED)
    naive_ranges = []
    for _ in range(20000):
        _, hh, ll, _ = naive_bar(rng2, sigma_d, m=M)
        naive_ranges.append(hh - ll)
    naive_err = float(np.mean(np.array(naive_ranges) ** 2) / theory - 1.0)
    return {
        "n_bars": 50000, "true_vol_pct": 20.0,
        "mean_sq_range": float(np.mean(sq_range)), "theory_sq_range": float(theory),
        "pct_error": float(err * 100), "naive_pct_error": float(naive_err * 100),
        "mean_range": float(np.mean(h - l)),
    }


# ---------------------------------------------------------------- scoreboard
def scoreboard():
    results = {}
    for sigma_a in (0.15, 0.20, 0.30):
        sigma_d = sigma_a / SQRT252
        rng = np.random.default_rng(SEED)
        trials = {k: [] for k in EST_NAMES}
        R, N = 300, 20
        for _ in range(R):
            O, H, L, C = series_from_exact(rng, N, sigma_d)
            est = estimate_vols(O, H, L, C)
            for k in EST_NAMES:
                trials[k].append(est[k] * 100.0)
        stats = estimator_stats(trials, sigma_a * 100.0)
        results[f"{sigma_a:.2f}"] = {
            "stats": {idx: {col: float(stats.loc[idx, col]) for col in
                            ["bias", "std", "variance", "rmse", "mean_estimate",
                             "relative_efficiency"]}
                      for idx in stats.index},
            "crossover_days": {k: float(crossover_days(v)) for k, v in
                               zip(stats.index, stats["relative_efficiency"])},
        }
    return results


# ---------------------------------------------------------------- stress
SCENARIOS = {}


def stress():
    sigma_a = 0.20
    sigma_d = sigma_a / SQRT252
    gap_sigma = 0.7 * sigma_d
    defs = {
        "clean": (lambda rng, n: series_from_exact(rng, n, sigma_d), sigma_a),
        "overnight_gaps": (lambda rng, n: series_overnight(rng, n, sigma_d, gap_sigma),
                           float(np.sqrt(sigma_d ** 2 + gap_sigma ** 2) * SQRT252)),
        "intraday_jumps": (lambda rng, n: series_jump(rng, n, sigma_d),
                           float(np.sqrt(sigma_d ** 2 + 0.30 * (1.5 * sigma_d) ** 2) * SQRT252)),
        "drift": (lambda rng, n: series_from_exact(rng, n, sigma_d, drift_d=sigma_d), sigma_a),
        "discrete_m5": (lambda rng, n: series_naive(rng, n, sigma_d, 5), sigma_a),
        "flat_deceptive": (lambda rng, n: series_flat(rng, n, sigma_d), sigma_a),
    }
    out = {}
    for name, (gen, truth) in defs.items():
        rng = np.random.default_rng(SEED)
        trials = {k: [] for k in EST_NAMES}
        for _ in range(30):
            O, H, L, C = gen(rng, 250)
            est = estimate_vols(O, H, L, C)
            for k in EST_NAMES:
                trials[k].append(est[k] * 100.0)
        stats = estimator_stats(trials, truth * 100.0)
        out[name] = {
            "true_vol_pct": float(truth * 100.0),
            "bias_pct": {idx: float(stats.loc[idx, "bias"]) for idx in stats.index},
            "rmse_pct": {idx: float(stats.loc[idx, "rmse"]) for idx in stats.index},
            "mean_pct": {idx: float(stats.loc[idx, "mean_estimate"]) for idx in stats.index},
        }
        # winners / losers by RMSE
        rmse = stats["rmse"]
        out[name]["best"] = str(rmse.idxmin())
        out[name]["worst"] = str(rmse.idxmax())
    return out


# ---------------------------------------------------------------- alarm
def per_day_vars(O, H, L, C):
    """Per-day variance contributions for each estimator (arrays)."""
    o, h, l, c = [np.log(x) for x in (O, H, L, C)]
    prev_c = np.concatenate([[o[0]], c[:-1]])
    n = len(o)
    k = 0.34 / (1.34 + (10 + 1) / 9)  # Yang-Zhang weight for a 10-day window scale
    rs_day = (h - c) * (h - o) + (l - c) * (l - o)
    yz_day = (o - prev_c) ** 2 + k * (c - o) ** 2 + (1 - k) * rs_day
    gk_day = 0.5 * (h - l) ** 2 - (2 * LOG2 - 1) * (c - o) ** 2
    designed_day = 0.5 * gk_day + 0.3 * rs_day + 0.2 * yz_day
    return {
        "close_to_close": (c - prev_c) ** 2,
        "parkinson": (h - l) ** 2 / (4 * LOG2),
        "garman_klass": gk_day,
        "rogers_satchell": rs_day,
        "yang_zhang": yz_day,
        "wick": np.maximum((h - l) - np.abs(c - o), 0.0) ** 2 / 0.769,
        "designed": designed_day,
    }


def alarm_experiment():
    rng = np.random.default_rng(SEED)
    old_a, new_a = 0.15, 0.30
    threshold = float(np.sqrt(old_a * new_a) * 100.0)  # geometric midpoint, pct
    shift = 40
    R = 200
    per_est = {k: {"alarm": [], "confirm": []} for k in EST_NAMES}
    for _ in range(R):
        O1, H1, L1, C1 = series_from_exact(rng, shift, old_a / SQRT252)
        # Continue the level from the last close of part 1
        o2, h2, l2, c2 = exact_bar(rng, new_a / SQRT252, m=M, n=80)
        level = np.log(C1[-1])
        O2 = level + o2; H2 = level + h2; L2 = level + l2; C2 = level + c2
        # Chain part 2 internally
        O2c = np.zeros(80); H2c = np.zeros(80); L2c = np.zeros(80); C2c = np.zeros(80)
        lv = level
        for i in range(80):
            O2c[i] = lv; H2c[i] = lv + h2[i]; L2c[i] = lv + l2[i]; C2c[i] = lv + c2[i]
            lv = C2c[i]
        O = np.concatenate([np.log(O1), O2c]); H = np.concatenate([np.log(H1), H2c])
        L = np.concatenate([np.log(L1), L2c]); C = np.concatenate([np.log(C1), C2c])
        pdv = per_day_vars(np.exp(O), np.exp(H), np.exp(L), np.exp(C))
        series = {}
        for k, arr in pdv.items():
            post = arr[shift:]
            cum = np.cumsum(np.clip(post, -1e9, None)) / np.arange(1, len(post) + 1)
            # Variance estimates can be negative early for GK/RS; clip at 0 for vol
            vol = np.sqrt(np.clip(cum, 0, None) * 252) * 100.0
            full = np.concatenate([np.full(shift, np.nan), vol])
            series[k] = full
        rep = detector_report(series, shift, threshold)
        for k in EST_NAMES:
            a = rep[k]["days_until_alarm"]
            if a is not None:
                per_est[k]["alarm"].append(a + 1)  # days of new-regime data used
                if rep[k]["days_to_confirm"] is not None:
                    per_est[k]["confirm"].append(rep[k]["days_to_confirm"])
    out = {"threshold_pct": threshold, "old_vol_pct": 15.0, "new_vol_pct": 30.0,
           "shift_day": shift, "trials": R, "estimators": {}}
    for k in EST_NAMES:
        alarms = per_est[k]["alarm"]
        confs = per_est[k]["confirm"]
        out["estimators"][k] = {
            "detection_rate_pct": float(100 * len(alarms) / R),
            "median_days_until_alarm": float(np.median(alarms)) if alarms else None,
            "mean_days_until_alarm": float(np.mean(alarms)) if alarms else None,
            "median_days_to_confirm_extra": float(np.median(confs)) if confs else None,
        }
    return out


# ---------------------------------------------------------------- wick
def wick_experiment():
    rng = np.random.default_rng(SEED)
    sigma_d = 0.20 / SQRT252
    o, h, l, c = exact_bar(rng, sigma_d, m=M, n=50000)
    O, H, L, C = np.exp(o), np.exp(h), np.exp(l), np.exp(c)
    lam = wick_lambda(O, H, L, C)
    bq_range = h - l
    total_wick = bq_range - np.abs(c - o)
    out = {
        "wick_share_of_range_pct": float(100 * np.mean(total_wick) / np.mean(bq_range)),
        "lambda_mean": float(np.mean(lam)), "lambda_std": float(np.std(lam)),
        "lambda_corr_next_day_return": None,
        "wick_var_vol_pct": float(np.sqrt(max(wick_var(O, H, L, C), 0) * 252) * 100),
    }
    # lambda vs next-day body on a chained series
    rng2 = np.random.default_rng(SEED)
    O2, H2, L2, C2 = series_from_exact(rng2, 5000, sigma_d)
    lam2 = wick_lambda(O2, H2, L2, C2)
    nxt = np.diff(np.log(C2))
    out["lambda_corr_next_day_return"] = float(np.corrcoef(lam2[:-1], nxt)[0, 1])
    body = np.log(C2) - np.log(O2)
    out["lambda_corr_same_day_body"] = float(np.corrcoef(lam2, body)[0, 1])
    # Wick share under jumps vs clean
    rng3 = np.random.default_rng(SEED)
    Oj, Hj, Lj, Cj = series_jump(rng3, 5000, sigma_d)
    bqj = bar_quantities(Oj, Hj, Lj, Cj)
    out["wick_share_jump_pct"] = float(100 * bqj["total_wick"].mean() / bqj["range"].mean())
    # Realised vs bar estimates on grid paths with known intraday steps
    rng4 = np.random.default_rng(SEED)
    rets = rng4.normal(0, sigma_d / np.sqrt(M), size=(2000, M))
    paths = np.concatenate([np.zeros((2000, 1)), np.cumsum(rets, axis=1)], axis=1)
    # Chain days into one continuous price level so close-to-close and
    # overnight parts use the correct previous close.
    offsets = np.concatenate([[0.0], np.cumsum(paths[:-1, -1])])
    paths = paths + offsets[:, None]
    Og = np.exp(paths[:, 0]); Hg = np.exp(paths.max(axis=1)); Lg = np.exp(paths.min(axis=1)); Cg = np.exp(paths[:, -1])
    from candlestick_vol.wick import realized_estimates
    rest = realized_estimates(Og, Hg, Lg, Cg, intraday_returns=rets)
    out["realized_experiment"] = {k: float(v) for k, v in rest.items()}
    out["realized_experiment_true_vol_pct"] = 20.0
    return out


# ---------------------------------------------------------------- REITs
REITS = {  # label used in reports: Yahoo symbol actually fetched
    "CAR.UN.TO": "CAR-UN.TO", "REI.UN.TO": "REI-UN.TO", "GRT.UN.TO": "GRT-UN.TO",
    "AP.UN.TO": "AP-UN.TO", "CHP.UN.TO": "CHP-UN.TO", "SRU.UN.TO": "SRU-UN.TO",
}
REIT_NAMES = {
    "CAR.UN.TO": "Canadian Apartment Properties REIT",
    "REI.UN.TO": "RioCan REIT",
    "GRT.UN.TO": "Granite REIT",
    "AP.UN.TO": "Allied Properties REIT",
    "CHP.UN.TO": "Choice Properties REIT",
    "SRU.UN.TO": "SmartCentres REIT",
}


def reit_desk():
    import yfinance as yf
    out = {}
    for label, ysym in REITS.items():
        hist = yf.Ticker(ysym).history(period="3y", auto_adjust=False)
        hist = hist.dropna(subset=["Open", "High", "Low", "Close"])
        df = hist[["Open", "High", "Low", "Close", "Volume"]].copy()
        df.index = pd.to_datetime(df.index).tz_localize(None)
        df.to_csv(ROOT / "data" / f"{label.replace('.', '_')}.csv")
        O = df["Open"].to_numpy(); H = df["High"].to_numpy()
        L = df["Low"].to_numpy(); C = df["Close"].to_numpy()
        prof = asset_profile(label, O, H, L, C)
        rec_name, rec_reason = recommend_estimator(prof)
        # Alarm on real data: rolling 60-day Yang-Zhang vol, baseline is
        # the median of the first 250 rolling values; alarm is the first
        # later date at 1.5x baseline or more.
        pdv = per_day_vars(O, H, L, C)["yang_zhang"]
        roll = pd.Series(pdv).rolling(60).mean()
        roll_vol = np.sqrt(roll.clip(lower=0) * 252) * 100
        base = float(np.nanmedian(roll_vol.iloc[60:310])) if len(roll_vol) > 310 else float(np.nanmedian(roll_vol.dropna()))
        alarm_date, alarm_vol = None, None
        thr = 1.5 * base
        for i in range(310, len(roll_vol)):
            if np.isfinite(roll_vol.iloc[i]) and roll_vol.iloc[i] >= thr:
                alarm_date = str(df.index[i].date()); alarm_vol = float(roll_vol.iloc[i]); break
        half = len(C) // 2
        from candlestick_vol.estimators import yz_var as _yz
        v_first = float(np.sqrt(max(_yz(O[:half], H[:half], L[:half], C[:half]), 0) * 252) * 100)
        v_second = float(np.sqrt(max(_yz(O[half:], H[half:], L[half:], C[half:]), 0) * 252) * 100)
        out[label] = {
            "name": REIT_NAMES[label], "yahoo_symbol": ysym,
            "start": str(df.index[0].date()), "end": str(df.index[-1].date()),
            "n_days": prof["n_days"],
            "vols_pct": {k: float(v) for k, v in prof["vols_pct"].items()},
            "overnight_share_pct": float(prof["overnight_share"] * 100),
            "zero_range_share_pct": float(prof["zero_range_share"] * 100),
            "deceptive_share_pct": float(prof["deceptive_share"] * 100),
            "wick_share_of_range_pct": float(prof["wick_share_of_range"] * 100),
            "avg_range_pct": float(prof["avg_range_pct"]),
            "recommended": rec_name, "recommend_reason": rec_reason,
            "alarm_baseline_yz_vol_pct": base, "alarm_threshold_pct": float(thr),
            "alarm_date": alarm_date, "alarm_vol_pct": alarm_vol,
            "yz_first_half_pct": v_first, "yz_second_half_pct": v_second,
            "last_close": float(C[-1]),
        }
    return out


def main():
    results = {"seed": SEED, "m_steps": M}
    print("certify..."); results["certification"] = certify(); print(results["certification"])
    print("scoreboard..."); results["scoreboard"] = scoreboard()
    print("stress..."); results["stress"] = stress()
    print("alarm..."); results["alarm"] = alarm_experiment(); print(results["alarm"])
    print("wick..."); results["wick"] = wick_experiment(); print(results["wick"])
    print("reits..."); results["reits"] = reit_desk()
    (ROOT / "data" / "results.json").write_text(json.dumps(results, indent=2))
    # CSV tables
    rows = []
    for vol, blk in results["scoreboard"].items():
        for est, s in blk["stats"].items():
            rows.append({"true_vol_pct": float(vol) * 100, "estimator": est, **s,
                         "crossover_days": blk["crossover_days"][est]})
    pd.DataFrame(rows).to_csv(ROOT / "data" / "scoreboard.csv", index=False)
    rows = []
    for scen, blk in results["stress"].items():
        for est in EST_NAMES:
            rows.append({"scenario": scen, "true_vol_pct": blk["true_vol_pct"],
                         "estimator": est, "bias_pct_points": blk["bias_pct"][est],
                         "rmse_pct_points": blk["rmse_pct"][est],
                         "mean_vol_pct": blk["mean_pct"][est],
                         "best": blk["best"], "worst": blk["worst"]})
    pd.DataFrame(rows).to_csv(ROOT / "data" / "stress_tests.csv", index=False)
    rows = [{"estimator": k, **v} for k, v in results["alarm"]["estimators"].items()]
    pd.DataFrame(rows).to_csv(ROOT / "data" / "alarm_timing.csv", index=False)
    rows = []
    for sym, blk in results["reits"].items():
        rows.append({"symbol": sym, "name": blk["name"], "n_days": blk["n_days"],
                     "start": blk["start"], "end": blk["end"],
                     **{f"vol_{k}_pct": v for k, v in blk["vols_pct"].items()},
                     "overnight_share_pct": blk["overnight_share_pct"],
                     "zero_range_share_pct": blk["zero_range_share_pct"],
                     "recommended": blk["recommended"],
                     "alarm_date": blk["alarm_date"]})
    pd.DataFrame(rows).to_csv(ROOT / "data" / "reit_desk.csv", index=False)
    print("DONE")


if __name__ == "__main__":
    main()
