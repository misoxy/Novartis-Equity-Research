"""Forecast and valuation model for Novartis.

One engine feeds the notebooks, the Streamlit app and the checks against Excel:

    pluvicto_forecast()   patient-based, capacity-constrained Pluvicto revenue (US and rest of world)
    company_forecast()    brand-by-brand group revenue, operating profit and free cash flow to the firm
    dcf()                 enterprise value, equity value and value per share
    run_scenario()        all of the above for bear, base or bull assumptions

Inputs live in data/assumptions.csv, data/brand_assumptions.csv and
data/pipeline_and_margin_paths.csv. All money values are USD millions unless stated.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

YEARS = list(range(2026, 2036))          # 2026E is the base year; 2027E to 2035E are forecast
FORECAST = YEARS[1:]
VALUATION_DATE = pd.Timestamp("2026-11-27")
SHARE_PRICE = 154.08

# Reported figures used to anchor 2026E (Q3 2026 Interim Financial Report and estimates in brand_assumptions.csv)
PLUVICTO_2026E_US = 506 + 493 + 502 + 515     # Q1 to Q3 2026 reported, Q4 estimate
PLUVICTO_2026E_ROW = 136 + 158 + 172 + 175
REMAINING_FY2025 = 15402
REMAINING_9M2026 = 11172
REMAINING_Q4_2026E = 3600

# Balance sheet at 30 September 2026 (Q3 2026 report p.21, p.31, p.32)
BRIDGE = {
    "financial_debt_book": 36699 + 9650,
    "bond_fair_value_adjustment": 37400 - 40404,
    "lease_liabilities": 1683 + 278,
    "cash_and_securities": 8870 + 105,
    "non_controlling_interests": 336,
    "financial_investments": 1600,
    "shares_outstanding_m": 1888.6,
}

# Annual erosion after loss of exclusivity, by years since the loss (1, 2, 3, 4 and later)
EROSION = {
    "small_molecule": [-0.55, -0.45, -0.30, -0.20],
    "biologic": [-0.30, -0.30, -0.25, -0.15],
    "radiopharma": [-0.25, -0.25, -0.20, -0.10],
    "none": [0.0, 0.0, 0.0, 0.0],
    "model": [0.0, 0.0, 0.0, 0.0],
}


# Inputs
def load_assumptions(scenario: str = "base") -> dict:
    """Scalar assumptions for one scenario, with percentages converted to decimals."""
    a = pd.read_csv(DATA / "assumptions.csv")
    out = {}
    for _, r in a.iterrows():
        v = float(r[scenario])
        if r["unit"] in ("%", "% of sales"):
            v /= 100
        out[r["key"]] = v
    return out


def load_brands() -> pd.DataFrame:
    return pd.read_csv(DATA / "brand_assumptions.csv").set_index("brand")


def load_paths() -> pd.DataFrame:
    return pd.read_csv(DATA / "pipeline_and_margin_paths.csv").set_index("year")


# Pluvicto
def pluvicto_forecast(a: dict) -> pd.DataFrame:
    """Patient-based demand, capacity limits and revenue for Pluvicto, 2026E to 2035E."""
    rows = {k: {} for k in [
        "us_mcrpc_incident", "us_mhspc_incident", "us_mhspc_eligible", "us_mhspc_uptake", "us_mhspc_patients",
        "us_mcrpc_eligible_gross", "us_mcrpc_removed", "us_mcrpc_eligible", "us_mcrpc_uptake", "us_mcrpc_patients",
        "competition_loss", "us_dose_demand", "us_treatment_capacity", "us_mfg_capacity", "us_doses_delivered",
        "us_unfulfilled_doses", "us_binding_constraint", "us_net_price", "us_loe_factor", "us_revenue",
        "us_revenue_unconstrained",
        "row_eligible", "row_access", "row_patients", "row_doses", "row_net_price", "row_revenue",
        "total_revenue", "total_doses",
    ]}
    g = a["patient_growth"]
    for y in YEARS:
        t = y - 2026
        mc_inc = a["us_mcrpc_incidence_2026"] * (1 + g) ** t
        mh_inc = a["us_mhspc_incidence_2026"] * (1 + g) ** t
        mh_elig = mh_inc * a["psma_positive"] * a["mhspc_fit"]
        mh_up = 0.0 if y == 2026 else a["mhspc_uptake_peak"] * min(1.0, t / a["mhspc_years_to_peak"])
        mh_pat = mh_elig * mh_up
        mc_gross = mc_inc * a["psma_positive"] * a["mcrpc_fit"]
        lag_year = y - int(a["mhspc_to_mcrpc_lag"])
        removed = rows["us_mhspc_patients"].get(lag_year, 0.0)
        mc_elig = mc_gross - removed

        price_us = a["us_net_price_2026"] * (1 + a["us_price_change"]) ** t
        if y >= 2033:
            price_us *= 1 + a["ira_price_cut_2033"]

        if y == 2026:
            # Calibrate 2026 mCRPC uptake to reported 9M 2026 US sales plus the Q4 estimate
            mc_up = PLUVICTO_2026E_US * 1e6 / price_us / a["doses_mcrpc"] / mc_elig
            a["_mcrpc_uptake_2026"] = mc_up
        else:
            start = a["_mcrpc_uptake_2026"]
            mc_up = start + (a["mcrpc_uptake_peak"] - start) * min(1.0, t / 3)
        mc_pat = mc_elig * mc_up

        loss = a["competition_share_loss"] * min(1.0, max(0.0, (y - 2027) / 3))
        demand = (mc_pat * a["doses_mcrpc"] + mh_pat * a["doses_mhspc"]) * (1 - loss)
        treat_cap = a["us_treatment_capacity_2026"] * (1 + a["us_treatment_capacity_growth"]) ** t
        installed = a["us_mfg_capacity_installed"]
        installed += a["mfg_new_site_doses"] if y >= a["texas_online_year"] else 0
        installed += a["mfg_new_site_doses"] if y >= a["florida_online_year"] else 0
        mfg_cap = installed * a["mfg_utilisation"] * a["pluvicto_allocation"]
        delivered = min(demand, treat_cap, mfg_cap)
        binding = "Demand" if delivered == demand else ("Treatment capacity" if delivered == treat_cap else "Manufacturing")
        loe = (1 - a["us_loe_erosion"]) ** max(0, y - 2034)

        row_elig = (mc_gross + mh_elig) * a["row_eligible_multiple"]
        row_price = a["row_net_price_2026"] * (1 + a["row_price_change"]) ** t
        if y == 2026:
            access = PLUVICTO_2026E_ROW * 1e6 / row_price / a["row_doses"] / a["row_uptake"] / row_elig
            a["_row_access_2026"] = access
        else:
            s = a["_row_access_2026"]
            access = s + (a["row_access_peak"] - s) * min(1.0, t / a["row_access_years"])
        row_pat = row_elig * access * a["row_uptake"]
        row_doses = row_pat * a["row_doses"] * (1 - loss)

        vals = {
            "us_mcrpc_incident": mc_inc, "us_mhspc_incident": mh_inc, "us_mhspc_eligible": mh_elig,
            "us_mhspc_uptake": mh_up, "us_mhspc_patients": mh_pat, "us_mcrpc_eligible_gross": mc_gross,
            "us_mcrpc_removed": removed, "us_mcrpc_eligible": mc_elig, "us_mcrpc_uptake": mc_up,
            "us_mcrpc_patients": mc_pat, "competition_loss": loss, "us_dose_demand": demand,
            "us_treatment_capacity": treat_cap, "us_mfg_capacity": mfg_cap, "us_doses_delivered": delivered,
            "us_unfulfilled_doses": demand - delivered, "us_binding_constraint": binding,
            "us_net_price": price_us, "us_loe_factor": loe,
            "us_revenue": delivered * price_us * loe / 1e6,
            "us_revenue_unconstrained": demand * price_us * loe / 1e6,
            "row_eligible": row_elig, "row_access": access, "row_patients": row_pat, "row_doses": row_doses,
            "row_net_price": row_price, "row_revenue": row_doses * row_price / 1e6,
        }
        vals["total_revenue"] = vals["us_revenue"] + vals["row_revenue"]
        vals["total_doses"] = delivered + row_doses
        for k, v in vals.items():
            rows[k][y] = v
    return pd.DataFrame(rows).T[YEARS]


def required_doses_for_sales(target_usd_m: float, us_share: float, us_price: float, row_price: float) -> dict:
    """Reverse-engineer the doses needed to reach a sales level such as USD 5 bn."""
    us_doses = target_usd_m * 1e6 * us_share / us_price
    row_doses = target_usd_m * 1e6 * (1 - us_share) / row_price
    return {"us_doses": us_doses, "row_doses": row_doses, "total_doses": us_doses + row_doses}


# Group revenue
def brand_forecast(a: dict, pluvicto_rev: pd.Series) -> pd.DataFrame:
    """Revenue by brand. Each brand is split into US and ex-US so each can lose exclusivity in its own year."""
    brands = load_brands()
    paths = load_paths()
    out = {}
    for name, b in brands.iterrows():
        if name == "Pluvicto":
            out[name] = pluvicto_rev
            continue
        fy26 = b["nine_m_2026a"] + b["q4_2026e"]
        parts = {"us": (fy26 * b["us_share"], int(b["us_loe"])), "ex": (fy26 * (1 - b["us_share"]), int(b["exus_loe"]))}
        series = {}
        for part, (start, loe) in parts.items():
            vals = {2026: start}
            for y in FORECAST:
                prev = vals[y - 1]
                if y <= loe:
                    gr = float(b[f"g{y}"])
                    gr = gr * a["growth_multiplier"] if gr > 0 else gr
                else:
                    k = min(y - loe, 4) - 1
                    gr = max(-0.95, EROSION[b["erosion_type"]][k] * a["erosion_severity"])
                vals[y] = prev * (1 + gr)
            series[part] = pd.Series(vals)
        out[name] = series["us"] + series["ex"]
    rem = {2026: REMAINING_9M2026 + REMAINING_Q4_2026E}
    for y in FORECAST:
        rem[y] = rem[y - 1] * (1 + a["remaining_portfolio_growth"])
    out["Remaining portfolio"] = pd.Series(rem)
    out["Risk-adjusted pipeline"] = paths["pipeline_base_usd_m"] * a["pipeline_multiplier"]
    df = pd.DataFrame(out).T[YEARS]
    df.loc["Total net sales"] = df.sum()
    return df


def company_forecast(a: dict, revenue: pd.Series) -> pd.DataFrame:
    paths = load_paths()
    f = pd.DataFrame(index=YEARS)
    f["net_sales"] = revenue
    f["sales_growth"] = f["net_sales"].pct_change()
    f.loc[2026, "sales_growth"] = f.loc[2026, "net_sales"] / 54532 - 1
    f["core_margin"] = paths["core_margin_base"] + a["core_margin_offset"] / 100
    f.loc[2026, "core_margin"] = paths.loc[2026, "core_margin_base"]   # 2026 is guided, not a scenario lever
    f["core_operating_income"] = f["net_sales"] * f["core_margin"]
    f["amortization"] = f["net_sales"] * a["amortization_pct"]
    f["other_noncore"] = f["net_sales"] * a["other_noncore_pct"]
    f["ebit"] = f["core_operating_income"] - f["amortization"] - f["other_noncore"]
    f["tax_rate"] = a["tax_rate"]
    f["taxes"] = f["ebit"] * f["tax_rate"]
    f["nopat"] = f["ebit"] - f["taxes"]
    f["depreciation"] = f["net_sales"] * a["depreciation_pct"]
    f["d_and_a"] = f["depreciation"] + f["amortization"]
    f["capex"] = f["net_sales"] * a["capex_pct"]
    f["bd_reinvestment"] = f["net_sales"] * a["bd_reinvestment"]
    prev_sales = f["net_sales"].shift(1)
    prev_sales.loc[2026] = 54532
    f["change_in_nwc"] = (f["net_sales"] - prev_sales) * a["nwc_pct"]
    f["fcff"] = f["nopat"] + f["d_and_a"] - f["capex"] - f["bd_reinvestment"] - f["change_in_nwc"]
    return f


# Valuation
def discount_times() -> dict:
    """Mid-year discounting measured from the valuation date (27 Nov 2026)."""
    stub = (pd.Timestamp("2026-12-31") - VALUATION_DATE).days / 365
    return {y: (y - 2027) + 0.5 + stub for y in FORECAST} | {"terminal": (2035 - 2026) + stub}


def dcf(fcff: pd.Series, wacc: float, g: float, q4_stub: float) -> dict:
    if wacc <= g:
        raise ValueError("WACC must exceed terminal growth")
    t = discount_times()
    pv = {y: fcff[y] / (1 + wacc) ** t[y] for y in FORECAST}
    tv = fcff[2035] * (1 + g) / (wacc - g)
    pv_tv = tv / (1 + wacc) ** t["terminal"]
    ev = q4_stub + sum(pv.values()) + pv_tv
    net_debt_mv = BRIDGE["financial_debt_book"] + BRIDGE["bond_fair_value_adjustment"] - BRIDGE["cash_and_securities"]
    equity = ev - net_debt_mv - BRIDGE["lease_liabilities"] - BRIDGE["non_controlling_interests"] + BRIDGE["financial_investments"]
    per_share = equity / BRIDGE["shares_outstanding_m"]
    return {
        "q4_2026_fcff": q4_stub, "pv_fcff": sum(pv.values()), "terminal_value": tv, "pv_terminal_value": pv_tv,
        "enterprise_value": ev, "net_debt_market_value": net_debt_mv, "lease_liabilities": BRIDGE["lease_liabilities"],
        "non_controlling_interests": BRIDGE["non_controlling_interests"],
        "financial_investments": BRIDGE["financial_investments"], "equity_value": equity,
        "value_per_share": per_share, "upside": per_share / SHARE_PRICE - 1,
        "terminal_share_of_ev": pv_tv / ev, "pv_by_year": pv,
    }


def implied_terminal_growth(fcff: pd.Series, wacc: float, q4_stub: float, price: float = SHARE_PRICE) -> float:
    """Reverse DCF: the terminal growth rate that makes value per share equal the market price (closed form)."""
    t = discount_times()
    equity_target = price * BRIDGE["shares_outstanding_m"]
    net_debt_mv = BRIDGE["financial_debt_book"] + BRIDGE["bond_fair_value_adjustment"] - BRIDGE["cash_and_securities"]
    ev_target = equity_target + net_debt_mv + BRIDGE["lease_liabilities"] + BRIDGE["non_controlling_interests"] - BRIDGE["financial_investments"]
    pv_explicit = q4_stub + sum(fcff[y] / (1 + wacc) ** t[y] for y in FORECAST)
    tv_needed = (ev_target - pv_explicit) * (1 + wacc) ** t["terminal"]
    f = fcff[2035]
    return (tv_needed * wacc - f) / (tv_needed + f)


@dataclass
class ScenarioResult:
    name: str
    assumptions: dict
    pluvicto: pd.DataFrame
    brands: pd.DataFrame
    financials: pd.DataFrame
    valuation: dict


def run_scenario(name: str = "base", overrides: dict | None = None, pluvicto_from: str | None = None) -> ScenarioResult:
    """Run the full model. pluvicto_from runs Pluvicto on another scenario's assumptions (rest of company unchanged)."""
    a = load_assumptions(name)
    if overrides:
        a.update(overrides)
    pa = load_assumptions(pluvicto_from) if pluvicto_from else dict(a)
    if overrides and not pluvicto_from:
        pa.update(overrides)
    plu = pluvicto_forecast(pa)
    brands = brand_forecast(a, plu.loc["total_revenue"].astype(float))
    fin = company_forecast(a, brands.loc["Total net sales"])
    q4_stub = fin.loc[2026, "fcff"] * 0.25
    val = dcf(fin["fcff"], a["wacc"], a["terminal_growth"], q4_stub)
    val["implied_terminal_growth"] = implied_terminal_growth(fin["fcff"], a["wacc"], q4_stub)
    return ScenarioResult(name, a, plu, brands, fin, val)


def sensitivity_grid(res: ScenarioResult, waccs, growths) -> pd.DataFrame:
    q4 = res.financials.loc[2026, "fcff"] * 0.25
    return pd.DataFrame(
        [[dcf(res.financials["fcff"], w, g, q4)["value_per_share"] for g in growths] for w in waccs],
        index=pd.Index(waccs, name="wacc"), columns=pd.Index(growths, name="terminal_growth"),
    )


def pluvicto_value_per_share(res: ScenarioResult) -> float:
    """Value per share attributable to Pluvicto: base case minus the same case with Pluvicto revenue set to zero.

    Removing Pluvicto revenue removes its operating profit at the group core margin, its share of
    reinvestment and working capital, so the difference approximates the drug's standalone value.
    """
    a = dict(res.assumptions)
    zero = res.pluvicto.copy()
    zero.loc["total_revenue"] = 0.0
    brands = brand_forecast(a, zero.loc["total_revenue"].astype(float))
    fin = company_forecast(a, brands.loc["Total net sales"])
    val = dcf(fin["fcff"], a["wacc"], a["terminal_growth"], fin.loc[2026, "fcff"] * 0.25)
    return res.valuation["value_per_share"] - val["value_per_share"]
