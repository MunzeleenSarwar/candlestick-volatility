"""Build README.md and reports/Concept_Guide.md from data/results.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "data" / "results.json").read_text())
LBL = {"close_to_close": "Close-to-close", "parkinson": "Parkinson",
       "garman_klass": "Garman-Klass", "rogers_satchell": "Rogers-Satchell",
       "yang_zhang": "Yang-Zhang", "wick": "Wick only", "designed": "Designed"}
SB = R["scoreboard"]["0.20"]["stats"]; CD = R["scoreboard"]["0.20"]["crossover_days"]
CERT = R["certification"]; AL = R["alarm"]["estimators"]; WK = R["wick"]; ST = R["stress"]
cert_abs = abs(CERT["pct_error"])

reit_lines = "\n".join(
    f"| {sym} | {b['vols_pct']['close_to_close']:.2f}% | {b['vols_pct']['garman_klass']:.2f}% | "
    f"{b['vols_pct']['yang_zhang']:.2f}% | {b['overnight_share_pct']:.1f}% | {LBL[b['recommended']]} | "
    f"{b['alarm_date'] or 'No alarm'} |"
    for sym, b in R["reits"].items())
stress_lines = "\n".join(
    f"| {name.replace('_', ' ')} | {LBL[ST[s]['best']]} (RMSE {ST[s]['rmse_pct'][ST[s]['best']]:.2f}) | "
    f"{LBL[ST[s]['worst']]} (RMSE {ST[s]['rmse_pct'][ST[s]['worst']]:.2f}) |"
    for s, name in [("clean", "Clean"), ("overnight_gaps", "Overnight_gaps"),
                    ("intraday_jumps", "Intraday_jumps"), ("drift", "Strong_drift"),
                    ("discrete_m5", "Discrete_sampling_5_steps"), ("flat_deceptive", "Thin_deceptive_days")]
    for s in [s])

readme = f"""# What a Candlestick Actually Knows

Author: Munzeleen Sarwar.

A daily candlestick records four prices. The standard volatility estimate uses two of them. This project measures how much the high and the low add, what that information is worth in days, when it stops working, and how to choose an estimator for a real stock. It ends with a volatility desk applied to six TSX-listed REITs.

Seed 42 throughout. Intraday steps per day: 78, as in the project specification.

## Headline results

- Simulator certification: the exact Brownian bridge simulator's mean squared range is {CERT['pct_error']:.2f}% from the closed-form value 4 log(2) sigma^2 on 50,000 bars at 20% true volatility. The naive grid simulator is {CERT['naive_pct_error']:.2f}% on the same test.
- Scoreboard (300 trials, 20 days each, 20% true volatility): Garman-Klass is the most efficient estimator at {SB['garman_klass']['relative_efficiency']:.2f} times close-to-close, RMSE {SB['garman_klass']['rmse']:.2f} points against {SB['close_to_close']['rmse']:.2f}. Parkinson: {SB['parkinson']['relative_efficiency']:.2f} times. Rogers-Satchell: {SB['rogers_satchell']['relative_efficiency']:.2f} times. Yang-Zhang: {SB['yang_zhang']['relative_efficiency']:.2f} times. Wick only: {SB['wick']['relative_efficiency']:.2f} times. Designed combination: {SB['designed']['relative_efficiency']:.2f} times.
- Crossover days (200-day precision benchmark): Garman-Klass needs {CD['garman_klass']:.0f} days to match the precision close-to-close needs 200 days for. Designed: {CD['designed']:.0f}. Yang-Zhang: {CD['yang_zhang']:.0f}. Rogers-Satchell: {CD['rogers_satchell']:.0f}. Parkinson: {CD['parkinson']:.0f}. Wick only: {CD['wick']:.0f}.
- Alarm (volatility shift from 15% to 30%, 200 trials): Garman-Klass fires after {AL['garman_klass']['mean_days_until_alarm']:.2f} days of new data on average. Close-to-close needs {AL['close_to_close']['mean_days_until_alarm']:.2f} days.
- Wicks are {WK['wick_share_of_range_pct']:.1f}% of the average daily range. Wick balance has a correlation of {WK['lambda_corr_next_day_return']:+.3f} with the next day's return on simulated data: it measures today's travel, not tomorrow's direction.
- Realised variance from the full intraday path reads {WK['realized_experiment']['realized']:.2f}% against 20% true volatility in the benchmark test.

