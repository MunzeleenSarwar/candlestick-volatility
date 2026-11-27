"""Charts for the report and dashboard. Colours are allowed in charts."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "data" / "results.json").read_text())
CH = ROOT / "charts"
LABELS = {"close_to_close": "Close-to-close", "parkinson": "Parkinson",
          "garman_klass": "Garman-Klass", "rogers_satchell": "Rogers-Satchell",
          "yang_zhang": "Yang-Zhang", "wick": "Wick only", "designed": "Designed"}
ORDER = ["close_to_close", "parkinson", "garman_klass", "rogers_satchell",
         "yang_zhang", "wick", "designed"]
COLORS = ["#666666", "#1f77b4", "#2ca02c", "#9467bd", "#d62728", "#8c564b", "#ff7f0e"]


def fig_efficiency():
    stats = R["scoreboard"]["0.20"]["stats"]
    eff = [stats[k]["relative_efficiency"] for k in ORDER]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar([LABELS[k] for k in ORDER], eff, color=COLORS)
    ax.axhline(1.0, color="black", linewidth=0.8)
    for i, v in enumerate(eff):
        ax.text(i, v + 0.25, f"{v:.1f}x", ha="center", fontsize=9)
    ax.set_ylabel("Relative efficiency vs close-to-close")
    ax.set_title("Efficiency at 20% true volatility, 20-day estimates, 300 trials")
    plt.xticks(rotation=20, ha="right"); plt.tight_layout()
    fig.savefig(CH / "efficiency.png", dpi=150); plt.close(fig)


def fig_crossover():
    cd = R["scoreboard"]["0.20"]["crossover_days"]
    vals = [cd[k] for k in ORDER]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar([LABELS[k] for k in ORDER], vals, color=COLORS)
    for i, v in enumerate(vals):
        ax.text(i, v + 5, f"{v:.0f}", ha="center", fontsize=9)
    ax.set_ylabel("Days needed to match 200-day close-to-close precision")
    ax.set_title("Crossover days against the 200-day precision benchmark")
    plt.xticks(rotation=20, ha="right"); plt.tight_layout()
    fig.savefig(CH / "crossover_days.png", dpi=150); plt.close(fig)


def fig_stress():
    scen = ["clean", "overnight_gaps", "intraday_jumps", "drift", "discrete_m5", "flat_deceptive"]
    names = ["Clean", "Overnight gaps", "Intraday jumps", "Drift", "Discrete (5 steps)", "Thin / deceptive"]
    data = np.array([[R["stress"][s]["bias_pct"][k] for k in ORDER] for s in scen])
    fig, ax = plt.subplots(figsize=(9, 4.6))
    x = np.arange(len(scen)); w = 0.11
    for j, k in enumerate(ORDER):
        ax.bar(x + (j - 3) * w, data[:, j], width=w, label=LABELS[k], color=COLORS[j])
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x); ax.set_xticklabels(names, rotation=15, ha="right")
    ax.set_ylabel("Bias, volatility points")
    ax.set_title("Stress test bias by scenario (true vol 20%, gaps 24.4%, jumps 25.9%)")
    ax.legend(fontsize=7, ncol=4); plt.tight_layout()
    fig.savefig(CH / "stress_bias.png", dpi=150); plt.close(fig)


def fig_alarm():
    est = R["alarm"]["estimators"]
    means = [est[k]["mean_days_until_alarm"] for k in ORDER]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar([LABELS[k] for k in ORDER], means, color=COLORS)
    for i, v in enumerate(means):
        ax.text(i, v + 0.08, f"{v:.2f}", ha="center", fontsize=9)
    ax.set_ylabel("Mean days of new-regime data until alarm")
    ax.set_title("Alarm timing: volatility shift from 15% to 30%, 200 trials")
    plt.xticks(rotation=20, ha="right"); plt.tight_layout()
    fig.savefig(CH / "alarm_timing.png", dpi=150); plt.close(fig)


def fig_reit():
    syms = list(R["reits"].keys())
    keys = ["close_to_close", "parkinson", "garman_klass", "rogers_satchell", "yang_zhang"]
    data = {k: [R["reits"][s]["vols_pct"][k] for s in syms] for k in keys}
    fig, ax = plt.subplots(figsize=(9, 4.6))
    x = np.arange(len(syms)); w = 0.16
    cols = ["#666666", "#1f77b4", "#2ca02c", "#9467bd", "#d62728"]
    for j, k in enumerate(keys):
        ax.bar(x + (j - 2) * w, data[k], width=w, label=LABELS[k], color=cols[j])
    ax.set_xticks(x); ax.set_xticklabels(syms)
    ax.set_ylabel("Annualised volatility (%)")
    ax.set_title("REIT volatility by estimator, 30 Oct 2023 to 30 Oct 2026, 755 days each")
    ax.legend(fontsize=8); plt.tight_layout()
    fig.savefig(CH / "reit_vols.png", dpi=150); plt.close(fig)


def fig_cert():
    # Convergence of mean squared range to theory, recomputed quickly
    sys.path.insert(0, str(ROOT))
    from candlestick_vol.simulator import exact_bar
    rng = np.random.default_rng(42)
    sd = 0.20 / np.sqrt(252)
    o, h, l, c = exact_bar(rng, sd, m=78, n=50000)
    sq = (h - l) ** 2
    theory = 4 * np.log(2) * sd ** 2
    ns = np.array([100, 500, 1000, 5000, 10000, 25000, 50000])
    vals = [np.mean(sq[:n]) / theory * 100 - 100 for n in ns]
    fig, ax = plt.subplots(figsize=(8, 4.0))
    ax.plot(ns, vals, marker="o", color="#1f77b4")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xscale("log")
    ax.set_xlabel("Number of simulated bars"); ax.set_ylabel("Error vs theory (%)")
    ax.set_title("Simulator certification: error in mean squared range as bars increase")
    plt.tight_layout(); fig.savefig(CH / "certification.png", dpi=150); plt.close(fig)


def fig_anatomy():
    # One simulated day from the project model (seed 42, 78 steps, 20% vol),
    # drawn as a price path and as a single candle with labelled parts.
    rng = np.random.default_rng(42)
    sd = 0.20 / np.sqrt(252)
    steps = rng.normal(0, sd, 78)
    path = 100 * np.exp(np.concatenate([[0.0], np.cumsum(steps)]))
    o, c = path[0], path[-1]
    h, l = path.max(), path.min()
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.2), gridspec_kw={"width_ratios": [3, 1]})
    ax = axes[0]
    ax.plot(path, color="#1f77b4", linewidth=1.2)
    for val, lab, col in [(o, "Open", "#666666"), (h, "High", "#2ca02c"),
                          (l, "Low", "#d62728"), (c, "Close", "#9467bd")]:
        ax.axhline(val, color=col, linewidth=0.9, linestyle="--")
        ax.text(79, val, f" {lab} {val:.2f}", va="center", fontsize=8, color=col)
    ax.set_xlim(0, 100); ax.set_xlabel("Intraday step (78 steps in the day)")
    ax.set_ylabel("Price")
    ax.set_title("One simulated day as a price path")
    ax = axes[1]
    top, bot = max(o, c), min(o, c)
    ax.plot([0.5, 0.5], [l, h], color="black", linewidth=2)
    ax.add_patch(plt.Rectangle((0.25, bot), 0.5, top - bot, facecolor="#1f77b4", edgecolor="black"))
    ax.annotate("Upper wick", (0.55, (h + top) / 2), fontsize=8, va="center")
    ax.annotate("Body", (0.55, (top + bot) / 2), fontsize=8, va="center")
    ax.annotate("Lower wick", (0.55, (l + bot) / 2), fontsize=8, va="center")
    ax.annotate("", xy=(1.55, h), xytext=(1.55, l),
                arrowprops=dict(arrowstyle="<->", color="black"))
    ax.text(1.62, (h + l) / 2, "Range", fontsize=8, va="center", rotation=90)
    ax.set_xlim(0, 1.9); ax.set_ylim(l - 0.4, h + 0.4)
    ax.set_xticks([]); ax.set_ylabel("Price")
    ax.set_title("The same day as a candle")
    plt.tight_layout(); fig.savefig(CH / "candle_anatomy.png", dpi=150); plt.close(fig)


def fig_rolling_gk():
    # Rolling 60-day Garman-Klass volatility for the six REITs, computed
    # from the saved daily OHLC CSVs in data/ with the project package.
    sys.path.insert(0, str(ROOT))
    from candlestick_vol.estimators import gk_var
    fig, ax = plt.subplots(figsize=(9, 4.6))
    for f in sorted((ROOT / "data").glob("*_UN_TO.csv")):
        df = pd.read_csv(f, parse_dates=["Date"])
        o, h, l, c = (df[k].to_numpy() for k in ["Open", "High", "Low", "Close"])
        win = 60
        vals = [np.sqrt(max(gk_var(o[i - win + 1:i + 1], h[i - win + 1:i + 1],
                                    l[i - win + 1:i + 1], c[i - win + 1:i + 1]), 0) * 252) * 100
                for i in range(win - 1, len(df))]
        ax.plot(df["Date"].iloc[win - 1:], vals, linewidth=1.1,
                label=f.name.replace("_", ".").replace(".csv", ""))
    ax.set_ylabel("Rolling 60-day Garman-Klass volatility (%)")
    ax.set_title("Rolling volatility of the six REITs, computed from saved daily data")
    ax.legend(fontsize=7.5, ncol=3); plt.tight_layout()
    fig.savefig(CH / "reit_rolling_gk.png", dpi=150); plt.close(fig)


def fig_heatmap():
    sb = pd.read_csv(ROOT / "data" / "scoreboard.csv")
    piv = sb.pivot(index="estimator", columns="true_vol_pct", values="rmse").loc[ORDER]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    im = ax.imshow(piv.to_numpy(), cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(len(piv.columns))); ax.set_xticklabels([f"{v:.0f}%" for v in piv.columns])
    ax.set_yticks(range(len(piv.index))); ax.set_yticklabels([LABELS[k] for k in piv.index])
    ax.set_xlabel("True volatility"); ax.set_ylabel("Estimator")
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            ax.text(j, i, f"{piv.iloc[i, j]:.2f}", ha="center", va="center", fontsize=9)
    ax.set_title("Scoreboard RMSE (volatility points) at three true volatility levels")
    fig.colorbar(im, ax=ax, shrink=0.9, label="RMSE")
    plt.tight_layout(); fig.savefig(CH / "scoreboard_heatmap.png", dpi=150); plt.close(fig)


if __name__ == "__main__":
    fig_efficiency(); fig_crossover(); fig_stress(); fig_alarm(); fig_reit(); fig_cert()
    fig_anatomy(); fig_rolling_gk(); fig_heatmap()
    print("charts done")
