# Concept Guide: Reading Volatility From a Candlestick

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

Use it when: data are clean, trade continuously, and have small overnight moves. It is 5.3 times as efficient as close-to-close on clean data.

Watch out for: it never sees overnight gaps, so it reads low when prices jump between close and open (bias -4.53 points in the gap stress test). Drift also inflates it.

## Garman-Klass

What it does: combines the range with the open-to-close move: half the squared range, minus a weighted squared body move.

Plain reading: Parkinson plus the ending position. Knowing where the price ended inside its range sharpens the estimate.

Use it when: conditions are clean. It was the most efficient estimator in the project at 8.0 times close-to-close, reaching 200-day close-to-close precision in 25 days, and the desk's default choice.

Watch out for: it weights the range heavily, so it fails hardest when the recorded range is wrong: it was the worst estimator on thin or deceptive days (bias -3.10 points).

## Rogers-Satchell

What it does: multiplies the high and low against both the open and the close in a form where a steady trend cancels out.

Plain reading: the drift-proof range estimator. A day that trends steadily upward is not automatically read as a high-volatility day.

Use it when: the asset trends, or drift is a material share of daily movement. It won the drift stress test with RMSE 0.45 points while close-to-close showed a bias of +8.23 points.

Watch out for: like Parkinson, it does not count overnight gaps.

## Yang-Zhang

What it does: adds three parts: the overnight move (open against the previous close), the open-to-close move, and the Rogers-Satchell part, with set weights.

Plain reading: the all-in-one estimator. It is the only one of the four that was built for overnight gaps and drift at the same time.

Use it when: overnight moves are a large share of total movement (the desk switches to it above a 25% overnight share), or when the recorded range is unreliable. It won the overnight gap stress test clearly (RMSE 0.51 points).

Watch out for: slightly less efficient than Garman-Klass on perfectly clean data (7.1 times against 8.0 times).

## Wick-only estimator (built in this project)

What it does: uses only the wicks, the parts of the range outside the open-to-close body, scaled by a constant measured on simulated data.

Plain reading: it measures how far the price went and came back. It throws away the net move on purpose, to test how much information the retraced travel carries on its own.

Finding: wicks are 50.0% of the average range, and this estimator still reaches 3.2 times close-to-close efficiency. But wick balance does not predict the next day (correlation +0.011 with the next day's return in simulation).

## Designed combination (built in this project)

What it does: 50% Garman-Klass, 30% Rogers-Satchell, 20% Yang-Zhang, fixed before testing.

Plain reading: a hedge across assumptions. It was second on clean data (7.7 times efficiency) and was never the worst estimator in any stress test.

## Which one should be used

Profile the data first. If overnight moves are more than about a quarter of total movement, use Yang-Zhang. If many days have a zero or unreliable recorded range, use Yang-Zhang or close-to-close. If the asset trends hard, use Rogers-Satchell. If the data are clean, use Garman-Klass, or the designed combination when the conditions are mixed. That is the rule set the project desk applies, and the workbook shows it applied to six TSX REITs.

## Two terms used in the report

Efficiency: how much an estimate jumps around across repeated samples. An estimator with one eighth of the variance of close-to-close (Garman-Klass, about 8 times efficiency) needs about one eighth of the days for the same precision.

Crossover days: the days an estimator needs to match the precision close-to-close reaches in 200 days. Lower is better. Garman-Klass: 25 days. Wick only: 63 days. Close-to-close: 200 days by definition.