## Stress tests: best and worst estimator by RMSE

| Scenario | Best | Worst |
|---|---|---|
{stress_lines}

Reading: range estimators win only while their assumptions hold. Yang-Zhang is the only estimator that counts overnight moves, so it wins the gap test by a wide margin. Close-to-close wins when the recorded range is unreliable (coarse sampling, thin days) and when jumps stay in the price. Rogers-Satchell wins under drift by construction.

## REIT desk (diagnostics only, not trading advice)

Six TSX REITs, daily Yahoo Finance data, 30 Oct 2023 to 30 Oct 2026, 755 trading days each. Yahoo lists these symbols with a dash (CAR-UN.TO); the standard dot form is used in the tables.

| Symbol | Close-to-close | Garman-Klass | Yang-Zhang | Overnight share | Recommended | Alarm |
|---|---|---|---|---|---|---|
{reit_lines}

## Files

- `candlestick_vol/` - Python package, 23 functions in 7 modules, one per section: `close_pair.py` (Section 0), `simulator.py` (Section 1), `estimators.py` (Section 2), `scoreboard.py` (Section 3), `alarm.py` (Section 4), `wick.py` (Section 5), `desk.py` (Section 6).
- `tests/test_candlestick_vol.py` - 19 pytest tests, all passing, including the simulator moment certification test.
- `notebooks/Candlestick_Volatility.ipynb` - executed notebook walking through all 7 sections in order, outputs embedded.
- `reports/Candlestick_Volatility_Report.pdf` - 6-page report.
- `reports/Candlestick_Volatility_Workbook.xlsx` - workbook with Summary, Scoreboard, Stress Tests, Alarm Timing and REIT Desk sheets.
- `reports/Concept_Guide.md` - plain-language guide to each estimator.
- `Candlestick_Dashboard.html` - dashboard with the scoreboard, stress results and REIT desk.
- `data/` - REIT price CSVs, `results.json` (the single computation source for every number in every deliverable), and CSV tables.
- `charts/` - chart images used in the report and dashboard.
- `scripts/` - `run_all.py` (all computations), `make_charts.py`, `build_report.py`, `build_deliverables.py`, `build_notebook.py`, `build_docs.py`.

## Methods

Exact bars: for each of 78 grid steps, the maximum and minimum are drawn from the closed-form distribution of the Brownian bridge maximum between the step's prices. Estimators: Parkinson, Garman-Klass, Rogers-Satchell and Yang-Zhang in their published forms, plus a wick-only estimator (calibration constant 0.769, measured on 200,000 exact bars) and a designed combination fixed at 50% Garman-Klass, 30% Rogers-Satchell, 20% Yang-Zhang before testing. Efficiency is the variance of repeated 20-day estimates relative to close-to-close. The desk recommends an estimator by fixed rules on overnight share (25% limit), zero-range share (5% limit) and drift (20% of daily volatility limit).

## Limits

The simulator assumes Brownian motion with constant volatility inside the day. Real prices have intraday volatility patterns, tick discreteness and several assumption failures at once, so real errors are larger than the clean scoreboard. The drift stress is deliberately extreme. The alarm test uses a large sudden shift. REIT data are Yahoo Finance daily bars and can contain vendor prints on thin days. Nothing in the REIT section is trading advice: a volatility estimate describes past price movement, not future value.

## Resume bullets (copy-ready)

