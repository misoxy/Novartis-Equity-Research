"""Healthcare Equity Intelligence | Novartis (NVS)

Interactive equity research dashboard: capacity-constrained Pluvicto forecast, brand-level
group forecast and DCF. All numbers come from src/model.py and data/processed/.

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

BLUE, ORANGE, AQUA, YELLOW, GREY = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#8a8984"
LIGHT_BLUE, INK, INK_2, GRID = "#b7d3f6", "#0b0b0b", "#52514e", "#ecebe7"

st.set_page_config(page_title="Novartis (NVS) | Healthcare Equity Intelligence", page_icon="📉", layout="wide")

st.markdown(
    """
<style>
.block-container {padding-top: 1.6rem; max-width: 1400px;}
.hero {background:#0f2747; color:#fff; border-radius:10px; padding:18px 24px; margin-bottom:14px;}
.hero h1 {color:#fff; font-size:1.65rem; margin:0 0 4px 0; font-weight:700;}
.hero .sub {color:#c9d6ea; font-size:0.92rem;}
.badge {display:inline-block; padding:3px 12px; border-radius:6px; font-weight:700; font-size:0.95rem; margin-left:10px; vertical-align:middle;}
.sell {background:#e34948; color:#fff;}
.hold {background:#eda100; color:#0b0b0b;}
.buy {background:#1baf7a; color:#fff;}
.kpi {background:#ffffff; border:1px solid #e6e4de; border-radius:10px; padding:12px 14px; height:100%;}
.kpi .label {color:#52514e; font-size:0.76rem; text-transform:uppercase; letter-spacing:0.03em;}
.kpi .value {color:#0b0b0b; font-size:1.5rem; font-weight:700; line-height:1.25;}
.kpi .note {color:#8a8984; font-size:0.78rem;}
.thesis {background:#ffffff; border-left:4px solid #2a78d6; border-radius:6px; padding:12px 16px; margin:12px 0 10px 0;}
.thesis li {margin-bottom:4px;}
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
        "summary": j("model_summary.json"),
        "wacc": j("wacc_summary.json"),
        "scenarios": c("valuation_scenarios.csv"),
        "sens": c("dcf_sensitivity_wacc_growth.csv", index_col=0),
        "reverse": c("reverse_dcf.csv"),
        "validation": c("pluvicto_validation.csv"),
        "fcf_rec": c("fcf_reconciliation_2025.csv"),
        "bridge": c("dcf_bridge_base.csv"),
        "hist": c("historical_metrics.csv", index_col=0),
        "betas": c("beta_estimates_nvs.csv"),
        "wacc_cmp": c("wacc_comparison.csv", index_col=0),
        "quarterly": pd.read_csv(DATA / "pluvicto_quarterly_sales.csv"),
        "clinical": pd.read_csv(DATA / "clinical_evidence.csv"),
        "catalysts": pd.read_csv(DATA / "catalysts.csv"),
        "assumptions": pd.read_csv(DATA / "assumptions.csv"),
        "brands_in": pd.read_csv(DATA / "brand_assumptions.csv"),
        "sources": pd.read_csv(DATA / "sources.csv", dtype=str),
    }


@st.cache_data
def scenario(name: str, overrides: tuple = (), pluvicto_from: str | None = None):
    r = run_scenario(name, overrides=dict(overrides) or None, pluvicto_from=pluvicto_from)
    return r.pluvicto, r.brands, r.financials, {k: v for k, v in r.valuation.items() if k != "pv_by_year"}


D = load()
S = D["summary"]
YRS = [f"{y}E" for y in YEARS]


def fig_style(fig, h=360, xpct=False, legend=True):
    fig.update_layout(
        height=h, margin=dict(l=8, r=8, t=40, b=40), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial, sans-serif", size=12, color=INK_2), hoverlabel=dict(bgcolor="white", font_size=12),
        legend=dict(orientation="h", yanchor="top", y=-0.14, xanchor="left", x=0), showlegend=legend,
        title_font=dict(size=14, color=INK),
    )
    fig.update_xaxes(showgrid=False, linecolor="#c3c2b7", tickformat=".0%" if xpct else None)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def kpi(col, label, value, note=""):
    col.markdown(f'<div class="kpi"><div class="label">{label}</div><div class="value">{value}</div><div class="note">{note}</div></div>',
                 unsafe_allow_html=True)


def pct_or_num(v):
    if isinstance(v, str):
        return v
    return f"{v:.0%}" if abs(v) < 1.5 else f"{v:,.0f}"


# Header
badge = {"SELL": "sell", "HOLD": "hold", "BUY": "buy"}[S["rating"]]
st.markdown(
    f"""
<div class="hero">
  <h1>Novartis AG (NYSE: NVS) <span class="badge {badge}">{S['rating']}</span></h1>
  <div class="sub">From clinical efficacy to commercial value: a capacity-constrained Pluvicto forecast and DCF valuation
  &nbsp;|&nbsp; Valuation date 27 Nov 2026 &nbsp;|&nbsp; USD</div>
</div>
""",
    unsafe_allow_html=True,
)
k = st.columns(6)
kpi(k[0], "Price target (base DCF)", f"${S['price_target']:.0f}", f"vs price ${S['share_price']:.2f}")
kpi(k[1], "Downside to target", f"{S['upside_to_target']:+.0%}", "SELL below -10%")
kpi(k[2], "Bear / bull value", f"${S['bear_value']:.0f} / ${S['bull_value']:.0f}", f"25/50/25 weighted ${S['probability_weighted_value']:.0f}")
kpi(k[3], "Growth the price implies", f"{S['implied_terminal_growth']:.1%}", f"after 2035, vs {S['terminal_growth']:.1%} in base")
kpi(k[4], "Pluvicto peak sales (base)", f"${S['pluvicto_peak_base'] / 1000:.1f} bn", "management: USD 5 bn+")
kpi(k[5], "Pluvicto value per share", f"${S['pluvicto_value_per_share']:.0f}", f"{S['pluvicto_share_of_value']:.0%} of base value")

st.markdown(
    f"""
<div class="thesis"><b>The thesis in four lines</b><ol style="margin:6px 0 0 0;">
<li><b>Pluvicto works clinically, but US sales have stalled.</b> US sales have held at about USD 0.5 bn a quarter for four quarters. Treatment capacity (sites, staff, referrals) is the limit, not manufacturing.</li>
<li><b>USD 5 bn is a bull case.</b> The base case peaks at USD {S['pluvicto_peak_base'] / 1000:.1f} bn. Reaching USD 5 bn needs about 85,000 US doses a year by 2031, against about 68,000 in the base case.</li>
<li><b>Pluvicto is too small to move the stock.</b> It is worth about USD {S['pluvicto_value_per_share']:.0f} a share. The bigger issue is replacing about USD 17 bn of Kisqali, Cosentyx and Kesimpta sales lost after 2030.</li>
<li><b>The price already assumes success.</b> USD {S['share_price']:.2f} needs {S['implied_terminal_growth']:.1%} growth for ever after 2035, or a pipeline {S['implied_pipeline_multiple']:.1f} times the base risk-adjusted path.</li>
</ol></div>
""",
    unsafe_allow_html=True,
)

tabs = st.tabs(["Summary", "Pluvicto model", "Valuation", "Company forecast", "Clinical evidence", "Cost of capital",
                "Risks and catalysts", "Sources"])

# Summary
with tabs[0]:
    c1, c2 = st.columns([1.1, 1])
    with c1:
        sc = D["scenarios"].set_index("scenario")
        sens = D["sens"]
        bars = [
            ("Scenarios: bear to bull", sc.loc["Bear", "value_per_share"], sc.loc["Bull", "value_per_share"], BLUE),
            ("Base: WACC 6.9-8.2%, growth 1-3%", float(sens.values.min()), float(sens.values.max()), LIGHT_BLUE),
            ("Pluvicto bear to bull only", sc.loc["Pluvicto bear only", "value_per_share"], sc.loc["Pluvicto bull only", "value_per_share"], LIGHT_BLUE),
        ]
        fig = go.Figure()
        for lab, lo, hi, col in bars:
            fig.add_trace(go.Bar(y=[lab], x=[hi - lo], base=[lo], orientation="h", marker_color=col, width=0.5,
                                 hovertemplate=f"{lab}<br>USD {lo:.0f} to {hi:.0f}<extra></extra>", showlegend=False,
                                 text=f"{lo:.0f} to {hi:.0f}", textposition="inside", insidetextanchor="middle",
                                 textfont=dict(color=INK)))
        fig.add_vline(x=S["share_price"], line=dict(color=ORANGE, width=3))
        fig.add_vline(x=S["base_value_per_share"], line=dict(color=INK, width=1.5, dash="dash"))
        fig.add_annotation(x=S["share_price"], y=1.08, yref="paper", text=f"Price {S['share_price']:.0f}", showarrow=False, font=dict(color=INK))
        fig.add_annotation(x=S["base_value_per_share"], y=1.08, yref="paper", text=f"Base {S['base_value_per_share']:.0f}", showarrow=False, font=dict(color=INK))
        fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
        fig.update_xaxes(range=[40, 190], title="Value per share (USD)")
        fig.update_layout(title="Valuation range")
        st.plotly_chart(fig_style(fig, 310, legend=False), width="stretch")
    with c2:
        q = D["quarterly"]
        fig = go.Figure()
        fig.add_trace(go.Bar(x=q["quarter"], y=q["us"], name="United States", marker_color=BLUE,
                             hovertemplate="%{x}: USD %{y:,.0f} m<extra>US</extra>"))
        fig.add_trace(go.Bar(x=q["quarter"], y=q["rest_of_world"], name="Rest of world", marker_color=LIGHT_BLUE,
                             hovertemplate="%{x}: USD %{y:,.0f} m<extra>Rest of world</extra>"))
        fig.add_trace(go.Bar(x=q["quarter"], y=np.where(q["us"].isna(), q["total"], np.nan), name="Total (split not disclosed)",
                             marker_color="#d9d8d3", hovertemplate="%{x}: USD %{y:,.0f} m<extra>Total</extra>"))
        fig.add_hline(y=500, line=dict(color=ORANGE, dash="dash", width=1.5))
        fig.update_layout(barmode="stack", title="Pluvicto quarterly sales (USD m): US flat since Q4 2025")
        st.plotly_chart(fig_style(fig, 310), width="stretch")

    c3, c4 = st.columns([1.1, 1])
    with c3:
        _, brands, fin, _ = scenario("base")
        groups = {
            "Kisqali, Cosentyx, Kesimpta": (["Kisqali", "Cosentyx", "Kesimpta"], BLUE),
            "Pluvicto": (["Pluvicto"], ORANGE),
            "Other launch brands": (["Scemblix", "Leqvio", "Fabhalta", "Zolgensma Group", "Rhapsido"], AQUA),
            "Mature and declining": (["Entresto", "Ilaris", "Jakavi", "Xolair", "Lutathera", "Promacta/Revolade", "Tasigna", "Remaining portfolio"], "#d9d8d3"),
            "Risk-adjusted pipeline": (["Risk-adjusted pipeline"], YELLOW),
        }
        fig = go.Figure()
        for name, (members, col) in groups.items():
            vals = brands.loc[members].sum() / 1000
            fig.add_trace(go.Bar(x=YRS, y=vals, name=name, marker_color=col,
                                 hovertemplate="%{x}: USD %{y:.1f} bn<extra>" + name + "</extra>"))
        fig.update_layout(barmode="stack", title="Group sales by source, base case (USD bn)")
        st.plotly_chart(fig_style(fig, 340), width="stretch")
    with c4:
        t = D["scenarios"][["scenario", "value_per_share", "upside", "sales_cagr_2026_2031", "pluvicto_peak", "implied_terminal_growth"]].copy()
        t.columns = ["Scenario", "Value / share", "vs price", "Sales CAGR 26-31", "Pluvicto peak (USD m)", "Implied g"]
        st.markdown("**Scenario values**")
        st.dataframe(t.style.format({"Value / share": "${:.0f}", "vs price": "{:+.0%}", "Sales CAGR 26-31": "{:.1%}",
                                     "Pluvicto peak (USD m)": "{:,.0f}", "Implied g": "{:.1%}"}), hide_index=True, width="stretch")
        st.markdown(
            "**What would change the call:** Phase III wins that lift the risk-adjusted pipeline well above USD 16 bn by 2035; "
            "US Pluvicto sales above USD 0.65 bn a quarter in 2027; or the share price falling towards USD 120."
        )

# Pluvicto model
with tabs[1]:
    st.markdown("Change the drivers and the model recomputes patients, dose demand, capacity limits and revenue. "
                "Delivered doses = the lowest of demand, treatment capacity and manufacturing capacity.")
    left, right = st.columns([1, 2.3])
    with left:
        preset = st.radio("Start from", ["bear", "base", "bull"], index=1, horizontal=True, key="plu_preset")
        a0 = load_assumptions(preset)
        cap_g = st.slider("US treatment capacity growth a year", 0.0, 30.0, a0["us_treatment_capacity_growth"] * 100, 1.0, format="%.0f%%", key=f"cap{preset}") / 100
        mh = st.slider("Peak mHSPC uptake (share of eligible)", 5.0, 50.0, a0["mhspc_uptake_peak"] * 100, 1.0, format="%.0f%%", key=f"mh{preset}") / 100
        mc = st.slider("Peak mCRPC uptake (share of eligible)", 30.0, 60.0, a0["mcrpc_uptake_peak"] * 100, 1.0, format="%.0f%%", key=f"mc{preset}") / 100
        dm = st.slider("Doses per mCRPC patient", 3.0, 5.0, a0["doses_mcrpc"], 0.1, key=f"dm{preset}")
        dh = st.slider("Doses per mHSPC patient", 3.5, 6.0, a0["doses_mhspc"], 0.1, key=f"dh{preset}")
        pc = st.slider("US net price change a year", -5.0, 3.0, a0["us_price_change"] * 100, 0.5, format="%.1f%%", key=f"pc{preset}") / 100
        cl = st.slider("Demand lost to competing PSMA RLTs by 2030", 0.0, 30.0, a0["competition_share_loss"] * 100, 1.0, format="%.0f%%", key=f"cl{preset}") / 100
        ra = st.slider("Peak rest-of-world access", 25.0, 65.0, a0["row_access_peak"] * 100, 1.0, format="%.0f%%", key=f"ra{preset}") / 100
    a = dict(a0)
    a.update({"us_treatment_capacity_growth": cap_g, "mhspc_uptake_peak": mh, "mcrpc_uptake_peak": mc, "doses_mcrpc": dm,
              "doses_mhspc": dh, "us_price_change": pc, "competition_share_loss": cl, "row_access_peak": ra})
    p = pluvicto_forecast(a)
    with right:
        tot = p.loc["total_revenue"].astype(float)
        m = st.columns(4)
        kpi(m[0], "Peak Pluvicto sales", f"${tot.max() / 1000:.2f} bn", f"in {int(tot.idxmax())}")
        kpi(m[1], "2031E sales", f"${tot[2031] / 1000:.2f} bn", f"US ${float(p.loc['us_revenue', 2031]) / 1000:.2f} bn")
        unf = p.loc["us_unfulfilled_doses"].astype(float)
        kpi(m[2], "US doses lost to capacity", f"{unf.sum():,.0f}", "2026E-2035E total")
        bind = [y for y in YEARS if p.loc["us_binding_constraint", y] != "Demand"]
        kpi(m[3], "Years capacity binds", ", ".join(str(y) for y in bind) if bind else "None", "US")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=YRS, y=p.loc["us_doses_delivered"].astype(float), fill="tozeroy", name="Doses delivered",
                                 line=dict(color=LIGHT_BLUE, width=0.5), fillcolor="rgba(183,211,246,0.6)",
                                 hovertemplate="%{x}: %{y:,.0f}<extra>Delivered</extra>"))
        fig.add_trace(go.Scatter(x=YRS, y=p.loc["us_dose_demand"].astype(float), name="Dose demand", line=dict(color=ORANGE, width=2.5),
                                 hovertemplate="%{x}: %{y:,.0f}<extra>Demand</extra>"))
        fig.add_trace(go.Scatter(x=YRS, y=p.loc["us_treatment_capacity"].astype(float), name="Treatment capacity",
                                 line=dict(color=GREY, width=2, dash="dash"), hovertemplate="%{x}: %{y:,.0f}<extra>Treatment capacity</extra>"))
        fig.add_trace(go.Scatter(x=YRS, y=p.loc["us_mfg_capacity"].astype(float), name="Manufacturing capacity",
                                 line=dict(color=AQUA, width=2, dash="dot"), hovertemplate="%{x}: %{y:,.0f}<extra>Manufacturing</extra>"))
        fig.update_layout(title="US doses a year", hovermode="x unified")
        st.plotly_chart(fig_style(fig, 330), width="stretch")
        fig = go.Figure()
        fig.add_trace(go.Bar(x=YRS, y=p.loc["us_revenue"].astype(float) / 1000, name="US", marker_color=BLUE,
                             hovertemplate="%{x}: USD %{y:.2f} bn<extra>US</extra>"))
        fig.add_trace(go.Bar(x=YRS, y=p.loc["row_revenue"].astype(float) / 1000, name="Rest of world", marker_color=LIGHT_BLUE,
                             hovertemplate="%{x}: USD %{y:.2f} bn<extra>Rest of world</extra>"))
        fig.add_hline(y=5, line=dict(color=INK, dash="dot"), annotation_text="Management USD 5 bn+", annotation_position="top left")
        fig.update_layout(barmode="stack", title="Pluvicto revenue (USD bn)")
        st.plotly_chart(fig_style(fig, 300), width="stretch")
    with st.expander("Model detail by year"):
        rows = {"us_mcrpc_eligible": "Eligible mCRPC (after removing mHSPC-treated)", "us_mcrpc_uptake": "mCRPC uptake",
                "us_mhspc_eligible": "Eligible mHSPC", "us_mhspc_uptake": "mHSPC uptake", "us_dose_demand": "US dose demand",
                "us_treatment_capacity": "US treatment capacity", "us_mfg_capacity": "US manufacturing capacity",
                "us_doses_delivered": "US doses delivered", "us_binding_constraint": "Binding constraint",
                "us_net_price": "US net price per dose (USD)", "us_revenue": "US revenue (USD m)", "row_access": "Rest-of-world access",
                "row_doses": "Rest-of-world doses", "row_revenue": "Rest-of-world revenue (USD m)", "total_revenue": "Total revenue (USD m)"}
        t = p.loc[list(rows)].copy()
        t.index = list(rows.values())
        t.columns = YRS
        st.dataframe(t.map(pct_or_num), width="stretch")
    v = D["validation"].set_index("item")["value"]
    st.markdown(f"**Validation.** Calibrated on FY2025 only, the model predicts 9M 2026 US sales of USD {v['Predicted 9M 2026 US sales (USD m)']:,.0f} m "
                f"against USD 1,501 m reported ({v['Prediction error']:+.1%}).")

# Valuation
with tabs[2]:
    st.markdown("Pick a scenario and override the main valuation levers. The full model (brands, Pluvicto, cash flows, DCF) reruns.")
    l, r = st.columns([1, 2.3])
    with l:
        scn = st.radio("Scenario", ["bear", "base", "bull"], index=1, horizontal=True, key="val_scn")
        a0 = load_assumptions(scn)
        w = st.slider("WACC", 6.0, 10.0, round(a0["wacc"] * 100, 2), 0.05, format="%.2f%%", key=f"w{scn}") / 100
        g = st.slider("Terminal growth after 2035", 0.0, 4.0, a0["terminal_growth"] * 100, 0.25, format="%.2f%%", key=f"g{scn}") / 100
        pm = st.slider("Pipeline multiplier (x base risk-adjusted path)", 0.0, 3.0, a0["pipeline_multiplier"], 0.1, key=f"pm{scn}")
        mo = st.slider("Core margin shift (percentage points)", -5.0, 5.0, a0["core_margin_offset"], 0.5, key=f"mo{scn}")
        pf = st.selectbox("Pluvicto assumptions", ["same as scenario", "bear", "base", "bull"], key=f"pf{scn}")
    if w <= g:
        st.error("WACC must be above terminal growth.")
    else:
        ov = (("wacc", w), ("terminal_growth", g), ("pipeline_multiplier", pm), ("core_margin_offset", mo))
        pl, br, fn, val = scenario(scn, ov, None if pf == "same as scenario" else pf)
        with r:
            m = st.columns(4)
            kpi(m[0], "Value per share", f"${val['value_per_share']:.2f}", f"{val['upside']:+.0%} vs ${SHARE_PRICE:.2f}")
            rating = "BUY" if val["upside"] > 0.10 else ("SELL" if val["upside"] < -0.10 else "HOLD")
            kpi(m[1], "Rating at these inputs", rating, "BUY above +10%, SELL below -10%")
            kpi(m[2], "Enterprise value", f"${val['enterprise_value'] / 1000:.0f} bn", f"terminal value {val['terminal_share_of_ev']:.0%} of EV")
            kpi(m[3], "Growth the price implies", f"{val['implied_terminal_growth']:.1%}", "after 2035")
            fig = go.Figure()
            fig.add_trace(go.Bar(x=YRS, y=fn["net_sales"] / 1000, name="Net sales", marker_color=LIGHT_BLUE,
                                 hovertemplate="%{x}: USD %{y:.1f} bn<extra>Net sales</extra>"))
            fig.add_trace(go.Bar(x=YRS, y=fn["fcff"] / 1000, name="Free cash flow to the firm", marker_color=BLUE,
                                 hovertemplate="%{x}: USD %{y:.1f} bn<extra>FCFF</extra>"))
            fig.update_layout(title="Net sales and free cash flow to the firm (USD bn)", barmode="group")
            st.plotly_chart(fig_style(fig, 320), width="stretch")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Base case: value per share by WACC and terminal growth (USD)**")
            sens = D["sens"]
            z = sens.values
            fig = go.Figure(go.Heatmap(z=z, x=[f"{float(c):.1%}" for c in sens.columns], y=[f"{float(i):.2%}" for i in sens.index],
                                       colorscale=[[0, "#eef4fd"], [1, "#5598e7"]], showscale=False, xgap=2, ygap=2,
                                       text=[[f"{v:.0f}" for v in row] for row in z], texttemplate="%{text}",
                                       textfont=dict(color=INK, size=12), hovertemplate="WACC %{y}, g %{x}: USD %{z:.1f}<extra></extra>"))
            fig.update_xaxes(title="Terminal growth", type="category")
            fig.update_yaxes(title="WACC", type="category", gridcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_style(fig, 300, legend=False), width="stretch")
        with c2:
            st.markdown("**Reverse DCF: what USD 154.08 implies**")
            rv = D["reverse"].copy()
            rv["value"] = [f"{v:.1%}" if "growth" in i.lower() else f"{v:.2f}" for i, v in zip(rv["item"], rv["value"])]
            st.dataframe(rv.rename(columns={"item": "Question", "value": "Answer", "note": "Context"}), hide_index=True, width="stretch")
        with st.expander("Equity bridge (base case) and free cash flow reconciliation"):
            b = D["bridge"].copy()
            b["value"] = [f"{v:,.2f}" if abs(v) < 1000 else f"{v:,.0f}" for v in b["value"]]
            st.dataframe(b, hide_index=True, width="stretch")
            fr = D["fcf_rec"].copy()
            fr["usd_m"] = fr["usd_m"].map("{:,.0f}".format)
            st.dataframe(fr, hide_index=True, width="stretch")

# Company forecast
with tabs[3]:
    scn = st.radio("Scenario", ["bear", "base", "bull"], index=1, horizontal=True, key="co_scn")
    pl, br, fn, val = scenario(scn)
    fig = go.Figure()
    top = ["Kisqali", "Cosentyx", "Kesimpta", "Pluvicto", "Scemblix", "Leqvio", "Rhapsido", "Risk-adjusted pipeline"]
    palette = [BLUE, "#6da7ec", "#184f95", ORANGE, AQUA, "#0f7a55", YELLOW, "#c98500"]
    for name, col in zip(top, palette):
        fig.add_trace(go.Scatter(x=YRS, y=br.loc[name] / 1000, name=name, line=dict(color=col, width=2),
                                 hovertemplate="%{x}: USD %{y:.2f} bn<extra>" + name + "</extra>"))
    fig.update_layout(title=f"Key brands, {scn} case (USD bn)", hovermode="x unified")
    st.plotly_chart(fig_style(fig, 380), width="stretch")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Exclusivity dates (Form 20-F 2025) and management peak guidance**")
        bi = D["brands_in"][["brand", "fy2025a", "us_share", "us_loe", "exus_loe", "peak_guidance_usd_bn"]].copy()
        bi["us_loe"] = bi["us_loe"].map(lambda x: "none" if x >= 2099 else str(int(x)))
        bi["exus_loe"] = bi["exus_loe"].map(lambda x: "none" if x >= 2099 else str(int(x)))
        bi.columns = ["Brand", "FY2025 sales (USD m)", "US share", "US LoE", "Ex-US LoE", "Peak guidance (USD bn)"]
        st.dataframe(bi.style.format({"FY2025 sales (USD m)": "{:,.0f}", "US share": "{:.0%}"}), hide_index=True, width="stretch")
    with c2:
        st.markdown("**Financial forecast (USD m)**")
        ft = fn[["net_sales", "sales_growth", "core_margin", "core_operating_income", "ebit", "nopat", "fcff"]].T
        ft.columns = YRS
        ft.index = ["Net sales", "Growth", "Core margin", "Core operating income", "EBIT", "NOPAT", "FCFF"]
        st.dataframe(ft.map(lambda v: f"{v:.1%}" if abs(v) < 1.5 else f"{v:,.0f}"), width="stretch")
        st.markdown("**History**")
        h = D["hist"][["fy2023", "fy2024", "fy2025", "nine_m_2026"]].copy()
        h.columns = ["FY2023", "FY2024", "FY2025", "9M 2026"]
        h.index = ["Net sales (USD m)", "Sales growth", "Gross margin", "IFRS operating margin", "Core operating margin",
                   "R&D intensity", "Capex intensity", "FCF margin", "Net debt / EBITDA (x)", "ROIC"]
        fmt_h = h.copy().astype(object)
        for i in h.index:
            for c in h.columns:
                v = h.loc[i, c]
                fmt_h.loc[i, c] = "" if pd.isna(v) else (f"{v:,.0f}" if "USD" in i else (f"{v:.2f}" if "(x)" in i else f"{v:.1%}"))
        st.dataframe(fmt_h, width="stretch")

# Clinical evidence
with tabs[4]:
    ce = D["clinical"][["trial", "setting", "patients_randomised", "comparator", "rpfs_median_months", "rpfs_hazard_ratio",
                        "os_result", "regulatory_status", "commercial_reading"]].copy()
    ce.columns = ["Trial", "Setting", "Patients", "Comparator", "rPFS median (months)", "rPFS HR", "Overall survival",
                  "Regulatory status", "Commercial reading"]
    st.dataframe(ce, hide_index=True, width="stretch")
    st.markdown("A hazard ratio of 0.72 means a 28% lower rate of progression or death at any time. "
                "It is not a 28% gain in revenue, survival time or uptake.")
    pb = pluvicto_forecast(dict(load_assumptions("base")))
    funnel = [
        ("New mCRPC patients", pb.loc["us_mcrpc_incident", 2027], BLUE),
        ("PSMA-positive and fit", pb.loc["us_mcrpc_eligible_gross", 2027], BLUE),
        ("Treated with Pluvicto (mCRPC)", pb.loc["us_mcrpc_patients", 2027], ORANGE),
        ("New mHSPC patients", pb.loc["us_mhspc_incident", 2027], "#6da7ec"),
        ("PSMA-positive and suitable", pb.loc["us_mhspc_eligible", 2027], "#6da7ec"),
        ("Treated with Pluvicto (mHSPC)", pb.loc["us_mhspc_patients", 2027], ORANGE),
    ]
    fig = go.Figure(go.Bar(x=[float(v) for _, v, _ in funnel], y=[n for n, _, _ in funnel], orientation="h",
                           marker_color=[c for _, _, c in funnel], text=[f"{float(v):,.0f}" for _, v, _ in funnel],
                           textposition="outside", hovertemplate="%{y}: %{x:,.0f}<extra></extra>"))
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
    fig.update_xaxes(range=[0, 60000])
    fig.update_layout(title="From patients to treatment, US 2027E, base case")
    st.plotly_chart(fig_style(fig, 320, legend=False), width="stretch")
    st.caption("Sources: ACS Cancer Statistics 2026 (333,830 new prostate cancer cases); Scher et al. 2015 (mCRPC incidence); "
               "VISION screening (PSMA positivity); uptake from the model.")

# Cost of capital
with tabs[5]:
    W = D["wacc"]
    m = st.columns(5)
    kpi(m[0], "WACC (base)", f"{W['wacc_base']:.2%}", f"range {W['wacc_low']:.2%} to {W['wacc_high']:.2%}")
    kpi(m[1], "Risk-free rate", f"{W['risk_free_rate']:.2%}", "10y Treasury, 27 Nov 2026")
    kpi(m[2], "Beta (adjusted)", f"{W['beta_base']:.3f}", "own and peer bottom-up")
    kpi(m[3], "Equity risk premium", f"{W['erp_base']:.2%}", "Damodaran and Kroll")
    kpi(m[4], "Cost of debt (pre-tax)", f"{W['kd_base']:.2%}", "AA corporate yield")
    c1, c2 = st.columns(2)
    with c1:
        cmp = D["wacc_cmp"]["wacc"]
        fig = go.Figure(go.Bar(x=cmp.values, y=cmp.index, orientation="h", marker_color=[BLUE] + [LIGHT_BLUE] * (len(cmp) - 1),
                               text=[f"{v:.2%}" for v in cmp.values], textposition="outside",
                               hovertemplate="%{y}: %{x:.2%}<extra></extra>"))
        fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
        fig.update_xaxes(range=[0, 0.11])
        fig.update_layout(title="WACC versus other estimates")
        st.plotly_chart(fig_style(fig, 300, xpct=True, legend=False), width="stretch")
    with c2:
        bt = D["betas"][["estimate", "raw_beta", "adjusted_beta", "r_squared", "observations"]].copy()
        bt.columns = ["Estimate", "Raw beta", "Adjusted beta", "R squared", "Obs"]
        st.dataframe(bt.style.format({"Raw beta": "{:.2f}", "Adjusted beta": "{:.2f}", "R squared": "{:.2f}"}),
                     hide_index=True, width="stretch")
    st.markdown("Built without a Bloomberg Terminal: Treasury yield curve, own regressions on daily prices, Damodaran and Kroll "
                "equity risk premiums, ICE BofA AA yields from FRED and the Q3 2026 balance sheet. Beta explains almost all of "
                "the difference from other estimates.")

# Risks and catalysts
with tabs[6]:
    ct = D["catalysts"].copy()
    ct.columns = ["Catalyst", "Timing", "What to monitor", "Supports the SELL thesis if", "Invalidates the thesis if"]
    st.dataframe(ct, hide_index=True, width="stretch")
    st.markdown(
        "**Key risks to the SELL call**  \n"
        "1. Pipeline success: Novartis guides to 35+ potentially submission-enabling readouts by 2031; two or three large wins would close much of the gap.  \n"
        "2. Treatment capacity may grow faster than assumed, unlocking the bull-case Pluvicto path (about USD 7 bn peak).  \n"
        "3. Capital allocation: buybacks or acquisitions could bridge the post-2030 exclusivity cliff.  \n"
        "4. Model limits: treatment capacity is inferred from the sales plateau, and net prices are estimates."
    )

# Sources
with tabs[7]:
    st.markdown("**Assumptions (bear, base, bull)**")
    asm = D["assumptions"][["section", "key", "description", "unit", "bear", "base", "bull", "evidence_type", "rationale"]]
    st.dataframe(asm, hide_index=True, width="stretch")
    st.markdown("**Source register**")
    st.dataframe(D["sources"], hide_index=True, width="stretch", column_config={"source_url": st.column_config.LinkColumn("source_url")})
    st.markdown("Model, notebooks and Excel workbook: [github.com/misoxy/novartis-equity-research](https://github.com/misoxy/novartis-equity-research)")
