"""Novartis Equity Research: dashboard for Novartis AG (NYSE: NVS).

Five pages: Overview, Commercial Analysis, Financials & Valuation, Risks & Catalysts, Research & Data.
Every figure comes from src/model.py and data/processed/ (written by src/build_outputs.py).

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
REPO = "https://github.com/misoxy/Novartis-Equity-Research"

NAVY, MID, LIGHT, PALE = "#1f3a5f", "#5b7aa0", "#a9b9cf", "#dfe6ef"
INK, INK_2, GRID, AXIS = "#1a1f2b", "#5a6475", "#eef1f5", "#c5ccd6"
NEG, POS = "#a32d2d", "#2e6b3f"
D_ = "\\$"          # dollar sign inside Streamlit markdown (a bare $ starts a formula)

st.set_page_config(page_title="Novartis Equity Research", layout="wide")
st.markdown(
    """
<style>
.block-container {padding-top: 2.2rem; max-width: 1240px;}
[data-testid="stMarkdownContainer"] h1 {font-size: 1.45rem; font-weight: 600; color: #1a1f2b; padding-bottom: 0.1rem;}
[data-testid="stMarkdownContainer"] h3 {font-size: 1.02rem; font-weight: 600; color: #1f3a5f; padding-top: 0.8rem;}
[data-testid="stMetricValue"] {font-size: 1.35rem; font-weight: 600; color: #1f3a5f;}
[data-testid="stMetricLabel"] p {font-size: 0.8rem; color: #5a6475;}
.sub {color: #5a6475; font-size: 0.86rem; margin-bottom: 0.6rem;}
.cards {display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 10px; margin: 6px 0 14px 0;}
.card {border: 1px solid #dde2e9; border-radius: 4px; padding: 10px 14px;}
.card .l {color: #5a6475; font-size: 0.78rem;}
.card .v {color: #1f3a5f; font-size: 1.5rem; font-weight: 600; line-height: 1.3;}
.card .n {color: #5a6475; font-size: 0.74rem;}
.view {border-left: 3px solid #1f3a5f; padding: 2px 0 2px 16px; margin: 4px 0 12px 0; line-height: 1.55; color: #1a1f2b;}
.view p {margin: 0 0 0.55rem 0;}
.foot {color: #8a94a3; font-size: 0.76rem; margin-top: 1.6rem; border-top: 1px solid #eef1f5; padding-top: 0.5rem;}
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
        "terminal": c("terminal_checks.csv"), "ronic": c("terminal_ronic_sensitivity.csv"),
        "consensus": c("consensus_comparison.csv"), "revisions": c("model_revisions_bridge.csv"),
        "hist": c("historical_metrics.csv", index_col=0), "betas": c("beta_estimates_nvs.csv"),
        "wacc_cmp": c("wacc_comparison.csv", index_col=0),
        "quarterly": pd.read_csv(DATA / "pluvicto_quarterly_sales.csv"),
        "clinical": pd.read_csv(DATA / "clinical_evidence.csv"), "catalysts": pd.read_csv(DATA / "catalysts.csv"),
        "assumptions": pd.read_csv(DATA / "assumptions.csv"), "brands_in": pd.read_csv(DATA / "brand_assumptions.csv"),
        "pipeline_in": pd.read_csv(DATA / "pipeline_assets.csv"), "sources": pd.read_csv(DATA / "sources.csv", dtype=str),
        "consensus_src": pd.read_csv(DATA / "consensus_sales.csv"),
    }


@st.cache_data
def scenario(name: str, overrides: tuple = (), pluvicto_from: str | None = None):
    r = run_scenario(name, overrides=dict(overrides) or None, pluvicto_from=pluvicto_from)
    return r.pluvicto, r.brands, r.financials, {k: v for k, v in r.valuation.items() if k != "pv_by_year"}, r.pipeline


D = load()
S = D["summary"]
YRS = [f"{y}E" for y in YEARS]
SC = D["scenarios"].set_index("scenario")
RET = S["base_value_per_share"] / S["share_price"] - 1
GAP = S["share_price"] - S["base_value_per_share"]
PLU_RANGE = S["pluvicto_bull_only_value"] - S["pluvicto_bear_only_value"]
CONS_2035 = S["consensus_2035_total_bn"]


def bn(v_m: float, dp: int = 1) -> str:
    return f"{D_}{v_m / 1000:,.{dp}f}bn"


def style(fig, h=320, legend=True, yfmt=",.0f"):
    fig.update_layout(
        height=h, margin=dict(l=6, r=10, t=26, b=6), paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Arial, Helvetica, sans-serif", size=12, color=INK_2), showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, font=dict(size=11)),
        hoverlabel=dict(bgcolor="white", font_size=12),
    )
    fig.update_xaxes(showgrid=False, linecolor=AXIS, ticks="outside", tickcolor=AXIS)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=AXIS, tickformat=yfmt)
    return fig


def esc(text: str) -> str:
    """Escape dollar signs so Streamlit markdown shows them as currency, not as a formula."""
    return text.replace("$", D_)


def chart(fig, title, source=None, h=320, **k):
    st.markdown(f"**{esc(title)}**")
    st.plotly_chart(style(fig, h, **k), width="stretch", config={"displayModeBar": False, "responsive": True})
    if source:
        st.caption(esc(source))


def table(df, fmt=None, signed=None, **k):
    sty = df.style
    if fmt:
        sty = sty.format(fmt)
    if signed:
        sty = sty.map(lambda v: f"color: {NEG}" if isinstance(v, (int, float)) and v < 0 else
                      (f"color: {POS}" if isinstance(v, (int, float)) and v > 0 else ""), subset=signed)
    st.dataframe(sty, hide_index=True, width="stretch", **k)


def footer():
    st.markdown('<div class="foot">Independent research prepared for educational purposes. It is not personalised investment advice.</div>',
                unsafe_allow_html=True)


# Overview
def overview():
    st.markdown("# Novartis Equity Research")
    st.markdown('<div class="sub">Novartis AG (NYSE: NVS). Prices and valuation as of 27 November 2026, in US dollars.</div>',
                unsafe_allow_html=True)
    ret_col = NEG if RET < 0 else POS
    st.markdown(
        f"""<div class="cards">
<div class="card"><div class="l">Market price</div><div class="v">&#36;{S['share_price']:.2f}</div><div class="n">NYSE close</div></div>
<div class="card"><div class="l">Base-case DCF fair value</div><div class="v">&#36;{S['base_value_per_share']:.0f}</div><div class="n">per share</div></div>
<div class="card"><div class="l">Implied {'downside' if RET < 0 else 'upside'}</div><div class="v" style="color:{ret_col}">{RET:+.0%}</div><div class="n">price return to fair value, excluding dividends</div></div>
<div class="card"><div class="l">Investment view</div><div class="v">{S['rating']}</div><div class="n">conclusion of the model under base-case assumptions</div></div>
</div>""",
        unsafe_allow_html=True,
    )
    decline = S["three_brands_2030"] - S["three_brands_2035"]
    st.markdown(
        f"""<div class="view">
<p>On base-case assumptions, Novartis appears overvalued relative to its projected cash flows and its patent exposure after 2030.
The DCF implies {abs(RET):.0%} {'downside' if RET < 0 else 'upside'}.</p>
<p>Risk-adjusted sales from the named pipeline reach &#36;{S['pipeline_2035_base'] / 1000:.1f}bn by 2035, short of the &#36;{decline / 1000:.1f}bn
fall in Kisqali, Cosentyx and Kesimpta sales between 2030 and 2035. Group sales are forecast at &#36;{S['sales_2035_base'] / 1000:.1f}bn in 2035,
below published consensus of about &#36;{CONS_2035:.0f}bn.</p>
<p>Moving Pluvicto from its bear to its bull case changes group value by &#36;{PLU_RANGE:.0f} per share, well short of the &#36;{GAP:.0f} gap to the share price.</p>
<p>At the current price, the reverse DCF implies either {S['implied_terminal_growth']:.1%} perpetual growth or a {S['implied_wacc']:.1%} WACC,
holding other assumptions constant.</p>
</div>""",
        unsafe_allow_html=True,
    )

    sens = D["sens"]
    rows = [
        ("Full-company scenarios, bear to bull", SC.loc["Bear", "value_per_share"], SC.loc["Bull", "value_per_share"], NAVY),
        ("Pluvicto only, bear to bull (rest at base)", SC.loc["Pluvicto bear only", "value_per_share"], SC.loc["Pluvicto bull only", "value_per_share"], MID),
        ("Base case, WACC 6.9% to 8.2%, growth 1% to 3%", float(sens.values.min()), float(sens.values.max()), LIGHT),
    ]
    fig = go.Figure()
    for lab, lo, hi, col in rows:
        wide = hi - lo > 25
        fig.add_trace(go.Bar(y=[lab], x=[hi - lo], base=[lo], orientation="h", marker_color=col, width=0.36, showlegend=False,
                             text=f"{lo:.0f} to {hi:.0f}", textposition="inside" if wide else "outside", insidetextanchor="middle",
                             textfont=dict(color="white" if (wide and col != LIGHT) else INK), cliponaxis=False,
                             hovertemplate=f"{lab}: ${lo:.0f} to ${hi:.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(y=["Base case with 2035 sales at consensus"], x=[S["consensus_2035_value_per_share"]], mode="markers+text",
                             marker=dict(color=NAVY, size=10, symbol="diamond"), text=[f"{S['consensus_2035_value_per_share']:.0f}"],
                             textposition="middle right", showlegend=False, hovertemplate="$%{x:.0f}<extra></extra>"))
    for lab in [r[0] for r in rows] + ["Base case with 2035 sales at consensus"]:
        fig.add_annotation(x=40, y=lab, xref="x", yref="y", text=lab, showarrow=False, xanchor="left", yshift=21,
                           font=dict(color=INK_2, size=11))
    fig.add_vline(x=S["share_price"], line=dict(color=INK, width=1.4, dash="dash"))
    fig.add_annotation(x=S["share_price"], y=1.05, yref="paper", text=f"Price {S['share_price']:.0f}", showarrow=False,
                       xanchor="right", font=dict(color=INK, size=11))
    fig.update_yaxes(autorange="reversed", gridcolor="white", showticklabels=False)
    fig.update_xaxes(range=[40, 185], title="Value per share ($)", showgrid=True, gridcolor=GRID)
    chart(fig, "Value per share by case against the market price ($)", h=330, legend=False,
          source="The market price is above every value in the range tested. Source: author's DCF model.")
    footer()


# Commercial Analysis
def commercial():
    st.markdown("# Commercial Analysis")
    st.markdown('<div class="sub">Patient demand, treatment access and capacity for Pluvicto, and the group portfolio\'s exposure to loss of exclusivity.</div>',
                unsafe_allow_html=True)

    st.markdown("### Pluvicto")
    c1, c2 = st.columns(2)
    with c1:
        q = D["quarterly"]
        fig = go.Figure()
        fig.add_trace(go.Bar(x=q["quarter"], y=q["us"], name="United States", marker_color=NAVY, hovertemplate="%{x}: $%{y:,.0f}m<extra>US</extra>"))
        fig.add_trace(go.Bar(x=q["quarter"], y=q["rest_of_world"], name="Rest of world", marker_color=LIGHT,
                             hovertemplate="%{x}: $%{y:,.0f}m<extra>Rest of world</extra>"))
        fig.add_trace(go.Bar(x=q["quarter"], y=np.where(q["us"].isna(), q["total"], np.nan), name="Total, split not disclosed",
                             marker_color=PALE, hovertemplate="%{x}: $%{y:,.0f}m<extra>Total</extra>"))
        fig.update_layout(barmode="stack")
        chart(fig, "Quarterly net sales, reported ($m)", "Source: Novartis quarterly reports.", h=300)
    with c2:
        fig = go.Figure()
        for name, col, dash in [("bear", LIGHT, "dot"), ("base", NAVY, "solid"), ("bull", MID, "dash")]:
            p = pd.read_csv(PROC / f"pluvicto_forecast_{name}.csv", index_col=0)
            fig.add_trace(go.Scatter(x=YRS, y=p.loc["total_revenue"].astype(float) / 1000, name=name.capitalize(),
                                     line=dict(color=col, width=2.2, dash=dash), hovertemplate="%{x}: $%{y:.1f}bn<extra>" + name + "</extra>"))
        fig.add_trace(go.Scatter(x=["2025A"], y=[1.994], name="2025 reported", mode="markers", marker=dict(color=INK, size=8),
                                 hovertemplate="2025A: $%{y:.1f}bn<extra>reported</extra>"))
        fig.add_hline(y=5, line=dict(color=INK_2, width=1, dash="dot"), annotation_text="Management ambition $5bn+", annotation_position="top left")
        fig.update_xaxes(categoryorder="array", categoryarray=["2025A"] + YRS)
        fig.update_layout(hovermode="x unified")
        chart(fig, "Net sales by scenario ($bn)", "2025 is reported; 2026 combines nine months reported with a Q4 estimate. Source: author's model.",
              h=300, yfmt=".1f")

    yrs_b, yrs_bull, mfg_bull = S["treatment_capacity_years_base"], S["treatment_capacity_years_bull"], S["manufacturing_years_bull"]
    st.markdown(
        f"US sales have been close to {D_}0.5bn a quarter since Q4 2025. The model's explanation is that demand levelled off once the "
        f"March 2025 pre-chemotherapy label had been fully taken up: with uptake held at its 2025 rate, it reproduces nine-month 2026 US sales "
        f"to within {abs(S['validation_error']):.2%}. This is a hypothesis consistent with the data, not proof. Sales alone cannot separate demand "
        "from pricing, inventory, reimbursement, referral patterns or treatment capacity.\n\n"
        f"In the base case, US treatment capacity binds only in {', '.join(map(str, yrs_b)) or 'no year'}; demand is the constraint in every later year. "
        f"Base-case sales peak at {bn(S['pluvicto_peak_base'])} in {S['pluvicto_peak_year_base']}. Management's {D_}5bn+ ambition requires the bull case, "
        f"where treatment capacity binds from {yrs_bull[0]} to {yrs_bull[-1]} and the share of global manufacturing available to Pluvicto binds from {mfg_bull[0]}."
    )

    with st.expander("Treatment and manufacturing capacity"):
        case = st.radio("Case", ["base", "bull"], horizontal=True, key="cap_case")
        p = pd.read_csv(PROC / f"pluvicto_forecast_{case}.csv", index_col=0)
        c1, c2 = st.columns(2)
        with c1:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=YRS, y=p.loc["us_dose_demand"].astype(float) / 1000, name="Dose demand", line=dict(color=NAVY, width=2.2)))
            fig.add_trace(go.Scatter(x=YRS, y=p.loc["us_treatment_capacity"].astype(float) / 1000, name="Treatment capacity", line=dict(color=INK_2, width=1.5, dash="dash")))
            fig.add_trace(go.Scatter(x=YRS, y=p.loc["us_doses_delivered"].astype(float) / 1000, name="Doses delivered", line=dict(color=MID, width=1.5, dash="dot")))
            fig.update_layout(hovermode="x unified")
            chart(fig, f"US doses a year, {case} case (thousands)", h=280, yfmt=",.0f")
        with c2:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=YRS, y=p.loc["global_dose_demand"].astype(float) / 1000, name="Global Pluvicto demand", line=dict(color=NAVY, width=2.2)))
            fig.add_trace(go.Scatter(x=YRS, y=p.loc["mfg_capacity_pluvicto"].astype(float) / 1000, name="Capacity available to Pluvicto", line=dict(color=INK_2, width=1.5, dash="dash")))
            fig.update_layout(hovermode="x unified")
            chart(fig, f"Global doses a year, {case} case (thousands)", h=280, yfmt=",.0f")
        st.markdown(
            "Novartis states that its radioligand network can make more than 250,000 doses a year. The figure covers every site and every "
            "radioligand therapy, including Lutathera, so the model compares it with global Pluvicto demand after a utilisation rate and a "
            "Pluvicto share. Neither site capacities nor US treatment capacity are disclosed. Treatment capacity is set just above modelled 2026 "
            "demand, and each announced US site is assumed to add 25,000 doses."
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
            cl = st.slider("Demand lost to competing PSMA therapies by 2030", 0.0, 30.0, a0["competition_share_loss"] * 100, 1.0, format="%.0f%%", key=f"cl{preset}") / 100
            al = st.slider("Share of manufacturing capacity for Pluvicto", 50.0, 100.0, a0["pluvicto_allocation"] * 100, 5.0, format="%.0f%%", key=f"al{preset}") / 100
        a = dict(a0)
        a.update({"us_treatment_capacity_growth": cap_g, "mhspc_uptake_peak": mh, "mcrpc_uptake_peak": mc, "doses_mcrpc": dm,
                  "doses_mhspc": dh, "us_price_change": pc, "competition_share_loss": cl, "pluvicto_allocation": al})
        p = pluvicto_forecast(a)
        with right:
            tot = p.loc["total_revenue"].astype(float)
            k = st.columns(3)
            k[0].metric("Peak sales", f"${tot.max() / 1000:.1f}bn", f"in {int(tot.idxmax())}", delta_color="off")
            k[1].metric("2031 sales", f"${tot[2031] / 1000:.1f}bn")
            limits = [str(y) for y in YEARS if p.loc["us_binding_constraint", y] != "Demand"]
            k[2].metric("Years a capacity limit binds", ", ".join(limits) or "None")
            fig = go.Figure()
            fig.add_trace(go.Bar(x=YRS, y=p.loc["us_revenue"].astype(float) / 1000, name="US", marker_color=NAVY))
            fig.add_trace(go.Bar(x=YRS, y=p.loc["row_revenue"].astype(float) / 1000, name="Rest of world", marker_color=LIGHT))
            fig.update_layout(barmode="stack")
            chart(fig, "Pluvicto net sales ($bn)", h=270, yfmt=".1f")
        rows = {"us_mcrpc_eligible": "Eligible mCRPC patients (after mHSPC-treated)", "us_mcrpc_uptake": "mCRPC uptake",
                "us_mhspc_eligible": "Eligible mHSPC patients", "us_mhspc_uptake": "mHSPC uptake", "us_dose_demand": "US dose demand",
                "us_treatment_capacity": "US treatment capacity", "global_dose_demand": "Global dose demand",
                "mfg_capacity_pluvicto": "Capacity available to Pluvicto", "us_doses_delivered": "US doses delivered",
                "us_binding_constraint": "Binding constraint (US)", "us_net_price": "US net price per dose ($)",
                "us_revenue": "US sales ($m)", "row_revenue": "Rest-of-world sales ($m)", "total_revenue": "Total sales ($m)"}
        t = p.loc[list(rows)].copy()
        t.index, t.columns = list(rows.values()), YRS
        st.dataframe(t.map(lambda v: v if isinstance(v, str) else (f"{v:.0%}" if abs(v) < 1.5 else f"{v:,.0f}")), width="stretch")

    with st.expander("Historical consistency check"):
        v = D["validation"].set_index("item")["value"]
        st.markdown(
            f"Uptake is calibrated on 2025 US sales and held flat. On that basis the model predicts nine-month 2026 US sales of "
            f"{D_}{v['Predicted 9M 2026 US sales (USD m)']:,.0f}m against {D_}1,501m reported, an error of {v['Prediction error']:.2%}. "
            "This is a historical consistency check rather than independent out-of-sample validation. The structural assumptions were set "
            "with the 2026 results known, and doses per patient and the gross-to-net discount cancel out, so the test checks only the "
            "eligible patient pool and the price."
        )
        vv = D["validation"].copy()
        vv["value"] = [f"{x:.2%}" if abs(x) < 1.5 else f"{x:,.0f}" for x in vv["value"]]
        table(vv.rename(columns={"item": "Item", "value": "Value"}))

    with st.expander("Clinical evidence"):
        ce = D["clinical"][["trial", "setting", "patients_randomised", "rpfs_hazard_ratio", "os_result", "regulatory_status", "commercial_reading"]].copy()
        ce.columns = ["Trial", "Setting", "Patients", "rPFS hazard ratio", "Overall survival", "Approval", "Commercial reading (author's interpretation)"]
        table(ce)
        st.caption("A hazard ratio of 0.72 means the rate of radiographic progression or death was about 28% lower in the Pluvicto arm during "
                   "follow-up, assuming proportional hazards. It does not mean 28% more patients benefit or 28% more sales. Sources: NEJM 2021; "
                   "Lancet 2024; Annals of Oncology 2025; FDA, 31 July 2026.")

    st.markdown("### Group portfolio")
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
                             hovertemplate="%{x}: $%{y:.1f}bn<extra>" + name + "</extra>"))
    cons = D["consensus"]
    ct = cons[cons.line == "Total net sales"]
    fig.add_trace(go.Scatter(x=[f"{y}E" for y in ct.year], y=ct.consensus_usd_bn, mode="markers", name="Consensus, total",
                             marker=dict(color=INK, size=9, symbol="diamond")))
    fig.update_layout(barmode="stack")
    chart(fig, "Group net sales by source, base case ($bn)",
          "Sources: author's model; Bloomberg consensus as of 27 October 2026, reproduced in Novartis's Meet Novartis Management presentation "
          "(19 November 2026, slide 15).", h=340)
    gap35 = -cons[(cons.year == 2035) & (cons.line == "Total net sales")]["difference_usd_bn"].iloc[0]
    st.markdown(
        f"Kisqali, Cosentyx and Kesimpta lose US exclusivity between 2029 and 2031. In the base case their combined sales fall from "
        f"{bn(S['three_brands_2030'])} in 2030 to {bn(S['three_brands_2035'])} in 2035. The explicit pipeline adds {bn(S['pipeline_2035_base'])} "
        "of risk-adjusted sales by 2035, but it covers only 13 identifiable late-stage assets. Early-stage programmes, assets without published "
        "peak sales guidance and future acquisitions are left out. That restricted coverage probably explains much of the "
        f"{D_}{gap35:.1f}bn gap to consensus in 2035. A higher consensus figure is not necessarily wrong: the gap shows how much the market "
        "attributes to assets the model does not yet count."
    )
    with st.expander("Pipeline assets in the forecast"):
        pi = D["pipeline_in"][["asset", "indication", "status_nov_2026", "launch_year", "peak_usd_m", "probability_of_approval", "bio_category", "bio_stage"]].copy()
        pi["2035 risk-adjusted ($m)"] = pipe[2035].values
        pi.columns = ["Asset", "Indication", "Status, November 2026", "Launch", "Peak ($m)", "Probability", "BIO category", "BIO stage", "2035 risk-adjusted ($m)"]
        table(pi, {"Peak ($m)": "{:,.0f}", "Probability": "{:.0%}", "2035 risk-adjusted ($m)": "{:,.0f}"})
        st.markdown(
            f"Peak sales follow management guidance. Where Novartis gives only 'multi-billion', I use {D_}2bn, the lowest value consistent with "
            "the wording. Probabilities of approval come from BIO's 2011 to 2020 study, by disease area and phase. Each asset ramps "
            "linearly to peak over six years."
        )
    with st.expander("Model against consensus"):
        cc = cons.rename(columns={"year": "Year", "line": "Line", "consensus_usd_bn": "Consensus ($bn)", "model_base_usd_bn": "Model ($bn)",
                                  "difference_usd_bn": "Difference ($bn)", "difference_pct": "Difference"})
        table(cc, {"Consensus ($bn)": "{:.1f}", "Model ($bn)": "{:.1f}", "Difference ($bn)": "{:+.1f}", "Difference": "{:+.0%}"},
              signed=["Difference ($bn)", "Difference"])
        st.caption(D["consensus_src"]["source"].iloc[0] + ".")
    with st.expander("Exclusivity dates and peak sales guidance"):
        bi = D["brands_in"][["brand", "fy2025a", "us_share", "us_loe", "exus_loe", "peak_guidance_usd_bn"]].copy()
        bi["us_loe"] = bi["us_loe"].map(lambda x: "none" if x >= 2099 else str(int(x)))
        bi["exus_loe"] = bi["exus_loe"].map(lambda x: "none" if x >= 2099 else str(int(x)))
        bi.columns = ["Brand", "2025 sales ($m)", "US share", "US exclusivity ends", "Ex-US exclusivity ends", "Peak guidance ($bn)"]
        table(bi, {"2025 sales ($m)": "{:,.0f}", "US share": "{:.0%}"})
        st.caption("Sources: Novartis Form 20-F 2025 (exclusivity dates); Meet Novartis Management 2026 (peak sales guidance).")
    footer()


# Financials & Valuation
def valuation():
    st.markdown("# Financials & Valuation")
    st.markdown('<div class="sub">How the forecasts translate into equity value, and which assumptions matter most.</div>', unsafe_allow_html=True)

    c1, c2 = st.columns([1.15, 1])
    with c1:
        st.markdown("**Full-company scenarios**")
        t = D["scenarios"].set_index("scenario").loc[["Bear", "Base", "Bull"]].reset_index()
        t = pd.DataFrame({"Case": t["scenario"], "Value per share ($)": t["value_per_share"], "Implied price return": t["upside"],
                          "2031 sales ($bn)": t["sales_2031"] / 1000, "2035 sales ($bn)": t["sales_2035"] / 1000,
                          "Pluvicto peak ($bn)": t["pluvicto_peak"] / 1000})
        table(t, {"Value per share ($)": "{:.0f}", "Implied price return": "{:+.0%}", "2031 sales ($bn)": "{:.1f}",
                  "2035 sales ($bn)": "{:.1f}", "Pluvicto peak ($bn)": "{:.1f}"}, signed=["Implied price return"])
        st.caption(esc(f"Every driver moves together. The 25/50/25 weights are a subjective judgement, not estimated probabilities; "
                       f"the weighted value is ${S['probability_weighted_value']:.0f}. Rating rule: BUY above +10%, SELL below -10%."))
    with c2:
        st.markdown("**Pluvicto-only scenarios (rest of Novartis at base)**")
        rows = []
        for lab, key in [("Pluvicto bear", "Pluvicto bear only"), ("Base", "Base"), ("Pluvicto bull", "Pluvicto bull only")]:
            rows.append({"Case": lab, "Peak sales ($bn)": SC.loc[key, "pluvicto_peak"] / 1000,
                         "Value per share ($)": SC.loc[key, "value_per_share"],
                         "Change from base ($)": SC.loc[key, "value_per_share"] - SC.loc["Base", "value_per_share"]})
        table(pd.DataFrame(rows), {"Peak sales ($bn)": "{:.1f}", "Value per share ($)": "{:.0f}", "Change from base ($)": "{:+.1f}"},
              signed=["Change from base ($)"])
        st.caption(esc(f"Pluvicto is worth about ${S['pluvicto_value_per_share']:.0f} per share. Its full range of outcomes moves group value by "
                       f"${PLU_RANGE:.0f}, against a ${GAP:.0f} gap to the price."))

    st.markdown("### Explore the valuation")
    l, r = st.columns([1, 2.2])
    with l:
        scn = st.radio("Scenario", ["bear", "base", "bull"], index=1, horizontal=True, key="val_scn")
        a0 = load_assumptions(scn)
        w = st.slider("WACC", 6.0, 10.0, round(a0["wacc"] * 100, 2), 0.05, format="%.2f%%", key=f"w{scn}") / 100
        g = st.slider("Terminal growth after 2035", 0.0, 4.0, a0["terminal_growth"] * 100, 0.25, format="%.2f%%", key=f"g{scn}") / 100
        rn = st.slider("Return on new capital after 2035", 6.0, 40.0, a0["return_on_new_capital"] * 100, 0.5, format="%.1f%%", key=f"rn{scn}") / 100
        pm = st.slider("Pipeline multiplier (x named-asset build)", 0.0, 4.0, a0["pipeline_multiplier"], 0.1, key=f"pm{scn}")
        mo = st.slider("Core margin shift (percentage points)", -5.0, 5.0, a0["core_margin_offset"], 0.5, key=f"mo{scn}")
        pf = st.selectbox("Pluvicto inputs", ["same as scenario", "bear", "base", "bull"], key=f"pf{scn}")
    if w <= g:
        st.error("WACC must be above terminal growth.")
        footer()
        return
    ov = (("wacc", w), ("terminal_growth", g), ("return_on_new_capital", rn), ("pipeline_multiplier", pm), ("core_margin_offset", mo))
    pl, br, fn, val, _ = scenario(scn, ov, None if pf == "same as scenario" else pf)
    with r:
        k = st.columns(3)
        k[0].metric("Value per share", f"${val['value_per_share']:.0f}")
        k[1].metric("Implied price return", f"{val['upside']:+.0%}")
        k[2].metric("Terminal value share of EV", f"{val['terminal_share_of_ev']:.0%}")
        fig = go.Figure()
        fig.add_trace(go.Bar(x=YRS, y=fn["net_sales"] / 1000, name="Net sales", marker_color=LIGHT))
        fig.add_trace(go.Bar(x=YRS, y=fn["fcff"] / 1000, name="Free cash flow to the firm", marker_color=NAVY))
        fig.update_layout(barmode="group")
        chart(fig, "Net sales and free cash flow to the firm ($bn)", h=280)

    st.markdown("### Sensitivity and reverse DCF")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(esc("**Value per share by WACC and terminal growth, base case ($)**"))
        sens = D["sens"].copy()
        sens.index = [f"{float(i):.2%}" for i in sens.index]
        sens.columns = [f"{float(c):.1%}" for c in sens.columns]
        sens.index.name = "WACC"
        st.dataframe(sens.style.format("{:.0f}"), width="stretch")
        st.caption(esc(f"Every value in this grid is below the ${SHARE_PRICE:.2f} price."))
    with c2:
        st.markdown("**What would bring the value up to the price**")
        rv = D["reverse"].copy()
        rv = rv[rv["item"].isin(["Terminal growth after 2035", "WACC", "Core margin shift in every year from 2027 (percentage points)",
                                 "Multiple of the named-asset pipeline", "Value per share with 2035 sales at consensus"])]
        rv["value"] = [f"{v:.1%}" if i in ("Terminal growth after 2035", "WACC") else (f"${v:.0f}" if "Value per share" in i else f"{v:.1f}")
                       for i, v in zip(rv["item"], rv["value"])]
        table(rv.rename(columns={"item": "Assumption changed", "value": "Value needed", "note": "Base case"}))
        st.caption("Each row changes one assumption and holds the others constant. These are alternative ways of reaching the price, "
                   "not a measure of what the market actually expects.")

    with st.expander("DCF bridge, base case"):
        b = D["bridge"].copy()
        b["value"] = [f"{v:,.4f}" if 0 < abs(v) < 2 else (f"{v:,.2f}" if abs(v) < 1000 else f"{v:,.0f}") for v in b["value"]]
        table(b.rename(columns={"item": "Item", "value": "$m unless stated"}))
        st.caption("Cash flows are discounted to 30 September 2026, the date of the balance sheet in the bridge, and the equity value is carried "
                   f"forward to 27 November 2026 at the {S['cost_of_equity']:.2%} cost of equity. Bonds are at fair value and leases are treated as debt.")
    with st.expander("Terminal value and the return on new capital"):
        st.markdown(
            f"Growth has to be paid for. If new investment earns a return *r*, sustaining growth *g* requires reinvesting *g / r* of operating "
            f"profit after tax (NOPAT). The terminal cash flow is therefore NOPAT x (1 + g) x (1 - g / r). The base case uses r = "
            f"{S['return_on_new_capital']:.1%}, the average of Novartis's return on invested capital in 2024 and 2025, so 2.0% growth needs "
            f"{S['terminal_reinvestment_rate']:.1%} of NOPAT to be reinvested.\n\n"
            f"The earlier version of the model implied a 55% return on new capital in the base case, and negative net reinvestment in the bull "
            f"case. I did not consider either defensible. Assuming new investment only earns the WACC, so that growth adds no value, gives "
            f"{D_}{S['value_ronic_equal_wacc']:.0f} per share."
        )
        rt = D["ronic"].rename(columns={"return_on_new_capital": "Return on new capital", "bear": "Bear ($)", "base": "Base ($)", "bull": "Bull ($)"})
        table(rt, {"Bear ($)": "{:.0f}", "Base ($)": "{:.0f}", "Bull ($)": "{:.0f}"})
        tc = D["terminal"].copy()
        tc["value"] = [f"{v:.1f}x" if "EBITDA" in i else f"{v:.1%}" for i, v in zip(tc["item"], tc["value"])]
        table(tc.rename(columns={"item": "Check", "value": "Value", "note": "Reference"}))
    with st.expander("Financial forecast and history"):
        _, _, fb, _, _ = scenario("base")
        ft = fb[["net_sales", "sales_growth", "core_margin", "core_operating_income", "ebit", "nopat", "fcff"]].T
        ft.columns = YRS
        ft.index = ["Net sales ($m)", "Growth", "Core operating margin", "Core operating income ($m)", "EBIT ($m)", "NOPAT ($m)", "FCFF ($m)"]
        st.dataframe(ft.map(lambda v: f"{v:.1%}" if abs(v) < 1.5 else f"{v:,.0f}"), width="stretch")
        h = D["hist"][["fy2023", "fy2024", "fy2025", "nine_m_2026"]].copy()
        h.columns = ["2023A", "2024A", "2025A", "9M 2026A"]
        h.index = ["Net sales ($m)", "Sales growth", "Gross margin", "IFRS operating margin", "Core operating margin",
                   "R&D / sales", "Capex / sales", "FCF margin", "Net debt / EBITDA (x)", "ROIC"]
        fh = h.copy().astype(object)
        for i in h.index:
            for c in h.columns:
                v = h.loc[i, c]
                fh.loc[i, c] = "" if pd.isna(v) else (f"{v:,.0f}" if "$m" in i else (f"{v:.2f}" if "(x)" in i else f"{v:.1%}"))
        st.dataframe(fh, width="stretch")
        fr = D["fcf_rec"].copy()
        fr["usd_m"] = fr["usd_m"].map("{:,.0f}".format)
        table(fr.rename(columns={"item": "2025 free cash flow reconciliation", "usd_m": "$m"}))
    with st.expander("Cost of capital"):
        W = D["wacc"]
        k = st.columns(5)
        k[0].metric("WACC", f"{W['wacc_base']:.2%}")
        k[1].metric("Risk-free rate", f"{W['risk_free_rate']:.2%}")
        k[2].metric("Beta (adjusted)", f"{W['beta_base']:.2f}")
        k[3].metric("Equity risk premium", f"{W['erp_base']:.2%}")
        k[4].metric("Pre-tax cost of debt", f"{W['kd_base']:.2%}")
        st.markdown(f"The range runs from {W['wacc_low']:.2%} to {W['wacc_high']:.2%}. I built it without a Bloomberg Terminal, from the 10-year "
                    "Treasury yield, my own and peer beta regressions, Damodaran and Kroll equity risk premiums, ICE BofA AA bond yields and "
                    "the Q3 2026 balance sheet. A US dollar rate is used because the forecast is in US dollars.")
        cmp = D["wacc_cmp"][["wacc", "source"]].copy()
        cmp["wacc"] = cmp["wacc"].map("{:.2%}".format)
        st.dataframe(cmp.rename(columns={"wacc": "WACC", "source": "Basis"}), width="stretch")
        bt = D["betas"][["estimate", "raw_beta", "adjusted_beta", "r_squared", "observations"]].copy()
        bt.columns = ["Estimate", "Raw beta", "Adjusted beta", "R squared", "Observations"]
        table(bt, {"Raw beta": "{:.2f}", "Adjusted beta": "{:.2f}", "R squared": "{:.2f}"})
    footer()


# Risks & Catalysts
def risks():
    st.markdown("# Risks & Catalysts")
    st.markdown('<div class="sub">Developments that could strengthen or weaken the investment view.</div>', unsafe_allow_html=True)
    hold_lo, hold_hi = S["base_value_per_share"] / 1.10, S["base_value_per_share"] / 0.90
    st.markdown(
        f"""### Risks to the view

1. Novartis expects more than 35 potentially submission-enabling readouts by 2031. Reaching the price through the pipeline alone would need about {S['implied_pipeline_multiple']:.1f} times the named-asset forecast.
2. Early-stage programmes, assets without peak guidance and acquisitions are not counted and could close part of the gap to consensus.
3. The price is consistent with the base-case cash flows at a {S['implied_wacc']:.1%} WACC, so a lower risk-free rate or equity risk premium would raise the value.
4. Generic or biosimilar entry for Kisqali, Cosentyx or Kesimpta later than the 20-F dates would add value.
5. The Pluvicto bull case adds {D_}{S['pluvicto_bull_only_value'] - S['base_value_per_share']:.0f} per share and the bear case removes {D_}{S['base_value_per_share'] - S['pluvicto_bear_only_value']:.0f}.

### Conditions for revising the view

The view would move towards HOLD at a share price between about {D_}{hold_lo:.0f} and {D_}{hold_hi:.0f}, within 10% of fair value. It would also change on positive Phase III results for abelacimab (2027), ianalumab in lupus and ITP (2027) or 225Ac-PSMA-617 (2028); on delivery of the +5% sales growth guided to 2031 with a margin above 40% by 2029; or on settlements that delay generic entry beyond 2031.
"""
    )
    ct = D["catalysts"].copy()
    ct.columns = ["Catalyst", "Timing", "What to monitor", "Supports the view if", "Weakens the view if"]
    st.markdown("### Catalyst calendar")
    table(ct)
    footer()


# Research & Data
def research():
    st.markdown("# Research & Data")
    st.markdown("### Research materials")
    files = [
        ("Equity Research Report (PDF)", ROOT / "report" / "Novartis_Equity_Research.pdf", "application/pdf",
         "Seven-page report: investment view, Pluvicto forecast, portfolio, valuation, risks."),
        ("Financial Model (Excel)", ROOT / "financial_model" / "Novartis_Valuation.xlsx",
         "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
         "Formula-driven workbook with a scenario switch; matches the Python model."),
        ("Investment Presentation (PowerPoint)", ROOT / "report" / "Novartis_Pitch_Deck.pptx",
         "application/vnd.openxmlformats-officedocument.presentationml.presentation",
         "Six slides for a five-minute pitch, with speaker notes."),
    ]
    cols = st.columns(3)
    for col, (label, path, mime, desc) in zip(cols, files):
        with col:
            if path.exists():
                st.download_button(label, path.read_bytes(), file_name=path.name, mime=mime, key=f"dl_{path.name}", width="stretch")
            st.caption(desc)
    st.markdown(f"Code, data and notebooks: [{REPO.replace('https://', '')}]({REPO})")

    st.markdown("### Research documentation")
    with st.expander("Methodology"):
        st.markdown(
            "- **Pluvicto.** US patients are counted in two treatment lines, mHSPC and mCRPC; patients actually treated in mHSPC leave the mCRPC pool "
            "two years later. Patients become dose demand, limited by US treatment capacity. US and rest-of-world doses together are then limited by "
            "the share of Novartis's global manufacturing capacity available to Pluvicto. 2026 is calibrated to reported sales.\n"
            "- **Group sales.** Sixteen brands are forecast separately, split into US and ex-US so each loses exclusivity in its own year (2025 Form 20-F). "
            "A declining remaining portfolio and a risk-adjusted pipeline of 13 named assets complete the total.\n"
            "- **Cash flow.** Core operating income less amortisation and cash non-core charges, taxed at 17%, plus depreciation and amortisation, "
            "less capex, licensing and bolt-on deals (5% of sales) and working capital.\n"
            "- **Valuation.** Mid-period DCF to the 30 September 2026 balance sheet date, with bonds at fair value and leases as debt; equity value is "
            f"carried forward to 27 November 2026 at the cost of equity. The terminal value funds 2.0% growth at a {S['return_on_new_capital']:.1%} "
            "return on new capital.\n"
            "- **Evidence labels.** Every input is marked as a reported actual, management guidance, external evidence or an analyst assumption."
        )
    with st.expander("Model assumptions"):
        asm = D["assumptions"][["section", "description", "unit", "bear", "base", "bull", "evidence_type", "rationale"]]
        asm.columns = ["Section", "Input", "Unit", "Bear", "Base", "Bull", "Evidence type", "Rationale and source"]
        table(asm)
    with st.expander("Sources and references"):
        st.dataframe(D["sources"], hide_index=True, width="stretch", column_config={"source_url": st.column_config.LinkColumn("source_url")})
        st.caption("Consensus figures come from Novartis's public investor presentation, not from a Bloomberg Terminal.")
    with st.expander("Model revision history"):
        st.markdown("Each change was applied in turn, so the effect of each on value per share is visible.")
        rv = D["revisions"][["review", "step", "bear_value", "base_value", "bull_value", "base_change"]].copy()
        rv.columns = ["Review", "Change", "Bear ($)", "Base ($)", "Bull ($)", "Change in base ($)"]
        table(rv, {"Bear ($)": "{:.1f}", "Base ($)": "{:.1f}", "Bull ($)": "{:.1f}", "Change in base ($)": "{:+.1f}"})
        doc = ROOT / "report" / "Model_Revisions.md"
        if doc.exists():
            st.markdown(doc.read_text().split("\n", 1)[1].replace("$", D_))
    with st.expander("Reproducibility"):
        st.markdown(
            f"""Clone [{REPO.replace('https://', '')}]({REPO}), then from the repository root:

```
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-analysis.txt
python src/download_data.py          # refreshes market data
python src/build_outputs.py          # runs every scenario
python src/build_workbook.py --overwrite
python src/check_workbook.py         # Excel against Python
python src/build_report.py
node src/deck/build_deck.js
streamlit run app.py
```

The Excel workbook reproduces the Python value per share to within one cent in each scenario."""
        )
    footer()


pg = st.navigation(
    [st.Page(overview, title="Overview", default=True), st.Page(commercial, title="Commercial Analysis", url_path="commercial"),
     st.Page(valuation, title="Financials & Valuation", url_path="valuation"), st.Page(risks, title="Risks & Catalysts", url_path="risks"),
     st.Page(research, title="Research & Data", url_path="research")],
    position="top",
)
pg.run()
