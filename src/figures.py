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

NAVY, MID, LIGHT, PALE, GREY = "#1f3a5f", "#5b7aa0", "#a9b9cf", "#dfe6ef", "#8a94a3"
BLUE, LIGHT_BLUE = NAVY, LIGHT
INK, INK2 = "#1a1f2b", "#5a6475"

plt.rcParams.update({
    "font.family": "Arial", "font.size": 10, "axes.edgecolor": "#c5ccd6", "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#eef1f5", "grid.linewidth": 0.8, "figure.dpi": 150,
    "savefig.bbox": "tight", "axes.titleweight": "bold", "axes.titlesize": 10.5, "axes.titlelocation": "left", "legend.frameon": False,
})


def _source(fig, text, y=-0.03):
    fig.text(0, y, text, fontsize=8, color=GREY)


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
    ax.bar(x[~known], q["total"][~known], color=PALE, width=0.62, label="Total (split not disclosed)")
    for i, t in enumerate(q["total"]):
        ax.text(i, t + 12, f"{t:,.0f}", ha="center", fontsize=8, color=INK)
    ax.axhline(500, color=INK2, linewidth=1, linestyle="--")
    ax.text(-0.3, 512, "US sales about USD 500 m a quarter since Q4 2025", color=INK, fontsize=8, ha="left", va="bottom")
    ax.set_xticks(x, q["quarter"])
    ax.set_ylabel("Net sales (USD m)")
    ax.set_title("Pluvicto quarterly sales (USD m): US flat since Q4 2025, growth now outside the US")
    ax.legend(loc="upper left", fontsize=8, bbox_to_anchor=(0, 0.93))
    ax.set_ylim(0, 760)
    _source(fig, "Source: Novartis quarterly reports Q1 2025 to Q3 2026. Q3 2025 US derived from the reported +9% growth.")
    fig.savefig(FIG / "pluvicto_quarterly_sales.png")
    plt.close(fig)


def pluvicto_capacity(scenario="base"):
    p = pd.read_csv(PROC / f"pluvicto_forecast_{scenario}.csv", index_col=0)
    p.columns = p.columns.astype(int)
    yrs = p.columns
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(7.4, 3.4), sharey=False)
    ax.plot(yrs, p.loc["us_dose_demand"].astype(float) / 1000, color=NAVY, linewidth=2, label="US dose demand")
    ax.plot(yrs, p.loc["us_treatment_capacity"].astype(float) / 1000, color=INK2, linewidth=1.4, linestyle="--", label="US treatment capacity")
    ax.fill_between(yrs, 0, p.loc["us_doses_delivered"].astype(float) / 1000, color=PALE, label="US doses delivered")
    ax.set_title("United States (thousand doses)")
    ax.legend(fontsize=7, loc="upper left")
    ax2.plot(yrs, p.loc["global_dose_demand"].astype(float) / 1000, color=NAVY, linewidth=2, label="Global Pluvicto demand")
    ax2.plot(yrs, p.loc["mfg_capacity_pluvicto"].astype(float) / 1000, color=INK2, linewidth=1.4, linestyle="--", label="RLT capacity available to Pluvicto")
    ax2.set_title("Global (thousand doses)")
    ax2.legend(fontsize=7, loc="upper left")
    for a_ in (ax, ax2):
        a_.set_xticks(yrs[::2], [f"{y}E" for y in yrs[::2]], fontsize=7.5)
        a_.set_ylim(0, None)
    ax.set_ylim(0, max(p.loc["us_treatment_capacity"].astype(float).max(), p.loc["us_dose_demand"].astype(float).max()) / 1000 * 1.15)
    ax2.set_ylim(0, max(p.loc["mfg_capacity_pluvicto"].astype(float).max(), p.loc["global_dose_demand"].astype(float).max()) / 1000 * 1.3)
    fig.suptitle(f"Pluvicto doses against capacity, {scenario} case", x=0.01, ha="left", fontsize=10.5, fontweight="bold")
    fig.tight_layout()
    _source(fig, "Source: author's model. Global capacity: Novartis's >250,000-dose RLT network (all sites, all RLTs) plus two new US sites, at the scenario's utilisation and Pluvicto share.")
    fig.savefig(FIG / f"pluvicto_capacity_{scenario}.png")
    plt.close(fig)


