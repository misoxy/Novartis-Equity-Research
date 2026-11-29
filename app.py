"""Healthcare Equity Intelligence | Novartis Research

Streamlit dashboard for the Novartis equity research project.
Current module: cost of capital (WACC). Revenue forecast and DCF tabs will be
added as those parts of the model are finished.

Run locally:   streamlit run app.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
PROC = ROOT / "data" / "processed"

# Chart colours (validated categorical palette, light mode)
BLUE, ORANGE, AQUA, GREY = "#2a78d6", "#eb6834", "#1baf7a", "#8a8984"
INK, INK_2, GRID = "#0b0b0b", "#52514e", "#ecebe7"

st.set_page_config(
    page_title="Healthcare Equity Intelligence | Novartis Research",
    page_icon="📈",
    layout="wide",
)


# Data
@st.cache_data
def load():
    summary = json.loads((PROC / "wacc_summary.json").read_text())
    return {
        "summary": summary,
        "scenarios": pd.read_csv(PROC / "wacc_scenarios.csv", index_col=0),
        "betas": pd.read_csv(PROC / "beta_estimates_nvs.csv"),
        "peers": pd.read_csv(PROC / "beta_peers.csv"),
        "rolling": pd.read_csv(PROC / "rolling_beta_nvs.csv", index_col=0, parse_dates=True),
        "comparison": pd.read_csv(PROC / "wacc_comparison.csv", index_col=0),
        "kd": pd.read_csv(PROC / "cost_of_debt_estimates.csv", index_col=0),
        "erp": pd.read_csv(PROC / "erp_estimates.csv", index_col=0),
        "crp": pd.read_csv(PROC / "country_risk_weights.csv", index_col=0),
        "capital": pd.read_csv(PROC / "capital_structure.csv", index_col=0),
        "sources": pd.read_csv(ROOT / "data" / "sources.csv", dtype=str),
    }


D = load()
S = D["summary"]


def style_fig(fig: go.Figure, height: int = 380, y_pct: bool = False, x_pct: bool = False) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=40, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial, sans-serif", size=13, color=INK_2),
        hoverlabel=dict(bgcolor="white", font_size=13),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    fig.update_xaxes(showgrid=False, linecolor="#c3c2b7", tickformat=".1%" if x_pct else None)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickformat=".1%" if y_pct else None)
    return fig


def pct(x: float, d: int = 2) -> str:
    return f"{x:.{d}%}"


# Header
st.title("Healthcare Equity Intelligence")
st.markdown(
    "**Novartis AG (NYSE: NVS)** · Capacity-constrained revenue forecast and equity valuation  \n"
    f"Valuation date {pd.Timestamp(S['valuation_date']):%d %B %Y} · all figures in US dollars"
)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("NVS share price", f"${S['share_price']:.2f}")
c2.metric("Market value of equity", f"${S['equity_value_usd_m'] / 1000:,.1f} bn")
c3.metric("Debt at market value", f"${S['debt_market_value_usd_m'] / 1000:,.1f} bn")
c4.metric("Base WACC", pct(S["wacc_base"]))
c5.metric("WACC range", f"{S['wacc_low']:.1%} to {S['wacc_high']:.1%}")

tab_overview, tab_wacc, tab_beta, tab_inputs, tab_sources = st.tabs(
    ["Overview", "Cost of Capital", "Beta Analysis", "Inputs", "Sources"]
)

# Overview
with tab_overview:
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Research question")
        st.markdown(
            "Can Novartis convert the growing clinical demand for **Pluvicto** into sustainable revenue and "
            "cash flow, and does the current share price reflect the opportunities and risks of radioligand therapy?"
        )
        st.subheader("Where the project stands")
        st.markdown(
            "| Module | Status |\n|---|---|\n"
            "| Cost of capital (WACC) | Complete, shown in this app |\n"
            "| Historical financial analysis | In progress |\n"
            "| Patient-based, capacity-constrained Pluvicto forecast | In progress |\n"
            "| DCF, scenarios and reverse DCF | Not started |\n"
            "| Rating and price target | Decided only after the valuation is complete |"
        )
    with right:
        st.subheader("Key facts, Q3 2026")
        src = D["sources"].set_index("variable")["value"]
        st.markdown(
            f"* Pluvicto net sales: **USD {float(src['pluvicto_sales_q3']):,.0f} m** in Q3 2026, "
            f"**USD {float(src['pluvicto_sales_9m']):,.0f} m** in 9M 2026 (+42% in USD)\n"
            f"* Group net sales 9M 2026: **USD {float(src['net_sales_9m']) / 1000:,.1f} bn**\n"
            f"* Net debt: **USD {float(src['net_debt_reported']) / 1000:,.1f} bn** at 30 Sep 2026, up from USD 21.9 bn "
            "after the Avidity Biosciences acquisition\n"
            f"* Credit rating: **{src['credit_rating']}**"
        )
        st.caption("Source: Novartis Q3 2026 Interim Financial Report and media release, 27 October 2026.")

# WACC
with tab_wacc:
    st.subheader("Build your own WACC")
    st.caption("Sliders start at the base case. Move them to see how each input changes the discount rate.")
    a, b = st.columns([2, 3])
    with a:
        # Sliders work in percent so the labels read 4.94% rather than 0.0494
        rf = st.slider("Risk-free rate (10-year Treasury)", 3.0, 6.0, round(S["risk_free_rate"] * 100, 2), 0.01, format="%.2f%%") / 100
        beta = st.slider("Beta (adjusted)", 0.30, 1.20, float(round(S["beta_base"], 3)), 0.001, format="%.3f")
        erp = st.slider("Equity risk premium", 3.5, 7.0, round(S["erp_base"] * 100, 3), 0.005, format="%.3f%%") / 100
        kd = st.slider("Pre-tax cost of debt", 4.0, 7.0, round(S["kd_base"] * 100, 2), 0.01, format="%.2f%%") / 100
        tax = st.slider("Tax rate", 10.0, 25.0, round(S["tax_rate"] * 100, 1), 0.5, format="%.1f%%") / 100
        wd = st.slider("Debt weight, D/(D+E)", 0.0, 30.0, round(S["debt_weight"] * 100, 2), 0.01, format="%.2f%%") / 100
    ke = rf + beta * erp
    kd_at = kd * (1 - tax)
    w = (1 - wd) * ke + wd * kd_at
    with b:
        m1, m2, m3 = st.columns(3)
        m1.metric("Cost of equity", pct(ke), f"{(ke - S['cost_of_equity_base']) * 100:+.2f} pp vs base", delta_color="off")
        m2.metric("After-tax cost of debt", pct(kd_at))
        m3.metric("WACC", pct(w), f"{(w - S['wacc_base']) * 100:+.2f} pp vs base", delta_color="off")
        st.latex(r"WACC = \tfrac{E}{D+E}\,(R_f + \beta \cdot ERP) + \tfrac{D}{D+E}\,R_d\,(1-T)")
        st.markdown(
            f"= {1 - wd:.1%} × ({rf:.2%} + {beta:.3f} × {erp:.2%}) + {wd:.1%} × {kd:.2%} × (1 − {tax:.1%}) "
            f"= **{w:.2%}**"
        )
        cmp = D["comparison"]["wacc"].copy()
        cmp.loc["Your inputs (sliders)"] = w
        order = ["Your inputs (sliders)", "This project, base case", "Bloomberg method, public data",
                 "Alpha Spread (third party)", "Damodaran, US pharma industry", "Damodaran, global pharma industry"]
        cmp = cmp.reindex(order)
        colors = [ORANGE, BLUE] + ["#b7d3f6"] * 4
        fig = go.Figure(go.Bar(
            x=cmp.values, y=cmp.index, orientation="h", marker_color=colors,
            text=[f"{v:.2%}" for v in cmp.values], textposition="outside",
            hovertemplate="%{y}: %{x:.2%}<extra></extra>",
        ))
        fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
        fig.update_layout(title="WACC compared with other estimates")
        style_fig(fig, 320, x_pct=True)
        fig.update_xaxes(range=[0, max(cmp.max(), 0.10) * 1.15])
        st.plotly_chart(fig, width="stretch")

    st.subheader("Scenarios")
    sc = D["scenarios"].copy()
    labels = {
        "risk_free_rate": "Risk-free rate", "beta": "Beta (adjusted)", "equity_risk_premium": "Equity risk premium",
        "cost_of_equity": "Cost of equity", "pre_tax_cost_of_debt": "Pre-tax cost of debt", "tax_rate": "Tax rate",
        "after_tax_cost_of_debt": "After-tax cost of debt", "weight_equity": "Weight of equity",
        "weight_debt": "Weight of debt", "wacc": "WACC",
    }
    sc.index = [labels[i] for i in sc.index]
    shown = sc.apply(lambda col: [f"{v:.3f}" if name == "Beta (adjusted)" else f"{v:.2%}" for name, v in col.items()])
    st.dataframe(shown, width="stretch")
    st.markdown(
        "* **Low:** Bloomberg's default beta method (S&P 500, two years weekly), Damodaran's market-implied ERP, "
        "synthetic-rating cost of debt.\n"
        "* **Base:** average of Novartis's own global beta and the peer bottom-up beta; ERP midway between "
        "Damodaran (4.41%) and Kroll restated to a 10-year basis (5.42%); AA corporate yield.\n"
        "* **High:** five-year monthly beta against MSCI ACWI; Kroll ERP on a 10-year basis; Novartis's own new-issue spread."
    )

    st.subheader("Sensitivity: WACC by beta and equity risk premium")
    betas_g = np.round(np.arange(0.45, 0.951, 0.05), 2)
    erps_g = np.round(np.arange(0.04, 0.0601, 0.0025), 4)
    z = np.array([[(1 - S["debt_weight"]) * (S["risk_free_rate"] + bb * ee)
                   + S["debt_weight"] * S["kd_base"] * (1 - S["tax_rate"]) for ee in erps_g] for bb in betas_g])
    heat = go.Figure(go.Heatmap(
        z=z, x=[f"{e:.2%}" for e in erps_g], y=[f"{bb:.2f}" for bb in betas_g],
        colorscale=[[0, "#eef4fd"], [1, "#5598e7"]],
        text=[[f"{v:.1%}" for v in row] for row in z], texttemplate="%{text}", textfont=dict(size=11, color=INK),
        hovertemplate="Beta %{y}, ERP %{x}: WACC %{z:.2%}<extra></extra>", showscale=False, xgap=2, ygap=2,
    ))
    heat.update_xaxes(title="Equity risk premium", type="category")
    heat.update_yaxes(title="Beta", gridcolor="rgba(0,0,0,0)", type="category")
    st.plotly_chart(style_fig(heat, 460), width="stretch")
    st.caption("Holds the base cost of debt (5.58%), tax rate (16.5%) and market-value weights.")

    with st.expander("How this replaces Bloomberg's WACC function"):
        st.markdown(
            "| Input | Bloomberg | Public source used |\n|---|---|---|\n"
            "| Risk-free rate | Government bond yield | US Treasury daily par yield curve |\n"
            "| Beta | BETA: adjusted beta, 2 years weekly vs local index | Own regressions on Yahoo Finance prices, plus peer bottom-up beta |\n"
            "| Equity risk premium | Bloomberg's own country risk premium | Damodaran implied ERP and Kroll recommended ERP |\n"
            "| Cost of debt | Government yield + credit spread | ICE BofA AA corporate yield (FRED), Novartis new-issue yield, Damodaran rating spreads |\n"
            "| Weights | Market cap and book debt | Market cap and fair-value debt from the Q3 2026 report |\n"
            "| Tax rate | Effective tax rate | Core tax rate (16.5%); IFRS rate used in the Bloomberg replication |\n\n"
            "Bloomberg's own ERP cannot be reproduced, so the replication uses this project's base ERP. "
            "The Excel model has blank cells to enter the terminal values for a line-by-line comparison."
        )
    with st.expander("Why the discount rate must be in US dollars"):
        st.markdown(
            f"The forecast is in US dollars, so every rate must be too. The Swiss 10-year yield is about "
            f"{float(D['sources'].set_index('variable').loc['swiss_10y_yield', 'value']):.2f}%. Using it with USD cash flows "
            f"would cut the WACC by roughly 4 percentage points and inflate the valuation. If a CHF discount rate is ever "
            f"needed, convert the USD WACC with the interest rate differential: the base case equals about "
            f"**{S['wacc_chf_equivalent']:.1%}** in CHF terms."
        )

# Beta
with tab_beta:
    st.subheader("Novartis beta estimates")
    bt = D["betas"].copy()
    bt_show = bt[["estimate", "raw_beta", "std_error", "ci_low_95", "ci_high_95", "r_squared", "adjusted_beta", "observations"]]
    bt_show.columns = ["Estimate", "Raw beta", "Std error", "95% low", "95% high", "R squared", "Adjusted beta", "Observations"]
    st.dataframe(bt_show.style.format({c: "{:.3f}" for c in bt_show.columns[1:7]}), width="stretch", hide_index=True)
    st.markdown(
        "* Against the S&P 500 the beta is low (about 0.3 to 0.4) and the market explains under 10% of Novartis's "
        "returns. Against the global index the fit roughly doubles.\n"
        "* The SIX listing against the SMI gives a beta near 1 because Novartis is one of the index's three largest "
        "members. It is not a sign of higher risk.\n"
        "* Raw betas are adjusted toward 1 (0.67 × raw + 0.33), the same Blume adjustment Bloomberg uses."
    )

    st.markdown("**Rolling two-year weekly beta**")
    r = D["rolling"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=r.index, y=r["vs MSCI ACWI"], name="vs MSCI ACWI", line=dict(color=BLUE, width=2),
                             hovertemplate="%{x|%d %b %Y}: %{y:.2f}<extra>vs MSCI ACWI</extra>"))
    fig.add_trace(go.Scatter(x=r.index, y=r["vs S&P 500"], name="vs S&P 500", line=dict(color=ORANGE, width=2),
                             hovertemplate="%{x|%d %b %Y}: %{y:.2f}<extra>vs S&P 500</extra>"))
    fig.add_hline(y=1, line=dict(color=GREY, width=1, dash="dot"))
    fig.update_layout(hovermode="x unified")
    fig.update_yaxes(range=[0, 1.25], title="Raw beta")
    st.plotly_chart(style_fig(fig, 400), width="stretch")
    st.caption("Source: Yahoo Finance total returns, 104-week rolling regressions. Author's calculation.")

    st.subheader("Peer group and bottom-up beta")
    p = D["peers"].sort_values("beta_raw")
    fig = go.Figure(go.Bar(
        x=p["beta_raw"], y=p["company"], orientation="h", marker_color="#b7d3f6",
        error_x=dict(type="data", array=1.96 * p["std_error"], color=GREY, thickness=1),
        customdata=np.stack([p["beta_unlevered"], p["debt_to_equity"], p["r_squared"]], axis=1),
        hovertemplate="%{y}<br>Raw beta %{x:.2f}<br>Unlevered %{customdata[0]:.2f}<br>D/E %{customdata[1]:.2f}"
                      "<br>R squared %{customdata[2]:.2f}<extra></extra>",
        name="Peer raw beta",
    ))
    fig.add_vline(x=S["beta_nvs_raw"], line=dict(color=BLUE, width=2))
    fig.add_vline(x=S["beta_base"], line=dict(color=ORANGE, width=2))
    fig.add_annotation(x=S["beta_nvs_raw"], y=1.02, yref="paper", text=f"Novartis raw {S['beta_nvs_raw']:.2f}",
                       showarrow=False, font=dict(color=INK, size=12), xanchor="right")
    fig.add_annotation(x=S["beta_base"], y=1.02, yref="paper", text=f"Base beta {S['beta_base']:.2f}",
                       showarrow=False, font=dict(color=INK, size=12), xanchor="left")
    fig.update_layout(title=" ", showlegend=False)
    fig.update_xaxes(title="Beta against MSCI ACWI, 5 years weekly (lines show 95% interval)")
    st.plotly_chart(style_fig(fig, 460), width="stretch")
    st.markdown(
        f"Median unlevered peer beta **{S['beta_peer_median_unlevered']:.3f}**, relevered at Novartis's market-value "
        f"debt-to-equity and Blume adjusted, is close to Novartis's own adjusted beta. The base beta of "
        f"**{S['beta_base']:.3f}** is the average of the two."
    )

# Inputs
with tab_inputs:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Capital structure (USD m)")
        st.dataframe(D["capital"].style.format("{:,.0f}"), width="stretch")
        st.caption("Bonds at fair value (USD 37.4 bn against 40.4 bn carrying). Lease liabilities included as debt.")
        st.subheader("Equity risk premium evidence")
        erp_t = D["erp"].copy()
        erp_t.columns = ["ERP"]
        st.dataframe(erp_t.style.format("{:.2%}"), width="stretch")
    with c2:
        st.subheader("Pre-tax cost of debt evidence")
        kd_t = D["kd"].copy()
        kd_t.columns = ["Pre-tax cost of debt", "Working"]
        st.dataframe(kd_t.style.format({"Pre-tax cost of debt": "{:.2%}"}), width="stretch")
        st.subheader("Sales-weighted country risk")
        crp_t = D["crp"].copy()
        crp_t.columns = ["Sales 9M 2026 (USD m)", "Sales weight", "Country risk premium", "Weighted"]
        st.dataframe(crp_t.style.format({"Sales 9M 2026 (USD m)": "{:,.0f}", "Sales weight": "{:.1%}",
                                         "Country risk premium": "{:.2%}", "Weighted": "{:.2%}"}),
                     width="stretch")
        st.caption("Country risk premiums: Damodaran, July 2026 update, GDP-weighted by region.")

# Sources
with tab_sources:
    st.subheader("Source register")
    st.caption("Every input with its value, period, publication date, link and evidence type.")
    src = D["sources"]
    kinds = st.multiselect("Evidence type", sorted(src["evidence_type"].unique()), default=sorted(src["evidence_type"].unique()))
    st.dataframe(
        src[src["evidence_type"].isin(kinds)],
        width="stretch", hide_index=True,
        column_config={"source_url": st.column_config.LinkColumn("source_url")},
    )
    st.markdown(
        "**Evidence types.** *Reported actual*: published historical result. *Management guidance*: company "
        "expectation. *External evidence*: independent market or regulatory data. *Analyst assumption*: my own "
        "estimate, with the method stated."
    )

st.divider()
st.caption(
    "Independent student research for educational purposes. Not investment advice. Market data from public sources "
    "as of the valuation date; no Bloomberg data is shown."
)
