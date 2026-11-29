"""Forecast and valuation model for Novartis.

One engine feeds the notebooks, the Streamlit app and the checks against Excel:

    pluvicto_forecast()   patient-based Pluvicto revenue with US treatment and global manufacturing limits
    pipeline_forecast()   risk-adjusted revenue from named late-stage assets
    brand_forecast()      brand-by-brand group revenue
    company_forecast()    operating profit and free cash flow to the firm
    dcf()                 enterprise value, equity value and value per share
    run_scenario()        all of the above for bear, base or bull assumptions

Inputs live in data/assumptions.csv, data/brand_assumptions.csv, data/pipeline_assets.csv and
data/core_margin_path.csv. All money values are USD millions unless stated.

The `legacy` argument reproduces the methods used before the November 2026 review, one at a time,
so src/build_outputs.py can show how much each correction moved the value (report/Model_Revisions.md):

    "capacity_us"      250,000-dose RLT capacity treated as US capacity for Pluvicto alone
    "cohort_demand"    mHSPC patients removed from the mCRPC pool on demand, not on actual treatment
    "timing"           discounting from 27 Nov 2026 against a 30 Sep 2026 balance sheet, no roll-forward
    "terminal_raw"     terminal value grown from 2035 FCFF including that year's working capital release
    "pipeline_path"    top-down pipeline path instead of the named-asset build
    "terminal_nwc"     terminal value from 2035 cash flow before working capital (first review); its reinvestment
                       implied a 55% return on new capital in the base case
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

YEARS = list(range(2026, 2036))          # 2026E is the base year; 2027E to 2035E are forecast
FORECAST = YEARS[1:]
BALANCE_SHEET_DATE = pd.Timestamp("2026-09-30")
VALUATION_DATE = pd.Timestamp("2026-11-27")
SHARE_PRICE = 154.08
DAYS_TO_YEAR_END = (pd.Timestamp("2026-12-31") - BALANCE_SHEET_DATE).days        # 92
DAYS_TO_VALUATION = (VALUATION_DATE - BALANCE_SHEET_DATE).days                    # 58

# Reported figures used to anchor 2026E (Q3 2026 Interim Financial Report and estimates in brand_assumptions.csv)
PLUVICTO_2026E_US = 506 + 493 + 502 + 515     # Q1 to Q3 2026 reported, Q4 estimate
PLUVICTO_2026E_ROW = 136 + 158 + 172 + 175
REMAINING_FY2025 = 15402
REMAINING_9M2026 = 11172
REMAINING_Q4_2026E = 3600
SALES_FY2025 = 54532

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

# Top-down pipeline path used before the review; kept only for the revision bridge
LEGACY_PIPELINE_PATH = dict(zip(YEARS, [0, 300, 1200, 2600, 4400, 6500, 8800, 11200, 13600, 16000]))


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


def load_margin_path() -> pd.Series:
    return pd.read_csv(DATA / "core_margin_path.csv").set_index("year")["core_margin_base"]


def load_pipeline() -> pd.DataFrame:
    return pd.read_csv(DATA / "pipeline_assets.csv")


# Pluvicto
def pluvicto_forecast(a: dict, legacy: frozenset = frozenset()) -> pd.DataFrame:
    """Patient-based demand, capacity limits and revenue for Pluvicto, 2026E to 2035E.

    US doses are limited first by demand and US treatment capacity. US and rest-of-world doses together
    are then limited by the share of the global RLT network available to Pluvicto; when that binds,
    both regions are scaled back pro rata. Patients treated in mHSPC leave the mCRPC pool two years later.
    """
    keys = [
        "us_mcrpc_incident", "us_mhspc_incident", "us_mhspc_eligible", "us_mhspc_uptake", "us_mhspc_patients",
        "us_mcrpc_eligible_gross", "us_mcrpc_removed", "us_mcrpc_eligible", "us_mcrpc_uptake", "us_mcrpc_patients",
        "competition_loss", "us_dose_demand", "us_treatment_capacity", "us_doses_before_mfg",
        "row_eligible", "row_access", "row_patients", "row_dose_demand",
        "global_dose_demand", "mfg_capacity_pluvicto", "mfg_scale",
        "us_doses_delivered", "row_doses", "us_unfulfilled_doses", "us_fulfilment", "us_binding_constraint",
        "us_mhspc_treated", "us_net_price", "us_loe_factor", "us_revenue", "us_revenue_unconstrained",
        "row_net_price", "row_revenue", "total_revenue", "total_doses",
    ]
    rows = {k: {} for k in keys}
    g = a["patient_growth"]
    lag = int(a["mhspc_to_mcrpc_lag"])
    for y in YEARS:
        t = y - 2026
        mc_inc = a["us_mcrpc_incidence_2026"] * (1 + g) ** t
        mh_inc = a["us_mhspc_incidence_2026"] * (1 + g) ** t
        mh_elig = mh_inc * a["psma_positive"] * a["mhspc_fit"]
        mh_up = 0.0 if y == 2026 else a["mhspc_uptake_peak"] * min(1.0, t / a["mhspc_years_to_peak"])
        mh_pat = mh_elig * mh_up
        mc_gross = mc_inc * a["psma_positive"] * a["mcrpc_fit"]
        if "cohort_demand" in legacy:
            removed = rows["us_mhspc_patients"].get(y - lag, 0.0)
        else:
            removed = rows["us_mhspc_treated"].get(y - lag, 0.0)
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
        us_pre = min(demand, treat_cap)

        row_elig = (mc_gross + mh_elig) * a["row_eligible_multiple"]
        row_price = a["row_net_price_2026"] * (1 + a["row_price_change"]) ** t
        if y == 2026:
            access = PLUVICTO_2026E_ROW * 1e6 / row_price / a["row_doses"] / a["row_uptake"] / row_elig
            a["_row_access_2026"] = access
        else:
            s = a["_row_access_2026"]
            access = s + (a["row_access_peak"] - s) * min(1.0, t / a["row_access_years"])
        row_pat = row_elig * access * a["row_uptake"]
        row_dem = row_pat * a["row_doses"] * (1 - loss)

        installed = a["rlt_network_capacity"]
        installed += a["mfg_new_site_doses"] if y >= a["texas_online_year"] else 0
        installed += a["mfg_new_site_doses"] if y >= a["florida_online_year"] else 0
        mfg_cap = installed * a["mfg_utilisation"] * a["pluvicto_allocation"]

        if "capacity_us" in legacy:
            us_del = min(us_pre, mfg_cap)
            row_doses = row_dem
            scale = 1.0
        else:
            scale = min(1.0, mfg_cap / (us_pre + row_dem))
            us_del = us_pre * scale
            row_doses = row_dem * scale
        if us_del >= demand - 1e-9:
            binding = "Demand"
        elif scale < 1.0 or ("capacity_us" in legacy and us_del < us_pre):
            binding = "Manufacturing"
        else:
            binding = "Treatment capacity"
        fulfil = us_del / demand if demand > 0 else 1.0
        # mHSPC patients who actually received a PSMA RLT: those lost to competitors plus Pluvicto patients after capacity limits
        mh_treated = mh_pat * (loss + (1 - loss) * fulfil)
        loe = (1 - a["us_loe_erosion"]) ** max(0, y - 2034)

        vals = {
            "us_mcrpc_incident": mc_inc, "us_mhspc_incident": mh_inc, "us_mhspc_eligible": mh_elig,
            "us_mhspc_uptake": mh_up, "us_mhspc_patients": mh_pat, "us_mcrpc_eligible_gross": mc_gross,
            "us_mcrpc_removed": removed, "us_mcrpc_eligible": mc_elig, "us_mcrpc_uptake": mc_up,
            "us_mcrpc_patients": mc_pat, "competition_loss": loss, "us_dose_demand": demand,
            "us_treatment_capacity": treat_cap, "us_doses_before_mfg": us_pre,
            "row_eligible": row_elig, "row_access": access, "row_patients": row_pat, "row_dose_demand": row_dem,
            "global_dose_demand": us_pre + row_dem, "mfg_capacity_pluvicto": mfg_cap, "mfg_scale": scale,
            "us_doses_delivered": us_del, "row_doses": row_doses, "us_unfulfilled_doses": demand - us_del,
            "us_fulfilment": fulfil, "us_binding_constraint": binding, "us_mhspc_treated": mh_treated,
            "us_net_price": price_us, "us_loe_factor": loe,
            "us_revenue": us_del * price_us * loe / 1e6,
            "us_revenue_unconstrained": demand * price_us * loe / 1e6,
            "row_net_price": row_price, "row_revenue": row_doses * row_price / 1e6,
        }
        vals["total_revenue"] = vals["us_revenue"] + vals["row_revenue"]
        vals["total_doses"] = us_del + row_doses
        for k, v in vals.items():
            rows[k][y] = v
    return pd.DataFrame(rows).T[YEARS]


def required_doses_for_sales(target_usd_m: float, us_share: float, us_price: float, row_price: float) -> dict:
    """Reverse-engineer the doses needed to reach a sales level such as USD 5 bn."""
    us_doses = target_usd_m * 1e6 * us_share / us_price
    row_doses = target_usd_m * 1e6 * (1 - us_share) / row_price
    return {"us_doses": us_doses, "row_doses": row_doses, "total_doses": us_doses + row_doses}


# Pipeline
def pipeline_forecast(a: dict, legacy: frozenset = frozenset()) -> pd.DataFrame:
    """Risk-adjusted sales by named asset: peak x probability of approval x linear ramp from launch.

    Sales in year y = peak x probability x min(1, (y - launch + 0.5) / years to peak) for y >= launch,
    so the launch year carries half a year of ramp. The scenario multiplier scales every asset.
    """
    if "pipeline_path" in legacy:
        return pd.DataFrame({"Top-down path": pd.Series(LEGACY_PIPELINE_PATH) * a["pipeline_multiplier"]}).T[YEARS]
    p = load_pipeline()
    out = {}
    for r in p.itertuples(index=False):
        ramp = {y: min(1.0, max(0.0, (y - r.launch_year + 0.5) / r.years_to_peak)) if y >= r.launch_year else 0.0
                for y in YEARS}
        label = f"{r.asset}: {r.indication}"
        out[label] = pd.Series({y: r.peak_usd_m * r.probability_of_approval * ramp[y] * a["pipeline_multiplier"] for y in YEARS})
    return pd.DataFrame(out).T[YEARS]


# Group revenue
def brand_forecast(a: dict, pluvicto_rev: pd.Series, legacy: frozenset = frozenset()) -> pd.DataFrame:
    """Revenue by brand. Each brand is split into US and ex-US so each can lose exclusivity in its own year."""
    brands = load_brands()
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
    out["Risk-adjusted pipeline"] = pipeline_forecast(a, legacy).sum()
    df = pd.DataFrame(out).T[YEARS]
    df.loc["Total net sales"] = df.sum()
    return df


def company_forecast(a: dict, revenue: pd.Series) -> pd.DataFrame:
    margin = load_margin_path()
    f = pd.DataFrame(index=YEARS)
    f["net_sales"] = revenue
    f["sales_growth"] = f["net_sales"].pct_change()
    f.loc[2026, "sales_growth"] = f.loc[2026, "net_sales"] / SALES_FY2025 - 1
    f["core_margin"] = margin + a["core_margin_offset"] / 100
    f.loc[2026, "core_margin"] = margin.loc[2026]   # 2026 is guided, not a scenario lever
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
    prev_sales.loc[2026] = SALES_FY2025
    f["change_in_nwc"] = (f["net_sales"] - prev_sales) * a["nwc_pct"]
    f["fcff"] = f["nopat"] + f["d_and_a"] - f["capex"] - f["bd_reinvestment"] - f["change_in_nwc"]
    return f


# Valuation
def discount_times(legacy: frozenset = frozenset()) -> dict:
    """Mid-period discount times in years.

    Cash flows are discounted to the balance sheet date (30 Sep 2026) so they match the debt, cash and share
    count in the equity bridge: Q4 2026 at its mid-point, each later year at mid-year, the terminal value at
    end-2035. The legacy method discounted from 27 Nov 2026 and left the Q4 cash flow undiscounted.
    """
    if "timing" in legacy:
        stub = (pd.Timestamp("2026-12-31") - VALUATION_DATE).days / 365
        return {"q4": 0.0} | {y: (y - 2027) + 0.5 + stub for y in FORECAST} | {"terminal": (2035 - 2026) + stub}
    q = DAYS_TO_YEAR_END / 365
    return {"q4": q / 2} | {y: q + (y - 2027) + 0.5 for y in FORECAST} | {"terminal": q + 9}


def roll_forward(a: dict, legacy: frozenset = frozenset()) -> float:
    """Factor that carries equity value from 30 Sep to 27 Nov 2026 at the cost of equity (no dividend in between)."""
    return 1.0 if "timing" in legacy else (1 + a["cost_of_equity"]) ** (DAYS_TO_VALUATION / 365)


def terminal_cash_flow(fin: pd.DataFrame, a: dict, g: float, legacy: frozenset = frozenset(),
                       ronic: float | None = None) -> float:
    """2036 free cash flow on which the terminal value is built.

    Growth has to be paid for. With a return on new capital r, sustaining growth g needs net reinvestment of
    g / r of NOPAT, so FCF = NOPAT_2035 x (1 + g) x (1 - g / r). r comes from data/assumptions.csv
    (return_on_new_capital) unless passed in. Legacy methods: "terminal_raw" grows raw 2035 FCFF;
    "terminal_nwc" grows 2035 cash flow before working capital and deducts growth working capital only.
    """
    f = fin.loc[2035]
    if ronic is None:
        if "terminal_raw" in legacy:
            return f["fcff"] * (1 + g)
        if "terminal_nwc" in legacy:
            return (f["fcff"] + f["change_in_nwc"]) * (1 + g) - a["nwc_pct"] * f["net_sales"] * g
        ronic = a["return_on_new_capital"]
    return f["nopat"] * (1 + g) * (1 - g / ronic)


def net_claims() -> float:
    """Net debt at market value plus leases and NCI, less financial investments, at 30 Sep 2026."""
    nd = BRIDGE["financial_debt_book"] + BRIDGE["bond_fair_value_adjustment"] - BRIDGE["cash_and_securities"]
    return nd + BRIDGE["lease_liabilities"] + BRIDGE["non_controlling_interests"] - BRIDGE["financial_investments"]


def dcf(fin: pd.DataFrame, a: dict, wacc: float, g: float, legacy: frozenset = frozenset(),
        ronic: float | None = None) -> dict:
    if wacc <= g:
        raise ValueError("WACC must exceed terminal growth")
    t = discount_times(legacy)
    fcff = fin["fcff"]
    q4 = fcff[2026] * 0.25
    pv_q4 = q4 / (1 + wacc) ** t["q4"]
    pv = {y: fcff[y] / (1 + wacc) ** t[y] for y in FORECAST}
    tcf = terminal_cash_flow(fin, a, g, legacy, ronic)
    tv = tcf / (wacc - g)
    pv_tv = tv / (1 + wacc) ** t["terminal"]
    ev = pv_q4 + sum(pv.values()) + pv_tv
    net_debt_mv = BRIDGE["financial_debt_book"] + BRIDGE["bond_fair_value_adjustment"] - BRIDGE["cash_and_securities"]
    equity_bs = ev - net_claims()
    roll = roll_forward(a, legacy)
    equity = equity_bs * roll
    per_share = equity / BRIDGE["shares_outstanding_m"]
    ebitda_2035 = fin.loc[2035, "ebit"] + fin.loc[2035, "d_and_a"]
    reinvest = 1 - tcf / (fin.loc[2035, "nopat"] * (1 + g))
    return {
        "q4_2026_fcff": q4, "pv_q4_2026_fcff": pv_q4, "pv_fcff": sum(pv.values()),
        "terminal_cash_flow": tcf, "terminal_value": tv, "pv_terminal_value": pv_tv,
        "enterprise_value": ev, "net_debt_market_value": net_debt_mv, "lease_liabilities": BRIDGE["lease_liabilities"],
        "non_controlling_interests": BRIDGE["non_controlling_interests"],
        "financial_investments": BRIDGE["financial_investments"], "equity_value_30sep": equity_bs,
        "roll_forward_factor": roll, "equity_value": equity,
        "value_per_share": per_share, "upside": per_share / SHARE_PRICE - 1,
        "terminal_share_of_ev": pv_tv / ev, "pv_by_year": pv,
        "tv_to_ebitda_2035": tv / ebitda_2035, "terminal_reinvestment_rate": reinvest,
        "implied_return_on_new_capital": g / reinvest if reinvest > 0 else float("nan"),
    }


def implied_terminal_growth(fin: pd.DataFrame, a: dict, wacc: float, price: float = SHARE_PRICE,
                            legacy: frozenset = frozenset()) -> float:
    """Reverse DCF: the terminal growth rate that makes value per share equal the market price (closed form).

    Every other input, including the return on new capital, is held constant. This is one of several
    single-variable solutions and does not by itself reveal what the market expects.
    """
    t = discount_times(legacy)
    fcff = fin["fcff"]
    equity_bs = price * BRIDGE["shares_outstanding_m"] / roll_forward(a, legacy)
    ev_target = equity_bs + net_claims()
    pv_explicit = fcff[2026] * 0.25 / (1 + wacc) ** t["q4"] + sum(fcff[y] / (1 + wacc) ** t[y] for y in FORECAST)
    tv = (ev_target - pv_explicit) * (1 + wacc) ** t["terminal"]
    f = fin.loc[2035]
    if "terminal_raw" in legacy:
        return (tv * wacc - f["fcff"]) / (tv + f["fcff"])
    if "terminal_nwc" in legacy:
        b = f["fcff"] + f["change_in_nwc"]
        n = a["nwc_pct"] * f["net_sales"]
        return (tv * wacc - b) / (tv + b - n)
    # tv x (wacc - g) = N (1 + g)(1 - g / r)  ->  (N / r) g^2 - (tv + N - N / r) g + (tv x wacc - N) = 0
    # Both roots are positive; the smaller one is the growth rate below the WACC.
    n, r = f["nopat"], a["return_on_new_capital"]
    qa, qb, qc = n / r, tv + n - n / r, tv * wacc - n
    return (qb - (qb * qb - 4 * qa * qc) ** 0.5) / (2 * qa)


@dataclass
class ScenarioResult:
    name: str
    assumptions: dict
    pluvicto: pd.DataFrame
    pipeline: pd.DataFrame
    brands: pd.DataFrame
    financials: pd.DataFrame
    valuation: dict
    legacy: frozenset


def run_scenario(name: str = "base", overrides: dict | None = None, pluvicto_from: str | None = None,
                 legacy: frozenset = frozenset()) -> ScenarioResult:
    """Run the full model. pluvicto_from runs Pluvicto on another scenario's assumptions (rest of company unchanged)."""
    a = load_assumptions(name)
    if overrides:
        a.update(overrides)
    pa = load_assumptions(pluvicto_from) if pluvicto_from else dict(a)
    if overrides and not pluvicto_from:
        pa.update(overrides)
    plu = pluvicto_forecast(pa, legacy)
    pipe = pipeline_forecast(a, legacy)
    brands = brand_forecast(a, plu.loc["total_revenue"].astype(float), legacy)
    fin = company_forecast(a, brands.loc["Total net sales"])
    val = dcf(fin, a, a["wacc"], a["terminal_growth"], legacy)
    val["implied_terminal_growth"] = implied_terminal_growth(fin, a, a["wacc"], legacy=legacy)
    return ScenarioResult(name, a, plu, pipe, brands, fin, val, legacy)


def sensitivity_grid(res: ScenarioResult, waccs, growths) -> pd.DataFrame:
    return pd.DataFrame(
        [[dcf(res.financials, res.assumptions, w, g, res.legacy)["value_per_share"] for g in growths] for w in waccs],
        index=pd.Index(waccs, name="wacc"), columns=pd.Index(growths, name="terminal_growth"),
    )


def pluvicto_value_per_share(res: ScenarioResult) -> float:
    """Value per share attributable to Pluvicto: the case minus the same case with Pluvicto revenue set to zero.

    Removing Pluvicto revenue removes its operating profit at the group core margin, its share of
    reinvestment and working capital, so the difference approximates the drug's standalone value.
    """
    a = dict(res.assumptions)
    zero = pd.Series(0.0, index=YEARS)
    brands = brand_forecast(a, zero, res.legacy)
    fin = company_forecast(a, brands.loc["Total net sales"])
    val = dcf(fin, a, a["wacc"], a["terminal_growth"], res.legacy)
    return res.valuation["value_per_share"] - val["value_per_share"]
