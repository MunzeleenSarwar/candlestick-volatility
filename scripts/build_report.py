"""Build reports/Candlestick_Volatility_Report.pdf from data/results.json.

Rules: black text, headings and tables only (charts may use colour),
no first person, no em or en dashes, no banned table or figure lead-ins,
author name at the top only, page numbers in the footer.
Every table and figure carries a numbered label and title, followed by
an explanation paragraph.
"""
import json
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, Image, PageBreak)
from reportlab.pdfgen import canvas as pdfcanvas

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "data" / "results.json").read_text())
LBL = {"close_to_close": "Close-to-close", "parkinson": "Parkinson",
       "garman_klass": "Garman-Klass", "rogers_satchell": "Rogers-Satchell",
       "yang_zhang": "Yang-Zhang", "wick": "Wick only", "designed": "Designed"}
ORDER = ["close_to_close", "parkinson", "garman_klass", "rogers_satchell",
         "yang_zhang", "wick", "designed"]
SB = R["scoreboard"]["0.20"]["stats"]; CD = R["scoreboard"]["0.20"]["crossover_days"]
CERT = R["certification"]; AL = R["alarm"]["estimators"]; WK = R["wick"]; ST = R["stress"]
RE = R["reits"]
SCEN_LBL = {"clean": "Clean", "overnight_gaps": "Overnight gaps", "intraday_jumps": "Intraday jumps",
            "drift": "Strong drift", "discrete_m5": "Discrete sampling (5 steps)",
            "flat_deceptive": "Thin / deceptive days"}

title = ParagraphStyle("t", fontName="Times-Bold", fontSize=21, leading=25, textColor=colors.black)
author = ParagraphStyle("a", fontName="Times-Roman", fontSize=12.5, leading=16, textColor=colors.black)
basis = ParagraphStyle("ba", fontName="Times-Roman", fontSize=10, leading=13,
                       textColor=colors.black, spaceAfter=2)
h1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=13, leading=16,
                    spaceBefore=10, spaceAfter=5, textColor=colors.black)
h2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11, leading=14,
                    spaceBefore=9, spaceAfter=4, textColor=colors.black)
body = ParagraphStyle("b", fontName="Times-Roman", fontSize=10.2, leading=13.5,
                      spaceAfter=6, alignment=TA_LEFT, textColor=colors.black)
bullet = ParagraphStyle("bl", parent=body, leftIndent=12, bulletIndent=2, spaceAfter=3)
cap = ParagraphStyle("cp", fontName="Helvetica-Bold", fontSize=9.5, leading=12,
                     spaceBefore=7, spaceAfter=3, textColor=colors.black)
cell = ParagraphStyle("c", fontName="Helvetica", fontSize=8.5, leading=11, textColor=colors.black)
cellb = ParagraphStyle("cb", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.black)
boxcell = ParagraphStyle("bx", fontName="Times-Roman", fontSize=10.5, leading=13.8, textColor=colors.black)


def T(headers, rows, widths):
    data = [[Paragraph(h, cellb) for h in headers]] + \
           [[Paragraph(str(x), cell) for x in r] for r in rows]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.black),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDDDDD")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    return t


def img(name, w=14.4 * cm):
    from PIL import Image as PILImage
    p = ROOT / "charts" / name
    iw, ih = PILImage.open(p).size
    return Image(str(p), width=w, height=w * ih / iw)


def caption(text):
    return Paragraph(text, cap)


def expl(text):
    return Paragraph(text, body)