def pluvicto_scenarios():
    fig, ax = plt.subplots(figsize=(7, 3.8))
    for s, col in [("bear", LIGHT), ("base", NAVY), ("bull", MID)]:
        p = pd.read_csv(PROC / f"pluvicto_forecast_{s}.csv", index_col=0)
        p.columns = p.columns.astype(int)
        v = p.loc["total_revenue"].astype(float) / 1000
        ax.plot(p.columns, v, color=col, linewidth=2, label=s.capitalize())
        ax.text(p.columns[-1] + 0.15, v.iloc[-1], f"{s.capitalize()} {v.max():.1f}", color=INK, fontsize=8, va="center")
    ax.axhline(5, color=INK, linewidth=1, linestyle=":")
    ax.text(2026, 5.1, "Management: USD 5 bn+ peak", fontsize=8, color=INK)
    ax.set_ylabel("Pluvicto net sales (USD bn)")
    ax.set_title("Pluvicto net sales by scenario (USD bn): only the bull case reaches USD 5 bn")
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
    colors = [NAVY, "#3b5b82", MID, PALE, LIGHT]
    fig, ax = plt.subplots(figsize=(7.2, 4))
    bottom = np.zeros(len(b.columns))
    for (name, members), col in zip(groups.items(), colors):
        vals = b.loc[members].sum().values / 1000
        ax.bar(b.columns, vals, bottom=bottom, color=col, width=0.7, label=name, edgecolor="white", linewidth=1)
        bottom += vals
    for x, t in zip(b.columns, bottom):
        ax.text(x, t + 0.6, f"{t:.0f}", ha="center", fontsize=8, color=INK)
    ax.set_ylabel("Net sales (USD bn)")
    cons = pd.read_csv(PROC / "consensus_comparison.csv")
    ct = cons[cons.line == "Total net sales"]
    ax.scatter(ct.year, ct.consensus_usd_bn, marker="D", color=INK, s=22, zorder=5, label="Bloomberg consensus")
    ax.set_title(f"Group net sales, {scenario} case (USD bn): the exclusivity cliff after 2031 is not replaced")
    ax.legend(fontsize=7.5, loc="upper right", ncol=2)
    ax.set_xticks(b.columns, [f"{y}E" for y in b.columns], fontsize=8)
    ax.set_ylim(0, bottom.max() * 1.25)
    _source(fig, "Source: author's brand-level model; exclusivity dates from the 2025 Form 20-F; consensus as shown in Meet Novartis Management 2026, slide 15.")
    fig.savefig(FIG / f"group_revenue_{scenario}.png")
    plt.close(fig)


def football_field():
    sc = pd.read_csv(PROC / "valuation_scenarios.csv").set_index("scenario")
    sens = pd.read_csv(PROC / "dcf_sensitivity_wacc_growth.csv", index_col=0)
    summary = json.loads((PROC / "model_summary.json").read_text())
    bars = [
        ("Bear to bull scenarios", sc.loc["Bear", "value_per_share"], sc.loc["Bull", "value_per_share"], NAVY),
        ("Pluvicto bear to bull, rest of Novartis at base", sc.loc["Pluvicto bear only", "value_per_share"], sc.loc["Pluvicto bull only", "value_per_share"], MID),
        ("Base case, WACC 6.9-8.2% and growth 1-3%", sens.values.min(), sens.values.max(), LIGHT),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    ax.set_axisbelow(True)
    for i, (lab, lo, hi, col) in enumerate(bars):
        ax.barh(i, hi - lo, left=lo, color=col, height=0.5)
        ax.text(lo - 2, i, f"{lo:.0f}", ha="right", va="center", fontsize=8, color=INK)
        if hi > summary["share_price"] - 12:
            ax.text(hi - 2, i, f"{hi:.0f}", ha="right", va="center", fontsize=8, color=INK if col == LIGHT else "white")
        else:
            ax.text(hi + 2, i, f"{hi:.0f}", ha="left", va="center", fontsize=8, color=INK)
    ax.plot(summary["consensus_2035_value_per_share"], 3, marker="D", color=NAVY, markersize=6)
    ax.text(summary["consensus_2035_value_per_share"] + 2.5, 3, f"{summary['consensus_2035_value_per_share']:.0f}", va="center", fontsize=8, color=INK)
    ax.set_yticks(range(4), [b[0] for b in bars] + ["Base case with 2035 sales at consensus"], fontsize=8)
    ax.invert_yaxis()
    ax.axvline(summary["share_price"], color=INK, linewidth=1.2, linestyle="--")
    ax.text(summary["share_price"] + 1.5, -0.45, f"Price {summary['share_price']:.2f}", color=INK, fontsize=8)
    ax.set_xlabel("Value per share (USD)")
    ax.set_title("Value per share against the market price: the price is above every case", pad=10)
    ax.set_xlim(40, 190)
    _source(fig, "Source: author's DCF. Price is the NYSE close on 27 November 2026.", y=-0.1)
    fig.savefig(FIG / "valuation_football_field.png")
    plt.close(fig)


def historical():
    m = pd.read_csv(PROC / "historical_metrics.csv", index_col=0)
    cols = ["fy2023", "fy2024", "fy2025"]
    fig, ax1 = plt.subplots(figsize=(7, 3.6))
    ax1.bar([0, 1, 2], m.loc["net_sales", cols].astype(float) / 1000, color=LIGHT, width=0.55, label="Net sales (USD bn)")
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
