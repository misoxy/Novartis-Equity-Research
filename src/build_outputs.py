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
    BRIDGE, SHARE_PRICE, YEARS, dcf, load_assumptions, pluvicto_value_per_share, required_doses_for_sales,
    run_scenario, sensitivity_grid,
)

LEGACY_ALL = frozenset({"capacity_us", "cohort_demand", "timing", "terminal_raw", "pipeline_path"})
REVISION_STEPS = [
    ("First review", "Original model", LEGACY_ALL),
    ("First review", "Manufacturing capacity treated as global and shared with Lutathera", LEGACY_ALL - {"capacity_us"}),
    ("First review", "mHSPC patients removed from the mCRPC pool on actual treatment", LEGACY_ALL - {"capacity_us", "cohort_demand"}),
    ("First review", "Cash flows discounted to the 30 Sep balance sheet date, equity rolled forward",
     frozenset({"terminal_raw", "pipeline_path", "terminal_nwc"})),
    ("First review", "Terminal cash flow with steady-state working capital", frozenset({"pipeline_path", "terminal_nwc"})),
    ("First review", "Bottom-up risk-adjusted pipeline replaces the top-down path", frozenset({"terminal_nwc"})),
    ("Second review", "Terminal reinvestment set by a 22.5% return on new capital", frozenset()),
]
RONIC_TESTS = [("Equal to the WACC (growth adds no value)", None), ("10%", 0.10), ("15%", 0.15),
               ("22.5%, FY2024-25 average ROIC (base)", 0.225), ("30%", 0.30)]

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
    """Hold-out test: calibrate uptake on FY2025 US sales only, then predict 9M 2026 US Pluvicto sales.

    Doses per patient and the gross-to-net discount appear on both sides and cancel, so the test checks the
    eligible-pool and price inputs with uptake held flat. It is out of sample in data terms only: the
    structural inputs were set in November 2026 with the 2026 results known.
    """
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


def five_billion_test(base, bull) -> pd.DataFrame:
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
            "base_mfg_capacity_pluvicto": p.loc["mfg_capacity_pluvicto", y],
            "bull_total_doses": bull.pluvicto.loc["total_doses", y],
            "us_patient_course_equivalents": req["us_doses"] / 4.0,
            "base_revenue": p.loc["total_revenue", y],
        })
    return pd.DataFrame(rows)


def consensus_comparison(base) -> pd.DataFrame:
    """Model base case against Bloomberg consensus as shown by Novartis (27 Oct 2026)."""
    c = pd.read_csv(ROOT / "data" / "consensus_sales.csv")
    b = base.brands
    rows = []
    for y in (2030, 2035):
        three = ["Kisqali", "Kesimpta", "Cosentyx"]
        model = {k: b.loc[k, y] / 1000 for k in three}
        model["Rest of portfolio"] = b.loc["Total net sales", y] / 1000 - sum(model.values())
        model["Total net sales"] = b.loc["Total net sales", y] / 1000
        cons = c[c.year == y].set_index("line")["consensus_usd_bn"].to_dict()
        cons["Total net sales"] = sum(cons.values())
        for k in three + ["Rest of portfolio", "Total net sales"]:
            rows.append({"year": y, "line": k, "consensus_usd_bn": cons[k], "model_base_usd_bn": model[k],
                         "difference_usd_bn": model[k] - cons[k], "difference_pct": model[k] / cons[k] - 1})
    return pd.DataFrame(rows)


def bisect(fn, lo, hi, target, n=60):
    for _ in range(n):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fn(mid) < target else (lo, mid)
    return (lo + hi) / 2