class NumberedCanvas(pdfcanvas.Canvas):
    """Footer with page numbers only, drawn on every page."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved = []

    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved)
        for state in self._saved:
            self.__dict__.update(state)
            self.setFont("Helvetica", 8.5)
            self.setFillColor(colors.black)
            self.drawCentredString(A4[0] / 2, 1.1 * cm, f"Page {self._pageNumber} of {total}")
            super().showPage()
        super().save()


S = []
# ---------- Title block ----------
S.append(Paragraph("What a Candlestick Actually Knows", title))
S.append(Spacer(1, 4))
S.append(Paragraph("Munzeleen Sarwar", author))
S.append(Spacer(1, 2))
S.append(Paragraph("Report date: 2 November 2026", basis))
S.append(Paragraph("Data basis: Monte Carlo simulation with seed 42 and 78 intraday steps per day, "
                   "and daily open, high, low and close prices for six TSX-listed REITs from Yahoo Finance, "
                   "30 October 2023 to 30 October 2026, 755 trading days each.", basis))
S.append(Paragraph("Subject: how much volatility information sits in the high and low of a daily candle, "
                   "measured with an exact bar simulator, four range estimators, stress tests, a volatility "
                   "shift alarm, a wick study, and a set of desk rules for choosing an estimator.", basis))
rule = Table([[""]], colWidths=[17.4 * cm], rowHeights=[0.5])
rule.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1.2, colors.black)]))
S.append(rule)

# ---------- Key findings box ----------
findings = [
    f"Simulator certified to {CERT['pct_error']:.2f} percent against the closed-form range formula "
    f"(grid simulator error: {CERT['naive_pct_error']:.2f} percent).",
    f"Garman-Klass is the most efficient estimator on clean data: {SB['garman_klass']['relative_efficiency']:.2f} "
    f"times close-to-close, RMSE {SB['garman_klass']['rmse']:.2f} points at 20 percent true volatility.",
    f"Garman-Klass needs {CD['garman_klass']:.0f} days to match the precision close-to-close reaches in 200 days.",
    "The ranking reverses under stress: Yang-Zhang wins on overnight gaps, Rogers-Satchell wins under drift, "
    "and close-to-close wins under intraday jumps, coarse sampling and thin trading.",
    f"Range based alarms detect a volatility shift in {AL['garman_klass']['mean_days_until_alarm']:.2f} days on "
    f"average, against {AL['close_to_close']['mean_days_until_alarm']:.2f} days for close-to-close.",
    f"Wicks are {WK['wick_share_of_range_pct']:.1f} percent of the average daily range, and wick balance has no "
    f"measured link to the next day return (correlation {WK['lambda_corr_next_day_return']:+.3f}).",
    "Desk rules applied to six TSX REITs select Garman-Klass for four stocks and Yang-Zhang for two, and flag "
    "one clear regime change: Allied Properties REIT, alarm date 27 November 2025.",
]
box_rows = [[Paragraph("<b>Key findings</b>", boxcell)]] + \
           [[Paragraph("- " + f, boxcell)] for f in findings]
box = Table(box_rows, colWidths=[17.4 * cm], hAlign="LEFT")
box.setStyle(TableStyle([
    ("BOX", (0, 0), (-1, -1), 0.9, colors.black),
    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F2F2F2")),
    ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
]))
S.append(Spacer(1, 6))
S.append(box)

# ---------- Executive summary ----------
S.append(Paragraph("Executive summary", h1))
S.append(Paragraph(
    "A daily candlestick records four prices: open, high, low and close. The standard volatility estimate, "
    "close-to-close, uses only two of them and discards the path the price took during the day. The high and "
    "the low record that path in summary form. This report measures, in days and in error points, how much "
    "the discarded information is worth, and under which market conditions it stops being worth anything.", body))
S.append(Paragraph(
    "Measurement comes first. Estimator tests are only as honest as the simulated bars behind them, and a "
    "simulator that reads the high and low off a fixed intraday grid understates the true range. Section 3 "
    "certifies an exact simulator, which draws the true extreme of each intraday step from its closed-form "
    "distribution, against the known formula for the expected squared range. The certified error is "
    f"{CERT['pct_error']:.2f} percent. All estimator scores in the report rest on those bars.", body))
S.append(Paragraph("Headline results", h2))
for b in [
    f"On clean data at 20 percent true volatility, Garman-Klass reaches {SB['garman_klass']['relative_efficiency']:.2f} "
    f"times the efficiency of close-to-close, the designed combination reaches {SB['designed']['relative_efficiency']:.2f} "
    f"times, and Yang-Zhang reaches {SB['yang_zhang']['relative_efficiency']:.2f} times.",
    "Efficiency is conditional. Each stress test in Section 6 breaks one assumption, and the leading estimator "
    "changes in four of the six scenarios.",
    "Efficiency also buys time. Section 7 shows range based estimates detecting a doubling of volatility "
    "about two days earlier than close-to-close.",
    "Section 9 turns the results into desk rules and applies them to six TSX REITs. The rules select the "
    "estimator from the data profile of each stock, and the reasons are stated stock by stock.",
]:
    S.append(Paragraph(b, bullet, bulletText="-"))
S.append(Paragraph(
    "Nothing in the report is a trading recommendation. Volatility measurement describes how much a price "
    "has moved. Sections on real data are diagnostics only.", body))

# ---------- 1. The question ----------
S.append(Paragraph("1. The question: what a candle records", h1))
S.append(Paragraph(
    "The close records where the price ended. The high and low record how far the price travelled to get "
    "there. Two days can end at the same close with very different travel: a quiet day that moved 0.3 percent "
    "end to end, and a day that fell 3 percent, recovered, and closed flat. Close-to-close estimation gives "
    "both days the same weight, because both contribute the same squared close move of zero. Range based "
    "estimation separates them, and that separation is most of the gain measured in this report.", body))
S.append(Paragraph(
    "The parts of a candle have fixed names. The body is the move from open to close. The upper wick is the "
    "part of the range above the body, and the lower wick is the part below it: prices that were visited and "
    "then retraced. The range is the full distance from low to high. Figure 1 draws one simulated day twice, "
    "as the intraday path and as the finished candle, so that each part can be matched to the travel that "
    "produced it.", body))
S.append(caption("Figure 1: Anatomy of one simulated candle, as a price path and as a candle"))
S.append(img("candle_anatomy.png"))
S.append(expl(
    "The left panel draws the 78 intraday steps of one simulated day at 20 percent annual volatility, with "
    "dashed lines at the open, high, low and close. The right panel compresses the same day into one candle: "
    "the wick line spans the full range, and the body spans only the open-to-close move. The compression is "
    "the point of the whole study. The candle keeps the four summary prices and discards the path, and the "
    "estimators in Section 4 differ in how much of the kept information they use. Close-to-close uses one "
    "number from the right panel. Parkinson uses the wick line. Garman-Klass and the later estimators use "
    "the body as well."))
S.append(Paragraph(
    "One fact from the standard price model makes the range measurable. If the log price follows Brownian "
    "motion, meaning a random walk with independent steps and constant volatility, then the expected squared "
    "log range of a day equals 4 log(2) times the daily variance. That identity supports the Parkinson "
    "estimator, and it also gives the simulator a closed-form target to be certified against in Section 3. "
    "Efficiency in this report has one plain meaning: how much an estimate varies across repeated samples "
    "around the true value. An estimator with half the variance of another reaches the same precision in "
    "half the days, which is why efficiency can be stated as a number of days saved.", body))

# ---------- 2. Methods ----------
S.append(Paragraph("2. Methods: simulation design and measures", h1))
S.append(Paragraph(
    "Every simulation in the report uses seed 42, so every number can be reproduced exactly. A simulated day "
    "has 78 intraday steps, matching the number of five-minute intervals in a standard trading day. True "
    "volatility is set at 15, 20 and 30 percent per year, covering a quiet stock, a typical stock and a "
    "stressed stock. Prices inside a day follow Brownian motion with the stated volatility and, except in "
    "the drift stress test, no trend. Table 1 lists the design in full.", body))
S.append(caption("Table 1: Simulation design settings"))
S.append(T(["Item", "Setting", "Purpose"],
           [["Random seed", "42, fixed for all runs", "Exact reproduction of every result"],
            ["Intraday steps per day", "78", "Matches five-minute intervals in a trading day"],
            ["True volatility levels", "15, 20 and 30 percent per year", "Quiet, typical and stressed cases"],
            ["Certification run", "50,000 exact bars at 20 percent", "Checks the simulator against the closed-form range formula"],
            ["Scoreboard runs", "300 trials of 20 days at each level", "Measures bias, variance and RMSE of 20-day estimates"],
            ["Stress runs", "30 trials of 250 days per scenario", "Measures estimator error when one assumption fails"],
            ["Alarm runs", "200 paths, shift from 15 to 30 percent at day 40", "Measures detection speed after a volatility shift"],
            ["Real data", "Six TSX REITs, 755 days each, Yahoo Finance", "Applies the desk rules outside simulation"]],
           [3.6 * cm, 5.2 * cm, 8.6 * cm]))
S.append(expl(
    "The settings separate the three questions the report asks. Certification uses a very large sample so "
    "that simulation noise cannot hide a simulator fault. The scoreboard uses short 20-day samples because "
    "that is the window a desk actually faces when a quick volatility read is needed, and short samples are "
    "where estimator efficiency matters most. The stress runs use longer samples so that the error in each "
    "scenario is measured as a stable bias rather than as luck in a short window."))
S.append(Paragraph("Measures used throughout", h2))
for b in [
    "Bias: the average estimate minus the true value, in volatility points. A negative bias means the "
    "estimator reads low on average.",
    "RMSE: root mean squared error, in volatility points. It combines bias and spread into one error size, "
    "and lower is better.",
    "Relative efficiency: the variance of the close-to-close estimate divided by the variance of the "
    "estimator. A value of 8 means the estimator reaches a given precision with about one eighth of the days.",
    "Crossover days: the number of days an estimator needs to match the precision that close-to-close "
    "reaches in 200 days. The 200-day figure is the benchmark, so close-to-close scores 200 by construction.",
    "Annualisation: daily variance estimates are multiplied by 252 trading days and square rooted, and are "
    "stated in percent per year.",
]:
    S.append(Paragraph(b, bullet, bulletText="-"))
S.append(Paragraph(
    "One measurement detail applies to every scoreboard row. Each estimator first produces an estimate of "
    "variance, and the square root converts variance to volatility. The square root of an unbiased variance "
    "estimate is slightly biased downward, so every estimator shows a small negative bias in volatility "
    "points. That shared effect is part of the measurement, not a fault of any single estimator, and it is "
    "visible in Table 4.", body))

# ---------- 3. Certification ----------
S.append(Paragraph("3. Simulating an honest price bar", h1))
S.append(Paragraph(
    "A simulator that takes the high and low from a grid of 78 intraday prices understates the range, "
    "because the price also moved between grid points, and the true extreme of the day usually sits between "
    "two recorded prices. On the certification settings the grid simulator's mean squared range is "
    f"{CERT['naive_pct_error']:.2f} percent below the closed-form value. An estimator test run on such bars "
    "would score range estimators against a range that is too small, and the scores would be wrong in a "
    "direction that punishes exactly the estimators under study.", body))
S.append(Paragraph(
    "The exact simulator removes the problem at the level of each step. Between the two endpoint prices of "
    "one intraday step, the price path is a Brownian bridge, and the maximum of that bridge has a closed-form "
    "distribution. The simulator draws the step maximum and minimum from those distributions, so each step "
    "contributes its true extreme rather than the larger of its two endpoints. Table 2 states the "
    "certification result, and Figure 2 shows the error shrinking as the sample grows.", body))
S.append(caption("Table 2: Simulator certification at 20 percent true volatility, 50,000 bars"))
S.append(T(["Quantity", "Value", "Reading"],
           [["Mean squared log range, exact bars", f"{CERT['mean_sq_range']:.6f}", "Measured on simulated bars"],
            ["Closed-form value, 4 log(2) x daily variance", f"{CERT['theory_sq_range']:.6f}", "The target from the Brownian motion model"],
            ["Exact simulator error", f"{CERT['pct_error']:.2f} percent", "Inside the 1 percent tolerance, with room to spare"],
            ["Grid simulator error", f"{CERT['naive_pct_error']:.2f} percent", "The fault the exact simulator was built to remove"],
            ["Mean log range", f"{CERT['mean_range']:.4f}", "Average daily travel in log terms"]],
           [6.2 * cm, 3.4 * cm, 7.8 * cm]))
S.append(expl(
    "Certification compares a measured average against a formula, not against another simulation, so the "
    "check is independent of the code being tested. The exact simulator lands within about a third of one "
    "percent of the formula, which is the size of sampling variation expected at 50,000 bars. The grid "
    "simulator misses by almost 15 percent on the same quantity, far outside sampling variation. Every "
    "estimator score that follows uses exact bars, so the scoreboard measures estimator quality rather than "
    "simulator error."))
S.append(caption("Figure 2: Simulator certification error as the number of bars rises"))
S.append(img("certification.png"))
S.append(expl(
    "The line tracks the percentage error of the mean squared range as the sample grows from 100 to 50,000 "
    "bars. Early samples swing widely because a few unusual days dominate the average. The error then "
    "settles towards zero and ends at "
    f"{CERT['pct_error']:.2f} percent. The settling pattern matters as much as the endpoint: a biased "
    "simulator would level off away from zero, and the line does not. The remaining distance from zero is "
    "sampling noise, which is why the certification tolerance is set at 1 percent rather than at zero."))

# ---------- 4. Estimators ----------
S.append(Paragraph("4. The estimators in plain words", h1))
S.append(Paragraph(
    "Each estimator converts the four prices of a day, or of a set of days, into a variance estimate. Each "
    "one buys efficiency with an assumption, and the stress tests in Section 6 are organised by those "
    "assumptions. Formulas use H, L, O and C for high, low, open and close, in log prices, and give variance "
    "per day before annualisation.", body))
for name, formula, buys in [
    ("Close-to-close (baseline).",
     "Variance per day = average of (log close today - log close yesterday) squared.",
     "Uses one number per day and makes no assumption about the path inside the day. Overnight moves are "
     "included automatically, because yesterday's close is the starting point. The cost is information: the "
     "whole travel of the day is ignored."),
    ("Parkinson (1980).",
     "Variance per day = (log(H/L)) squared / (4 log 2).",
     "Uses the range only. The divisor comes from the expected squared range identity in Section 1. Assumes "
     "no drift, no overnight gap and continuous trading. Very efficient while those hold, and blind to "
     "anything that happens outside the recorded range, including the overnight gap."),
    ("Garman-Klass (1980).",
     "Variance per day = 0.5 x (log(H/L)) squared - (2 log 2 - 1) x (log(C/O)) squared.",
     "Adds the open-to-close body move to the range with a correction weight. Keeps the Parkinson "
     "assumptions and uses more of the candle, which is why it tops the clean-data scoreboard. The second "
     "term can make a single day negative; the average over a sample is the estimate."),
    ("Rogers-Satchell (1991).",
     "Variance per day = log(H/C) x log(H/O) + log(L/C) x log(L/O).",
     "Uses all four prices in a form where a steady trend inside the day cancels out. The estimate stays "
     "centred under drift, which no other range estimator in the set guarantees. Still assumes the day "
     "starts where the previous day ended, so overnight gaps are outside the design."),
    ("Yang-Zhang (2000).",
     "Variance per day = overnight variance + k x open-to-close variance + (1 - k) x Rogers-Satchell "
     "variance, with k set by sample size (about 0.16 at 20 days).",
     "The only estimator of the four built to count the overnight move and handle drift at the same time. "
     "The overnight part is measured from open against previous close. The cost is a small loss of "
     "efficiency on clean data relative to Garman-Klass."),
    ("Wick only (Section 8).",
     "Variance per day = (total wick length) squared / 0.769, where 0.769 is a calibration constant measured "
     "on simulated bars.",
     "Ignores the body completely and reads only the retraced travel. Included to measure how much "
     "information sits in the wicks alone, not as a practical first choice."),
    ("Designed combination.",
     "Variance per day = 0.50 x Garman-Klass + 0.30 x Rogers-Satchell + 0.20 x Yang-Zhang.",
     "Weights fixed before testing. Garman-Klass carries the largest weight for clean-data efficiency, "
     "Rogers-Satchell adds drift protection, and Yang-Zhang adds overnight protection. The combination is "
     "scored on the same terms as every other estimator, with no adjustment after the results were seen."),
]:
    S.append(Paragraph(f"<b>{name}</b> {formula}", bullet, bulletText="-"))
    S.append(Paragraph(buys, body))
S.append(caption("Table 3: The estimators at a glance"))
S.append(T(["Estimator", "Prices used", "Key assumption", "Overnight gap", "Drift"],
           [["Close-to-close", "Close only", "None about the intraday path", "Counted", "Counted as variance"],
            ["Parkinson", "High, low", "No drift, no gap, continuous trading", "Missed", "Inflates the range"],
            ["Garman-Klass", "Open, high, low, close", "No drift, no gap, continuous trading", "Missed", "Partly counted"],
            ["Rogers-Satchell", "Open, high, low, close", "No overnight gap", "Missed", "Cancels out"],
            ["Yang-Zhang", "All four, plus previous close", "Overnight and intraday moves both present", "Counted", "Handled"],
            ["Wick only", "Wick lengths", "Wick share of range is stable", "Missed", "Partly counted"],
            ["Designed", "All four, plus previous close", "Blend of the three above", "Partly counted", "Handled"]],
           [2.9 * cm, 3.9 * cm, 5.0 * cm, 2.7 * cm, 2.9 * cm]))
S.append(expl(
    "The table reads as a set of trade-offs rather than a ranking. Moving down the rows adds information and "
    "removes assumptions, at a small cost in clean-data efficiency. The two right-hand columns predict the "
    "stress results in Section 6 almost exactly: the estimators that miss the overnight gap fail the gap "
    "test, and the estimator built to cancel drift wins the drift test. Table 3 is therefore the map for "
    "the rest of the report."))

# ---------- 5. Scoreboard ----------
S.append(Paragraph("5. Scoreboard on clean data", h1))
S.append(Paragraph(
    "The scoreboard runs 300 trials of 20 days at each of the three volatility levels, on exact bars with "
    "no gaps, jumps, drift or recording faults. Results scale with the volatility level, so Table 4 shows "
    "the 20 percent case in full and the appendix gives all three levels. Figures 3, 4 and 5 show the same "
    "results as bars and as a heatmap.", body))
S.append(caption("Table 4: Estimator scoreboard at 20 percent true volatility, 300 trials of 20 days"))
rows = [[LBL[k], f"{SB[k]['mean_estimate']:.2f}", f"{SB[k]['bias']:+.2f}", f"{SB[k]['rmse']:.2f}",
         f"{SB[k]['relative_efficiency']:.2f}x", f"{CD[k]:.0f}"] for k in ORDER]
S.append(T(["Estimator", "Mean estimate (%)", "Bias (points)", "RMSE (points)", "Relative efficiency", "Crossover days"],
           rows, [3.4 * cm, 2.9 * cm, 2.4 * cm, 2.5 * cm, 3.0 * cm, 2.6 * cm]))
S.append(expl(
    f"Garman-Klass leads on every column that matters: the lowest RMSE at {SB['garman_klass']['rmse']:.2f} "
    f"points and the highest efficiency at {SB['garman_klass']['relative_efficiency']:.2f} times "
    f"close-to-close. The designed combination is second (RMSE {SB['designed']['rmse']:.2f}, efficiency "
    f"{SB['designed']['relative_efficiency']:.2f} times), close enough to show the blend works and far enough "
    "to show the pure estimator still wins on its home ground. Close-to-close is last by a wide margin, with "
    f"an RMSE of {SB['close_to_close']['rmse']:.2f} points, close to three times the Garman-Klass figure. "
    "Bias separates the rows far less than RMSE does: every estimator sits within about half a point of the "
    "true value, so the contest on clean data is about spread, not about centre. The wick-only row is the "
    "surprise in the table: an estimator that ignores the body still beats close-to-close by "
    f"{SB['wick']['relative_efficiency']:.2f} times."))
S.append(caption("Figure 3: Relative efficiency against close-to-close at 20 percent true volatility"))
S.append(img("efficiency.png"))
S.append(expl(
    "The bars restate the efficiency column of Table 4 against the close-to-close line at 1. Five of the six "
    "alternatives cluster between 5 and 8 times, which means the broad conclusion does not depend on picking "
    "the single best range estimator: any of them is several times better than closes alone on clean data. "
    "The gaps inside the cluster still matter for short samples. At 20 days, the difference between "
    "Garman-Klass at 8.01 times and Parkinson at 5.32 times is the difference between an estimate built on "
    "the range alone and one built on the range plus the body."))
S.append(caption("Figure 4: Crossover days against the 200-day precision benchmark"))
S.append(img("crossover_days.png"))
S.append(expl(
    f"Crossover days translate efficiency into the unit a desk feels: waiting time. Garman-Klass reaches in "
    f"{CD['garman_klass']:.0f} days the precision that close-to-close reaches in 200 days, and the designed "
    f"combination needs {CD['designed']:.0f} days. Parkinson needs {CD['parkinson']:.0f} days and the "
    f"wick-only estimator {CD['wick']:.0f} days, which prices the body information and the full-range "
    "information in days. A risk read that close-to-close delivers after about ten months of data is "
    "available from Garman-Klass after about five weeks, at the same precision, on clean data."))
S.append(caption("Figure 5: Scoreboard RMSE heatmap at 15, 20 and 30 percent true volatility"))
S.append(img("scoreboard_heatmap.png"))
S.append(expl(
    "Each cell is the RMSE of one estimator at one volatility level, and darker cells mark larger errors. "
    "Two patterns stand out. First, every row darkens left to right: absolute error grows with the level of "
    "volatility, roughly in proportion, so the ranking is a property of the estimators rather than of the "
    "level chosen. Second, the close-to-close row is darkest at every level, and the Garman-Klass row is "
    "lightest at every level. The heatmap is the appendix table in visual form, and it supports reporting "
    "the 20 percent case in the main text without loss."))

# ---------- 6. Stress ----------
S.append(Paragraph("6. Stress tests: breaking one assumption at a time", h1))
S.append(Paragraph(
    "Each stress test changes one feature of the data and leaves the rest clean. Each runs 30 trials of 250 "
    "days. Overnight gaps add a gap with standard deviation 0.7 times the daily volatility, lifting total "
    "true volatility to 24.41 percent. Intraday jumps add a jump of 1.5 times daily volatility on 30 percent "
    "of days, lifting total true volatility to 25.88 percent. The drift case sets drift equal to one full "
    "daily standard deviation per day, an extreme trend chosen to expose drift sensitivity rather than to "
    "imitate a real stock. Discrete sampling records the bar from only 5 intraday points. Thin or deceptive "
    "days replace 20 percent of bars with the vendor print for very thin trading: high equal to low equal to "
    "close, with the full day move sitting in the open-to-close jump.", body))
S.append(caption("Table 5: Stress test results, 30 trials of 250 days per scenario"))
rows = []
for scen in SCEN_LBL:
    blk = ST[scen]
    rows.append([SCEN_LBL[scen], f"{blk['true_vol_pct']:.2f}",
                 f"{LBL[blk['best']]} ({blk['rmse_pct'][blk['best']]:.2f})",
                 f"{LBL[blk['worst']]} ({blk['rmse_pct'][blk['worst']]:.2f})",
                 f"{blk['bias_pct']['parkinson']:+.2f} / {blk['bias_pct']['yang_zhang']:+.2f}"])
S.append(T(["Scenario", "True vol (%)", "Best (RMSE)", "Worst (RMSE)", "Bias: Parkinson / Yang-Zhang"],
           rows, [3.6 * cm, 2.2 * cm, 4.2 * cm, 4.2 * cm, 3.4 * cm]))
S.append(expl(
    "The winner changes with the fault, and no estimator wins more than two scenarios. Yang-Zhang takes the "
    "clean row by a small margin and the gap row by a very large one. Close-to-close, last on clean data, "
    "wins three rows outright. Rogers-Satchell wins the drift row. The worst column is equally varied: "
    "Parkinson fails on gaps, the wick estimator fails on jumps and on coarse sampling, close-to-close fails "
    "on drift and on clean data, and Garman-Klass fails on thin days. A single favourite estimator is "
    "therefore not a defensible working method."))
for head, txt in [
    ("Overnight gaps.",
     f"Yang-Zhang wins clearly (RMSE {ST['overnight_gaps']['rmse_pct']['yang_zhang']:.2f}) because it is the "
     f"only estimator that counts the overnight move. Parkinson is worst (RMSE "
     f"{ST['overnight_gaps']['rmse_pct']['parkinson']:.2f}, bias {ST['overnight_gaps']['bias_pct']['parkinson']:+.2f} "
     "points) because the range never sees the gap: the day starts after the move has already happened."),
    ("Intraday jumps.",
     f"Close-to-close wins (RMSE {ST['intraday_jumps']['rmse_pct']['close_to_close']:.2f}) because a jump "
     "that stays in the price is fully counted in the close. A single jump adds less to the expected squared "
     "range than the same variance spread continuously, so range estimators read low, with Parkinson bias at "
     f"{ST['intraday_jumps']['bias_pct']['parkinson']:+.2f} points and the wick estimator worst overall."),
    ("Strong drift.",
     f"Rogers-Satchell wins (RMSE {ST['drift']['rmse_pct']['rogers_satchell']:.2f}, bias "
     f"{ST['drift']['bias_pct']['rogers_satchell']:+.2f}) by construction. The standard close-to-close "
     f"estimator is worst (bias {ST['drift']['bias_pct']['close_to_close']:+.2f} points) because it does not "
     "subtract the mean move, so squared drift is booked as variance."),
    ("Discrete sampling.",
     f"Close-to-close wins (RMSE {ST['discrete_m5']['rmse_pct']['close_to_close']:.2f}) and every range "
     "estimator reads low, the wick-only estimator most (bias "
     f"{ST['discrete_m5']['bias_pct']['wick']:+.2f} points), because five recorded points miss most of the "
     "travel that the range exists to record."),
    ("Thin or deceptive days.",
     f"Close-to-close wins again (RMSE {ST['flat_deceptive']['rmse_pct']['close_to_close']:.2f}). "
     f"Garman-Klass is worst (bias {ST['flat_deceptive']['bias_pct']['garman_klass']:+.2f} points) because a "
     "zero recorded range removes exactly the input it weights most heavily."),
]:
    S.append(Paragraph(f"<b>{head}</b> {txt}", body))
S.append(Paragraph(
    f"The designed combination behaves as intended across the six rows: never the winner, and never the "
    f"worst. Its largest error is under intraday jumps (RMSE {ST['intraday_jumps']['rmse_pct']['designed']:.2f}), "
    "and under overnight gaps its 20 percent Yang-Zhang weight cuts the Parkinson-style miss roughly in "
    f"half relative to Garman-Klass (bias {ST['overnight_gaps']['bias_pct']['designed']:+.2f} against "
    f"{ST['overnight_gaps']['bias_pct']['garman_klass']:+.2f} points). A blend trades the best clean-data "
    "score for protection against the faults that hurt most.", body))
S.append(caption("Figure 6: Estimator bias under each stress scenario"))
S.append(img("stress_bias.png"))
S.append(expl(
    "Bars below zero read low and bars above zero read high, in volatility points. The clean, gap and drift "
    "groups carry the information. On clean data every bar is short, confirming that clean-data differences "
    "are about spread. In the gap group every bar except Yang-Zhang drops to about minus 4.5 points: a "
    "shared, structural miss, not noise. In the drift group close-to-close towers above zero while "
    "Rogers-Satchell sits on the line, showing the drift cancellation working exactly as designed. The "
    "sampling and thin-day groups sink below zero for every range estimator, because a range that was never "
    "recorded cannot be recovered by any formula."))

# ---------- 7. Alarm ----------
S.append(Paragraph("7. Efficiency is time: the volatility alarm", h1))
S.append(Paragraph(
    f"The alarm test asks how quickly each estimator notices a change in volatility. Each of 200 simulated "
    f"paths runs at 15 percent volatility for 40 days and then steps to 30 percent. From the shift onward, "
    f"each estimator uses only new-regime days, and the alarm fires when the estimate first reaches "
    f"{R['alarm']['threshold_pct']:.2f} percent, the geometric midpoint of the two levels. Confirmation "
    "requires three consecutive days at or above that level. A monitoring system built on a slow estimator "
    "does not merely report the shift late; it sizes risk on the old regime for every day of the delay.", body))
S.append(caption("Table 6: Alarm test results, 200 paths, shift from 15 to 30 percent"))
rows = [[LBL[k], f"{AL[k]['detection_rate_pct']:.0f}", f"{AL[k]['median_days_until_alarm']:.0f}",
         f"{AL[k]['mean_days_until_alarm']:.2f}", f"{AL[k]['median_days_to_confirm_extra']:.0f}"] for k in ORDER]
S.append(T(["Estimator", "Detection rate (%)", "Median days to alarm", "Mean days to alarm", "Median extra days to confirm"],
           rows, [3.6 * cm, 3.2 * cm, 3.4 * cm, 3.4 * cm, 3.8 * cm]))
S.append(expl(
    "Detection is not the problem: every estimator fires in every one of the 200 trials. Speed is the "
    f"difference. Garman-Klass, Yang-Zhang and the designed combination average {AL['garman_klass']['mean_days_until_alarm']:.2f} "
    f"to {AL['yang_zhang']['mean_days_until_alarm']:.2f} days, with a median of 1 day, while close-to-close "
    f"averages {AL['close_to_close']['mean_days_until_alarm']:.2f} days with a median of 2. Confirmation adds "
    "a median of 2 extra days for every estimator, which is the minimum the three-day rule allows once an "
    "estimate stays above the threshold, so the confirmation rule costs the same for all and does not "
    "change the ranking. Parkinson sits between the groups at "
    f"{AL['parkinson']['mean_days_until_alarm']:.2f} days, and the wick-only estimator is the slowest of the "
    f"range group at {AL['wick']['mean_days_until_alarm']:.2f} days."))
S.append(caption("Figure 7: Mean days of new-regime data before the alarm fires"))
S.append(img("alarm_timing.png"))
S.append(expl(
    "The chart restates the mean column of Table 6. The three leaders are level at about 1.3 days, and "
    "close-to-close stands apart at about 3.2 days. In a monitoring setting that gap is the practical cash "
    "value of the efficiency measured in Section 5: the same information, read from the full candle instead "
    "of the close alone, arrives about two days earlier. Two days is small against a 200-day estimation "
    "window and large against a risk limit that is checked daily."))

# ---------- 8. Wicks ----------
S.append(Paragraph("8. What a wick knows", h1))
S.append(Paragraph(
    f"The wicks are the parts of the range outside the open-to-close body: travel that was made and then "
    f"retraced inside the day. On 50,000 clean bars, wicks make up {WK['wick_share_of_range_pct']:.1f} "
    "percent of the average daily range. About half of everything the price travelled in a day was travelled "
    "and given back. That share is large enough to ask whether the wicks alone can carry a volatility "
    "estimate, and Section 4 included a wick-only estimator to answer the question directly.", body))
for b in [
    f"A variance estimator built from wick length alone, ignoring the body move entirely, reaches "
    f"{SB['wick']['relative_efficiency']:.2f} times close-to-close efficiency with RMSE {SB['wick']['rmse']:.2f} "
    f"points on the scoreboard, and reads {WK['wick_var_vol_pct']:.2f} percent against 20 percent true "
    "volatility on a large clean sample. The wicks carry real variance information.",
    f"Wick balance (upper wick minus lower wick, divided by range) has standard deviation {WK['lambda_std']:.2f} "
    f"and a correlation of {WK['lambda_corr_next_day_return']:+.3f} with the next day return on simulated "
    "data. Under the standard model, wick balance carries no directional information about the next day. It "
    "measures the size of travel, not the direction of the next move.",
    f"Under intraday jumps the wick share of the range falls to {WK['wick_share_jump_pct']:.1f} percent, "
    "because a jump that stays in the price adds to the body rather than to retraced travel. A falling wick "
    "share is therefore itself a signal that the day type has changed.",
    f"As a benchmark, realised variance from the full intraday path reads {WK['realized_experiment']['realized']:.2f} "
    f"percent against 20 percent true volatility, while bar estimators computed from grid bars on the same "
    f"paths read between {WK['realized_experiment']['garman_klass']:.2f} percent and "
    f"{WK['realized_experiment']['close_to_close']:.2f} percent. The gap between the path-based figure and "
    "the grid-bar figures is the grid understatement that the exact simulator was built to remove.",
]:
    S.append(Paragraph(b, bullet, bulletText="-"))
S.append(Paragraph(
    "The wick result cuts in one direction only. Wicks are information about variance, and a desk that "
    "ignores them discards about half of the recorded travel of every day. Wicks are not information about "
    "direction, and any reading of wick shape as a forecast of the next day goes beyond what the standard "
    "model, and the simulation built on it, can support.", body))

# ---------- 9. Desk ----------
S.append(Paragraph("9. The desk applied to six TSX REITs", h1))
S.append(Paragraph(
    "The desk turns the simulation results into fixed rules for real data. The rules are applied in order, "
    "and the first rule that matches decides the estimator:", body))
for b in [
    "Yang-Zhang when zero-range days exceed 5 percent of the sample, because a high count of zero ranges "
    "marks thin or faulty prints and an overnight component is needed.",
    "Yang-Zhang when the overnight share of variance exceeds 25 percent, because range estimators that "
    "ignore the overnight move would miss more than a quarter of the variance (Section 6, gap row).",
    "Rogers-Satchell when drift is large relative to daily volatility, because drift is the fault it is "
    "built to cancel.",
    "Garman-Klass otherwise, because it is the most efficient estimator when none of the fault conditions "
    "is present.",
]:
    S.append(Paragraph(b, bullet, bulletText="-"))
S.append(Paragraph(
    "The desk was applied to daily open, high, low and close data for six TSX-listed real estate investment "
    "trusts from 30 October 2023 to 30 October 2026, 755 trading days each, from Yahoo Finance. The alarm "
    "check on real data uses a rolling 60-day Yang-Zhang estimate against 1.5 times its first-year median "
    "level. The section is diagnostics only. A volatility estimate describes how much a price has moved; "
    "the section gives no view on whether any stock should be bought or sold.", body))
S.append(caption("Table 7: Desk results for six TSX REITs, 30 October 2023 to 30 October 2026"))
rows = []
for sym, b in RE.items():
    rows.append([sym, f"{b['vols_pct']['close_to_close']:.2f}", f"{b['vols_pct']['garman_klass']:.2f}",
                 f"{b['vols_pct']['yang_zhang']:.2f}", f"{b['overnight_share_pct']:.1f}%",
                 LBL[b["recommended"]], b["alarm_date"] or "No alarm"])
S.append(T(["Symbol", "Close-to-close (%)", "Garman-Klass (%)", "Yang-Zhang (%)", "Overnight share", "Recommended", "Alarm"],
           rows, [2.5 * cm, 2.9 * cm, 2.7 * cm, 2.6 * cm, 2.4 * cm, 2.7 * cm, 2.4 * cm]))
S.append(expl(
    "Three findings stand out from the table. First, Allied Properties REIT sits in a different volatility "
    f"class from the other five: close-to-close volatility of {RE['AP.UN.TO']['vols_pct']['close_to_close']:.2f} "
    f"percent against {RE['SRU.UN.TO']['vols_pct']['close_to_close']:.2f} to "
    f"{RE['GRT.UN.TO']['vols_pct']['close_to_close']:.2f} percent for the rest. Second, overnight moves matter "
    f"for these stocks: the overnight share of variance runs from "
    f"{min(b['overnight_share_pct'] for b in RE.values()):.1f} percent to "
    f"{max(b['overnight_share_pct'] for b in RE.values()):.1f} percent, which is why Yang-Zhang reads above "
    "the intraday-only estimators for every stock. Third, alarms cluster in two patterns: a shared April "
    "2025 rise for Granite and SmartCentres, and a single-stock event at Allied Properties in November "
    "2025. The paragraphs after the figures take each stock in turn."))
S.append(caption("Figure 8: Rolling 60-day Garman-Klass volatility for the six REITs, computed from the saved daily data"))
S.append(img("reit_rolling_gk.png"))
S.append(expl(
    "Each line is a rolling 60-day Garman-Klass estimate, computed from the daily open, high, low and close "
    "data saved in the project data folder, so the figure shows how volatility moved through the sample "
    "rather than only where it ended. Most lines move together and rise around April 2025, matching the two "
    "alarm dates in Table 7. The Allied Properties line separates from the group during the second half of "
    "the sample and stays separated, which is the visual form of the regime change the desk flagged. The "
    "remaining five lines end the sample in a band between roughly 13 and 22 percent, close to the levels "
    "where they began."))
S.append(caption("Figure 9: Annualised volatility by estimator for the six REITs"))
S.append(img("reit_vols.png"))
S.append(expl(
    "The grouped bars compare the full-sample estimates behind Table 7. For five of the six stocks the five "
    "estimators agree within a few points, and the choice of estimator is a refinement. Allied Properties "
    "is the exception: close-to-close and Yang-Zhang read near 38 to 39 percent while the intraday range "
    "estimators read near 29 percent. A gap of that size between the overnight-counting and intraday-only "
    "estimators is the signature of a stock whose moves happen largely outside the trading day, and it is "
    "exactly the condition the second desk rule exists to catch."))
S.append(Paragraph("Stock by stock", h2))
S.append(Paragraph(
    f"<b>Canadian Apartment Properties REIT (CAR.UN.TO).</b> Garman-Klass is recommended. Overnight share is "
    f"{RE['CAR.UN.TO']['overnight_share_pct']:.1f} percent, zero-range days are absent, and no alarm fired. "
    f"Yang-Zhang volatility eased from {RE['CAR.UN.TO']['yz_first_half_pct']:.1f} percent in the first half "
    f"of the sample to {RE['CAR.UN.TO']['yz_second_half_pct']:.1f} percent in the second half, so the stock "
    "ends the sample calmer than it began.", body))
S.append(Paragraph(
    f"<b>RioCan REIT (REI.UN.TO).</b> Garman-Klass is recommended on the same clean profile: overnight share "
    f"{RE['REI.UN.TO']['overnight_share_pct']:.1f} percent and no alarm. The Yang-Zhang halves fall from "
    f"{RE['REI.UN.TO']['yz_first_half_pct']:.1f} percent to {RE['REI.UN.TO']['yz_second_half_pct']:.1f} "
    "percent, the largest easing among the four Garman-Klass names.", body))
S.append(Paragraph(
    f"<b>Choice Properties REIT (CHP.UN.TO).</b> Garman-Klass is recommended. Volatility is the second "
    f"lowest in the group on close-to-close ({RE['CHP.UN.TO']['vols_pct']['close_to_close']:.2f} percent), "
    f"the halves are nearly level ({RE['CHP.UN.TO']['yz_first_half_pct']:.1f} and "
    f"{RE['CHP.UN.TO']['yz_second_half_pct']:.1f} percent), and no alarm fired. The profile is the most "
    "stable in the set.", body))
S.append(Paragraph(
    f"<b>SmartCentres REIT (SRU.UN.TO).</b> Garman-Klass is recommended, and the stock is the quietest in "
    f"the group on close-to-close ({RE['SRU.UN.TO']['vols_pct']['close_to_close']:.2f} percent). The single "
    f"alarm, on {RE['SRU.UN.TO']['alarm_date']}, belongs to the April 2025 market-wide rise rather than to a "
    f"stock-specific change: the Yang-Zhang halves fall across the sample, from "
    f"{RE['SRU.UN.TO']['yz_first_half_pct']:.1f} percent to {RE['SRU.UN.TO']['yz_second_half_pct']:.1f} percent.", body))
S.append(Paragraph(
    f"<b>Granite REIT (GRT.UN.TO).</b> Yang-Zhang is recommended because the overnight share is "
    f"{RE['GRT.UN.TO']['overnight_share_pct']:.1f} percent, just above the 25 percent rule. The case is "
    "borderline and is reported as such: a share a fraction lower would have selected Garman-Klass, and the "
    f"full-sample estimates differ by about 3.4 points ({RE['GRT.UN.TO']['vols_pct']['yang_zhang']:.2f} "
    f"percent against {RE['GRT.UN.TO']['vols_pct']['garman_klass']:.2f} percent). The alarm on "
    f"{RE['GRT.UN.TO']['alarm_date']} matches the April 2025 market-wide rise.", body))
S.append(Paragraph(
    f"<b>Allied Properties REIT (AP.UN.TO).</b> Yang-Zhang is recommended because the overnight share is "
    f"{RE['AP.UN.TO']['overnight_share_pct']:.1f} percent, far above the 25 percent rule. Yang-Zhang "
    f"volatility rose from {RE['AP.UN.TO']['yz_first_half_pct']:.1f} percent in the first half of the sample "
    f"to {RE['AP.UN.TO']['yz_second_half_pct']:.1f} percent in the second half, and the desk alarm fired on "
    f"{RE['AP.UN.TO']['alarm_date']}. The stock is the one clear regime change in the sample, and the "
    "intraday-only estimators understate its movement by about 9 points because so much of the move happens "
    "overnight.", body))

# ---------- 10. Limitations ----------
S.append(Paragraph("10. Limitations", h1))
for b in [
    "The simulator assumes Brownian motion with constant volatility inside each day. Real prices show "
    "volatility that changes inside the day, opening and closing effects, and price steps set by the tick "
    "size. None of those features is modelled, so clean-data scores are best cases.",
    "The stress tests change one feature at a time. Real data changes several at once, so real-world "
    "estimator errors will be larger than the clean scoreboard suggests and will not match any single "
    "stress row.",
    "The drift stress uses an extreme drift, equal to one full daily standard deviation per day, to expose "
    "the direction of failure. Real trends are weaker, and the drift row overstates the practical size of "
    "the close-to-close error.",
    "The alarm test uses a large and sudden shift, from 15 to 30 percent. Smaller or gradual shifts take "
    "longer to detect for every estimator, and the two-day advantage should be read as a ranking, not as a "
    "promise for real-time monitoring.",
    "The wick-only estimator rests on a calibration constant measured under the same model that generated "
    "the test data. Its efficiency figure is therefore a statement about the model world first and about "
    "markets only by extension.",
    "The REIT results depend on Yahoo Finance daily bars, which are recorded to the traded tick and can "
    "contain vendor prints for thin days. The desk rules treat those prints as data, not as ground truth. "
    "The rolling lines in Figure 8 use Garman-Klass for all six stocks for comparability, including the "
    "two stocks where the desk recommends Yang-Zhang.",
    "Efficiency figures are relative to the close-to-close estimator as defined in the project, without "
    "mean adjustment. A mean-adjusted close-to-close estimator would narrow the drift result and slightly "
    "change the efficiency ratios.",
]:
    S.append(Paragraph(b, bullet, bulletText="-"))

# ---------- 11. Conclusion ----------
S.append(Paragraph("11. Conclusion", h1))
S.append(Paragraph(
    f"A candlestick knows the travel of the day, and the travel is worth days. Measured on a certified "
    f"simulator, Garman-Klass reads volatility with {SB['garman_klass']['relative_efficiency']:.2f} times "
    f"the efficiency of close-to-close and detects a volatility shift about two days sooner, but only while "
    "its assumptions hold. The stress tests show the ranking reversing as soon as gaps, jumps, drift, coarse "
    "sampling or thin trading enter the data. The defensible working method is therefore not a favourite "
    "estimator but the desk in Section 9: profile the data first, then let the overnight share, the "
    "zero-range share and the drift decide which estimator to trust. Applied to six TSX REITs, that method "
    "gives a stated estimator and a stated reason for each stock, and flags the one clear regime change in "
    "the sample, at Allied Properties REIT in late 2025. The designed combination is the fallback for data "
    "that has not been profiled: second on clean data, never the worst under stress.", body))

# ---------- Appendix ----------
S.append(PageBreak())
S.append(Paragraph("Appendix A: Full scoreboard at all three volatility levels", h1))
S.append(Paragraph(
    "Table 8 gives the complete scoreboard behind Table 4. Crossover days are the same at all three levels "
    "because relative efficiency is level-independent in the simulation design, so one crossover column is "
    "shown.", body))
S.append(caption("Table 8: Full scoreboard: RMSE and relative efficiency at 15, 20 and 30 percent true volatility"))
rows = []
for k in ORDER:
    rows.append([LBL[k],
                 f"{R['scoreboard']['0.15']['stats'][k]['rmse']:.2f}",
                 f"{R['scoreboard']['0.20']['stats'][k]['rmse']:.2f}",
                 f"{R['scoreboard']['0.30']['stats'][k]['rmse']:.2f}",
                 f"{R['scoreboard']['0.15']['stats'][k]['relative_efficiency']:.2f}x",
                 f"{R['scoreboard']['0.20']['stats'][k]['relative_efficiency']:.2f}x",
                 f"{R['scoreboard']['0.30']['stats'][k]['relative_efficiency']:.2f}x",
                 f"{CD[k]:.0f}"])
S.append(T(["Estimator", "RMSE 15%", "RMSE 20%", "RMSE 30%", "Efficiency 15%", "Efficiency 20%", "Efficiency 30%", "Crossover days"],
           rows, [3.2 * cm, 2.0 * cm, 2.0 * cm, 2.0 * cm, 2.3 * cm, 2.3 * cm, 2.3 * cm, 2.3 * cm]))
S.append(expl(
    "RMSE scales with the volatility level for every estimator, roughly in proportion: the close-to-close "
    "RMSE at 30 percent is almost exactly double its RMSE at 15 percent. Relative efficiency does not move "
    "with the level, which confirms that the estimator ranking is a property of the information each "
    "estimator uses, not of the test setting. The Garman-Klass row is lowest on RMSE and highest on "
    "efficiency at all three levels, and the designed combination is second at all three levels, so the "
    "main-text focus on the 20 percent case loses nothing."))
S.append(Paragraph("Methods and reproducibility", h1))
S.append(Paragraph(
    "Python package candlestick_vol (23 functions across 7 modules, one module per part of the study), with "
    "numpy, pandas, matplotlib, openpyxl, reportlab, nbformat and yfinance. Seed 42 for every simulation. "
    "Yahoo Finance lists these REITs with a dash in the symbol (for example CAR-UN.TO); report tables use "
    "the standard dot form (CAR.UN.TO). All figures in the report, workbook, dashboard, notebook and README "
    "come from one computation run stored in data/results.json, and the rolling volatility lines in Figure 8 "
    "are computed from the saved daily price files in the data folder. Unit tests: 19 tests, all passing, "
    "including the simulator moment certification test at a 2 percent tolerance.", body))

doc = SimpleDocTemplate(str(ROOT / "reports" / "Candlestick_Volatility_Report.pdf"),
                        pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                        topMargin=1.7 * cm, bottomMargin=1.9 * cm,
                        title="What a Candlestick Actually Knows")
doc.build(S, canvasmaker=NumberedCanvas)
import subprocess
out = subprocess.run(["pdfinfo", str(ROOT / "reports" / "Candlestick_Volatility_Report.pdf")],
                     capture_output=True, text=True).stdout
print([ln for ln in out.splitlines() if ln.startswith("Pages")])
