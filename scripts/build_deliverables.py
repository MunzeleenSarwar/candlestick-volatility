"""Build Excel, PDF, HTML, concept guide and README from data/results.json."""
import base64
import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "data" / "results.json").read_text())
LBL = {"close_to_close": "Close-to-close", "parkinson": "Parkinson",
       "garman_klass": "Garman-Klass", "rogers_satchell": "Rogers-Satchell",
       "yang_zhang": "Yang-Zhang", "wick": "Wick only", "designed": "Designed"}
ORDER = ["close_to_close", "parkinson", "garman_klass", "rogers_satchell",
         "yang_zhang", "wick", "designed"]
SB = R["scoreboard"]["0.20"]["stats"]
CD = R["scoreboard"]["0.20"]["crossover_days"]
CERT = R["certification"]
AL = R["alarm"]["estimators"]
WK = R["wick"]
SCEN_LBL = {"clean": "Clean", "overnight_gaps": "Overnight gaps", "intraday_jumps": "Intraday jumps",
            "drift": "Strong drift", "discrete_m5": "Discrete sampling (5 steps)",
            "flat_deceptive": "Thin / deceptive days"}


def f(x, d=2):
    return f"{x:,.{d}f}"


# ------------------------------------------------------------------ Excel
def build_excel():
    wb = Workbook()
    hdr_fill = PatternFill("solid", fgColor="1F3864")
    hdr_font = Font(color="FFFFFF", bold=True)
    title_font = Font(bold=True, size=13)

    def sheet(name, title, headers, rows, widths, note=None):
        ws = wb.create_sheet(name) if name != "Summary" else wb.active
        if name == "Summary":
            ws.title = "Summary"
        ws["A1"] = title; ws["A1"].font = title_font
        r0 = 3
        if note:
            ws["A2"] = note
            ws["A2"].font = Font(italic=True, size=10)
        for j, h in enumerate(headers, 1):
            c = ws.cell(row=r0, column=j, value=h)
            c.fill = hdr_fill; c.font = hdr_font
        for i, row in enumerate(rows, r0 + 1):
            for j, v in enumerate(row, 1):
                ws.cell(row=i, column=j, value=v)
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(j)].width = w
        return ws

    cert_err = abs(CERT["pct_error"])
    rows = [
        ["Simulator certification error vs closed-form range moment (%)", round(CERT["pct_error"], 2)],
        ["Naive grid simulator error on the same test (%)", round(CERT["naive_pct_error"], 2)],
        ["Most efficient estimator at 20% true vol", "Garman-Klass"],
        ["Garman-Klass relative efficiency vs close-to-close", round(SB["garman_klass"]["relative_efficiency"], 2)],
        ["Garman-Klass crossover days vs 200-day benchmark", round(CD["garman_klass"])],
        ["Mean days to alarm, Garman-Klass (15% to 30% shift)", round(AL["garman_klass"]["mean_days_until_alarm"], 2)],
        ["Mean days to alarm, close-to-close", round(AL["close_to_close"]["mean_days_until_alarm"], 2)],
        ["Wick share of the average daily range (%)", round(WK["wick_share_of_range_pct"], 1)],
        ["Wick-only estimator relative efficiency", round(SB["wick"]["relative_efficiency"], 2)],
        ["Random seed", R["seed"]],
        ["Intraday steps per day (m)", R["m_steps"]],
    ]
    sheet("Summary", "What a Candlestick Actually Knows - Summary",
          ["Item", "Value"], rows, [62, 18],
          note="All numbers come from data/results.json (seed 42). Simulated data unless the REIT Desk sheet is used.")
    rows = []
    for vol in ("0.15", "0.20", "0.30"):
        for k in ORDER:
            s = R["scoreboard"][vol]["stats"][k]
            rows.append([int(float(vol) * 100), LBL[k], round(s["mean_estimate"], 2), round(s["bias"], 2),
                         round(s["std"], 2), round(s["rmse"], 2), round(s["relative_efficiency"], 2),
                         round(R["scoreboard"][vol]["crossover_days"][k], 1)])
    sheet("Scoreboard", "Estimator scoreboard - 300 trials, 20 days per trial",
          ["True vol (%)", "Estimator", "Mean estimate (%)", "Bias (points)", "Std (points)",
           "RMSE (points)", "Relative efficiency", "Crossover days"], rows,
          [13, 18, 16, 13, 12, 13, 17, 14])
    rows = []
    for scen, blk in R["stress"].items():
        for k in ORDER:
            rows.append([SCEN_LBL[scen], round(blk["true_vol_pct"], 2), LBL[k],
                         round(blk["mean_pct"][k], 2), round(blk["bias_pct"][k], 2),
                         round(blk["rmse_pct"][k], 2), LBL[blk["best"]], LBL[blk["worst"]]])
    sheet("Stress Tests", "Stress tests - 30 trials of 250 days each, RMSE in volatility points",
          ["Scenario", "True vol (%)", "Estimator", "Mean estimate (%)", "Bias (points)",
           "RMSE (points)", "Best in scenario", "Worst in scenario"], rows,
          [22, 13, 18, 16, 13, 13, 18, 18])
    rows = [[LBL[k], round(AL[k]["mean_days_until_alarm"], 2), AL[k]["median_days_until_alarm"],
             AL[k]["median_days_to_confirm_extra"], AL[k]["detection_rate_pct"]] for k in ORDER]
    sheet("Alarm Timing", "Alarm timing - volatility shift from 15% to 30%, 200 trials, threshold 21.21%",
          ["Estimator", "Mean days to alarm", "Median days to alarm",
           "Median extra days to confirm", "Detection rate (%)"], rows, [18, 17, 17, 24, 16])
    rows = []
    for sym, b in R["reits"].items():
        rows.append([sym, b["name"], b["start"], b["end"], b["n_days"],
                     round(b["vols_pct"]["close_to_close"], 2), round(b["vols_pct"]["parkinson"], 2),
                     round(b["vols_pct"]["garman_klass"], 2), round(b["vols_pct"]["rogers_satchell"], 2),
                     round(b["vols_pct"]["yang_zhang"], 2), round(b["overnight_share_pct"], 1),
                     round(b["zero_range_share_pct"], 2), LBL[b["recommended"]],
                     b["alarm_date"] or "No alarm", b["recommend_reason"]])
    sheet("REIT Desk", "Volatility desk applied to six TSX REITs - diagnostics only, not trading advice",
          ["Symbol", "Name", "Start", "End", "Days", "Close-to-close (%)", "Parkinson (%)",
           "Garman-Klass (%)", "Rogers-Satchell (%)", "Yang-Zhang (%)", "Overnight share (%)",
           "Zero-range share (%)", "Recommended", "Alarm (1.5x baseline)", "Reason"], rows,
          [13, 30, 11, 11, 7, 14, 12, 13, 15, 12, 14, 14, 14, 15, 70])
    wb.save(ROOT / "reports" / "Candlestick_Volatility_Workbook.xlsx")
    return len(wb.sheetnames)


