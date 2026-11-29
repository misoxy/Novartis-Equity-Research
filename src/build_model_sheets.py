"""Forecast and valuation sheets for financial_model/Novartis_Valuation.xlsx.

Called by src/build_workbook.py. Every forecast cell is an Excel formula that mirrors
src/model.py, so the workbook and the Python model give the same answer. The active
scenario is chosen in the Assumptions sheet (cell B3: 1 Bear, 2 Base, 3 Bull).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

from src.build_workbook import (  # noqa: F401  (shared styles and helpers)
    BLACK, BLUE, BOLD, GREEN, HEAD_FILL, MULT, NUM2, NUM3, PCT, PCT1, SUB, TITLE, TOP_BORDER, USD2, USDM, YELLOW,
    header_row, put, ref, section, widths,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PROC = DATA / "processed"
YEARS = list(range(2026, 2036))
YC = {y: get_column_letter(3 + i) for i, y in enumerate(YEARS)}      # 2026 in column C ... 2035 in column L
NUM0 = '#,##0;(#,##0);"-"'
NUM1 = '#,##0.0;(#,##0.0);"-"'


def add_model_sheets(wb, M: dict) -> dict:
    A = _assumptions(wb)
    hist = _historical(wb)
    plu = _pluvicto(wb, A)
    pipe = _pipeline(wb, A)
    prod = _product_revenue(wb, A, plu, pipe)
    fin = _financial_forecast(wb, A, prod)
    dcf = _dcf(wb, A, fin, M)
    _sensitivity(wb, dcf, fin)
    _reverse_dcf(wb, dcf, fin)
    _scenario_summary(wb)
    _consensus(wb, prod)
    _revisions(wb)
    _clinical(wb)
    _catalysts(wb)
    _dashboard(wb, dcf, plu, A)
    _extend_checks(wb, A, plu, prod, dcf, M)
    order = ["Contents", "Dashboard", "Revisions", "Sources", "Market Data", "Historical Financials", "Product Revenue",
             "Clinical Evidence", "Pluvicto Forecast", "Pipeline", "Assumptions", "Financial Forecast", "Beta", "WACC",
             "WACC Sensitivity", "DCF", "Sensitivity", "Reverse DCF", "Scenario Summary", "Consensus", "Catalysts",
             "Model Checks"]
    wb._sheets = [wb[n] for n in order]
    return dcf


# Assumptions
def _assumptions(wb) -> dict:
    ws = wb.create_sheet("Assumptions")
    put(ws, "A1", "Assumptions: Bear, Base and Bull", font=TITLE)
    put(ws, "A2", "Scenarios change commercial drivers, not total revenue. Pick the active scenario in B3; every forecast sheet follows it.", font=SUB)
    put(ws, "A3", "Active scenario (1 Bear, 2 Base, 3 Bull)", bold=True)
    put(ws, "B3", 2, font=BLUE, fill=YELLOW, comment="Change to 1 or 3 to run the bear or bull case through the whole model.")
    put(ws, "C3", '=CHOOSE($B$3,"Bear","Base","Bull")', bold=True)
    header_row(ws, 5, ["Key", "Description", "Unit", "Bear", "Base", "Bull", "Active", "Evidence type", "Rationale and source"])
    a = pd.read_csv(DATA / "assumptions.csv")
    out = {"scenario": ref(ws, "B3"), "scenario_name": ref(ws, "C3")}
    r = 6
    section_now = None
    for _, row in a.iterrows():
        if row["section"] != section_now:
            section(ws, r, row["section"], 9)
            section_now = row["section"]
            r += 1
        pct = row["unit"] in ("%", "% of sales")
        fmt = PCT if pct else (NUM0 if row["unit"] in ("patients", "doses", "USD") else (NUM2 if row["unit"] in ("x", "doses", "pp") else "0"))
        if row["unit"] == "doses" and row["key"].startswith("doses"):
            fmt = NUM1
        if row["unit"] == "doses" and row["key"] in ("row_doses",):
            fmt = NUM1
        put(ws, f"A{r}", row["key"])
        put(ws, f"B{r}", row["description"])
        put(ws, f"C{r}", row["unit"])
        for col, scen in zip("DEF", ["bear", "base", "bull"]):
            v = float(row[scen]) / 100 if pct else float(row[scen])
            if row["key"] == "wacc":
                put(ws, f"{col}{r}", "='WACC'!$C$58", font=GREEN, fmt=PCT)
            elif row["key"] == "cost_of_equity":
                put(ws, f"{col}{r}", "='WACC'!$C$52", font=GREEN, fmt=PCT)
            else:
                put(ws, f"{col}{r}", v, font=BLUE, fmt=fmt)
        put(ws, f"G{r}", f"=CHOOSE($B$3,D{r},E{r},F{r})", fmt=fmt, fill=YELLOW if row["key"] in (
            "us_treatment_capacity_growth", "mhspc_uptake_peak", "competition_share_loss", "pipeline_multiplier", "wacc", "terminal_growth",
            "rlt_network_capacity", "pluvicto_allocation") else None)
        put(ws, f"H{r}", row["evidence_type"])
        put(ws, f"I{r}", row["rationale"])
        out[row["key"]] = ref(ws, f"G{r}")
        r += 1
    widths(ws, {"A": 34, "B": 62, "C": 10, "D": 11, "E": 11, "F": 11, "G": 11, "H": 18, "I": 110})
    ws.freeze_panes = "D6"
    return out


# Historical financials
def _historical(wb) -> dict:
    ws = wb.create_sheet("Historical Financials")
    put(ws, "A1", "Historical Financials (USD m)", font=TITLE)
    put(ws, "A2", "Reported figures from the 2025 Form 20-F and the Q4 2025 and Q3 2026 interim reports. 9M figures are nine months to 30 September.", font=SUB)
    h = pd.read_csv(DATA / "historical_financials.csv")
    header_row(ws, 4, ["Line item", "FY2023", "FY2024", "FY2025", "9M 2025", "9M 2026", "Source"])
    rows = {}
    for i, r in enumerate(h.itertuples(index=False), start=5):
        put(ws, f"A{i}", r.line_item)
        for col, v in zip("BCDEF", [r.fy2023, r.fy2024, r.fy2025, r.nine_m_2025, r.nine_m_2026]):
            if pd.notna(v):
                put(ws, f"{col}{i}", float(v), font=BLUE, fmt=USDM)
        put(ws, f"G{i}", r.source)
        rows[r.line_item] = i
    m0 = 5 + len(h) + 1
    section(ws, m0, "Fundamental metrics (formulas)", 7)
    R = rows
    metrics = [
        ("Net sales growth", {"C": f"=C{R['Net sales']}/B{R['Net sales']}-1", "D": f"=D{R['Net sales']}/C{R['Net sales']}-1",
                              "F": f"=F{R['Net sales']}/E{R['Net sales']}-1"}, PCT1),
        ("Gross margin (incl. other revenues)", {c: f"={c}{R['Gross profit']}/({c}{R['Net sales']}+{c}{R['Other revenues']})" for c in "BCD"}, PCT1),
        ("Operating margin, IFRS", {c: f"={c}{R['Operating income (IFRS)']}/{c}{R['Net sales']}" for c in "BCDEF"}, PCT1),
        ("Core operating margin", {c: f"={c}{R['Core operating income (non-IFRS)']}/{c}{R['Net sales']}" for c in "CDEF"}, PCT1),
        ("R&D intensity", {c: f"=-{c}{R['Research and development']}/{c}{R['Net sales']}" for c in "BCD"}, PCT1),
        ("Capex intensity", {c: f"=-{c}{R['Purchases of property plant and equipment']}/{c}{R['Net sales']}" for c in "BCDEF"}, PCT1),
        ("Free cash flow margin (company definition)", {c: f"={c}{R['Free cash flow (company definition)']}/{c}{R['Net sales']}" for c in "BCDEF"}, PCT1),
        ("Net debt / EBITDA (IFRS EBITDA incl. impairments)", {c: f"={c}{R['Net debt']}/({c}{R['Operating income (IFRS)']}+{c}{R['Depreciation amortization and impairments']})" for c in "BCD"}, '0.00"x"'),
        ("Effective tax rate", {c: f"=-{c}{R['Income taxes']}/({c}{R['Operating income (IFRS)']}+{c}{R['Interest expense']})" for c in "BCD"}, PCT1),
    ]
    for j, (lab, cells, fmt) in enumerate(metrics, start=m0 + 1):
        put(ws, f"A{j}", lab)
        for c, f in cells.items():
            put(ws, f"{c}{j}", f, fmt=fmt)
    k = m0 + 1 + len(metrics)
    tax_row = k - 1
    put(ws, f"A{k}", "ROIC (NOPAT / average equity plus net debt)")
    for c, p in (("C", "B"), ("D", "C")):
        put(ws, f"{c}{k}", f"={c}{R['Operating income (IFRS)']}*(1-{c}{tax_row})/AVERAGE({p}{R['Total equity']}+{p}{R['Net debt']},{c}{R['Total equity']}+{c}{R['Net debt']})", fmt=PCT1)
    put(ws, f"A{k + 2}", "Reading: growth since 2023 came from in-house launches (Kisqali, Kesimpta, Pluvicto, Scemblix, Leqvio) while Entresto, Promacta and Tasigna lost exclusivity. Leverage rose sharply in 2026 after the Avidity acquisition.", font=SUB)
    widths(ws, {"A": 50, "B": 12, "C": 12, "D": 12, "E": 12, "F": 12, "G": 80})
    ws.freeze_panes = "B5"
    return rows


# Pluvicto Forecast
def _pluvicto(wb, A: dict) -> dict:
    ws = wb.create_sheet("Pluvicto Forecast")
    put(ws, "A1", "Pluvicto: Patient-Based Revenue Forecast with Treatment and Manufacturing Limits", font=TITLE)
    put(ws, "A2", "US doses = MIN(demand, US treatment capacity). US and rest-of-world doses are then scaled back pro rata if they exceed the share of the global RLT network available to Pluvicto. Active scenario:", font=SUB)
    put(ws, "M2", f"={A['scenario_name']}", font=GREEN, bold=True)
    put(ws, "A3", "Year", bold=True)
    for y, c in YC.items():
        put(ws, f"{c}3", f"{y}E", bold=True, align=Alignment(horizontal="right"))
        put(ws, f"{c}4", y - 2026)
    put(ws, "A4", "Years from 2026")
    put(ws, "B3", "Unit", bold=True)
    put(ws, "A49", "US 2026E sales: Q1-Q3 reported (506 + 493 + 502) plus Q4 estimate", bold=True)
    put(ws, "C49", 2016, font=BLUE, fmt=USDM, fill=YELLOW)
    put(ws, "A50", "Rest-of-world 2026E sales: Q1-Q3 reported (136 + 158 + 172) plus Q4 estimate", bold=True)
    put(ws, "C50", 641, font=BLUE, fmt=USDM, fill=YELLOW)
    put(ws, "A51", "Lag before mHSPC-treated patients leave the mCRPC pool: 2 years (row 12 takes row 41 two columns to the left)", font=SUB)

    def row(r, label, unit, f, fmt=NUM0, bold=False):
        put(ws, f"A{r}", label, bold=bold)
        put(ws, f"B{r}", unit)
        for y, c in YC.items():
            v = f(y, c)
            if v is not None:
                put(ws, f"{c}{r}", v, fmt=fmt, bold=bold)

    def prevc(c, k=1):
        return get_column_letter(ord(c) - 64 - k)

    section(ws, 5, "United States: demand", 12)
    row(6, "New mCRPC patients", "patients", lambda y, c: f"={A['us_mcrpc_incidence_2026']}*(1+{A['patient_growth']})^{c}$4")
    row(7, "New mHSPC patients", "patients", lambda y, c: f"={A['us_mhspc_incidence_2026']}*(1+{A['patient_growth']})^{c}$4")
    row(8, "Eligible mHSPC (PSMA-positive and suitable)", "patients", lambda y, c: f"={c}7*{A['psma_positive']}*{A['mhspc_fit']}")
    row(9, "mHSPC uptake (approved Jul 2026)", "%", lambda y, c: "=0" if y == 2026 else f"={A['mhspc_uptake_peak']}*MIN(1,{c}$4/{A['mhspc_years_to_peak']})", PCT1)
    row(10, "mHSPC patients seeking treatment", "patients", lambda y, c: f"={c}8*{c}9")
    row(11, "Eligible mCRPC before removing mHSPC-treated patients", "patients", lambda y, c: f"={c}6*{A['psma_positive']}*{A['mcrpc_fit']}")
    row(12, "Less: mHSPC patients actually treated two years earlier (row 41)", "patients", lambda y, c: "=0" if y < 2028 else f"={prevc(c, 2)}41")
    row(13, "Eligible mCRPC (no double counting)", "patients", lambda y, c: f"={c}11-{c}12")
    row(14, "US net price per dose", "USD", lambda y, c: f"={A['us_net_price_2026']}*(1+{A['us_price_change']})^{c}$4*IF({y}>=2033,1+{A['ira_price_cut_2033']},1)", USDM)
    row(15, "mCRPC uptake (2026 calibrated to reported sales)", "%", lambda y, c: f"=$C$49*1000000/C14/{A['doses_mcrpc']}/C13" if y == 2026 else f"=$C$15+({A['mcrpc_uptake_peak']}-$C$15)*MIN(1,{c}$4/3)", PCT1)
    row(16, "mCRPC patients seeking treatment", "patients", lambda y, c: f"={c}13*{c}15")
    row(17, "Demand lost to competing PSMA RLTs", "%", lambda y, c: f"={A['competition_share_loss']}*MIN(1,MAX(0,({c}$4-1)/3))", PCT1)
    row(18, "US dose demand", "doses", lambda y, c: f"=({c}16*{A['doses_mcrpc']}+{c}10*{A['doses_mhspc']})*(1-{c}17)", NUM0, True)
    row(19, "US treatment capacity (sites, staff, referrals)", "doses", lambda y, c: f"={A['us_treatment_capacity_2026']}*(1+{A['us_treatment_capacity_growth']})^{c}$4")
    row(20, "US doses before the manufacturing limit", "doses", lambda y, c: f"=MIN({c}18,{c}19)", NUM0, True)
    section(ws, 22, "Rest of world: demand", 12)
    row(23, "Eligible patients (multiple of US eligible)", "patients", lambda y, c: f"=({c}11+{c}8)*{A['row_eligible_multiple']}")
    row(24, "Rest-of-world net price per dose", "USD", lambda y, c: f"={A['row_net_price_2026']}*(1+{A['row_price_change']})^{c}$4", USDM)
    row(25, "Share with reimbursed access (2026 calibrated)", "%", lambda y, c: f"=$C$50*1000000/C24/{A['row_doses']}/{A['row_uptake']}/C23" if y == 2026 else f"=$C$25+({A['row_access_peak']}-$C$25)*MIN(1,{c}$4/{A['row_access_years']})", PCT1)
    row(26, "Patients treated", "patients", lambda y, c: f"={c}23*{c}25*{A['row_uptake']}")
    row(27, "Rest-of-world dose demand", "doses", lambda y, c: f"={c}26*{A['row_doses']}*(1-{c}17)", NUM0, True)
    section(ws, 29, "Global RLT manufacturing (whole network, all RLTs)", 12)
    row(30, "Installed RLT capacity incl. new US sites", "doses", lambda y, c: f"={A['rlt_network_capacity']}+IF({y}>={A['texas_online_year']},{A['mfg_new_site_doses']},0)+IF({y}>={A['florida_online_year']},{A['mfg_new_site_doses']},0)")
    row(31, "Capacity available for Pluvicto (utilisation x allocation)", "doses", lambda y, c: f"={c}30*{A['mfg_utilisation']}*{A['pluvicto_allocation']}")
    row(32, "Global Pluvicto dose demand (US after treatment limit + rest of world)", "doses", lambda y, c: f"={c}20+{c}27")
    row(33, "Share of demand the network can supply", "%", lambda y, c: f"=MIN(1,{c}31/{c}32)", PCT1)
    section(ws, 35, "Delivered doses and revenue", 12)
    row(36, "US doses delivered", "doses", lambda y, c: f"={c}20*{c}33", NUM0, True)
    row(37, "Rest-of-world doses delivered", "doses", lambda y, c: f"={c}27*{c}33", NUM0, True)
    row(38, "US unfulfilled dose demand", "doses", lambda y, c: f"=MAX(0,{c}18-{c}36)")
    row(39, "Binding constraint (US)", "", lambda y, c: f'=IF({c}36>={c}18-0.001,"Demand",IF({c}33<1,"Manufacturing","Treatment capacity"))', "@")
    row(40, "Share of US demand delivered", "%", lambda y, c: f"={c}36/{c}18", PCT1)
    row(41, "mHSPC patients actually treated with a PSMA RLT", "patients", lambda y, c: f"={c}10*({c}17+(1-{c}17)*{c}40)")
    row(42, "Exclusivity factor (US loss of exclusivity 2034)", "x", lambda y, c: f"=(1-{A['us_loe_erosion']})^MAX(0,{y}-2034)", NUM2)
    row(43, "US revenue", "USD m", lambda y, c: f"={c}36*{c}14*{c}42/1000000", NUM0, True)
    row(44, "US revenue if capacity were unlimited", "USD m", lambda y, c: f"={c}18*{c}14*{c}42/1000000")
    row(45, "Rest-of-world revenue", "USD m", lambda y, c: f"={c}37*{c}24/1000000", NUM0, True)
    row(46, "Pluvicto revenue", "USD m", lambda y, c: f"={c}43+{c}45", NUM0, True)
    row(47, "Doses delivered worldwide", "doses", lambda y, c: f"={c}36+{c}37")
    for y, c in YC.items():
        ws[f"{c}46"].border = TOP_BORDER
    put(ws, "A53", "What USD 5 bn would require in 2031 (70% US): US doses", bold=True)
    put(ws, "C53", "=5000*1000000*0.7/H14", fmt=NUM0)
    put(ws, "D53", "rest-of-world doses")
    put(ws, "E53", "=5000*1000000*0.3/H24", fmt=NUM0)
    put(ws, "F53", "vs base US treatment capacity")
    put(ws, "H53", "=H19", fmt=NUM0, font=BLACK)
    widths(ws, {"A": 62, "B": 9, **{c: 11 for c in YC.values()}})
    ws.freeze_panes = "C5"
    return {"total": 46, "us_rev": 43, "row_rev": 45, "sheet": "Pluvicto Forecast"}


# Pipeline
def _pipeline(wb, A: dict) -> dict:
    ws = wb.create_sheet("Pipeline")
    put(ws, "A1", "Risk-Adjusted Pipeline: Named Late-Stage Assets (USD m)", font=TITLE)
    put(ws, "A2", "Sales = peak x probability of approval x MIN(1, MAX(0, (year - launch + 0.5) / years to peak)) x scenario multiplier. "
                  "Peaks from management guidance (multi-billion read as USD 2 bn); probabilities from BIO 2011-2020 by disease area and phase.", font=SUB)
    p = pd.read_csv(DATA / "pipeline_assets.csv")
    PCOL = {y: get_column_letter(10 + i) for i, y in enumerate(YEARS)}     # 2026 in J ... 2035 in S
    header_row(ws, 4, ["Asset", "Indication", "Status, November 2026", "First submission", "Launch year", "Peak sales (USD m)",
                       "Probability of approval", "Years to peak", "BIO category and stage"] + [f"{y}E" for y in YEARS] + ["Peak basis and source"])
    put(ws, "I3", "Scenario multiplier", bold=True)
    put(ws, "J3", f"={A['pipeline_multiplier']}", font=GREEN, fmt=NUM2)
    r0 = 5
    for i, r in enumerate(p.itertuples(index=False)):
        rr = r0 + i
        put(ws, f"A{rr}", r.asset, bold=True)
        put(ws, f"B{rr}", r.indication)
        put(ws, f"C{rr}", r.status_nov_2026)
        put(ws, f"D{rr}", int(r.first_submission), font=BLUE)
        put(ws, f"E{rr}", int(r.launch_year), font=BLUE, fill=YELLOW)
        put(ws, f"F{rr}", float(r.peak_usd_m), font=BLUE, fmt=USDM)
        put(ws, f"G{rr}", float(r.probability_of_approval), font=BLUE, fmt=PCT1)
        put(ws, f"H{rr}", int(r.years_to_peak), font=BLUE)
        put(ws, f"I{rr}", f"{r.bio_category}, {r.bio_stage}")
        for y, c in PCOL.items():
            put(ws, f"{c}{rr}", f"=$F{rr}*$G{rr}*MIN(1,MAX(0,({y}-$E{rr}+0.5)/$H{rr}))*$J$3", fmt=USDM)
        put(ws, f"T{rr}", f"{r.peak_basis}. {r.source}", font=SUB)
    last = r0 + len(p) - 1
    tot = last + 1
    put(ws, f"A{tot}", "Risk-adjusted pipeline", bold=True)
    for c in PCOL.values():
        put(ws, f"{c}{tot}", f"=SUM({c}{r0}:{c}{last})", fmt=USDM, bold=True)
        ws[f"{c}{tot}"].border = TOP_BORDER
    put(ws, f"A{tot + 2}", "Not included: assets without peak sales guidance (for example zigakibart and YTB323), Phase I projects and future deals. "
                          "Their revenue enters the valuation only through terminal growth.", font=SUB)
    widths(ws, {"A": 18, "B": 34, "C": 40, "D": 10, "E": 10, "F": 12, "G": 12, "H": 9, "I": 26,
                **{c: 10 for c in PCOL.values()}, "T": 90})
    ws.freeze_panes = "B5"
    return {"total_row": tot, "pcol": PCOL}


# Product revenue
def _product_revenue(wb, A: dict, plu: dict, pipe: dict) -> dict:
    ws = wb.create_sheet("Product Revenue")
    put(ws, "A1", "Product Revenue: History and Brand-Level Forecast (USD m)", font=TITLE)
    put(ws, "A2", "Each brand is split into US and ex-US so each part loses exclusivity in its own year (20-F 2025 patent table). Growth before exclusivity loss is scaled by the scenario growth multiplier; erosion after it by the erosion severity.", font=SUB)
    # Erosion table
    put(ws, "A4", "Erosion after exclusivity loss (annual change by year since loss)", bold=True)
    header_row(ws, 5, ["Type", "Year 1", "Year 2", "Year 3", "Year 4+"])
    ero = {"small_molecule": [-0.55, -0.45, -0.30, -0.20], "biologic": [-0.30, -0.30, -0.25, -0.15],
           "radiopharma": [-0.25, -0.25, -0.20, -0.10], "none": [0, 0, 0, 0]}
    for i, (k, vals) in enumerate(ero.items(), start=6):
        put(ws, f"A{i}", k)
        for j, v in enumerate(vals):
            put(ws, f"{get_column_letter(2 + j)}{i}", v, font=BLUE, fmt=PCT1)
    ERO = "$B$6:$E$9"
    TYPES = "$A$6:$A$9"
    # Main table columns: A brand, B item, C FY2023, D FY2024, E FY2025, F 9M2026A, G Q4 2026E, H..Q 2026E..2035E
    YCOL = {y: get_column_letter(8 + i) for i, y in enumerate(YEARS)}
    hdr = ["Brand", "Line", "FY2023", "FY2024", "FY2025", "9M 2026", "Q4 2026E"] + [f"{y}E" for y in YEARS]
    header_row(ws, 11, hdr)
    for c in ["C", "D", "E", "F", "G"]:
        ws.column_dimensions[c].width = 10
    b = pd.read_csv(DATA / "brand_assumptions.csv")
    r = 12
    total_rows = []
    brand_rows = {}
    for br in b.itertuples(index=False):
        if br.brand == "Pluvicto":
            put(ws, f"A{r}", "Pluvicto", bold=True)
            put(ws, f"B{r}", "Total (from Pluvicto Forecast)")
            for col, v in zip("CDEFG", [br.fy2023a, br.fy2024a, br.fy2025a, br.nine_m_2026a, br.q4_2026e]):
                put(ws, f"{col}{r}", float(v), font=BLUE, fmt=USDM)
            for y, c in YCOL.items():
                put(ws, f"{c}{r}", f"='Pluvicto Forecast'!{YC[y]}{plu['total']}", font=GREEN, fmt=USDM, bold=True)
            total_rows.append(r)
            r += 2
            continue
        g_row, us_row, ex_row, t_row = r, r + 1, r + 2, r + 3
        put(ws, f"A{g_row}", br.brand, bold=True)
        put(ws, f"B{g_row}", "Growth before exclusivity loss")
        put(ws, f"C{g_row}", "US share"); put(ws, f"D{g_row}", float(br.us_share), font=BLUE, fmt=PCT1)
        put(ws, f"E{g_row}", "US LoE"); put(ws, f"F{g_row}", int(br.us_loe), font=BLUE)
        put(ws, f"G{g_row}", f"ex-US {int(br.exus_loe)}" if br.exus_loe < 2099 else "ex-US none")
        for y in YEARS[1:]:
            put(ws, f"{YCOL[y]}{g_row}", float(getattr(br, f"g{y}")), font=BLUE, fmt=PCT1)
        put(ws, f"R{g_row}", br.erosion_type, font=BLUE)
        put(ws, f"S{g_row}", int(br.exus_loe), font=BLUE)
        put(ws, f"T{g_row}", br.notes, font=SUB)
        for part_row, share, loe_cell in ((us_row, f"$D${g_row}", f"$F${g_row}"), (ex_row, f"(1-$D${g_row})", f"$S${g_row}")):
            put(ws, f"B{part_row}", "US" if part_row == us_row else "Ex-US")
            put(ws, f"H{part_row}", f"=$H${t_row}*{share}", fmt=USDM)
            for y in YEARS[1:]:
                c, p = YCOL[y], YCOL[y - 1]
                g = f"{c}${g_row}"
                pre = f"{p}{part_row}*(1+IF({g}>0,{g}*{A['growth_multiplier']},{g}))"
                post = (f"{p}{part_row}*(1+MAX(-0.95,INDEX({ERO},MATCH($R${g_row},{TYPES},0),MIN({y}-{loe_cell},4))*{A['erosion_severity']}))")
                put(ws, f"{c}{part_row}", f"=IF({y}<={loe_cell},{pre},{post})", fmt=USDM)
        put(ws, f"B{t_row}", "Total")
        for col, v in zip("CDEFG", [br.fy2023a, br.fy2024a, br.fy2025a, br.nine_m_2026a, br.q4_2026e]):
            if pd.notna(v):
                put(ws, f"{col}{t_row}", float(v), font=BLUE, fmt=USDM)
        put(ws, f"H{t_row}", f"=F{t_row}+G{t_row}", fmt=USDM, bold=True)
        for y in YEARS[1:]:
            put(ws, f"{YCOL[y]}{t_row}", f"={YCOL[y]}{us_row}+{YCOL[y]}{ex_row}", fmt=USDM, bold=True)
        total_rows.append(t_row)
        brand_rows[br.brand] = t_row
        r += 5
    # Remaining portfolio and pipeline
    rem = r
    put(ws, f"A{rem}", "Remaining portfolio", bold=True)
    put(ws, f"B{rem}", "All other products and contract manufacturing")
    put(ws, f"E{rem}", 15402, font=BLUE, fmt=USDM)
    put(ws, f"F{rem}", 11172, font=BLUE, fmt=USDM)
    put(ws, f"G{rem}", 3600, font=BLUE, fmt=USDM)
    put(ws, f"H{rem}", f"=F{rem}+G{rem}", fmt=USDM, bold=True)
    for y in YEARS[1:]:
        put(ws, f"{YCOL[y]}{rem}", f"={YCOL[y - 1]}{rem}*(1+{A['remaining_portfolio_growth']})", fmt=USDM, bold=True)
    total_rows.append(rem)
    pip = rem + 2
    put(ws, f"A{pip}", "Risk-adjusted pipeline", bold=True)
    put(ws, f"B{pip}", "Named late-stage assets (Pipeline sheet)")
    for y in YEARS:
        put(ws, f"{YCOL[y]}{pip}", f"=Pipeline!{pipe['pcol'][y]}{pipe['total_row']}", font=GREEN, fmt=USDM, bold=True)
    total_rows.append(pip)
    tot = pip + 2
    put(ws, f"A{tot}", "Total net sales", bold=True)
    for col in ["C", "D", "E"]:
        put(ws, f"{col}{tot}", {"C": 45440, "D": 50317, "E": 54532}[col], font=BLUE, fmt=USDM, bold=True)
    put(ws, f"F{tot}", 42043, font=BLUE, fmt=USDM, bold=True)
    put(ws, f"G{tot}", "=" + "+".join(f"G{x}" for x in total_rows if x != pip), fmt=USDM, bold=True)
    for y in YEARS:
        c = YCOL[y]
        put(ws, f"{c}{tot}", "=" + "+".join(f"{c}{x}" for x in total_rows), fmt=USDM, bold=True)
        ws[f"{c}{tot}"].border = TOP_BORDER
    put(ws, f"A{tot + 1}", "Growth", font=SUB)
    put(ws, f"H{tot + 1}", f"=H{tot}/E{tot}-1", fmt=PCT1)
    for y in YEARS[1:]:
        put(ws, f"{YCOL[y]}{tot + 1}", f"={YCOL[y]}{tot}/{YCOL[y - 1]}{tot}-1", fmt=PCT1)
    put(ws, f"A{tot + 2}", "Sales CAGR 2026E to 2031E (management guides +5% in constant currencies)", font=SUB)
    put(ws, f"H{tot + 2}", f"=(M{tot}/H{tot})^(1/5)-1", fmt=PCT1)
    widths(ws, {"A": 26, "B": 30, **{c: 10 for c in YCOL.values()}, "R": 14, "S": 8, "T": 90})
    ws.freeze_panes = "C12"
    return {"total_row": tot, "ycol": YCOL, "pipeline_row": pip, "brand_rows": brand_rows}


# Financial forecast
def _financial_forecast(wb, A: dict, prod: dict) -> dict:
    ws = wb.create_sheet("Financial Forecast")
    put(ws, "A1", "Financial Forecast and Free Cash Flow to the Firm (USD m)", font=TITLE)
    put(ws, "A2", "Core operating income less amortisation and cash non-core charges gives the IFRS-style EBIT used in the DCF. Core and IFRS measures are not mixed.", font=SUB)
    put(ws, "A3", "Year", bold=True)
    for y, c in YC.items():
        put(ws, f"{c}3", f"{y}E", bold=True, align=Alignment(horizontal="right"))
    paths = pd.read_csv(DATA / "core_margin_path.csv").set_index("year")
    P = prod["ycol"]
    T = prod["total_row"]
    lines = [
        (4, "Net sales", lambda y, c: f"='Product Revenue'!{P[y]}{T}", USDM, GREEN),
        (5, "Sales growth", lambda y, c: f"={c}4/{'54532' if y == 2026 else get_column_letter(ord(c) - 65)+'4'}-1", PCT1, BLACK),
        (6, "Core operating margin, base path", lambda y, c: float(paths.loc[y, "core_margin_base"]), PCT1, BLUE),
        (7, "Core operating margin applied", lambda y, c: f"={c}6" if y == 2026 else f"={c}6+{A['core_margin_offset']}/100", PCT1, GREEN),
        (8, "Core operating income", lambda y, c: f"={c}4*{c}7", USDM, BLACK),
        (9, "Less amortisation of intangible assets", lambda y, c: f"=-{c}4*{A['amortization_pct']}", USDM, GREEN),
        (10, "Less cash non-core charges", lambda y, c: f"=-{c}4*{A['other_noncore_pct']}", USDM, GREEN),
        (11, "EBIT", lambda y, c: f"={c}8+{c}9+{c}10", USDM, BLACK),
        (12, "Tax rate", lambda y, c: f"={A['tax_rate']}", PCT1, GREEN),
        (13, "Less taxes on EBIT", lambda y, c: f"=-{c}11*{c}12", USDM, BLACK),
        (14, "NOPAT", lambda y, c: f"={c}11+{c}13", USDM, BLACK),
        (15, "Add depreciation", lambda y, c: f"={c}4*{A['depreciation_pct']}", USDM, GREEN),
        (16, "Add amortisation", lambda y, c: f"=-{c}9", USDM, BLACK),
        (17, "Less capital expenditure incl. new leases", lambda y, c: f"=-{c}4*{A['capex_pct']}", USDM, GREEN),
        (18, "Less licensing and bolt-on acquisitions", lambda y, c: f"=-{c}4*{A['bd_reinvestment']}", USDM, GREEN),
        (19, "Less increase in operating working capital", lambda y, c: f"=-({c}4-{'54532' if y == 2026 else get_column_letter(ord(c) - 65)+'4'})*{A['nwc_pct']}", USDM, GREEN),
        (20, "Free cash flow to the firm", lambda y, c: f"={c}14+{c}15+{c}16+{c}17+{c}18+{c}19", USDM, BLACK),
        (21, "FCFF margin", lambda y, c: f"={c}20/{c}4", PCT1, BLACK),
    ]
    for r, lab, f, fmt, font in lines:
        put(ws, f"A{r}", lab, bold=r in (4, 8, 11, 14, 20))
        for y, c in YC.items():
            put(ws, f"{c}{r}", f(y, c), fmt=fmt, font=font, bold=r in (8, 11, 14, 20))
    for c in YC.values():
        ws[f"{c}20"].border = TOP_BORDER
    put(ws, "A23", "FY2025 sales base for 2026E growth and working capital: USD 54,532 m (20-F 2025).", font=SUB)
    put(ws, "A24", "Reconciliation, 2025A: company FCF 17,596 + after-tax net interest 557 - intangibles 2,188 - asset acquisitions 2,769 - business acquisitions 147 - equity compensation 1,096 = unlevered FCF after deals of about 11,950.", font=SUB)
    widths(ws, {"A": 46, **{c: 11 for c in YC.values()}})
    ws.freeze_panes = "B4"
    return {"fcff_row": 20, "sales_row": 4}


# DCF
def _dcf(wb, A: dict, fin: dict, M: dict) -> dict:
    ws = wb.create_sheet("DCF")
    put(ws, "A1", "Discounted Cash Flow Valuation", font=TITLE)
    put(ws, "A2", "Cash flows are discounted to the balance sheet date (30 Sep 2026) so they match the debt, cash and share count in the bridge. "
                  "Equity value is then carried forward to the share price date (27 Nov 2026) at the cost of equity.", font=SUB)
    put(ws, "A4", "Active scenario"); put(ws, "B4", f"={A['scenario_name']}", font=GREEN, bold=True)
    put(ws, "A5", "WACC"); put(ws, "B5", f"={A['wacc']}", font=GREEN, fmt=PCT)
    put(ws, "A6", "Terminal growth"); put(ws, "B6", f"={A['terminal_growth']}", font=GREEN, fmt=PCT)
    put(ws, "A7", "Cost of equity (roll-forward)"); put(ws, "B7", f"={A['cost_of_equity']}", font=GREEN, fmt=PCT)
    put(ws, "A8", "Balance sheet date / share price date"); put(ws, "B8", "30 Sep 2026 / 27 Nov 2026", font=BLUE)
    put(ws, "A9", "Days from 30 Sep 2026 to 31 Dec 2026"); put(ws, "B9", 92, font=BLUE)
    put(ws, "A10", "Days from 30 Sep 2026 to 27 Nov 2026"); put(ws, "B10", 58, font=BLUE)
    header_row(ws, 12, ["Period", "FCFF", "Discount period (years from 30 Sep 2026)", "Discount factor", "Present value"])
    put(ws, "A13", "Q4 2026E (25% of 2026E)")
    put(ws, "B13", f"=0.25*'Financial Forecast'!C{fin['fcff_row']}", font=GREEN, fmt=USDM)
    put(ws, "C13", "=$B$9/365/2", fmt=NUM3)
    put(ws, "D13", "=1/(1+$B$5)^C13", fmt="0.0000")
    put(ws, "E13", "=B13*D13", fmt=USDM)
    for i, y in enumerate(YEARS[1:], start=14):
        put(ws, f"A{i}", f"{y}E")
        put(ws, f"B{i}", f"='Financial Forecast'!{YC[y]}{fin['fcff_row']}", font=GREEN, fmt=USDM)
        put(ws, f"C{i}", f"=$B$9/365+{y - 2027}+0.5", fmt=NUM3)
        put(ws, f"D{i}", f"=1/(1+$B$5)^C{i}", fmt="0.0000")
        put(ws, f"E{i}", f"=B{i}*D{i}", fmt=USDM)
    first, last = 13, 13 + len(YEARS[1:])      # rows 13 (Q4 2026) to 22 (2035)
    s = last + 2
    L = YC[2035]
    FF = "'Financial Forecast'!"
    rows = [
        ("Sum of PV, Q4 2026E to 2035E", f"=SUM(E{first}:E{last})", USDM, BLACK),
        ("2035E NOPAT", f"={FF}{L}14", USDM, GREEN),
        ("Return on new capital after 2035", f"={A['return_on_new_capital']}", PCT1, GREEN),
        ("Terminal cash flow, 2036E: NOPAT x (1 + g) x (1 - g / return on new capital)", f"=B{s + 1}*(1+$B$6)*(1-$B$6/B{s + 2})", USDM, BLACK),
        ("Terminal value at end-2035", f"=B{s + 3}/($B$5-$B$6)", USDM, BLACK),
        ("Discount period for terminal value", "=$B$9/365+9", NUM3, BLACK),
        ("PV of terminal value", f"=B{s + 4}/(1+$B$5)^B{s + 5}", USDM, BLACK),
        ("Enterprise value at 30 Sep 2026", f"=B{s}+B{s + 6}", USDM, BLACK),
        ("Less financial debt (book)", f"=-({M['financial_debt_noncurrent']}+{M['financial_debt_current']})", USDM, GREEN),
        ("Add back: bonds below carrying value (fair value adjustment)", f"=-({M['bonds_fair_value']}-{M['bonds_carrying_amount']})", USDM, GREEN),
        ("Add cash and marketable securities", f"={M['cash_and_equivalents']}+{M['marketable_securities']}", USDM, GREEN),
        ("Less lease liabilities", f"=-({M['lease_liabilities_noncurrent']}+{M['lease_liabilities_current']})", USDM, GREEN),
        ("Less non-controlling interests", -336, USDM, BLUE),
        ("Add financial investments (equity and fund investments)", 1600, USDM, BLUE),
        ("Equity value at 30 Sep 2026", f"=SUM(B{s + 7}:B{s + 13})", USDM, BLACK),
        ("Roll-forward factor to 27 Nov 2026 at the cost of equity", "=(1+$B$7)^($B$10/365)", "0.0000", BLACK),
        ("Equity value at 27 Nov 2026", f"=B{s + 14}*B{s + 15}", USDM, BLACK),
        ("Shares outstanding, 30 Sep 2026 (m)", f"={M['shares_outstanding']}", "#,##0.0", GREEN),
        ("Value per share (USD)", f"=B{s + 16}/B{s + 17}", USD2, BLACK),
        ("NVS share price, 27 Nov 2026 (USD)", f"={M['share_price_nvs']}", USD2, GREEN),
        ("Upside / downside", f"=B{s + 18}/B{s + 19}-1", PCT1, BLACK),
        ("Rating (BUY above +10%, SELL below -10%)", f'=IF(B{s + 20}>0.1,"BUY",IF(B{s + 20}<-0.1,"SELL","HOLD"))', "@", BLACK),
        ("Terminal value share of enterprise value", f"=B{s + 6}/B{s + 7}", PCT1, BLACK),
        ("Terminal value / 2035E EBITDA", f"=B{s + 4}/({FF}{L}11+{FF}{L}15+{FF}{L}16)", '0.0"x"', BLACK),
        ("Net reinvestment needed for terminal growth (share of NOPAT)", f"=$B$6/B{s + 2}", PCT1, BLACK),
    ]
    key = ("Enterprise value at 30 Sep 2026", "Equity value at 27 Nov 2026", "Value per share (USD)", "Rating (BUY above +10%, SELL below -10%)")
    out = {}
    for i, (lab, f, fmt, font) in enumerate(rows):
        r = s + i
        put(ws, f"A{r}", lab, bold=lab in key)
        put(ws, f"B{r}", f, fmt=fmt, font=font, bold=lab in key, fill=YELLOW if lab.startswith("Value per share") else None)
        out[lab] = f"B{r}"
    put(ws, f"C{s + 12}", "Q3 2026 report p.21", font=SUB)
    put(ws, f"C{s + 13}", "Q3 2026 report p.32: USD 1.6 bn of non-current debt and equity securities and fund investments", font=SUB)
    put(ws, f"C{s + 23}", "Damodaran US pharma EV/EBITDA 15.25x (January 2026)", font=SUB)
    widths(ws, {"A": 66, "B": 16, "C": 24, "D": 16, "E": 16})
    out.update({"first": first, "last": last, "start": s, "wacc": "B5", "g": "B6",
                "bridge": (s + 8, s + 13), "roll": f"B{s + 15}", "shares": f"B{s + 17}", "vps": f"B{s + 18}",
                "price": f"B{s + 19}", "upside": f"B{s + 20}", "rating": f"B{s + 21}", "tv_period": f"B{s + 5}",
                "nopat": f"B{s + 1}", "ronic": f"B{s + 2}"})
    return out


def _sensitivity(wb, dcf: dict, fin: dict):
    ws = wb.create_sheet("Sensitivity")
    put(ws, "A1", "Value per Share Sensitivity: WACC and Terminal Growth (USD)", font=TITLE)
    put(ws, "A2", "Uses the active scenario's cash flows from the DCF sheet. WACC rows span the low to high cases from the WACC sheet.", font=SUB)
    f, l = dcf["first"], dcf["last"]
    b0, b1 = dcf["bridge"]
    put(ws, "A4", "WACC / terminal growth", bold=True)
    gs = [0.01, 0.015, 0.02, 0.025, 0.03]
    ws_ = ["='WACC'!$B$58", 0.0731, "='WACC'!$C$58", 0.0795, "='WACC'!$D$58"]
    for j, g in enumerate(gs):
        put(ws, f"{get_column_letter(2 + j)}4", g, font=BLUE, fmt=PCT1, bold=True)
    nop, ron, tp = (dcf[k].replace("B", "$B$") for k in ("nopat", "ronic", "tv_period"))
    roll, sh = dcf["roll"].replace("B", "$B$"), dcf["shares"].replace("B", "$B$")
    for i, w in enumerate(ws_):
        r = 5 + i
        put(ws, f"A{r}", w, font=GREEN if isinstance(w, str) else BLUE, fmt=PCT, bold=True)
        for j in range(len(gs)):
            c = get_column_letter(2 + j)
            ev = (f"(SUMPRODUCT(DCF!$B${f}:$B${l},1/(1+$A{r})^DCF!$C${f}:$C${l})"
                  f"+DCF!{nop}*(1+{c}$4)*(1-{c}$4/DCF!{ron})/($A{r}-{c}$4)/(1+$A{r})^DCF!{tp})")
            put(ws, f"{c}{r}", f"=({ev}+SUM(DCF!$B${b0}:$B${b1}))*DCF!{roll}/DCF!{sh}", fmt=USD2)
    put(ws, "A11", "Share price for comparison"); put(ws, "B11", f"=DCF!{dcf['price']}", font=GREEN, fmt=USD2)
    widths(ws, {"A": 26, **{get_column_letter(2 + j): 12 for j in range(5)}})


def _reverse_dcf(wb, dcf: dict, fin: dict):
    ws = wb.create_sheet("Reverse DCF")
    put(ws, "A1", "Reverse DCF: What the Share Price Implies", font=TITLE)
    put(ws, "A2", "Holds the active scenario's cash flows to 2035E and solves for the terminal growth that equates value per share to the market price.", font=SUB)
    s = dcf["start"]
    b0, b1 = dcf["bridge"]
    rows = [
        ("Market capitalisation at 27 Nov 2026 (price x shares)", f"=DCF!{dcf['price']}*DCF!{dcf['shares']}", USDM),
        ("Equivalent equity value at 30 Sep 2026 (discounted at the cost of equity)", f"=B4/DCF!{dcf['roll']}", USDM),
        ("Less equity bridge items (net debt, leases, NCI, investments)", f"=-SUM(DCF!B{b0}:B{b1})", USDM),
        ("Enterprise value implied by the share price", "=B5+B6", USDM),
        ("Less PV of Q4 2026E to 2035E cash flows", f"=-DCF!B{s}", USDM),
        ("PV of terminal value the market requires", "=B7+B8", USDM),
        ("Terminal value required at end-2035", f"=B9*(1+DCF!B5)^DCF!{dcf['tv_period']}", USDM),
        ("Terminal growth implied by the share price (smaller root of the quadratic)",
         f"=((B10+DCF!{dcf['nopat']}-DCF!{dcf['nopat']}/DCF!{dcf['ronic']})-SQRT((B10+DCF!{dcf['nopat']}-DCF!{dcf['nopat']}/DCF!{dcf['ronic']})^2"
         f"-4*DCF!{dcf['nopat']}/DCF!{dcf['ronic']}*(B10*DCF!B5-DCF!{dcf['nopat']})))/(2*DCF!{dcf['nopat']}/DCF!{dcf['ronic']})", PCT),
        ("Terminal growth in the active scenario", "=DCF!B6", PCT),
    ]
    for i, (lab, fml, fmt) in enumerate(rows, start=4):
        put(ws, f"A{i}", lab, bold=i == 11)
        put(ws, f"B{i}", fml, fmt=fmt, bold=i == 11, fill=YELLOW if i == 11 else None)
    rev = pd.read_csv(PROC / "reverse_dcf.csv")
    put(ws, "A15", "Other single-lever reverse DCFs for the base case (solved in src/build_outputs.py by bisection; Excel Goal Seek gives the same answer)", bold=True)
    header_row(ws, 16, ["Question", "Answer", "Context"])
    for i, r in enumerate(rev.itertuples(index=False), start=17):
        put(ws, f"A{i}", r.item)
        low = r.item.lower()
        fmt = PCT if ("growth" in low or "wacc" in low) else (USD2 if "usd" in low else NUM2)
        put(ws, f"B{i}", float(r.value), font=BLUE, fmt=fmt)
        put(ws, f"C{i}", r.note)
    put(ws, f"A{18 + len(rev)}", "To reproduce in Excel: Data > What-If Analysis > Goal Seek. Set DCF value per share to the share price by changing one assumption in the Assumptions sheet.", font=SUB)
    widths(ws, {"A": 72, "B": 14, "C": 60})


def _scenario_summary(wb):
    ws = wb.create_sheet("Scenario Summary")
    put(ws, "A1", "Scenario Summary", font=TITLE)
    put(ws, "A2", "Values from src/build_outputs.py. Set Assumptions!B3 to 1, 2 or 3 to reproduce the first three rows in the live model (checked in Model Checks). "
                  "Pluvicto-only rows run Pluvicto on bear or bull inputs with the rest of Novartis on base inputs.", font=SUB)
    sc = pd.read_csv(PROC / "valuation_scenarios.csv")
    cols = ["scenario", "value_per_share", "upside", "enterprise_value", "sales_2031", "sales_2035", "pluvicto_peak",
            "pluvicto_peak_year", "implied_terminal_growth", "probability"]
    header_row(ws, 4, ["Scenario", "Value per share (USD)", "Upside", "Enterprise value (USD m)", "Net sales 2031E", "Net sales 2035E",
                       "Pluvicto peak (USD m)", "Peak year", "Implied terminal growth", "Weight (subjective)"])
    fmts = [None, USD2, PCT1, USDM, USDM, USDM, USDM, "0", PCT, PCT1]
    for i, r in enumerate(sc[cols].itertuples(index=False), start=5):
        for j, (v, fmt) in enumerate(zip(r, fmts)):
            c = get_column_letter(1 + j)
            if isinstance(v, float) and pd.isna(v):
                continue
            put(ws, f"{c}{i}", v if isinstance(v, str) else float(v), font=BLUE if j else BLACK, fmt=fmt)
    put(ws, "A11", "Weighted value per share (25/50/25, subjective weights)", bold=True)
    put(ws, "B11", "=SUMPRODUCT(B5:B7,J5:J7)", fmt=USD2, bold=True)
    put(ws, "A12", "Pluvicto bear-to-bull range with the rest of Novartis held at base (USD per share)", bold=True)
    put(ws, "B12", "=B9-B8", fmt=USD2, bold=True)
    widths(ws, {"A": 30, **{get_column_letter(c): 16 for c in range(2, 11)}})


def _consensus(wb, prod: dict):
    ws = wb.create_sheet("Consensus")
    put(ws, "A1", "Model Against Consensus (USD bn)", font=TITLE)
    put(ws, "A2", "Consensus is Bloomberg's at 27 Oct 2026 as shown by Novartis (Meet Novartis Management 2026, slide 15). Model figures link to Product Revenue for the active scenario.", font=SUB)
    c = pd.read_csv(DATA / "consensus_sales.csv")
    P, T = prod["ycol"], prod["total_row"]
    rows = prod["brand_rows"]
    header_row(ws, 4, ["Year", "Line", "Consensus", "Model", "Difference", "Difference %"])
    r = 5
    for y in (2030, 2035):
        start = r
        for line in ["Kisqali", "Kesimpta", "Cosentyx", "Rest of portfolio"]:
            put(ws, f"A{r}", y)
            put(ws, f"B{r}", line)
            put(ws, f"C{r}", float(c[(c.year == y) & (c.line == line)].consensus_usd_bn.iloc[0]), font=BLUE, fmt=NUM1)
            if line == "Rest of portfolio":
                put(ws, f"D{r}", f"='Product Revenue'!{P[y]}{T}/1000-SUM(D{start}:D{r - 1})", fmt=NUM1)
            else:
                put(ws, f"D{r}", f"='Product Revenue'!{P[y]}{rows[line]}/1000", font=GREEN, fmt=NUM1)
            put(ws, f"E{r}", f"=D{r}-C{r}", fmt=NUM1)
            put(ws, f"F{r}", f"=D{r}/C{r}-1", fmt=PCT1)
            r += 1
        put(ws, f"A{r}", y); put(ws, f"B{r}", "Total net sales", bold=True)
        put(ws, f"C{r}", f"=SUM(C{start}:C{r - 1})", fmt=NUM1, bold=True)
        put(ws, f"D{r}", f"=SUM(D{start}:D{r - 1})", fmt=NUM1, bold=True)
        put(ws, f"E{r}", f"=D{r}-C{r}", fmt=NUM1, bold=True)
        put(ws, f"F{r}", f"=D{r}/C{r}-1", fmt=PCT1, bold=True)
        r += 2
    put(ws, f"A{r}", "The main difference is the rest of the portfolio in 2035: the model counts only named pipeline assets with peak sales guidance, "
                     "while consensus is likely to include unnamed assets and future deals.", font=SUB)
    widths(ws, {"A": 8, "B": 22, "C": 12, "D": 12, "E": 12, "F": 13})


def _revisions(wb):
    ws = wb.create_sheet("Revisions")
    put(ws, "A1", "Model Revisions, November 2026 Review (value per share, USD)", font=TITLE)
    put(ws, "A2", "Each correction applied in turn to the previous model. Values from src/build_outputs.py, which can rerun any earlier method through the legacy switches in src/model.py. "
                  "Full rationale in report/Model_Revisions.md.", font=SUB)
    b = pd.read_csv(PROC / "model_revisions_bridge.csv")
    header_row(ws, 4, ["Step", "Bear", "Base", "Bull", "Change: bear", "Change: base", "Change: bull"])
    for i, r in enumerate(b.itertuples(index=False), start=5):
        put(ws, f"A{i}", r.step)
        for col, v in zip("BCDEFG", [r.bear_value, r.base_value, r.bull_value, r.bear_change, r.base_change, r.bull_change]):
            if pd.notna(v):
                put(ws, f"{col}{i}", float(v), font=BLUE, fmt=USD2)
    widths(ws, {"A": 74, **{c: 13 for c in "BCDEFG"}})


def _clinical(wb):
    ws = wb.create_sheet("Clinical Evidence")
    put(ws, "A1", "Clinical Evidence: Phase III Pluvicto Trials", font=TITLE)
    put(ws, "A2", "A hazard ratio of 0.72 means the rate of progression or death was about 28% lower during follow-up, assuming proportional hazards. It is not a 28% gain in patients benefiting or in sales.", font=SUB)
    c = pd.read_csv(DATA / "clinical_evidence.csv")
    header_row(ws, 4, [x.replace("_", " ").capitalize() for x in c.columns])
    for i, r in enumerate(c.itertuples(index=False), start=5):
        for j, v in enumerate(r):
            cell = ws.cell(row=i, column=1 + j, value=v)
            cell.font = BLACK
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    widths(ws, {get_column_letter(j): 22 for j in range(1, 13)})
    ws.column_dimensions["L"].width = 34


def _catalysts(wb):
    ws = wb.create_sheet("Catalysts")
    put(ws, "A1", "Catalyst Tracker", font=TITLE)
    put(ws, "A2", "For each event, what would support or weaken the investment view.", font=SUB)
    c = pd.read_csv(DATA / "catalysts.csv")
    header_row(ws, 4, ["Catalyst", "Timing", "What to monitor", "Supports thesis if", "Invalidates thesis if"])
    for i, r in enumerate(c.itertuples(index=False), start=5):
        for j, v in enumerate(r):
            cell = ws.cell(row=i, column=1 + j, value=v)
            cell.font = BLACK
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    widths(ws, {"A": 30, "B": 26, "C": 44, "D": 44, "E": 44})


def _dashboard(wb, dcf: dict, plu: dict, A: dict):
    ws = wb.create_sheet("Dashboard")
    put(ws, "A1", "Novartis Equity Research: Investment Summary", font=TITLE)
    put(ws, "A2", "All figures link to the model. Share price date 27 November 2026; balance sheet 30 September 2026.", font=SUB)
    items = [
        ("Rating", f"=DCF!{dcf['rating']}", "@"),
        ("DCF value per share, active scenario (USD)", f"=DCF!{dcf['vps']}", USD2),
        ("Share price, 27 Nov 2026 (USD)", f"=DCF!{dcf['price']}", USD2),
        ("Implied return to DCF value", f"=DCF!{dcf['upside']}", PCT1),
        ("Bear-case value per share (USD)", "='Scenario Summary'!B5", USD2),
        ("Base-case value per share (USD)", "='Scenario Summary'!B6", USD2),
        ("Bull-case value per share (USD)", "='Scenario Summary'!B7", USD2),
        ("Pluvicto bear only / bull only (USD)", "=TEXT('Scenario Summary'!B8,\"0.0\")&\" / \"&TEXT('Scenario Summary'!B9,\"0.0\")", "@"),
        ("WACC", "='WACC'!C58", PCT),
        ("Terminal growth implied by the share price", "='Reverse DCF'!B11", PCT),
        ("Pluvicto revenue 2026E (USD m)", f"='Pluvicto Forecast'!C{plu['total']}", USDM),
        ("Pluvicto peak revenue, active scenario (USD m)", f"=MAX('Pluvicto Forecast'!C{plu['total']}:L{plu['total']})", USDM),
        ("Group sales CAGR 2026E-2031E", "=('Financial Forecast'!H4/'Financial Forecast'!C4)^(1/5)-1", PCT1),
        ("Active scenario", f"={A['scenario_name']}", "@"),
    ]
    for i, (lab, f, fmt) in enumerate(items, start=4):
        put(ws, f"A{i}", lab, bold=i in (4, 5))
        put(ws, f"B{i}", f, font=GREEN, fmt=fmt, bold=i in (4, 5))
    m = json.loads((PROC / "model_summary.json").read_text())
    put(ws, "A20", "Investment view (model conclusion under base-case assumptions; US dollars)", bold=True)
    decline = (m["three_brands_2030"] - m["three_brands_2035"]) / 1000
    lines = [
        f"1. Base-case DCF fair value of ${m['base_value_per_share']:.0f} against a ${m['share_price']:.2f} share price, an implied downside of {1 - m['base_value_per_share'] / m['share_price']:.0%}. The price is above the bull case (${m['bull_value']:.0f}).",
        f"2. Named pipeline assets add ${m['pipeline_2035_base'] / 1000:.1f}bn of risk-adjusted sales by 2035, short of the ${decline:.1f}bn fall in Kisqali, Cosentyx and Kesimpta sales from 2030.",
        f"3. Holding other assumptions constant, the price implies {m['implied_terminal_growth']:.1%} growth after 2035 or a {m['implied_wacc']:.1%} WACC. With 2035 sales at consensus the value is ${m['consensus_2035_value_per_share']:.0f}.",
        f"4. Pluvicto's bear and bull cases move group value by ${m['pluvicto_bull_only_value'] - m['pluvicto_bear_only_value']:.0f} per share. US treatment capacity binds only in 2027 in the base case.",
        "Independent research prepared for educational purposes; not personalised investment advice.",
    ]
    for i, t in enumerate(lines, start=21):
        put(ws, f"A{i}", t)
    widths(ws, {"A": 60, "B": 18})


def _extend_checks(wb, A: dict, plu: dict, prod: dict, dcf: dict, M: dict):
    ws = wb["Model Checks"]
    ws["B5"] = "=DCF!B6"
    ws["B5"].font = GREEN
    ws["A5"] = "Terminal growth used in the DCF"
    sc = pd.read_csv(PROC / "valuation_scenarios.csv").set_index("scenario")
    pipe = pd.read_csv(PROC / "pipeline_forecast_base.csv", index_col=0)
    put(ws, "D8", "Python value per share by scenario (src/build_outputs.py)", bold=True)
    for i, name in enumerate(["Bear", "Base", "Bull"], start=9):
        put(ws, f"D{i}", name)
        put(ws, f"E{i}", float(sc.loc[name, "value_per_share"]), font=BLUE, fmt=USD2)
    put(ws, "D12", "Python base pipeline 2035E (USD m)")
    put(ws, "E12", float(pipe["2035"].sum()), font=BLUE, fmt=USDM)
    T = prod["total_row"]
    P = "'Pluvicto Forecast'!"
    t = plu["total"]
    new = [
        ("Pluvicto 2026E equals reported 9M 2026 plus Q4 estimate (2,657)", f"=ABS({P}C{t}-2657)<1", f"={P}C{t}"),
        ("Product revenue 2026E equals 9M 2026 reported plus Q4 estimates", f"=ABS('Product Revenue'!H{T}-'Product Revenue'!F{T}-'Product Revenue'!G{T})<1", f"='Product Revenue'!H{T}"),
        ("Terminal growth below WACC", "=DCF!B6<DCF!B5", "=DCF!B5-DCF!B6"),
        ("Excel value per share equals Python for the active scenario (within USD 0.05)", f"=ABS(DCF!{dcf['vps']}-INDEX($E$9:$E$11,Assumptions!$B$3))<0.05", f"=DCF!{dcf['vps']}-INDEX($E$9:$E$11,Assumptions!$B$3)"),
        ("US delivered doses never exceed demand or treatment capacity",
         f"=SUMPRODUCT(--({P}C36:L36>{P}C18:L18+0.001))+SUMPRODUCT(--({P}C36:L36>{P}C19:L19+0.001))=0", f"={P}H36"),
        ("Worldwide Pluvicto doses never exceed the capacity available to Pluvicto", f"=SUMPRODUCT(--({P}C47:L47>{P}C31:L31+0.001))=0", f"={P}H47"),
        ("No patient counted twice: mCRPC pool reduced by mHSPC patients actually treated", f"=AND({P}E12={P}C41,{P}L12={P}J41)", f"={P}L12"),
        ("Base pipeline 2035E equals Python (base scenario only)", f"=IF(Assumptions!$B$3=2,ABS(Pipeline!S18-$E$12)<1,TRUE)", "=Pipeline!S18"),
    ]
    start = 17
    for c in ("A18", "B18"):
        ws[c] = None
    for i, (lab, f, detail) in enumerate(new, start=start):
        put(ws, f"A{i}", lab)
        put(ws, f"B{i}", f, font=GREEN)
        put(ws, f"C{i}", detail, font=GREEN, fmt=NUM2)
    last = start + len(new) - 1
    put(ws, f"A{last + 2}", "All checks pass", bold=True)
    put(ws, f"B{last + 2}", f"=AND(B9:B16,B{start}:B{last})", bold=True)
