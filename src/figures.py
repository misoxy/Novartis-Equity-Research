"""Charts for the notebooks and the research report (saved to figures/)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
PROC = ROOT / "data" / "processed"
DATA = ROOT / "data"

BLUE, ORANGE, AQUA, YELLOW, GREY = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#8a8984"
LIGHT_BLUE = "#b7d3f6"
INK, INK2 = "#0b0b0b", "#52514e"

plt.rcParams.update({
    "font.family": "Arial", "font.size": 10, "axes.edgecolor": "#c3c2b7", "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#ecebe7", "grid.linewidth": 0.8, "figure.dpi": 150,
    "savefig.bbox": "tight", "axes.titleweight": "bold", "axes.titlesize": 11, "legend.frameon": False,
})


def _source(fig, text):
    fig.text(0, -0.03, text, fontsize=8, color=GREY)


def pluvicto_quarterly():
    q = pd.read_csv(DATA / "pluvicto_quarterly_sales.csv")
    fig, ax = plt.subplots(figsize=(7, 3.8))
    x = np.arange(len(q))
    us = q["us"].fillna(0)
    row = q["rest_of_world"].fillna(0)
    known = q["us"].notna()
    ax.bar(x[known], us[known], color=BLUE, width=0.62, label="United States")
    ax.bar(x[known], row[known], bottom=us[known], color=LIGHT_BLUE, width=0.62, label="Rest of world",
           edgecolor="white", linewidth=1)
    ax.bar(x[~known], q["total"][~known], color="#d9d8d3", width=0.62, label="Total (split not disclosed)")
    for i, t in enumerate(q["total"]):
        ax.text(i, t + 12, f"{t:,.0f}", ha="center", fontsize=8, color=INK)
    ax.axhline(500, color=ORANGE, linewidth=1.2, linestyle="--")
    ax.text(-0.3, 512, "US plateau ~USD 500 m a quarter", color=INK, fontsize=8, ha="left", va="bottom")
    ax.set_xticks(x, q["quarter"])
    ax.set_ylabel("Net sales (USD m)")
    ax.set_title("Pluvicto quarterly sales: US flat since Q4 2025, growth now ex-US")
    ax.legend(loc="upper left", fontsize=8, bbox_to_anchor=(0, 0.93))
    ax.set_ylim(0, 760)
    _source(fig, "Source: Novartis quarterly reports Q1 2025 to Q3 2026. Q3 2025 US derived from the reported +9% growth.")
    fig.savefig(FIG / "pluvicto_quarterly_sales.png")
    plt.close(fig)


def pluvicto_capacity(scenario="base"):
    p = pd.read_csv(PROC / f"pluvicto_forecast_{scenario}.csv", index_col=0)
    p.columns = p.columns.astype(int)
    yrs = p.columns
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.plot(yrs, p.loc["us_dose_demand"].astype(float) / 1000, color=ORANGE, linewidth=2, label="Dose demand")
    ax.plot(yrs, p.loc["us_treatment_capacity"].astype(float) / 1000, color=GREY, linewidth=2, linestyle="--", label="Treatment capacity")
    ax.plot(yrs, p.loc["us_mfg_capacity"].astype(float) / 1000, color=AQUA, linewidth=2, linestyle=":", label="Manufacturing capacity (Pluvicto share)")
    ax.fill_between(yrs, 0, p.loc["us_doses_delivered"].astype(float) / 1000, color=LIGHT_BLUE, alpha=0.6, label="Doses delivered")
    ax.set_ylabel("US doses per year (thousands)")
    ax.set_title(f"US Pluvicto doses, {scenario} case: treatment capacity, not manufacturing, is the limit")
    ax.legend(fontsize=8, loc="center right")
    ax.set_ylim(0, 240)
    ax.set_xticks(yrs, [f"{y}E" for y in yrs], fontsize=8)
    _source(fig, "Source: author's patient and capacity model (src/model.py). Manufacturing from Novartis's >250,000-dose network at 80% utilisation and 80% Pluvicto allocation.")
    fig.savefig(FIG / f"pluvicto_capacity_{scenario}.png")
    plt.close(fig)


def pluvicto_scenarios():
    fig, ax = plt.subplots(figsize=(7, 3.8))
    for s, col in [("bear", GREY), ("base", BLUE), ("bull", ORANGE)]:
        p = pd.read_csv(PROC / f"pluvicto_forecast_{s}.csv", index_col=0)
        p.columns = p.columns.astype(int)
        v = p.loc["total_revenue"].astype(float) / 1000
        ax.plot(p.columns, v, color=col, linewidth=2, label=s.capitalize())
        ax.text(p.columns[-1] + 0.15, v.iloc[-1], f"{s.capitalize()} {v.max():.1f}", color=INK, fontsize=8, va="center")
    ax.axhline(5, color=INK, linewidth=1, linestyle=":")
    ax.text(2026, 5.1, "Management: USD 5 bn+ peak", fontsize=8, color=INK)
    ax.set_ylabel("Pluvicto net sales (USD bn)")
    ax.set_title("Pluvicto revenue by scenario: only the bull case reaches USD 5 bn")
    ax.legend(fontsize=8, loc="upper left")
    ax.set_xlim(2025.7, 2036.3)
    _source(fig, "Labels show peak sales (USD bn). Source: author's model; management guidance from Novartis investor communications.")
    fig.savefig(FIG / "pluvicto_revenue_scenarios.png")
    plt.close(fig)


def group_revenue(scenario="base"):
    b = pd.read_csv(PROC / f"brand_forecast_{scenario}.csv", index_col=0)
    b.columns = b.columns.astype(int)
    b = b.drop("Total net sales")
    groups = {
        "Kisqali, Cosentyx, Kesimpta": ["Kisqali", "Cosentyx", "Kesimpta"],
        "Pluvicto": ["Pluvicto"],
        "Other launch brands": ["Scemblix", "Leqvio", "Fabhalta", "Zolgensma Group", "Rhapsido"],
        "Mature and declining": ["Entresto", "Ilaris", "Jakavi", "Xolair", "Lutathera", "Promacta/Revolade", "Tasigna", "Remaining portfolio"],
        "Risk-adjusted pipeline": ["Risk-adjusted pipeline"],
    }
    colors = [BLUE, ORANGE, AQUA, "#d9d8d3", YELLOW]
    fig, ax = plt.subplots(figsize=(7.2, 4))
    bottom = np.zeros(len(b.columns))
    for (name, members), col in zip(groups.items(), colors):
        vals = b.loc[members].sum().values / 1000
        ax.bar(b.columns, vals, bottom=bottom, color=col, width=0.7, label=name, edgecolor="white", linewidth=1)
        bottom += vals
    for x, t in zip(b.columns, bottom):
        ax.text(x, t + 0.6, f"{t:.0f}", ha="center", fontsize=8, color=INK)
    ax.set_ylabel("Net sales (USD bn)")
    ax.set_title(f"Group sales, {scenario} case: the post-2030 exclusivity cliff outweighs Pluvicto")
    ax.legend(fontsize=7.5, loc="upper right", ncol=2)
    ax.set_xticks(b.columns, [f"{y}E" for y in b.columns], fontsize=8)
    ax.set_ylim(0, bottom.max() * 1.25)
    _source(fig, "Source: author's brand-level model. Exclusivity dates from Novartis 2025 Form 20-F.")
    fig.savefig(FIG / f"group_revenue_{scenario}.png")
    plt.close(fig)


def football_field():
    sc = pd.read_csv(PROC / "valuation_scenarios.csv").set_index("scenario")
    sens = pd.read_csv(PROC / "dcf_sensitivity_wacc_growth.csv", index_col=0)
    summary = json.loads((PROC / "model_summary.json").read_text())
    bars = [
        ("Scenarios (bear to bull)", sc.loc["Bear", "value_per_share"], sc.loc["Bull", "value_per_share"]),
        ("Base case, WACC 6.9-8.2% and g 1-3%", sens.values.min(), sens.values.max()),
        ("Pluvicto bear to bull, rest of company base", sc.loc["Pluvicto bear only", "value_per_share"], sc.loc["Pluvicto bull only", "value_per_share"]),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    for i, (lab, lo, hi) in enumerate(bars):
        ax.barh(i, hi - lo, left=lo, color=LIGHT_BLUE if i else BLUE, height=0.5)
        ax.text(lo - 2, i, f"{lo:.0f}", ha="right", va="center", fontsize=8, color=INK)
        ax.text(hi + 2, i, f"{hi:.0f}", ha="left", va="center", fontsize=8, color=INK)
    ax.set_yticks(range(len(bars)), [b[0] for b in bars], fontsize=8)
    ax.invert_yaxis()
    ax.axvline(summary["share_price"], color=ORANGE, linewidth=2)
    ax.text(summary["share_price"] + 1.5, 2.45, f"Price {summary['share_price']:.2f}", color=INK, fontsize=8)
    ax.axvline(summary["base_value_per_share"], color=INK, linewidth=1.2, linestyle="--")
    ax.text(summary["base_value_per_share"] - 1.5, -0.42, f"Base {summary['base_value_per_share']:.0f}", color=INK, fontsize=8, ha="right")
    ax.set_xlabel("Value per share (USD)")
    ax.set_title("Valuation range: the share price sits near the top of the bull case", pad=12)
    ax.set_xlim(40, 190)
    _source(fig, "Source: author's DCF. Price is the NYSE close on 27 November 2026.")
    fig.savefig(FIG / "valuation_football_field.png")
    plt.close(fig)


def historical():
    m = pd.read_csv(PROC / "historical_metrics.csv", index_col=0)
    cols = ["fy2023", "fy2024", "fy2025"]
    fig, ax1 = plt.subplots(figsize=(7, 3.6))
    ax1.bar([0, 1, 2], m.loc["net_sales", cols].astype(float) / 1000, color=LIGHT_BLUE, width=0.55, label="Net sales (USD bn)")
    for i, v in enumerate(m.loc["net_sales", cols].astype(float) / 1000):
        ax1.text(i, v + 0.8, f"{v:.1f}", ha="center", fontsize=8, color=INK)
    ax1.set_ylabel("Net sales (USD bn)")
    ax1.set_ylim(0, 70)
    ax1.set_xticks([0, 1, 2], ["FY2023", "FY2024", "FY2025"])
    ax1.set_title("Net sales and margins, FY2023 to FY2025")
    lab = {"operating_margin_ifrs": "IFRS operating margin", "core_operating_margin": "Core operating margin", "fcf_margin": "FCF margin"}
    txt = []
    for k, v in lab.items():
        vals = m.loc[k, cols].astype(float)
        txt.append(f"{v}: " + ", ".join("n/a" if np.isnan(x) else f"{x:.0%}" for x in vals))
    ax1.text(0.02, 0.97, "\n".join(txt), transform=ax1.transAxes, va="top", fontsize=8, color=INK)
    _source(fig, "Source: Novartis 2025 Form 20-F and Q4 2025 report. Continuing operations.")
    fig.savefig(FIG / "historical_sales_margins.png")
    plt.close(fig)


def make_all():
    pluvicto_quarterly()
    pluvicto_capacity("base")
    pluvicto_capacity("bull")
    pluvicto_scenarios()
    group_revenue("base")
    football_field()
    historical()


if __name__ == "__main__":
    make_all()
