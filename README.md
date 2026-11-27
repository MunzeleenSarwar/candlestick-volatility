# What a Candlestick Actually Knows

Author: Munzeleen Sarwar.

A daily candlestick records four prices. The standard volatility estimate uses two of them. This project measures how much the high and the low add, what that information is worth in days, when it stops working, and how to choose an estimator for a real stock. It ends with a volatility desk applied to six TSX-listed REITs.

Seed 42 throughout. Intraday steps per day: 78, as in the project specification.

## Headline results

- Simulator certification: the exact Brownian bridge simulator's mean squared range is -0.31% from the closed-form value 4 log(2) sigma^2 on 50,000 bars at 20% true volatility. The naive grid simulator is -14.76% on the same test.
- Scoreboard (300 trials, 20 days each, 20% true volatility): Garman-Klass is the most efficient estimator at 8.01 times close-to-close, RMSE 1.22 points against 3.45. Parkinson: 5.32 times. Rogers-Satchell: 6.33 times. Yang-Zhang: 7.07 times. Wick only: 3.16 times. Designed combination: 7.66 times.
- Crossover days (200-day precision benchmark): Garman-Klass needs 25 days to match the precision close-to-close needs 200 days for. Designed: 26. Yang-Zhang: 28. Rogers-Satchell: 32. Parkinson: 38. Wick only: 63.
- Alarm (volatility shift from 15% to 30%, 200 trials): Garman-Klass fires after 1.29 days of new data on average. Close-to-close needs 3.19 days.
- Wicks are 50.0% of the average daily range. Wick balance has a correlation of +0.011 with the next day's return on simulated data: it measures today's travel, not tomorrow's direction.
- Realised variance from the full intraday path reads 20.08% against 20% true volatility in the benchmark test.

## Stress tests: best and worst estimator by RMSE

| Scenario | Best | Worst |
|---|---|---|
| Clean | Yang-Zhang (RMSE 0.36) | Close-to-close (RMSE 0.88) |
| Overnight gaps | Yang-Zhang (RMSE 0.51) | Parkinson (RMSE 4.55) |
| Intraday jumps | Close-to-close (RMSE 1.20) | Wick only (RMSE 4.58) |
| Strong drift | Rogers-Satchell (RMSE 0.45) | Close-to-close (RMSE 8.27) |
| Discrete sampling 5 steps | Close-to-close (RMSE 0.71) | Wick only (RMSE 9.13) |
| Thin deceptive days | Close-to-close (RMSE 0.90) | Garman-Klass (RMSE 3.12) |

Reading: range estimators win only while their assumptions hold. Yang-Zhang is the only estimator that counts overnight moves, so it wins the gap test by a wide margin. Close-to-close wins when the recorded range is unreliable (coarse sampling, thin days) and when jumps stay in the price. Rogers-Satchell wins under drift by construction.

## REIT desk (diagnostics only, not trading advice)

Six TSX REITs, daily Yahoo Finance data, 30 Oct 2023 to 30 Oct 2026, 755 trading days each. Yahoo lists these symbols with a dash (CAR-UN.TO); the standard dot form is used in the tables.

| Symbol | Close-to-close | Garman-Klass | Yang-Zhang | Overnight share | Recommended | Alarm |
|---|---|---|---|---|---|---|
| CAR.UN.TO | 20.60% | 19.47% | 21.08% | 14.4% | Garman-Klass | No alarm |
| REI.UN.TO | 17.66% | 17.17% | 18.97% | 17.6% | Garman-Klass | No alarm |
| GRT.UN.TO | 21.12% | 21.48% | 24.88% | 25.0% | Yang-Zhang | 2025-04-07 |
| AP.UN.TO | 38.95% | 28.54% | 37.99% | 42.5% | Yang-Zhang | 2025-11-27 |
| CHP.UN.TO | 16.42% | 17.64% | 19.24% | 17.6% | Garman-Klass | No alarm |
| SRU.UN.TO | 14.97% | 14.56% | 16.64% | 22.3% | Garman-Klass | 2025-04-14 |

## Files

- `candlestick_vol/` - Python package, 23 functions in 7 modules, one per section: `close_pair.py` (Section 0), `simulator.py` (Section 1), `estimators.py` (Section 2), `scoreboard.py` (Section 3), `alarm.py` (Section 4), `wick.py` (Section 5), `desk.py` (Section 6).
- `tests/test_candlestick_vol.py` - 19 pytest tests, all passing, including the simulator moment certification test.
- `notebooks/Candlestick_Volatility.ipynb` - executed notebook walking through all 7 sections in order, outputs embedded.
- `reports/Candlestick_Volatility_Report.pdf` - 13-page report with 8 numbered and titled tables and 9 numbered and titled figures, each followed by an explanation.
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

- Built an exact Monte Carlo simulator for OHLC candlestick data from the conditional law of Brownian extremes, certified against closed-form range moments to within 0.31 percent (50,000 bars; the naive grid simulator misses by 14.8 percent on the same test)
- Measured volatility estimator efficiency by Monte Carlo (300 trials at 15%, 20% and 30% true volatility): Garman-Klass was 8.0 times as efficient as close-to-close and matched 200-day close-to-close precision in 25 days
- Stress-tested seven volatility estimators under overnight gaps, intraday jumps, drift, discrete sampling and thin trading, identifying the best and worst estimator in each case with bias and RMSE figures
- Built a volatility shift alarm showing range-based estimators detect a shift from 15% to 30% volatility in about 1.3 days of new data on average, against 3.2 days for close-to-close
- Applied a rules-based volatility desk to six TSX REITs over 755 trading days each (Oct 2023 to Oct 2026), producing a stated estimator recommendation and reason per stock and flagging a volatility regime change at Allied Properties REIT in November 2025

## Interview talking points

1. Why close-to-close variance ignores most of a candlestick, and what the high and low add: the close records only where the price ended, while the high and low record the full travel. Two days with the same close can have very different travel, and the travel is what separates them. The measured value of that information is the 200-day precision benchmark: close-to-close needs 200 days for a precision Garman-Klass reaches in 25 days.
2. Why an honest simulator cannot take highs and lows from a price grid: the price moves between grid points, so grid highs and lows understate the range by 14.8% in squared terms. The exact simulator draws each step's extremes from the Brownian bridge distribution instead, and certifies to 0.31% against the closed-form range moment.
3. Which estimator survives overnight gaps and why: Yang-Zhang, because it is the only one of the four that counts the overnight move as a separate variance part. In the gap stress test its RMSE was 0.51 points against 4.55 for Parkinson, which never sees the gap.
4. Why Rogers-Satchell survives drift: its formula multiplies price differences in a way that cancels a steady trend, so drift adds nothing in expectation. The standard close-to-close estimator does the opposite: it counts squared drift as variance, which produced a bias of +8.23 points in the drift stress test.
5. What a wick knows and what it does not: wicks are 50% of the average range, and a wick-only estimator still reaches 3.2 times close-to-close efficiency, so wicks carry real information about the size of today's move. Wick balance does not predict the next day: its correlation with the next day's return was +0.011 on simulated data.