def export_deck_data(results, summary, model_summary, cons) -> None:
    """Numbers for src/deck/build_deck.js."""
    base = results["base"]
    q = pd.read_csv(ROOT / "data" / "pluvicto_quarterly_sales.csv")
    groups = {
        "Kisqali, Cosentyx, Kesimpta": ["Kisqali", "Cosentyx", "Kesimpta"],
        "Other growth brands incl. Pluvicto": ["Pluvicto", "Scemblix", "Leqvio", "Fabhalta", "Zolgensma Group", "Rhapsido"],
        "Mature and declining": ["Entresto", "Ilaris", "Jakavi", "Xolair", "Lutathera", "Promacta/Revolade", "Tasigna", "Remaining portfolio"],
        "Risk-adjusted pipeline": ["Risk-adjusted pipeline"],
    }
    sc = summary.set_index("scenario")
    deck = {
        "summary": model_summary,
        "wacc": json.loads((OUT / "wacc_summary.json").read_text()),
        "scen": {k: round(float(v), 1) for k, v in sc["value_per_share"].items()},
        "quarters": q["quarter"].tolist(),
        "q_us": q["us"].fillna(0).tolist(), "q_row": q["rest_of_world"].fillna(0).tolist(),
        "q_total_only": np.where(q["us"].isna(), q["total"], 0).tolist(),
        "years": [f"{y}E" for y in YEARS],
        "groups": {k: [round(float(v) / 1000, 2) for v in base.brands.loc[m].sum()] for k, m in groups.items()},
        "consensus_total": {str(int(r.year)): float(r.consensus_usd_bn) for r in cons[cons.line == "Total net sales"].itertuples()},
        "rev": {s_: [round(float(v) / 1000, 2) for v in r.pluvicto.loc["total_revenue"]] for s_, r in results.items()},
        "peaks": {k: round(float(sc.loc[k, "pluvicto_peak"]) / 1000, 1) for k in ["Pluvicto bear only", "Base", "Pluvicto bull only"]},
    }
    (ROOT / "src" / "deck" / "data.json").write_text(json.dumps(deck, indent=1, default=float))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    results = {s: run_scenario(s) for s in SCENARIOS}
    pluvicto_only = {s: run_scenario("base", pluvicto_from=s) for s in ["bear", "bull"]}
    base, bull = results["base"], results["bull"]

    for s, r in results.items():
        r.pluvicto.to_csv(OUT / f"pluvicto_forecast_{s}.csv")
        r.brands.to_csv(OUT / f"brand_forecast_{s}.csv")
        r.financials.to_csv(OUT / f"financial_forecast_{s}.csv")
        r.pipeline.to_csv(OUT / f"pipeline_forecast_{s}.csv")

    def row(label, r, prob):
        v, f, p = r.valuation, r.financials, r.pluvicto.loc["total_revenue"].astype(float)
        return {
            "scenario": label, "value_per_share": v["value_per_share"], "upside": v["upside"],
            "enterprise_value": v["enterprise_value"], "equity_value": v["equity_value"],
            "terminal_share_of_ev": v["terminal_share_of_ev"], "implied_terminal_growth": v["implied_terminal_growth"],
            "sales_2031": f.loc[2031, "net_sales"], "sales_cagr_2026_2031": (f.loc[2031, "net_sales"] / f.loc[2026, "net_sales"]) ** 0.2 - 1,
            "sales_2035": f.loc[2035, "net_sales"],
            "pluvicto_peak": p.max(), "pluvicto_peak_year": int(p.idxmax()), "pluvicto_2031": p[2031],
            "probability": prob,
        }
    rows = [row(s.capitalize(), r, PROBABILITIES[s]) for s, r in results.items()]
    rows += [row(f"Pluvicto {s} only", r, np.nan) for s, r in pluvicto_only.items()]
    summary = pd.DataFrame(rows)
    summary.to_csv(OUT / "valuation_scenarios.csv", index=False)

    waccs = [0.0693, 0.0731, 0.0769, 0.0795, 0.0820]
    growths = [0.010, 0.015, 0.020, 0.025, 0.030]
    sensitivity_grid(base, waccs, growths).to_csv(OUT / "dcf_sensitivity_wacc_growth.csv")

    bv = base.valuation
    pd.DataFrame([
        ("Q4 2026E free cash flow to the firm", bv["q4_2026_fcff"]),
        ("PV of Q4 2026E FCFF at 30 Sep 2026", bv["pv_q4_2026_fcff"]),
        ("PV of FCFF 2027E to 2035E", bv["pv_fcff"]),
        ("Terminal cash flow, 2036E (steady-state working capital)", bv["terminal_cash_flow"]),
        ("Terminal value at end-2035", bv["terminal_value"]),
        ("PV of terminal value", bv["pv_terminal_value"]),
        ("Enterprise value at 30 Sep 2026", bv["enterprise_value"]),
        ("Less net debt at market value (bonds at fair value)", -bv["net_debt_market_value"]),
        ("Less lease liabilities", -bv["lease_liabilities"]),
        ("Less non-controlling interests", -bv["non_controlling_interests"]),
        ("Add financial investments", bv["financial_investments"]),
        ("Equity value at 30 Sep 2026", bv["equity_value_30sep"]),
        ("Roll-forward to 27 Nov 2026 at the cost of equity (factor)", bv["roll_forward_factor"]),
        ("Equity value at 27 Nov 2026", bv["equity_value"]),
        ("Shares outstanding at 30 Sep 2026 (m)", BRIDGE["shares_outstanding_m"]),
        ("Value per share (USD)", bv["value_per_share"]),
        ("NVS share price, 27 Nov 2026 (USD)", SHARE_PRICE),
        ("Upside / downside", bv["upside"]),
    ], columns=["item", "value"]).to_csv(OUT / "dcf_bridge_base.csv", index=False)
    pd.DataFrame({y: v for y, v in bv["pv_by_year"].items()}, index=["pv_fcff"]).T.to_csv(OUT / "dcf_pv_by_year_base.csv")

    # Terminal value cross-checks and the return on new capital
    pd.DataFrame([
        ("Terminal value share of enterprise value", bv["terminal_share_of_ev"], "Base case"),
        ("Terminal value / 2035E EBITDA", bv["tv_to_ebitda_2035"], "Damodaran US pharma average 15.25x (January 2026)"),
        ("Return on new capital after 2035", base.assumptions["return_on_new_capital"], "Novartis ROIC 21.7% (FY2024) and 23.4% (FY2025)"),
        ("Net reinvestment needed for 2.0% growth (share of NOPAT)", bv["terminal_reinvestment_rate"], "Growth divided by the return on new capital"),
    ], columns=["item", "value", "note"]).to_csv(OUT / "terminal_checks.csv", index=False)
    ronic_rows = []
    for label, r in RONIC_TESTS:
        row = {"return_on_new_capital": label}
        for s_ in SCENARIOS:
            res_ = results[s_]
            ron = res_.assumptions["wacc"] if r is None else r
            row[s_] = dcf(res_.financials, res_.assumptions, res_.assumptions["wacc"], res_.assumptions["terminal_growth"], ronic=ron)["value_per_share"]
        ronic_rows.append(row)
    prev_method = {s_: run_scenario(s_, legacy=frozenset({"terminal_nwc"})).valuation["value_per_share"] for s_ in SCENARIOS}
    ronic_rows.append({"return_on_new_capital": "Previous method (55% implied in the base case)", **prev_method})
    pd.DataFrame(ronic_rows).to_csv(OUT / "terminal_ronic_sensitivity.csv", index=False)

    # Reverse DCF: single-lever views
    implied_g = bv["implied_terminal_growth"]
    implied_margin_shift = bisect(lambda x: run_scenario("base", overrides={"core_margin_offset": x}).valuation["value_per_share"],
                                  -10.0, 40.0, SHARE_PRICE)
    implied_pipeline_mult = bisect(lambda x: run_scenario("base", overrides={"pipeline_multiplier": x}).valuation["value_per_share"],
                                   1.0, 12.0, SHARE_PRICE)
    lo, hi = 0.03, 0.12          # value falls as WACC rises
    for _ in range(60):
        mid = (lo + hi) / 2
        v = dcf(base.financials, base.assumptions, mid, base.assumptions["terminal_growth"])["value_per_share"]
        lo, hi = (mid, hi) if v > SHARE_PRICE else (lo, mid)
    implied_wacc = (lo + hi) / 2
    cons = consensus_comparison(base)
    cons.to_csv(OUT / "consensus_comparison.csv", index=False)
    gap_2035 = -cons[(cons.year == 2035) & (cons.line == "Total net sales")]["difference_usd_bn"].iloc[0] * 1000
    pipe_2035 = base.pipeline.sum()[2035]
    consensus_mult = 1 + gap_2035 / pipe_2035
    consensus_case = run_scenario("base", overrides={"pipeline_multiplier": consensus_mult})
    pv_pluvicto = pluvicto_value_per_share(base)
    gap = SHARE_PRICE - bv["value_per_share"]
    cons_total_2035 = cons[(cons.year == 2035) & (cons.line == "Total net sales")]["consensus_usd_bn"].iloc[0]
    reverse = pd.DataFrame([
        ("Terminal growth after 2035", implied_g, "Base 2.0%"),
        ("WACC", implied_wacc, f"Base {base.assumptions['wacc']:.2%}"),
        ("Core margin shift in every year from 2027 (percentage points)", implied_margin_shift, "Base path peaks at 40.5%"),
        ("Multiple of the named-asset pipeline", implied_pipeline_mult, f"Base pipeline ${pipe_2035 / 1000:.1f}bn in 2035"),
        ("Pipeline multiple that lifts 2035 sales to consensus", consensus_mult, f"Consensus 2035 sales ${cons_total_2035:.1f}bn"),
        ("Value per share with 2035 sales at consensus", consensus_case.valuation["value_per_share"], "Everything else as base"),
        ("Pluvicto value per share in the base case", pv_pluvicto, "Group value with and without Pluvicto"),
        ("Gap between share price and base value per share", gap, "Pluvicto would need to be worth this much more"),
        ("Pluvicto value needed to close the gap, multiple of base", (pv_pluvicto + gap) / pv_pluvicto, ""),
    ], columns=["item", "value", "note"])
    reverse.to_csv(OUT / "reverse_dcf.csv", index=False)

    # Revision bridge: each correction applied in turn
    bridge = []
    prev = None
    for review, label, legacy in REVISION_STEPS:
        vals = {s: run_scenario(s, legacy=legacy).valuation["value_per_share"] for s in SCENARIOS}
        bridge.append({"review": review, "step": label, **{f"{s}_value": vals[s] for s in SCENARIOS},
                       **{f"{s}_change": (vals[s] - prev[s]) if prev else np.nan for s in SCENARIOS}})
        prev = vals
    pd.DataFrame(bridge).to_csv(OUT / "model_revisions_bridge.csv", index=False)

    five_billion_test(base, bull).to_csv(OUT / "pluvicto_5bn_requirements.csv", index=False)
    validation().to_csv(OUT / "pluvicto_validation.csv", index=False)
    fcf_reconciliation().to_csv(OUT / "fcf_reconciliation_2025.csv", index=False)
    historical_metrics().to_csv(OUT / "historical_metrics.csv")

    weighted = sum(PROBABILITIES[s] * results[s].valuation["value_per_share"] for s in SCENARIOS)
    base_v = bv["value_per_share"]
    rating = "BUY" if base_v / SHARE_PRICE - 1 > 0.10 else ("SELL" if base_v / SHARE_PRICE - 1 < -0.10 else "HOLD")

    def years(res, label):
        return [int(y) for y in YEARS if res.pluvicto.loc["us_binding_constraint", y] == label]
    plu_only = summary.set_index("scenario")["value_per_share"]
    model_summary = {
        "valuation_date": "2026-11-27", "balance_sheet_date": "2026-09-30", "share_price": SHARE_PRICE, "rating": rating,
        "price_target": round(base_v), "base_value_per_share": base_v,
        "probability_weighted_value": weighted,
        "bear_value": results["bear"].valuation["value_per_share"], "bull_value": bull.valuation["value_per_share"],
        "pluvicto_bear_only_value": float(plu_only["Pluvicto bear only"]),
        "pluvicto_bull_only_value": float(plu_only["Pluvicto bull only"]),
        "upside_to_target": round(base_v) / SHARE_PRICE - 1,
        "implied_terminal_growth": implied_g, "implied_core_margin_shift_pp": implied_margin_shift,
        "implied_pipeline_multiple": implied_pipeline_mult, "implied_wacc": implied_wacc,
        "consensus_2035_value_per_share": consensus_case.valuation["value_per_share"],
        "pluvicto_value_per_share": pv_pluvicto, "pluvicto_share_of_value": pv_pluvicto / base_v,
        "pluvicto_peak_base": float(base.pluvicto.loc["total_revenue"].astype(float).max()),
        "pluvicto_peak_year_base": int(base.pluvicto.loc["total_revenue"].astype(float).idxmax()),
        "pluvicto_2031_base": float(base.pluvicto.loc["total_revenue", 2031]),
        "pluvicto_2026e": float(base.pluvicto.loc["total_revenue", 2026]),
        "pluvicto_peak_bull": float(bull.pluvicto.loc["total_revenue"].astype(float).max()),
        "us_doses_2031_base": float(base.pluvicto.loc["us_doses_delivered", 2031]),
        "pipeline_2035_base": float(pipe_2035), "pipeline_2030_base": float(base.pipeline.sum()[2030]),
        "sales_cagr_2026_2031_base": (base.financials.loc[2031, "net_sales"] / base.financials.loc[2026, "net_sales"]) ** 0.2 - 1,
        "sales_2026e": float(base.financials.loc[2026, "net_sales"]),
        "sales_2031_base": float(base.financials.loc[2031, "net_sales"]),
        "sales_2035_base": float(base.financials.loc[2035, "net_sales"]),
        "terminal_share_of_ev": bv["terminal_share_of_ev"], "tv_to_ebitda_2035": bv["tv_to_ebitda_2035"],
        "return_on_new_capital": base.assumptions["return_on_new_capital"],
        "terminal_reinvestment_rate": bv["terminal_reinvestment_rate"],
        "value_ronic_equal_wacc": float(ronic_rows[0]["base"]),
        "value_previous_terminal_method": float(prev_method["base"]),
        "three_brands_2030": float(base.brands.loc[["Kisqali", "Cosentyx", "Kesimpta"], 2030].sum()),
        "three_brands_2035": float(base.brands.loc[["Kisqali", "Cosentyx", "Kesimpta"], 2035].sum()),
        "consensus_2035_total_bn": float(cons_total_2035),
        "consensus_2030_total_bn": float(cons[(cons.year == 2030) & (cons.line == "Total net sales")]["consensus_usd_bn"].iloc[0]),
        "wacc": base.assumptions["wacc"], "terminal_growth": base.assumptions["terminal_growth"],
        "cost_of_equity": base.assumptions["cost_of_equity"],
        "treatment_capacity_years_base": years(base, "Treatment capacity"),
        "treatment_capacity_years_bull": years(bull, "Treatment capacity"),
        "manufacturing_years_bull": years(bull, "Manufacturing"),
        "manufacturing_years_base": years(base, "Manufacturing"),
        "validation_error": float(validation().set_index("item").loc["Prediction error", "value"]),
    }
    (OUT / "model_summary.json").write_text(json.dumps(model_summary, indent=2, default=float))
    export_deck_data(results, summary, model_summary, cons)
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in model_summary.items()}, indent=1))


if __name__ == "__main__":
    main()