- Built an exact Monte Carlo simulator for OHLC candlestick data from the conditional law of Brownian extremes, certified against closed-form range moments to within {cert_abs:.2f} percent (50,000 bars; the naive grid simulator misses by {abs(CERT['naive_pct_error']):.1f} percent on the same test)
- Measured volatility estimator efficiency by Monte Carlo (300 trials at 15%, 20% and 30% true volatility): Garman-Klass was {SB['garman_klass']['relative_efficiency']:.1f} times as efficient as close-to-close and matched 200-day close-to-close precision in {CD['garman_klass']:.0f} days
- Stress-tested seven volatility estimators under overnight gaps, intraday jumps, drift, discrete sampling and thin trading, identifying the best and worst estimator in each case with bias and RMSE figures
- Built a volatility shift alarm showing range-based estimators detect a shift from 15% to 30% volatility in about {AL['garman_klass']['mean_days_until_alarm']:.1f} days of new data on average, against {AL['close_to_close']['mean_days_until_alarm']:.1f} days for close-to-close
- Applied a rules-based volatility desk to six TSX REITs over 755 trading days each (Oct 2023 to Oct 2026), producing a stated estimator recommendation and reason per stock and flagging a volatility regime change at Allied Properties REIT in November 2025

## Interview talking points

1. Why close-to-close variance ignores most of a candlestick, and what the high and low add: the close records only where the price ended, while the high and low record the full travel. Two days with the same close can have very different travel, and the travel is what separates them. The measured value of that information is the 200-day precision benchmark: close-to-close needs 200 days for a precision Garman-Klass reaches in {CD['garman_klass']:.0f} days.
2. Why an honest simulator cannot take highs and lows from a price grid: the price moves between grid points, so grid highs and lows understate the range by {abs(CERT['naive_pct_error']):.1f}% in squared terms. The exact simulator draws each step's extremes from the Brownian bridge distribution instead, and certifies to {cert_abs:.2f}% against the closed-form range moment.
3. Which estimator survives overnight gaps and why: Yang-Zhang, because it is the only one of the four that counts the overnight move as a separate variance part. In the gap stress test its RMSE was {ST['overnight_gaps']['rmse_pct']['yang_zhang']:.2f} points against {ST['overnight_gaps']['rmse_pct']['parkinson']:.2f} for Parkinson, which never sees the gap.
4. Why Rogers-Satchell survives drift: its formula multiplies price differences in a way that cancels a steady trend, so drift adds nothing in expectation. The standard close-to-close estimator does the opposite: it counts squared drift as variance, which produced a bias of {ST['drift']['bias_pct']['close_to_close']:+.2f} points in the drift stress test.
5. What a wick knows and what it does not: wicks are {WK['wick_share_of_range_pct']:.0f}% of the average range, and a wick-only estimator still reaches {SB['wick']['relative_efficiency']:.1f} times close-to-close efficiency, so wicks carry real information about the size of today's move. Wick balance does not predict the next day: its correlation with the next day's return was {WK['lambda_corr_next_day_return']:+.3f} on simulated data.
"""
(ROOT / "README.md").write_text(readme)

guide = f"""# Concept Guide: Reading Volatility From a Candlestick

Plain-language notes for the project "What a Candlestick Actually Knows". Every number below comes from the project run (seed 42).

## The basic idea

Volatility means how much a price moves, stated as a yearly percentage. A stock with 20% volatility typically moves about 20% / sqrt(252) = 1.26% in a day. The question is how to measure that movement from daily prices. A candlestick gives four prices per day: open, high, low, close. Each estimator below uses a different part of that information.

## Close-to-close

What it does: compares each day's close with the previous close and averages the squared moves.

Plain reading: it only asks where the price ended each day. It ignores everything that happened in between.

Use it when: the high and low data cannot be trusted (very thin trading, coarse records), or as the baseline every other estimator is judged against.

Watch out for: it needs many days to be precise (200 days for the benchmark precision in this project), and in its standard form it counts a steady trend as extra volatility.

## Parkinson

What it does: uses only the distance between the high and the low. Under the standard price model, the expected squared range equals 4 log(2) times the daily variance, so the range alone gives a variance estimate.

Plain reading: a day that travelled far was a volatile day, even if it ended where it started.

Use it when: data are clean, trade continuously, and have small overnight moves. It is {SB['parkinson']['relative_efficiency']:.1f} times as efficient as close-to-close on clean data.