# ------------------------------------------------------------------ HTML
def b64img(name):
    data = (ROOT / "charts" / name).read_bytes()
    return "data:image/png;base64," + base64.b64encode(data).decode()


def build_html():
    sb_rows = "".join(
        f"<tr><td>{LBL[k]}</td><td>{SB[k]['mean_estimate']:.2f}</td><td>{SB[k]['bias']:+.2f}</td>"
        f"<td>{SB[k]['rmse']:.2f}</td><td>{SB[k]['relative_efficiency']:.2f}x</td><td>{CD[k]:.0f}</td></tr>"
        for k in ORDER)
    stress_rows = "".join(
        f"<tr><td>{SCEN_LBL[s]}</td><td>{R['stress'][s]['true_vol_pct']:.1f}%</td>"
        f"<td>{LBL[R['stress'][s]['best']]}</td><td>{R['stress'][s]['rmse_pct'][R['stress'][s]['best']]:.2f}</td>"
        f"<td>{LBL[R['stress'][s]['worst']]}</td><td>{R['stress'][s]['rmse_pct'][R['stress'][s]['worst']]:.2f}</td></tr>"
        for s in SCEN_LBL)
    reit_rows = "".join(
        f"<tr><td>{sym}</td><td>{b['vols_pct']['close_to_close']:.2f}</td><td>{b['vols_pct']['parkinson']:.2f}</td>"
        f"<td>{b['vols_pct']['garman_klass']:.2f}</td><td>{b['vols_pct']['rogers_satchell']:.2f}</td>"
        f"<td>{b['vols_pct']['yang_zhang']:.2f}</td><td>{b['overnight_share_pct']:.1f}%</td>"
        f"<td>{LBL[b['recommended']]}</td><td>{b['alarm_date'] or 'No alarm'}</td></tr>"
        for sym, b in R["reits"].items())
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<title>What a Candlestick Actually Knows - Dashboard</title>
<style>body{{font-family:Arial,sans-serif;margin:32px;color:#000;max-width:1100px}}
table{{border-collapse:collapse;margin:12px 0 24px}}th,td{{border:1px solid #444;padding:5px 9px;text-align:right}}
th{{background:#1f3864;color:#fff}}td:first-child,th:first-child{{text-align:left}}
img{{max-width:100%}}h1{{font-size:24px}}h2{{margin-top:28px}}</style></head><body>
<h1>What a Candlestick Actually Knows - Dashboard</h1>
<p>Munzeleen Sarwar. Seed 42, 78 intraday steps per day.
All figures from one computation source (data/results.json).</p>
<h2>Headline results</h2>
<ul>
<li>Exact simulator certification: mean squared range is {CERT['pct_error']:.2f}% from the closed-form value on 50,000 bars. The naive grid simulator is {CERT['naive_pct_error']:.2f}% on the same test.</li>
<li>Garman-Klass is the most efficient estimator on clean data: {SB['garman_klass']['relative_efficiency']:.1f} times close-to-close, RMSE {SB['garman_klass']['rmse']:.2f} points against {SB['close_to_close']['rmse']:.2f} points at 20% true volatility.</li>
<li>Crossover: Garman-Klass needs {CD['garman_klass']:.0f} days to match the precision close-to-close needs 200 days for.</li>
<li>Alarm: a shift from 15% to 30% volatility is flagged after {AL['garman_klass']['mean_days_until_alarm']:.2f} days of new data on average with Garman-Klass, against {AL['close_to_close']['mean_days_until_alarm']:.2f} days with close-to-close.</li>
<li>Wicks are {WK['wick_share_of_range_pct']:.1f}% of the average range. A wick-only estimator still reaches {SB['wick']['relative_efficiency']:.1f} times close-to-close efficiency.</li>
</ul>
<h2>Scoreboard at 20% true volatility (300 trials, 20 days each)</h2>
<table><tr><th>Estimator</th><th>Mean (%)</th><th>Bias</th><th>RMSE</th><th>Efficiency</th><th>Crossover days</th></tr>{sb_rows}</table>
<img src="{b64img('efficiency.png')}" alt="Efficiency chart">
<h2>Stress tests: best and worst estimator by RMSE (volatility points)</h2>
<table><tr><th>Scenario</th><th>True vol</th><th>Best</th><th>RMSE</th><th>Worst</th><th>RMSE</th></tr>{stress_rows}</table>
<img src="{b64img('stress_bias.png')}" alt="Stress bias chart">
<h2>REIT desk: six TSX REITs, 755 days each, 30 Oct 2023 to 30 Oct 2026</h2>
<p>Diagnostics only. This is a measurement choice, not trading advice.</p>
<table><tr><th>Symbol</th><th>Close-to-close (%)</th><th>Parkinson (%)</th><th>Garman-Klass (%)</th><th>Rogers-Satchell (%)</th><th>Yang-Zhang (%)</th><th>Overnight share</th><th>Recommended</th><th>Alarm</th></tr>{reit_rows}</table>
<img src="{b64img('reit_vols.png')}" alt="REIT volatility chart">
</body></html>"""
    (ROOT / "Candlestick_Dashboard.html").write_text(html)


if __name__ == "__main__":
    n = build_excel(); print("excel sheets:", n)
    build_html(); print("html done")
