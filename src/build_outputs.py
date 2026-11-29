"""Run the full model and save every table the app, report and Excel checks use.

    python src/build_outputs.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.model import (  # noqa: E402
    BRIDGE, SHARE_PRICE, YEARS, load_assumptions, pluvicto_value_per_share, required_doses_for_sales,
    run_scenario, sensitivity_grid,
)

OUT = ROOT / "data" / "processed"
SCENARIOS = ["bear", "base", "bull"]
PROBABILITIES = {"bear": 0.25, "base": 0.50, "bull": 0.25}


def historical_metrics() -> pd.DataFrame:
    h = pd.read_csv(ROOT / "data" / "historical_financials.csv").set_index("line_item")
    cols = ["fy2023", "fy2024", "fy2025", "nine_m_2025", "nine_m_2026"]
    h = h[cols].apply(pd.to_numeric, errors="coerce")
    m = pd.DataFrame(index=cols)
    s = h.loc["Net sales"]
    m["net_sales"] = s
    m["sales_growth"] = [np.nan, s["fy2024"] / s["fy2023"] - 1, s["fy2025"] / s["fy2024"] - 1, np.nan,
                         s["nine_m_2026"] / s["nine_m_2025"] - 1]
    m["gross_margin"] = h.loc["Gross profit"] / (s + h.loc["Other revenues"])
    m["operating_margin_ifrs"] = h.loc["Operating income (IFRS)"] / s
    m["core_operating_margin"] = h.loc["Core operating income (non-IFRS)"] / s
    m["rd_intensity"] = -h.loc["Research and development"] / s
    m["capex_intensity"] = -h.loc["Purchases of property plant and equipment"] / s
    m["fcf_margin"] = h.loc["Free cash flow (company definition)"] / s
    ebitda = h.loc["Operating income (IFRS)"] + h.loc["Depreciation amortization and impairments"]
    m["net_debt_to_ebitda"] = h.loc["Net debt"] / ebitda
    tax_rate = -h.loc["Income taxes"] / (h.loc["Operating income (IFRS)"] + h.loc["Interest expense"])
    nopat = h.loc["Operating income (IFRS)"] * (1 - tax_rate)
    ic = h.loc["Total equity"] + h.loc["Net debt"]
    roic = {c: np.nan for c in cols}
    for prev, cur in [("fy2023", "fy2024"), ("fy2024", "fy2025")]:
        roic[cur] = nopat[cur] / ((ic[prev] + ic[cur]) / 2)
    m["roic"] = pd.Series(roic)
    return m.T


def fcf_reconciliation() -> pd.DataFrame:
    """Company-defined free cash flow (2025) to unlevered free cash flow after business development."""
    t = 0.17
    rows = [
        ("Free cash flow, company definition (OCF less PP&E purchases)", 17596),
        ("Add back net interest paid, after tax (981 paid less 310 received)", (981 - 310) * (1 - t)),
        ("Less purchases of intangible assets, net of disposals (2,352 less 164)", -(2352 - 164)),
        ("Less asset acquisitions under the concentration test", -2769),
        ("Less acquisitions of businesses", -147),
        ("Less equity-settled compensation (non-cash, but a real cost to owners)", -1096),
    ]
    df = pd.DataFrame(rows, columns=["item", "usd_m"])
    df.loc[len(df)] = ["Unlevered free cash flow after business development, 2025A", df["usd_m"].sum()]
    return df


def validation() -> pd.DataFrame:
    """Out-of-sample test: calibrate on FY2025 only, predict 9M 2026 US Pluvicto sales."""
    a = load_assumptions("base")
    elig_2025 = a["us_mcrpc_incidence_2026"] / (1 + a["patient_growth"]) * a["psma_positive"] * a["mcrpc_fit"]
    price_2025 = 49677.80 * 0.85            # WAC on the 2025 product sheet less 15% gross-to-net
    doses_2025 = 1596e6 / price_2025
    patients_2025 = doses_2025 / a["doses_mcrpc"]
    # Pre-taxane label approved 28 March 2025: half of the pool was eligible for 76% of the year
    effective_pool_2025 = elig_2025 * (0.5 + 0.5 * 0.76)
    uptake_2025 = patients_2025 / effective_pool_2025
    elig_2026 = elig_2025 * (1 + a["patient_growth"])
    price_2026 = a["us_net_price_2026"]
    predicted_fy = elig_2026 * uptake_2025 * a["doses_mcrpc"] * price_2026 / 1e6
    predicted_9m = predicted_fy * 0.75
    actual_9m = 506 + 493 + 502
    return pd.DataFrame([
        ("US eligible mCRPC patients, 2025", elig_2025),
        ("US net price per dose, 2025 (USD)", price_2025),
        ("US doses implied by 2025 sales", doses_2025),
        ("Patients treated, 2025", patients_2025),
        ("Uptake on the time-weighted eligible pool, 2025", uptake_2025),
        ("Predicted 9M 2026 US sales (USD m)", predicted_9m),
        ("Actual 9M 2026 US sales (USD m)", actual_9m),
        ("Prediction error", predicted_9m / actual_9m - 1),
    ], columns=["item", "value"])


def five_billion_test(base) -> pd.DataFrame:
    p = base.pluvicto
    rows = []
    for y in [2029, 2031, 2033]:
        req = required_doses_for_sales(5000, 0.70, p.loc["us_net_price", y], p.loc["row_net_price", y])
        rows.append({
            "year": y, "us_net_price": p.loc["us_net_price", y], "row_net_price": p.loc["row_net_price", y],
            "required_us_doses": req["us_doses"], "required_row_doses": req["row_doses"],
            "required_total_doses": req["total_doses"],
            "base_us_doses": p.loc["us_doses_delivered", y], "base_row_doses": p.loc["row_doses", y],
            "base_us_treatment_capacity": p.loc["us_treatment_capacity", y],
            "us_patient_course_equivalents": req["us_doses"] / 4.0,
            "base_revenue": p.loc["total_revenue", y],
        })
    return pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    results = {s: run_scenario(s) for s in SCENARIOS}
    pluvicto_only = {s: run_scenario("base", pluvicto_from=s) for s in ["bear", "bull"]}
    base = results["base"]

    for s, r in results.items():
        r.pluvicto.to_csv(OUT / f"pluvicto_forecast_{s}.csv")
        r.brands.to_csv(OUT / f"brand_forecast_{s}.csv")
        r.financials.to_csv(OUT / f"financial_forecast_{s}.csv")

    rows = []
    for s, r in results.items():
        v, f = r.valuation, r.financials
        rows.append({
            "scenario": s.capitalize(), "value_per_share": v["value_per_share"], "upside": v["upside"],
            "enterprise_value": v["enterprise_value"], "equity_value": v["equity_value"],
            "terminal_share_of_ev": v["terminal_share_of_ev"], "implied_terminal_growth": v["implied_terminal_growth"],
            "sales_2031": f.loc[2031, "net_sales"], "sales_cagr_2026_2031": (f.loc[2031, "net_sales"] / f.loc[2026, "net_sales"]) ** 0.2 - 1,
            "pluvicto_peak": r.pluvicto.loc["total_revenue"].astype(float).max(),
            "pluvicto_peak_year": int(r.pluvicto.loc["total_revenue"].astype(float).idxmax()),
            "probability": PROBABILITIES[s],
        })
    for s, r in pluvicto_only.items():
        rows.append({
            "scenario": f"Pluvicto {s} only", "value_per_share": r.valuation["value_per_share"], "upside": r.valuation["upside"],
            "enterprise_value": r.valuation["enterprise_value"], "equity_value": r.valuation["equity_value"],
            "terminal_share_of_ev": r.valuation["terminal_share_of_ev"],
            "implied_terminal_growth": r.valuation["implied_terminal_growth"],
            "sales_2031": r.financials.loc[2031, "net_sales"],
            "sales_cagr_2026_2031": (r.financials.loc[2031, "net_sales"] / r.financials.loc[2026, "net_sales"]) ** 0.2 - 1,
            "pluvicto_peak": r.pluvicto.loc["total_revenue"].astype(float).max(),
            "pluvicto_peak_year": int(r.pluvicto.loc["total_revenue"].astype(float).idxmax()), "probability": np.nan,
        })
    summary = pd.DataFrame(rows)
    summary.to_csv(OUT / "valuation_scenarios.csv", index=False)

    waccs = [0.0693, 0.0731, 0.0769, 0.0795, 0.0820]
    growths = [0.010, 0.015, 0.020, 0.025, 0.030]
    sensitivity_grid(base, waccs, growths).to_csv(OUT / "dcf_sensitivity_wacc_growth.csv")

    bv = base.valuation
    pd.DataFrame([
        ("Q4 2026E free cash flow to the firm", bv["q4_2026_fcff"]),
        ("PV of FCFF 2027E to 2035E", bv["pv_fcff"]),
        ("Terminal value at end-2035", bv["terminal_value"]),
        ("PV of terminal value", bv["pv_terminal_value"]),
        ("Enterprise value", bv["enterprise_value"]),
        ("Less net debt at market value (bonds at fair value)", -bv["net_debt_market_value"]),
        ("Less lease liabilities", -bv["lease_liabilities"]),
        ("Less non-controlling interests", -bv["non_controlling_interests"]),
        ("Add financial investments", bv["financial_investments"]),
        ("Equity value", bv["equity_value"]),
        ("Shares outstanding (m)", BRIDGE["shares_outstanding_m"]),
        ("Value per share (USD)", bv["value_per_share"]),
        ("NVS share price, 27 Nov 2026 (USD)", SHARE_PRICE),
        ("Upside / downside", bv["upside"]),
    ], columns=["item", "value"]).to_csv(OUT / "dcf_bridge_base.csv", index=False)

    pd.DataFrame({y: v for y, v in bv["pv_by_year"].items()}, index=["pv_fcff"]).T.to_csv(OUT / "dcf_pv_by_year_base.csv")

    # Reverse DCF: three single-lever views
    implied_g = bv["implied_terminal_growth"]
    lo, hi = -10.0, 10.0
    for _ in range(60):
        mid = (lo + hi) / 2
        r = run_scenario("base", overrides={"core_margin_offset": mid})
        lo, hi = (mid, hi) if r.valuation["value_per_share"] < SHARE_PRICE else (lo, mid)
    implied_margin_shift = (lo + hi) / 2
    lo, hi = 1.0, 12.0
    for _ in range(60):
        mid = (lo + hi) / 2
        r = run_scenario("base", overrides={"pipeline_multiplier": mid})
        lo, hi = (mid, hi) if r.valuation["value_per_share"] < SHARE_PRICE else (lo, mid)
    implied_pipeline_mult = (lo + hi) / 2
    pv_pluvicto = pluvicto_value_per_share(base)
    gap = SHARE_PRICE - bv["value_per_share"]
    reverse = pd.DataFrame([
        ("Terminal growth after 2035 that justifies USD 154.08", implied_g, "Base assumes 2.0%"),
        ("Core margin shift in every year from 2027 (percentage points)", implied_margin_shift, "Base path peaks at 40.5%"),
        ("Multiple of the base risk-adjusted pipeline revenue", implied_pipeline_mult, "Base reaches USD 16.0 bn by 2035"),
        ("Pluvicto value per share in the base case (USD)", pv_pluvicto, "Group value with Pluvicto minus value without it"),
        ("Gap between share price and base value (USD per share)", gap, "Pluvicto would need to be worth this much more"),
        ("Pluvicto value needed to close the gap, as a multiple of base", (pv_pluvicto + gap) / pv_pluvicto, "Not plausible from one drug"),
    ], columns=["item", "value", "note"])
    reverse.to_csv(OUT / "reverse_dcf.csv", index=False)

    five_billion_test(base).to_csv(OUT / "pluvicto_5bn_requirements.csv", index=False)
    validation().to_csv(OUT / "pluvicto_validation.csv", index=False)
    fcf_reconciliation().to_csv(OUT / "fcf_reconciliation_2025.csv", index=False)
    historical_metrics().to_csv(OUT / "historical_metrics.csv")

    weighted = sum(PROBABILITIES[s] * results[s].valuation["value_per_share"] for s in SCENARIOS)
    base_v = bv["value_per_share"]
    rating = "BUY" if base_v / SHARE_PRICE - 1 > 0.10 else ("SELL" if base_v / SHARE_PRICE - 1 < -0.10 else "HOLD")
    model_summary = {
        "valuation_date": "2026-11-27", "share_price": SHARE_PRICE, "rating": rating,
        "price_target": round(base_v), "base_value_per_share": base_v,
        "probability_weighted_value": weighted,
        "bear_value": results["bear"].valuation["value_per_share"], "bull_value": results["bull"].valuation["value_per_share"],
        "upside_to_target": round(base_v) / SHARE_PRICE - 1,
        "implied_terminal_growth": implied_g, "implied_core_margin_shift_pp": implied_margin_shift,
        "implied_pipeline_multiple": implied_pipeline_mult,
        "pluvicto_value_per_share": pv_pluvicto, "pluvicto_share_of_value": pv_pluvicto / base_v,
        "pluvicto_peak_base": float(base.pluvicto.loc["total_revenue"].astype(float).max()),
        "pluvicto_2031_base": float(base.pluvicto.loc["total_revenue", 2031]),
        "pluvicto_2026e": float(base.pluvicto.loc["total_revenue", 2026]),
        "sales_cagr_2026_2031_base": (base.financials.loc[2031, "net_sales"] / base.financials.loc[2026, "net_sales"]) ** 0.2 - 1,
        "sales_2026e": float(base.financials.loc[2026, "net_sales"]),
        "terminal_share_of_ev": bv["terminal_share_of_ev"],
        "wacc": base.assumptions["wacc"], "terminal_growth": base.assumptions["terminal_growth"],
        "binding_years_base": [int(y) for y in YEARS if base.pluvicto.loc["us_binding_constraint", y] == "Treatment capacity"],
        "binding_years_bull": [int(y) for y in YEARS if results["bull"].pluvicto.loc["us_binding_constraint", y] == "Treatment capacity"],
    }
    (OUT / "model_summary.json").write_text(json.dumps(model_summary, indent=2, default=float))
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in model_summary.items()}, indent=1))


if __name__ == "__main__":
    main()
