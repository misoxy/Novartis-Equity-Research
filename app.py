"""Novartis Equity Research: dashboard for Novartis AG (NYSE: NVS).

Five sections: Overview, Commercial Analysis, Financials & Valuation, Risks & Catalysts, Research & Data.
Every number comes from src/model.py and data/processed/ (written by src/build_outputs.py).

Run locally:  streamlit run app.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.model import SHARE_PRICE, YEARS, load_assumptions, pluvicto_forecast, run_scenario

ROOT = Path(__file__).resolve().parent
PROC = ROOT / "data" / "processed"
DATA = ROOT / "data"

NAVY, MID, LIGHT, PALE = "#1f3a5f", "#5b7aa0", "#a9b9cf", "#dfe6ef"
INK, INK_2, GRID, AXIS = "#1a1f2b", "#5a6475", "#eef1f5", "#c5ccd6"

st.set_page_config(page_title="Novartis Equity Research", layout="wide")
st.markdown(
    """
<style>
.block-container {padding-top: 2.2rem; max-width: 1280px;}
[data-testid="stMarkdownContainer"] h1 {font-size: 1.5rem; font-weight: 600; color: #1a1f2b; padding-bottom: 0.2rem;}
[data-testid="stMarkdownContainer"] h3 {font-size: 1.05rem; font-weight: 600; color: #1f3a5f; padding-top: 0.6rem;}
[data-testid="stMetricValue"] {font-size: 1.6rem; font-weight: 600; color: #1f3a5f;}
[data-testid="stMetricLabel"] p {font-size: 0.82rem; color: #5a6475;}
.view {border: 1px solid #dde2e9; border-left: 3px solid #1f3a5f; padding: 14px 18px; margin: 6px 0 14px 0; line-height: 1.55;}
.small {color: #5a6475; font-size: 0.85rem;}
</style>
""",
    unsafe_allow_html=True,
)


# Data
@st.cache_data
def load():
    def j(n):
        return json.loads((PROC / n).read_text())

    def c(n, **k):
        return pd.read_csv(PROC / n, **k)

    return {
        "summary": j("model_summary.json"), "wacc": j("wacc_summary.json"),
        "scenarios": c("valuation_scenarios.csv"), "sens": c("dcf_sensitivity_wacc_growth.csv", index_col=0),
        "reverse": c("reverse_dcf.csv"), "validation": c("pluvicto_validation.csv"),
        "fcf_rec": c("fcf_reconciliation_2025.csv"), "bridge": c("dcf_bridge_base.csv"),
        "terminal": c("terminal_checks.csv"), "consensus": c("consensus_comparison.csv"),
        "revisions": c("model_revisions_bridge.csv"), "hist": c("historical_metrics.csv", index_col=0),
        "betas": c("beta_estimates_nvs.csv"), "wacc_cmp": c("wacc_comparison.csv", index_col=0),
        "quarterly": pd.read_csv(DATA / "pluvicto_quarterly_sales.csv"),
        "clinical": pd.read_csv(DATA / "clinical_evidence.csv"), "catalysts": pd.read_csv(DATA / "catalysts.csv"),
        "assumptions": pd.read_csv(DATA / "assumptions.csv"), "brands_in": pd.read_csv(DATA / "brand_assumptions.csv"),
        "pipeline_in": pd.read_csv(DATA / "pipeline_assets.csv"), "sources": pd.read_csv(DATA / "sources.csv", dtype=str),
    }


@st.cache_data
def scenario(name: str, overrides: tuple = (), pluvicto_from: str | None = None):
    r = run_scenario(name, overrides=dict(overrides) or None, pluvicto_from=pluvicto_from)
    return r.pluvicto, r.brands, r.financials, {k: v for k, v in r.valuation.items() if k != "pv_by_year"}, r.pipeline


D = load()
S = D["summary"]
YRS = [f"{y}E" for y in YEARS]
SC = D["scenarios"].set_index("scenario")


def style(fig, h=340, pct=False, legend=True, yfmt=None):
    fig.update_layout(
        height=h, margin=dict(l=8, r=12, t=28, b=8), paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Arial, Helvetica, sans-serif", size=12, color=INK_2), showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, font=dict(size=11)),
        hoverlabel=dict(bgcolor="white", font_size=12),
    )
    fig.update_xaxes(showgrid=False, linecolor=AXIS, ticks="outside", tickcolor=AXIS)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=AXIS, tickformat=yfmt or (".0%" if pct else ",.0f"))
    return fig


def chart(fig, title, source=None, h=340, **k):
    st.markdown(f"**{title}**")
    st.plotly_chart(style(fig, h, **k), width="stretch", config={"displayModeBar": False})
    if source:
        st.caption(source)


def table(df, fmt=None, **k):
    st.dataframe(df.style.format(fmt) if fmt else df, hide_index=True, width="stretch", **k)


def downloads(key):
    files = [("Research report (PDF)", ROOT / "report" / "Novartis_Equity_Research.pdf", "application/pdf"),
             ("Valuation model (Excel)", ROOT / "financial_model" / "Novartis_Valuation.xlsx",
              "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
             ("Pitch deck (PowerPoint)", ROOT / "report" / "Novartis_Pitch_Deck.pptx",
              "application/vnd.openxmlformats-officedocument.presentationml.presentation")]
    cols = st.columns(3)
    for col, (label, path, mime) in zip(cols, files):
        if path.exists():
            col.download_button(label, path.read_bytes(), file_name=path.name, mime=mime, key=f"{key}_{path.name}",
                                width="stretch")


# Overview
def overview():
    st.markdown("# Novartis Equity Research")
    st.markdown('<div class="small">Novartis AG (NYSE: NVS). Share price and valuation date 27 November 2026. USD.</div>', unsafe_allow_html=True)
    st.write("")
    m = st.columns(4)
    m[0].metric("Market price", f"USD {S['share_price']:.2f}", border=True)
    m[1].metric("DCF fair value (base case)", f"USD {S['base_value_per_share']:.0f}", border=True)
    m[2].metric("Implied return", f"{S['base_value_per_share'] / S['share_price'] - 1:+.0%}", border=True)
    m[3].metric("Investment view", S["rating"], border=True)

    pl_range = S["pluvicto_bull_only_value"] - S["pluvicto_bear_only_value"]
    st.markdown(
        f"""<div class="view">
<b>{S['rating']}.</b> Our base-case DCF value of USD {S['base_value_per_share']:.0f} per share is
{1 - S['base_value_per_share'] / S['share_price']:.0%} below the market price, and the price is above our bull case (USD {S['bull_value']:.0f}).<br><br>
Kisqali, Cosentyx and Kesimpta lose US exclusivity between 2029 and 2031. The ten late-stage assets with multi-billion
peak sales guidance, plus remibrutinib in multiple sclerosis, add USD {S['pipeline_2035_base'] / 1000:.1f} bn of risk-adjusted sales by 2035,
which does not replace the loss. Group sales fall from USD {S['sales_2031_base'] / 1000:.0f} bn in 2031 to USD {S['sales_2035_base'] / 1000:.0f} bn in 2035
in our base case, against USD 64 bn in Bloomberg consensus.<br><br>
The price implies {S['implied_terminal_growth']:.1%} annual growth after 2035, or a discount rate of {S['implied_wacc']:.1%}
against our {S['wacc']:.2%}. With 2035 sales at consensus our value is USD {S['consensus_2035_value_per_share']:.0f}, still below the price.<br><br>
Pluvicto does not change the conclusion. Moving it from our bear to our bull case, with the rest of Novartis unchanged,
moves group value by USD {pl_range:.0f} per share.
</div>""",
        unsafe_allow_html=True,
    )

    sens = D["sens"]
    bars = [
        ("Bear to bull scenarios", SC.loc["Bear", "value_per_share"], SC.loc["Bull", "value_per_share"], NAVY),
        ("Pluvicto bear to bull, rest of Novartis at base", SC.loc["Pluvicto bear only", "value_per_share"], SC.loc["Pluvicto bull only", "value_per_share"], MID),
        ("Base case: WACC 6.9% to 8.2%, growth 1% to 3%", float(sens.values.min()), float(sens.values.max()), LIGHT),
    ]
    fig = go.Figure()
    for lab, lo, hi, col in bars:
        fig.add_trace(go.Bar(y=[lab], x=[hi - lo], base=[lo], orientation="h", marker_color=col, width=0.45, showlegend=False,
                             text=f"{lo:.0f} to {hi:.0f}", textposition="inside" if hi - lo > 25 else "outside", insidetextanchor="middle",
                             textfont=dict(color="white" if (col != LIGHT and hi - lo > 25) else INK), cliponaxis=False,
                             hovertemplate=f"{lab}: USD {lo:.0f} to {hi:.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(y=["Base case with 2035 sales at consensus"], x=[S["consensus_2035_value_per_share"]], mode="markers+text",
                             marker=dict(color=NAVY, size=11, symbol="diamond"), text=[f"{S['consensus_2035_value_per_share']:.0f}"],
                             textposition="middle right", showlegend=False, hovertemplate="USD %{x:.0f}<extra></extra>"))
    fig.add_vline(x=S["share_price"], line=dict(color=INK, width=1.5, dash="dash"))
    fig.add_annotation(x=S["share_price"], y=1.06, yref="paper", text=f"Price {S['share_price']:.0f}", showarrow=False, font=dict(color=INK, size=11))
    fig.update_yaxes(autorange="reversed", gridcolor="white")
    fig.update_xaxes(range=[40, 185], title="Value per share (USD)", showgrid=True, gridcolor=GRID)
    chart(fig, "Value per share under each case against the market price", h=270, legend=False,
          source="Source: project DCF model. Pluvicto-only rows run Pluvicto on bear or bull inputs with the rest of Novartis on base inputs.")
    st.markdown("**Downloads**")
    downloads("ov")


# Commercial Analysis
def commercial():
    st.markdown("# Commercial Analysis")
    st.markdown("### Pluvicto: what each outcome is worth to Novartis")
    rows = []
    for lab, key, peak_key in [("Pluvicto bear case", "Pluvicto bear only", "Pluvicto bear only"), ("Base case", "Base", "Base"),
                               ("Pluvicto bull case", "Pluvicto bull only", "Pluvicto bull only")]:
        rows.append({"Pluvicto inputs": lab, "Peak sales (USD bn)": SC.loc[peak_key, "pluvicto_peak"] / 1000,
                     "Peak year": int(SC.loc[peak_key, "pluvicto_peak_year"]), "2031E sales (USD bn)": SC.loc[peak_key, "pluvicto_2031"] / 1000,
                     "Group value per share (USD)": SC.loc[key, "value_per_share"],
                     "Change against base (USD)": SC.loc[key, "value_per_share"] - SC.loc["Base", "value_per_share"]})
    c1, c2 = st.columns([1.25, 1])
    with c1:
        table(pd.DataFrame(rows), {"Peak sales (USD bn)": "{:.1f}", "2031E sales (USD bn)": "{:.1f}", "Group value per share (USD)": "{:.1f}",
                                   "Change against base (USD)": "{:+.1f}"})
    with c2:
        st.markdown(
            f"The rest of Novartis is held at base inputs in every row. Pluvicto is worth about USD {S['pluvicto_value_per_share']:.0f} per share "
            f"({S['pluvicto_share_of_value']:.0%} of base value), and its full bear-to-bull range moves group value by "
            f"USD {S['pluvicto_bull_only_value'] - S['pluvicto_bear_only_value']:.0f}. The gap between our base value and the price is "
            f"USD {S['share_price'] - S['base_value_per_share']:.0f}."
        )

    c1, c2 = st.columns(2)
    with c1:
        q = D["quarterly"]
        fig = go.Figure()
        fig.add_trace(go.Bar(x=q["quarter"], y=q["us"], name="United States", marker_color=NAVY, hovertemplate="%{x}: USD %{y:,.0f} m<extra>US</extra>"))
        fig.add_trace(go.Bar(x=q["quarter"], y=q["rest_of_world"], name="Rest of world", marker_color=LIGHT,
                             hovertemplate="%{x}: USD %{y:,.0f} m<extra>Rest of world</extra>"))
        fig.add_trace(go.Bar(x=q["quarter"], y=np.where(q["us"].isna(), q["total"], np.nan), name="Total (split not disclosed)",
                             marker_color=PALE, hovertemplate="%{x}: USD %{y:,.0f} m<extra>Total</extra>"))
        fig.update_layout(barmode="stack")
        chart(fig, "Pluvicto quarterly sales (USD m)", "Source: Novartis quarterly reports. Reported actuals.", h=320)
    with c2:
        fig = go.Figure()
        for name, col, dash in [("bear", LIGHT, "dot"), ("base", NAVY, "solid"), ("bull", MID, "dash")]:
            p = pd.read_csv(PROC / f"pluvicto_forecast_{name}.csv", index_col=0)
            fig.add_trace(go.Scatter(x=YRS, y=p.loc["total_revenue"].astype(float) / 1000, name=name.capitalize(),
                                     line=dict(color=col, width=2.2, dash=dash), hovertemplate="%{x}: USD %{y:.2f} bn<extra>" + name + "</extra>"))
        fig.add_hline(y=5, line=dict(color=INK_2, width=1, dash="dot"), annotation_text="Management: USD 5 bn+", annotation_position="top left")
        fig.update_layout(hovermode="x unified")
        chart(fig, "Pluvicto sales by scenario (USD bn)", "Source: project model. 2026E calibrated to 9M 2026 reported sales plus a Q4 estimate.",
              h=320, yfmt=".1f")

    yrs_b, yrs_bull, mfg_bull = S["treatment_capacity_years_base"], S["treatment_capacity_years_bull"], S["manufacturing_years_bull"]
    st.markdown(
        f"US sales have held at about USD 0.5 bn a quarter since Q4 2025. Our base case treats this as a demand plateau after the "
        f"pre-taxane label (March 2025) was fully in place: US treatment capacity binds only in {', '.join(map(str, yrs_b)) or 'no year'}, "
        f"and demand is the limit in every other year. Growth from here depends on mHSPC uptake (approved July 2026). "
        f"Management's USD 5 bn+ requires the bull case, in which treatment capacity binds from {yrs_bull[0]} to {yrs_bull[-1]} "
        f"and the share of Novartis's global RLT network available to Pluvicto binds from {mfg_bull[0]}."
    )

    with st.expander("Capacity analysis: US treatment capacity and global RLT manufacturing"):
        case = st.radio("Case", ["base", "bull"], horizontal=True, key="cap_case")
        p = pd.read_csv(PROC / f"pluvicto_forecast_{case}.csv", index_col=0)
        c1, c2 = st.columns(2)
        with c1:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=YRS, y=p.loc["us_dose_demand"].astype(float), name="US dose demand", line=dict(color=NAVY, width=2.2)))
            fig.add_trace(go.Scatter(x=YRS, y=p.loc["us_treatment_capacity"].astype(float), name="US treatment capacity", line=dict(color=INK_2, width=1.6, dash="dash")))
            fig.add_trace(go.Scatter(x=YRS, y=p.loc["us_doses_delivered"].astype(float), name="US doses delivered", line=dict(color=MID, width=1.6, dash="dot")))
            fig.update_layout(hovermode="x unified")
            chart(fig, f"US doses a year, {case} case", h=300)
        with c2:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=YRS, y=p.loc["global_dose_demand"].astype(float), name="Global Pluvicto demand", line=dict(color=NAVY, width=2.2)))
            fig.add_trace(go.Scatter(x=YRS, y=p.loc["mfg_capacity_pluvicto"].astype(float), name="RLT capacity available to Pluvicto", line=dict(color=INK_2, width=1.6, dash="dash")))
            fig.update_layout(hovermode="x unified")
            chart(fig, f"Global doses a year, {case} case", h=300)
        st.markdown(
            "Novartis states its RLT network has capacity of more than 250,000 doses. That figure covers every site worldwide and every "
            "radioligand therapy, including Lutathera, so the model compares it with global Pluvicto doses after a utilisation factor and a "
            "Pluvicto allocation. No per-site capacity is disclosed; each announced new US site is assumed to add 25,000 doses. "
            "US treatment capacity is not disclosed either; it is set just above modelled 2026 demand."
        )

    with st.expander("Interactive Pluvicto model"):
        left, right = st.columns([1, 2.2])
        with left:
            preset = st.radio("Start from", ["bear", "base", "bull"], index=1, horizontal=True, key="plu_preset")
            a0 = load_assumptions(preset)
            cap_g = st.slider("US treatment capacity growth a year", 0.0, 30.0, a0["us_treatment_capacity_growth"] * 100, 1.0, format="%.0f%%", key=f"cap{preset}") / 100
            mh = st.slider("Peak mHSPC uptake", 5.0, 50.0, a0["mhspc_uptake_peak"] * 100, 1.0, format="%.0f%%", key=f"mh{preset}") / 100
            mc = st.slider("Peak mCRPC uptake", 30.0, 60.0, a0["mcrpc_uptake_peak"] * 100, 1.0, format="%.0f%%", key=f"mc{preset}") / 100
            dm = st.slider("Doses per mCRPC patient", 3.0, 5.0, a0["doses_mcrpc"], 0.1, key=f"dm{preset}")
            dh = st.slider("Doses per mHSPC patient", 3.5, 6.0, a0["doses_mhspc"], 0.1, key=f"dh{preset}")
            pc = st.slider("US net price change a year", -5.0, 3.0, a0["us_price_change"] * 100, 0.5, format="%.1f%%", key=f"pc{preset}") / 100
            cl = st.slider("Demand lost to competing PSMA RLTs by 2030", 0.0, 30.0, a0["competition_share_loss"] * 100, 1.0, format="%.0f%%", key=f"cl{preset}") / 100
            al = st.slider("Share of RLT capacity for Pluvicto", 50.0, 100.0, a0["pluvicto_allocation"] * 100, 5.0, format="%.0f%%", key=f"al{preset}") / 100
        a = dict(a0)
        a.update({"us_treatment_capacity_growth": cap_g, "mhspc_uptake_peak": mh, "mcrpc_uptake_peak": mc, "doses_mcrpc": dm,
                  "doses_mhspc": dh, "us_price_change": pc, "competition_share_loss": cl, "pluvicto_allocation": al})
        p = pluvicto_forecast(a)
        with right:
            tot = p.loc["total_revenue"].astype(float)
            k = st.columns(3)
            k[0].metric("Peak sales", f"USD {tot.max() / 1000:.2f} bn", f"in {int(tot.idxmax())}", delta_color="off", border=True)
            k[1].metric("2031E sales", f"USD {tot[2031] / 1000:.2f} bn", border=True)
            limits = {y: p.loc["us_binding_constraint", y] for y in YEARS if p.loc["us_binding_constraint", y] != "Demand"}
            k[2].metric("Years a capacity limit binds", ", ".join(str(y) for y in limits) or "None", border=True)
            fig = go.Figure()
            fig.add_trace(go.Bar(x=YRS, y=p.loc["us_revenue"].astype(float) / 1000, name="US", marker_color=NAVY))
            fig.add_trace(go.Bar(x=YRS, y=p.loc["row_revenue"].astype(float) / 1000, name="Rest of world", marker_color=LIGHT))
            fig.update_layout(barmode="stack")
            chart(fig, "Pluvicto revenue (USD bn)", h=280, yfmt=".1f")
        rows = {"us_mcrpc_eligible": "Eligible mCRPC (after removing mHSPC-treated)", "us_mcrpc_uptake": "mCRPC uptake",
                "us_mhspc_eligible": "Eligible mHSPC", "us_mhspc_uptake": "mHSPC uptake", "us_dose_demand": "US dose demand",
                "us_treatment_capacity": "US treatment capacity", "global_dose_demand": "Global dose demand",
                "mfg_capacity_pluvicto": "RLT capacity available to Pluvicto", "us_doses_delivered": "US doses delivered",
                "us_binding_constraint": "Binding constraint (US)", "us_net_price": "US net price per dose (USD)",
                "us_revenue": "US revenue (USD m)", "row_revenue": "Rest-of-world revenue (USD m)", "total_revenue": "Total revenue (USD m)"}
        t = p.loc[list(rows)].copy()
        t.index, t.columns = list(rows.values()), YRS
        st.dataframe(t.map(lambda v: v if isinstance(v, str) else (f"{v:.0%}" if abs(v) < 1.5 else f"{v:,.0f}")), width="stretch")

    with st.expander("Validation of the patient model"):
        v = D["validation"].set_index("item")["value"]
        st.markdown(
            f"Calibrated on FY2025 US sales with uptake held flat, the model predicts 9M 2026 US sales of USD "
            f"{v['Predicted 9M 2026 US sales (USD m)']:,.0f} m against USD 1,501 m reported, an error of {v['Prediction error']:.2%}. "
            "The test is out of sample in data terms only: the structural inputs were set in November 2026 with the 2026 results known, "
            "and doses per patient and the gross-to-net discount appear on both sides and cancel. It is a consistency check on the "
            "patient pool and price inputs, not an independent forecast test. It does show that 2026 sales are explained by demand "
            "alone, without a capacity ceiling."
        )
        vv = D["validation"].copy()
        vv["value"] = [f"{x:.2%}" if abs(x) < 1.5 else f"{x:,.0f}" for x in vv["value"]]
        table(vv.rename(columns={"item": "Item", "value": "Value"}))

    with st.expander("Clinical evidence"):
        ce = D["clinical"][["trial", "setting", "patients_randomised", "comparator", "rpfs_median_months", "rpfs_hazard_ratio",
                            "os_result", "regulatory_status", "commercial_reading"]].copy()
        ce.columns = ["Trial", "Setting", "Patients", "Comparator", "rPFS median (months)", "rPFS HR", "Overall survival",
                      "Regulatory status", "Commercial reading"]
        table(ce)
        st.caption("A hazard ratio of 0.72 means a 28% lower rate of progression or death at any time; it is not a 28% gain in revenue or uptake.")

    st.markdown("### Group portfolio and pipeline")
    _, brands, _, _, pipe = scenario("base")
    groups = {
        "Kisqali, Cosentyx, Kesimpta": (["Kisqali", "Cosentyx", "Kesimpta"], NAVY),
        "Other growth brands incl. Pluvicto": (["Pluvicto", "Scemblix", "Leqvio", "Fabhalta", "Zolgensma Group", "Rhapsido"], MID),
        "Mature and declining": (["Entresto", "Ilaris", "Jakavi", "Xolair", "Lutathera", "Promacta/Revolade", "Tasigna", "Remaining portfolio"], PALE),
        "Risk-adjusted pipeline": (["Risk-adjusted pipeline"], LIGHT),
    }
    fig = go.Figure()
    for name, (members, col) in groups.items():
        fig.add_trace(go.Bar(x=YRS, y=brands.loc[members].sum() / 1000, name=name, marker_color=col,
                             hovertemplate="%{x}: USD %{y:.1f} bn<extra>" + name + "</extra>"))
    cons = D["consensus"]
    ct = cons[cons.line == "Total net sales"]
    fig.add_trace(go.Scatter(x=[f"{y}E" for y in ct.year], y=ct.consensus_usd_bn, mode="markers", name="Bloomberg consensus, total",
                             marker=dict(color=INK, size=9, symbol="diamond")))
    fig.update_layout(barmode="stack")
    chart(fig, "Group net sales by source, base case (USD bn)",
          "Sources: project model; Bloomberg consensus at 27 Oct 2026 as shown in Meet Novartis Management 2026, slide 15.", h=360, yfmt=".0f")

    with st.expander("Pipeline: named late-stage assets"):
        pi = D["pipeline_in"][["asset", "indication", "status_nov_2026", "launch_year", "peak_usd_m", "probability_of_approval", "bio_category", "bio_stage"]].copy()
        pi["2035E risk-adjusted (USD m)"] = pipe[2035].values
        pi.columns = ["Asset", "Indication", "Status, Nov 2026", "Launch", "Peak (USD m)", "Probability", "BIO category", "BIO stage", "2035E risk-adjusted (USD m)"]
        table(pi, {"Peak (USD m)": "{:,.0f}", "Probability": "{:.0%}", "2035E risk-adjusted (USD m)": "{:,.0f}"})
        st.markdown(
            "Peak sales follow management guidance, with multi-billion read as USD 2 bn, the lowest value consistent with the wording. "
            "Probabilities are BIO 2011-2020 likelihoods of approval by disease area and phase. Each asset ramps linearly to peak over six years. "
            "Assets without peak guidance, Phase I projects and future deals are not in the explicit forecast; they enter only through terminal growth."
        )
    with st.expander("Model against consensus"):
        cc = cons.rename(columns={"year": "Year", "line": "Line", "consensus_usd_bn": "Consensus (USD bn)", "model_base_usd_bn": "Model (USD bn)",
                                  "difference_usd_bn": "Difference (USD bn)", "difference_pct": "Difference"})
        table(cc, {"Consensus (USD bn)": "{:.1f}", "Model (USD bn)": "{:.1f}", "Difference (USD bn)": "{:+.1f}", "Difference": "{:+.0%}"})
    with st.expander("Exclusivity dates and peak sales guidance"):
        bi = D["brands_in"][["brand", "fy2025a", "us_share", "us_loe", "exus_loe", "peak_guidance_usd_bn"]].copy()
        bi["us_loe"] = bi["us_loe"].map(lambda x: "none" if x >= 2099 else str(int(x)))
        bi["exus_loe"] = bi["exus_loe"].map(lambda x: "none" if x >= 2099 else str(int(x)))
        bi.columns = ["Brand", "FY2025 sales (USD m)", "US share", "US exclusivity loss", "Ex-US exclusivity loss", "Peak guidance (USD bn)"]
        table(bi, {"FY2025 sales (USD m)": "{:,.0f}", "US share": "{:.0%}"})
        st.caption("Sources: Novartis Form 20-F 2025 (exclusivity); Meet Novartis Management 2026 (peak sales guidance).")


# Financials & Valuation
def valuation():
    st.markdown("# Financials & Valuation")
    t = D["scenarios"][["scenario", "value_per_share", "upside", "sales_2031", "sales_2035", "pluvicto_peak", "implied_terminal_growth"]].copy()
    t["sales_2031"] /= 1000
    t["sales_2035"] /= 1000
    t["pluvicto_peak"] /= 1000
    t.columns = ["Case", "Value per share (USD)", "Return to value", "Sales 2031E (USD bn)", "Sales 2035E (USD bn)", "Pluvicto peak (USD bn)",
                 "Growth implied by price"]
    st.markdown("**Scenario values**")
    table(t, {"Value per share (USD)": "{:.1f}", "Return to value": "{:+.0%}", "Sales 2031E (USD bn)": "{:.1f}", "Sales 2035E (USD bn)": "{:.1f}",
              "Pluvicto peak (USD bn)": "{:.1f}", "Growth implied by price": "{:.1%}"})
    st.caption(f"Probability-weighted value (25% bear, 50% base, 25% bull): USD {S['probability_weighted_value']:.0f}. "
               "Rating rule: BUY above +10% return to base value, SELL below -10%.")

    st.markdown("**Change the main valuation inputs**")
    l, r = st.columns([1, 2.2])
    with l:
        scn = st.radio("Scenario", ["bear", "base", "bull"], index=1, horizontal=True, key="val_scn")
        a0 = load_assumptions(scn)
        w = st.slider("WACC", 6.0, 10.0, round(a0["wacc"] * 100, 2), 0.05, format="%.2f%%", key=f"w{scn}") / 100
        g = st.slider("Terminal growth after 2035", 0.0, 4.0, a0["terminal_growth"] * 100, 0.25, format="%.2f%%", key=f"g{scn}") / 100
        pm = st.slider("Pipeline multiplier (x named-asset build)", 0.0, 4.0, a0["pipeline_multiplier"], 0.1, key=f"pm{scn}")
        mo = st.slider("Core margin shift (percentage points)", -5.0, 5.0, a0["core_margin_offset"], 0.5, key=f"mo{scn}")
        pf = st.selectbox("Pluvicto inputs", ["same as scenario", "bear", "base", "bull"], key=f"pf{scn}")
    if w <= g:
        st.error("WACC must be above terminal growth.")
        return
    ov = (("wacc", w), ("terminal_growth", g), ("pipeline_multiplier", pm), ("core_margin_offset", mo))
    pl, br, fn, val, _ = scenario(scn, ov, None if pf == "same as scenario" else pf)
    with r:
        k = st.columns(3)
        k[0].metric("Value per share", f"USD {val['value_per_share']:.2f}", border=True)
        k[1].metric("Return to value", f"{val['upside']:+.0%}", border=True)
        k[2].metric("Terminal value share of EV", f"{val['terminal_share_of_ev']:.0%}", border=True)
        fig = go.Figure()
        fig.add_trace(go.Bar(x=YRS, y=fn["net_sales"] / 1000, name="Net sales", marker_color=LIGHT))
        fig.add_trace(go.Bar(x=YRS, y=fn["fcff"] / 1000, name="Free cash flow to the firm", marker_color=NAVY))
        fig.update_layout(barmode="group")
        chart(fig, "Net sales and free cash flow to the firm (USD bn)", h=290, yfmt=".0f")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Value per share by WACC and terminal growth, base case (USD)**")
        sens = D["sens"].copy()
        sens.index = [f"{float(i):.2%}" for i in sens.index]
        sens.columns = [f"{float(c):.1%}" for c in sens.columns]
        sens.index.name = "WACC"
        st.dataframe(sens.style.format("{:.0f}"), width="stretch")
        st.caption(f"Every cell is below the USD {SHARE_PRICE:.2f} price.")
    with c2:
        st.markdown("**What the price implies (base cash flows)**")
        rv = D["reverse"].copy()
        rv["value"] = [f"{v:.1%}" if ("growth" in i.lower() or "wacc" in i.lower()) else (f"USD {v:.0f}" if "usd" in i.lower() else f"{v:.1f}")
                       for i, v in zip(rv["item"], rv["value"])]
        table(rv.rename(columns={"item": "Question", "value": "Answer", "note": "Context"}))

    with st.expander("DCF bridge, base case"):
        b = D["bridge"].copy()
        b["value"] = [f"{v:,.4f}" if 0 < abs(v) < 2 else (f"{v:,.2f}" if abs(v) < 1000 else f"{v:,.0f}") for v in b["value"]]
        table(b.rename(columns={"item": "Item", "value": "USD m unless stated"}))
        st.caption("Cash flows are discounted to 30 September 2026, the date of the balance sheet in the bridge; equity value is then carried "
                   "forward to 27 November 2026 at the 8.16% cost of equity. Bonds are at fair value and leases are treated as debt.")
    with st.expander("Terminal value cross-checks"):
        tc = D["terminal"].copy()
        tc["value"] = [f"{v:.1f}x" if "EBITDA" in i else f"{v:.1%}" for i, v in zip(tc["item"], tc["value"])]
        table(tc.rename(columns={"item": "Check", "value": "Value", "note": "Context"}))
        st.markdown(
            "The terminal cash flow grows 2035 cash flow before working capital by 2.0% and deducts the working capital that growth requires. "
            "The implied exit multiple is below the January 2026 US pharmaceutical average, which is consistent with a business still absorbing "
            "exclusivity losses in 2035. The implied return on new capital is high, so the terminal value is not conservative on that measure."
        )
    with st.expander("Financial forecast and history"):
        _, _, fb, _, _ = scenario("base")
        ft = fb[["net_sales", "sales_growth", "core_margin", "core_operating_income", "ebit", "nopat", "fcff"]].T
        ft.columns = YRS
        ft.index = ["Net sales (USD m)", "Growth", "Core operating margin", "Core operating income (USD m)", "EBIT (USD m)", "NOPAT (USD m)", "FCFF (USD m)"]
        st.dataframe(ft.map(lambda v: f"{v:.1%}" if abs(v) < 1.5 else f"{v:,.0f}"), width="stretch")
        h = D["hist"][["fy2023", "fy2024", "fy2025", "nine_m_2026"]].copy()
        h.columns = ["FY2023", "FY2024", "FY2025", "9M 2026"]
        h.index = ["Net sales (USD m)", "Sales growth", "Gross margin", "IFRS operating margin", "Core operating margin",
                   "R&D intensity", "Capex intensity", "FCF margin", "Net debt / EBITDA (x)", "ROIC"]
        fh = h.copy().astype(object)
        for i in h.index:
            for c in h.columns:
                v = h.loc[i, c]
                fh.loc[i, c] = "" if pd.isna(v) else (f"{v:,.0f}" if "USD" in i else (f"{v:.2f}" if "(x)" in i else f"{v:.1%}"))
        st.dataframe(fh, width="stretch")
        fr = D["fcf_rec"].copy()
        fr["usd_m"] = fr["usd_m"].map("{:,.0f}".format)
        table(fr.rename(columns={"item": "2025 free cash flow reconciliation", "usd_m": "USD m"}))
    with st.expander("Cost of capital"):
        W = D["wacc"]
        k = st.columns(5)
        k[0].metric("WACC", f"{W['wacc_base']:.2%}", border=True)
        k[1].metric("Risk-free rate", f"{W['risk_free_rate']:.2%}", border=True)
        k[2].metric("Beta (adjusted)", f"{W['beta_base']:.3f}", border=True)
        k[3].metric("Equity risk premium", f"{W['erp_base']:.2%}", border=True)
        k[4].metric("Pre-tax cost of debt", f"{W['kd_base']:.2%}", border=True)
        st.markdown(f"Range {W['wacc_low']:.2%} to {W['wacc_high']:.2%}. Built without a Bloomberg Terminal from the 10-year Treasury yield, "
                    "own and peer beta regressions, Damodaran and Kroll equity risk premiums, ICE BofA AA yields and the Q3 2026 balance sheet. "
                    "The USD rate matches the USD forecast.")
        cmp = D["wacc_cmp"][["wacc", "source"]].copy()
        cmp["wacc"] = cmp["wacc"].map("{:.2%}".format)
        st.dataframe(cmp.rename(columns={"wacc": "WACC", "source": "Basis"}), width="stretch")
        bt = D["betas"][["estimate", "raw_beta", "adjusted_beta", "r_squared", "observations"]].copy()
        bt.columns = ["Estimate", "Raw beta", "Adjusted beta", "R squared", "Observations"]
        table(bt, {"Raw beta": "{:.2f}", "Adjusted beta": "{:.2f}", "R squared": "{:.2f}"})


# Risks & Catalysts
def risks():
    st.markdown("# Risks & Catalysts")
    hold_lo, hold_hi = S["base_value_per_share"] / 1.10, S["base_value_per_share"] / 0.90
    st.markdown(
        f"""**Risks to the view**

1. Pipeline success. Novartis expects more than 35 potentially submission-enabling readouts by 2031. Our base case gives the named late-stage assets USD {S['pipeline_2035_base'] / 1000:.1f} bn of 2035 sales; the price needs about {S['implied_pipeline_multiple']:.1f} times that.
2. Unmodelled pipeline and deals. Assets without peak guidance, Phase I projects and future acquisitions are not in the explicit forecast. Consensus 2035 sales are USD 64 bn against our USD {S['sales_2035_base'] / 1000:.0f} bn.
3. Discount rate. The price is consistent with our cash flows at a {S['implied_wacc']:.1%} WACC. A lower risk-free rate or equity risk premium would raise our value.
4. Exclusivity timing. Later generic or biosimilar entry for Kisqali, Cosentyx or Kesimpta than the 20-F dates would add value.
5. Pluvicto. Faster mHSPC uptake and treatment capacity would lift Pluvicto towards our bull case, which adds USD {S['pluvicto_bull_only_value'] - S['base_value_per_share']:.0f} per share to group value; the Pluvicto bear case removes USD {S['base_value_per_share'] - S['pluvicto_bear_only_value']:.0f}.

**What would change the view**

At a share price between about USD {hold_lo:.0f} and USD {hold_hi:.0f}, within 10% of our value, the rating would be HOLD. Evidence that would raise our value: positive Phase III results for abelacimab (2027), ianalumab in SLE and ITP (2027) and 225Ac-PSMA-617 (2028); delivery of the +5% sales CAGR to 2031 with a margin above 40% by 2029; or settlements that delay generic entry beyond 2031.
"""
    )
    ct = D["catalysts"].copy()
    ct.columns = ["Catalyst", "Timing", "What to monitor", "Supports the view if", "Weakens the view if"]
    st.markdown("**Catalyst calendar**")
    table(ct)


# Research & Data
def research():
    st.markdown("# Research & Data")
    st.markdown("**Downloads**")
    downloads("rd")
    st.markdown(
        """**Method**

- Pluvicto: US patients in mutually exclusive lines (mHSPC, then mCRPC less patients actually treated in mHSPC two years earlier), converted to dose demand and limited by US treatment capacity; US and rest-of-world doses together are then limited by the share of the global RLT network available to Pluvicto. 2026 is calibrated to reported sales.
- Group: 16 brands split into US and ex-US with exclusivity dates from the 2025 Form 20-F, a declining remaining portfolio and a risk-adjusted pipeline of named assets.
- Cash flow: core operating income less amortisation and cash non-core charges, taxed at 17%, plus D&A, less capex, licensing and bolt-on deals (5% of sales) and working capital.
- Valuation: mid-period DCF to the 30 September 2026 balance sheet date, equity bridge with bonds at fair value and leases as debt, equity carried forward to 27 November 2026 at the cost of equity. The Excel model reproduces the Python value to within USD 0.01 per share in each scenario.
"""
    )
    with st.expander("Model revisions, November 2026 review"):
        rv = D["revisions"][["step", "bear_value", "base_value", "bull_value", "base_change"]].copy()
        rv.columns = ["Step", "Bear (USD)", "Base (USD)", "Bull (USD)", "Change in base (USD)"]
        table(rv, {"Bear (USD)": "{:.2f}", "Base (USD)": "{:.2f}", "Bull (USD)": "{:.2f}", "Change in base (USD)": "{:+.2f}"})
        doc = ROOT / "report" / "Model_Revisions.md"
        if doc.exists():
            st.markdown(doc.read_text().split("\n", 1)[1])
    with st.expander("Assumptions by scenario, with evidence type"):
        st.markdown("Each input is labelled as a reported actual, management guidance, external evidence or an analyst assumption.")
        asm = D["assumptions"][["section", "description", "unit", "bear", "base", "bull", "evidence_type", "rationale"]]
        asm.columns = ["Section", "Input", "Unit", "Bear", "Base", "Bull", "Evidence type", "Rationale and source"]
        table(asm)
    with st.expander("Source register"):
        st.dataframe(D["sources"], hide_index=True, width="stretch", column_config={"source_url": st.column_config.LinkColumn("source_url")})
    st.markdown(
        """**Reproducing the results**

Code, data and notebooks: [github.com/misoxy/Novartis-Equity-Research](https://github.com/misoxy/Novartis-Equity-Research). From the repository root:

```
pip install -r requirements-analysis.txt
python src/build_outputs.py
python src/build_workbook.py --overwrite
python src/check_workbook.py
streamlit run app.py
```
"""
    )


pg = st.navigation(
    [st.Page(overview, title="Overview", default=True), st.Page(commercial, title="Commercial Analysis", url_path="commercial"),
     st.Page(valuation, title="Financials & Valuation", url_path="valuation"), st.Page(risks, title="Risks & Catalysts", url_path="risks"),
     st.Page(research, title="Research & Data", url_path="research")],
    position="top",
)
pg.run()