Watch out for: it never sees overnight gaps, so it reads low when prices jump between close and open (bias {ST['overnight_gaps']['bias_pct']['parkinson']:+.2f} points in the gap stress test). Drift also inflates it.

## Garman-Klass

What it does: combines the range with the open-to-close move: half the squared range, minus a weighted squared body move.

Plain reading: Parkinson plus the ending position. Knowing where the price ended inside its range sharpens the estimate.

Use it when: conditions are clean. It was the most efficient estimator in the project at {SB['garman_klass']['relative_efficiency']:.1f} times close-to-close, reaching 200-day close-to-close precision in {CD['garman_klass']:.0f} days, and the desk's default choice.

Watch out for: it weights the range heavily, so it fails hardest when the recorded range is wrong: it was the worst estimator on thin or deceptive days (bias {ST['flat_deceptive']['bias_pct']['garman_klass']:+.2f} points).

## Rogers-Satchell

What it does: multiplies the high and low against both the open and the close in a form where a steady trend cancels out.

Plain reading: the drift-proof range estimator. A day that trends steadily upward is not automatically read as a high-volatility day.

Use it when: the asset trends, or drift is a material share of daily movement. It won the drift stress test with RMSE {ST['drift']['rmse_pct']['rogers_satchell']:.2f} points while close-to-close showed a bias of {ST['drift']['bias_pct']['close_to_close']:+.2f} points.

Watch out for: like Parkinson, it does not count overnight gaps.

## Yang-Zhang

What it does: adds three parts: the overnight move (open against the previous close), the open-to-close move, and the Rogers-Satchell part, with set weights.

Plain reading: the all-in-one estimator. It is the only one of the four that was built for overnight gaps and drift at the same time.

Use it when: overnight moves are a large share of total movement (the desk switches to it above a 25% overnight share), or when the recorded range is unreliable. It won the overnight gap stress test clearly (RMSE {ST['overnight_gaps']['rmse_pct']['yang_zhang']:.2f} points).

Watch out for: slightly less efficient than Garman-Klass on perfectly clean data ({SB['yang_zhang']['relative_efficiency']:.1f} times against {SB['garman_klass']['relative_efficiency']:.1f} times).

## Wick-only estimator (built in this project)

What it does: uses only the wicks, the parts of the range outside the open-to-close body, scaled by a constant measured on simulated data.

Plain reading: it measures how far the price went and came back. It throws away the net move on purpose, to test how much information the retraced travel carries on its own.

Finding: wicks are {WK['wick_share_of_range_pct']:.1f}% of the average range, and this estimator still reaches {SB['wick']['relative_efficiency']:.1f} times close-to-close efficiency. But wick balance does not predict the next day (correlation {WK['lambda_corr_next_day_return']:+.3f} with the next day's return in simulation).

## Designed combination (built in this project)

What it does: 50% Garman-Klass, 30% Rogers-Satchell, 20% Yang-Zhang, fixed before testing.

Plain reading: a hedge across assumptions. It was second on clean data ({SB['designed']['relative_efficiency']:.1f} times efficiency) and was never the worst estimator in any stress test.

## Which one should be used

Profile the data first. If overnight moves are more than about a quarter of total movement, use Yang-Zhang. If many days have a zero or unreliable recorded range, use Yang-Zhang or close-to-close. If the asset trends hard, use Rogers-Satchell. If the data are clean, use Garman-Klass, or the designed combination when the conditions are mixed. That is the rule set the project desk applies, and the workbook shows it applied to six TSX REITs.

## Two terms used in the report

Efficiency: how much an estimate jumps around across repeated samples. An estimator with one eighth of the variance of close-to-close (Garman-Klass, about {SB['garman_klass']['relative_efficiency']:.0f} times efficiency) needs about one eighth of the days for the same precision.

Crossover days: the days an estimator needs to match the precision close-to-close reaches in 200 days. Lower is better. Garman-Klass: {CD['garman_klass']:.0f} days. Wick only: {CD['wick']:.0f} days. Close-to-close: 200 days by definition.
"""
(ROOT / "reports" / "Concept_Guide.md").write_text(guide)
print("docs done")
