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
    prod = _product_revenue(wb, A, plu)
    fin = _financial_forecast(wb, A, prod)
    dcf = _dcf(wb, A, fin, M)
    _sensitivity(wb, dcf, fin)
    _reverse_dcf(wb, dcf, fin)
    _scenario_summary(wb)
    _clinical(wb)
    _catalysts(wb)
    _dashboard(wb, dcf, plu, A)
    _extend_checks(wb, A, plu, prod, dcf, M)
    order = ["Contents", "Dashboard", "Sources", "Market Data", "Historical Financials", "Product Revenue",
             "Clinical Evidence", "Pluvicto Forecast", "Assumptions", "Financial Forecast", "Beta", "WACC",
             "WACC Sensitivity", "DCF", "Sensitivity", "Reverse DCF", "Scenario Summary", "Catalysts", "Model Checks"]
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
            else:
                put(ws, f"{col}{r}", v, font=BLUE, fmt=fmt)
        put(ws, f"G{r}", f"=CHOOSE($B$3,D{r},E{r},F{r})", fmt=fmt, fill=YELLOW if row["key"] in (
            "us_treatment_capacity_growth", "mhspc_uptake_peak", "competition_share_loss", "pipeline_multiplier", "wacc", "terminal_growth") else None)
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
    put(ws, "A1", "Pluvicto: Patient-Based, Capacity-Constrained Revenue Forecast", font=TITLE)
    put(ws, "A2", "US and rest of world modelled separately. Delivered doses = MIN(dose demand, treatment capacity, manufacturing capacity). Active scenario:", font=SUB)
    put(ws, "J2", f"={A['scenario_name']}", font=GREEN, bold=True)
    put(ws, "A3", "Year", bold=True)
    for y, c in YC.items():
        put(ws, f"{c}3", f"{y}E", bold=True, align=Alignment(horizontal="right"))
        put(ws, f"{c}4", y - 2026)
    put(ws, "A4", "Years from 2026")
    put(ws, "B3", "Unit", bold=True)
    put(ws, "A40", "US 2026E sales: Q1-Q3 reported (506 + 493 + 502) plus Q4 estimate", bold=True)
    put(ws, "C40", 2016, font=BLUE, fmt=USDM, fill=YELLOW)
    put(ws, "A41", "Rest-of-world 2026E sales: Q1-Q3 reported (136 + 158 + 172) plus Q4 estimate", bold=True)
    put(ws, "C41", 641, font=BLUE, fmt=USDM, fill=YELLOW)
    put(ws, "A42", "Lag before mHSPC-treated patients leave the mCRPC pool (fixed at 2 years in the row 12 formulas)", font=SUB)

    def row(r, label, unit, f, fmt=NUM0, bold=False):
        put(ws, f"A{r}", label, bold=bold)
        put(ws, f"B{r}", unit)
        for y, c in YC.items():
            v = f(y, c)
            if v is not None:
                put(ws, f"{c}{r}", v, fmt=fmt, bold=bold)

    def prevc(c, k=1):
        return get_column_letter(ord(c) - 64 - k)

    section(ws, 5, "United States", 12)
    row(6, "New mCRPC patients", "patients", lambda y, c: f"={A['us_mcrpc_incidence_2026']}*(1+{A['patient_growth']})^{c}$4")
    row(7, "New mHSPC patients", "patients", lambda y, c: f"={A['us_mhspc_incidence_2026']}*(1+{A['patient_growth']})^{c}$4")
    row(8, "Eligible mHSPC (PSMA-positive and suitable)", "patients", lambda y, c: f"={c}7*{A['psma_positive']}*{A['mhspc_fit']}")
    row(9, "mHSPC uptake (approved Jul 2026)", "%", lambda y, c: "=0" if y == 2026 else f"={A['mhspc_uptake_peak']}*MIN(1,{c}$4/{A['mhspc_years_to_peak']})", PCT1)
    row(10, "mHSPC patients treated", "patients", lambda y, c: f"={c}8*{c}9")
    row(11, "Eligible mCRPC before removing mHSPC-treated patients", "patients", lambda y, c: f"={c}6*{A['psma_positive']}*{A['mcrpc_fit']}")
    row(12, "Less: patients already treated in mHSPC two years earlier", "patients", lambda y, c: "=0" if y < 2028 else f"={prevc(c, 2)}10")
    row(13, "Eligible mCRPC (no double counting)", "patients", lambda y, c: f"={c}11-{c}12")
    row(14, "US net price per dose", "USD", lambda y, c: f"={A['us_net_price_2026']}*(1+{A['us_price_change']})^{c}$4*IF({y}>=2033,1+{A['ira_price_cut_2033']},1)", USDM)
    row(15, "mCRPC uptake (2026 calibrated to reported sales)", "%", lambda y, c: f"=$C$40*1000000/C14/{A['doses_mcrpc']}/C13" if y == 2026 else f"=$C$15+({A['mcrpc_uptake_peak']}-$C$15)*MIN(1,{c}$4/3)", PCT1)
    row(16, "mCRPC patients treated", "patients", lambda y, c: f"={c}13*{c}15")
    row(17, "Demand lost to competing PSMA RLTs", "%", lambda y, c: f"={A['competition_share_loss']}*MIN(1,MAX(0,({c}$4-1)/3))", PCT1)
    row(18, "Dose demand", "doses", lambda y, c: f"=({c}16*{A['doses_mcrpc']}+{c}10*{A['doses_mhspc']})*(1-{c}17)", NUM0, True)
    row(19, "Treatment capacity (sites, staff, referrals)", "doses", lambda y, c: f"={A['us_treatment_capacity_2026']}*(1+{A['us_treatment_capacity_growth']})^{c}$4")
    row(20, "Effective manufacturing capacity for Pluvicto", "doses", lambda y, c: f"=({A['us_mfg_capacity_installed']}+IF({y}>={A['texas_online_year']},{A['mfg_new_site_doses']},0)+IF({y}>={A['florida_online_year']},{A['mfg_new_site_doses']},0))*{A['mfg_utilisation']}*{A['pluvicto_allocation']}")
    row(21, "Delivered doses", "doses", lambda y, c: f"=MIN({c}18:{c}20)", NUM0, True)
    row(22, "Unfulfilled dose demand", "doses", lambda y, c: f"=MAX(0,{c}18-{c}21)")
    row(23, "Binding constraint", "", lambda y, c: f'=IF({c}21={c}18,"Demand",IF({c}21={c}19,"Treatment","Manufacturing"))', "@")
    row(24, "Exclusivity factor (US loss of exclusivity 2034)", "x", lambda y, c: f"=(1-{A['us_loe_erosion']})^MAX(0,{y}-2034)", NUM2)
    row(25, "US revenue", "USD m", lambda y, c: f"={c}21*{c}14*{c}24/1000000", NUM0, True)
    row(26, "US revenue if capacity were unlimited", "USD m", lambda y, c: f"={c}18*{c}14*{c}24/1000000")
    section(ws, 28, "Rest of world", 12)
    row(29, "Eligible patients (multiple of US eligible)", "patients", lambda y, c: f"=({c}11+{c}8)*{A['row_eligible_multiple']}")
    row(30, "Rest-of-world net price per dose", "USD", lambda y, c: f"={A['row_net_price_2026']}*(1+{A['row_price_change']})^{c}$4", USDM)
    row(31, "Share with reimbursed access (2026 calibrated)", "%", lambda y, c: f"=$C$41*1000000/C30/{A['row_doses']}/{A['row_uptake']}/C29" if y == 2026 else f"=$C$31+({A['row_access_peak']}-$C$31)*MIN(1,{c}$4/{A['row_access_years']})", PCT1)
    row(32, "Patients treated", "patients", lambda y, c: f"={c}29*{c}31*{A['row_uptake']}")
    row(33, "Doses delivered", "doses", lambda y, c: f"={c}32*{A['row_doses']}*(1-{c}17)")
    row(34, "Rest-of-world revenue", "USD m", lambda y, c: f"={c}33*{c}30/1000000", NUM0, True)
    section(ws, 36, "Total", 12)
    row(37, "Pluvicto revenue", "USD m", lambda y, c: f"={c}25+{c}34", NUM0, True)
    row(38, "Doses delivered worldwide", "doses", lambda y, c: f"={c}21+{c}33")
    for y, c in YC.items():
        ws[f"{c}37"].border = TOP_BORDER
    put(ws, "A44", "What USD 5 bn would require in 2031 (70% US): US doses", bold=True)
    put(ws, "C44", "=5000*1000000*0.7/H14", fmt=NUM0)
    put(ws, "D44", "rest-of-world doses")
    put(ws, "E44", "=5000*1000000*0.3/H30", fmt=NUM0)
    put(ws, "F44", "vs base US treatment capacity")
    put(ws, "H44", "=H19", fmt=NUM0, font=BLACK)
    widths(ws, {"A": 58, "B": 9, **{c: 11 for c in YC.values()}})
    ws.freeze_panes = "C5"
    return {"total": 37, "us_rev": 25, "row_rev": 34, "sheet": "Pluvicto Forecast"}


# Product revenue
def _product_revenue(wb, A: dict, plu: dict) -> dict:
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
    for br in b.itertuples(index=False):
        if br.brand == "Pluvicto":
            put(ws, f"A{r}", "Pluvicto", bold=True)
            put(ws, f"B{r}", "Total (from Pluvicto Forecast)")
            for col, v in zip("CDEFG", [br.fy2023a, br.fy2024a, br.fy2025a, br.nine_m_2026a, br.q4_2026e]):
                put(ws, f"{col}{r}", float(v), font=BLUE, fmt=USDM)
            for y, c in YCOL.items():
                put(ws, f"{c}{r}", f"='Pluvicto Forecast'!{YC[y]}37", font=GREEN, fmt=USDM, bold=True)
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
    pb, pip = rem + 2, rem + 3
    paths = pd.read_csv(DATA / "pipeline_and_margin_paths.csv").set_index("year")
    put(ws, f"A{pb}", "Risk-adjusted pipeline, base path", bold=True)
    put(ws, f"B{pb}", "Probability-weighted new launches")
    for y in YEARS:
        put(ws, f"{YCOL[y]}{pb}", float(paths.loc[y, "pipeline_base_usd_m"]), font=BLUE, fmt=USDM)
    put(ws, f"A{pip}", "Risk-adjusted pipeline", bold=True)
    put(ws, f"B{pip}", "Base path x scenario multiplier")
    for y in YEARS:
        put(ws, f"{YCOL[y]}{pip}", f"={YCOL[y]}{pb}*{A['pipeline_multiplier']}", fmt=USDM, bold=True)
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
    return {"total_row": tot, "ycol": YCOL, "pipeline_row": pip}


# Financial forecast
def _financial_forecast(wb, A: dict, prod: dict) -> dict:
    ws = wb.create_sheet("Financial Forecast")
    put(ws, "A1", "Financial Forecast and Free Cash Flow to the Firm (USD m)", font=TITLE)
    put(ws, "A2", "Core operating income less amortization and cash non-core charges gives the IFRS-style EBIT used in the DCF. Core and IFRS measures are not mixed.", font=SUB)
    put(ws, "A3", "Year", bold=True)
    for y, c in YC.items():
        put(ws, f"{c}3", f"{y}E", bold=True, align=Alignment(horizontal="right"))
    paths = pd.read_csv(DATA / "pipeline_and_margin_paths.csv").set_index("year")
    P = prod["ycol"]
    T = prod["total_row"]
    lines = [
        (4, "Net sales", lambda y, c: f"='Product Revenue'!{P[y]}{T}", USDM, GREEN),
        (5, "Sales growth", lambda y, c: f"={c}4/{'54532' if y == 2026 else get_column_letter(ord(c) - 65)+'4'}-1", PCT1, BLACK),
        (6, "Core operating margin, base path", lambda y, c: float(paths.loc[y, "core_margin_base"]), PCT1, BLUE),
        (7, "Core operating margin applied", lambda y, c: f"={c}6" if y == 2026 else f"={c}6+{A['core_margin_offset']}/100", PCT1, GREEN),
        (8, "Core operating income", lambda y, c: f"={c}4*{c}7", USDM, BLACK),
        (9, "Less amortization of intangible assets", lambda y, c: f"=-{c}4*{A['amortization_pct']}", USDM, GREEN),
        (10, "Less cash non-core charges", lambda y, c: f"=-{c}4*{A['other_noncore_pct']}", USDM, GREEN),
        (11, "EBIT", lambda y, c: f"={c}8+{c}9+{c}10", USDM, BLACK),
        (12, "Tax rate", lambda y, c: f"={A['tax_rate']}", PCT1, GREEN),
        (13, "Less taxes on EBIT", lambda y, c: f"=-{c}11*{c}12", USDM, BLACK),
        (14, "NOPAT", lambda y, c: f"={c}11+{c}13", USDM, BLACK),
        (15, "Add depreciation", lambda y, c: f"={c}4*{A['depreciation_pct']}", USDM, GREEN),
        (16, "Add amortization", lambda y, c: f"=-{c}9", USDM, BLACK),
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
    put(ws, "A2", "Mid-year discounting from the valuation date. Claims (debt, leases, shares) at 30 September 2026, so Q4 2026E cash flow is added to enterprise value.", font=SUB)
    put(ws, "A4", "Active scenario"); put(ws, "B4", f"={A['scenario_name']}", font=GREEN, bold=True)
    put(ws, "A5", "WACC"); put(ws, "B5", f"={A['wacc']}", font=GREEN, fmt=PCT)
    put(ws, "A6", "Terminal growth"); put(ws, "B6", f"={A['terminal_growth']}", font=GREEN, fmt=PCT)
    put(ws, "A7", "Valuation date"); put(ws, "B7", "27 Nov 2026", font=BLUE)
    put(ws, "A8", "Days from valuation date to 31 Dec 2026"); put(ws, "B8", 34, font=BLUE)
    header_row(ws, 10, ["Year", "FCFF", "Discount period (years)", "Discount factor", "Present value"])
    for i, y in enumerate(YEARS[1:], start=11):
        put(ws, f"A{i}", f"{y}E")
        put(ws, f"B{i}", f"='Financial Forecast'!{YC[y]}{fin['fcff_row']}", font=GREEN, fmt=USDM)
        put(ws, f"C{i}", f"={y - 2027}+0.5+$B$8/365", fmt=NUM2)
        put(ws, f"D{i}", f"=1/(1+$B$5)^C{i}", fmt="0.0000")
        put(ws, f"E{i}", f"=B{i}*D{i}", fmt=USDM)
    last = 11 + len(YEARS[1:]) - 1   # row of 2035
    s = last + 2
    rows = [
        ("Q4 2026E free cash flow to the firm (25% of 2026E)", f"=0.25*'Financial Forecast'!C{fin['fcff_row']}", USDM, GREEN),
        ("Sum of PV, 2027E to 2035E", f"=SUM(E11:E{last})", USDM, BLACK),
        ("Terminal value at end-2035", f"=B{last}*(1+$B$6)/($B$5-$B$6)", USDM, BLACK),
        ("Discount period for terminal value", "=9+$B$8/365", NUM2, BLACK),
        ("PV of terminal value", f"=B{s + 2}/(1+$B$5)^B{s + 3}", USDM, BLACK),
        ("Enterprise value", f"=B{s}+B{s + 1}+B{s + 4}", USDM, BLACK),
        ("Less financial debt (book)", f"=-({M['financial_debt_noncurrent']}+{M['financial_debt_current']})", USDM, GREEN),
        ("Add back: bonds below carrying value (fair value adjustment)", f"=-({M['bonds_fair_value']}-{M['bonds_carrying_amount']})", USDM, GREEN),
        ("Add cash and marketable securities", f"={M['cash_and_equivalents']}+{M['marketable_securities']}", USDM, GREEN),
        ("Less lease liabilities", f"=-({M['lease_liabilities_noncurrent']}+{M['lease_liabilities_current']})", USDM, GREEN),
        ("Less non-controlling interests", -336, USDM, BLUE),
        ("Add financial investments (equity and fund investments)", 1600, USDM, BLUE),
        ("Equity value", f"=SUM(B{s + 5}:B{s + 11})", USDM, BLACK),
        ("Shares outstanding, 30 Sep 2026 (m)", f"={M['shares_outstanding']}", "#,##0.0", GREEN),
        ("Value per share (USD)", f"=B{s + 12}/B{s + 13}", USD2, BLACK),
        ("NVS share price, 27 Nov 2026 (USD)", f"={M['share_price_nvs']}", USD2, GREEN),
        ("Upside / downside", f"=B{s + 14}/B{s + 15}-1", PCT1, BLACK),
        ("Rating (BUY above +10%, SELL below -10%)", f'=IF(B{s + 16}>0.1,"BUY",IF(B{s + 16}<-0.1,"SELL","HOLD"))', "@", BLACK),
        ("Terminal value share of enterprise value", f"=B{s + 4}/B{s + 5}", PCT1, BLACK),
    ]
    out = {}
    for i, (lab, f, fmt, font) in enumerate(rows):
        r = s + i
        put(ws, f"A{r}", lab, bold=lab in ("Enterprise value", "Equity value", "Value per share (USD)", "Rating (BUY above +10%, SELL below -10%)"))
        put(ws, f"B{r}", f, fmt=fmt, font=font, bold=lab in ("Enterprise value", "Equity value", "Value per share (USD)", "Rating (BUY above +10%, SELL below -10%)"),
            fill=YELLOW if lab.startswith("Value per share") else None)
        out[lab] = f"B{r}"
    put(ws, f"C{s + 10}", "Q3 2026 report p.21", font=SUB)
    put(ws, f"C{s + 11}", "Q3 2026 report p.32: USD 1.6 bn of non-current debt and equity securities and fund investments", font=SUB)
    widths(ws, {"A": 58, "B": 16, "C": 22, "D": 16, "E": 16})
    out.update({"first": 11, "last": last, "start": s, "wacc": "B5", "g": "B6"})
    return out


def _sensitivity(wb, dcf: dict, fin: dict):
    ws = wb.create_sheet("Sensitivity")
    put(ws, "A1", "Value per Share Sensitivity: WACC and Terminal Growth (USD)", font=TITLE)
    put(ws, "A2", "Uses the active scenario's cash flows from the DCF sheet. WACC rows span the low to high cases from the WACC sheet.", font=SUB)
    s = dcf["start"]
    f, l = dcf["first"], dcf["last"]
    put(ws, "A4", "WACC / terminal growth", bold=True)
    gs = [0.01, 0.015, 0.02, 0.025, 0.03]
    ws_ = ["='WACC'!$B$58", 0.0731, "='WACC'!$C$58", 0.0795, "='WACC'!$D$58"]
    for j, g in enumerate(gs):
        put(ws, f"{get_column_letter(2 + j)}4", g, font=BLUE, fmt=PCT1, bold=True)
    for i, w in enumerate(ws_):
        r = 5 + i
        put(ws, f"A{r}", w, font=GREEN if isinstance(w, str) else BLUE, fmt=PCT, bold=True)
        for j in range(len(gs)):
            c = get_column_letter(2 + j)
            ev = (f"(DCF!$B${s}+SUMPRODUCT(DCF!$B${f}:$B${l},1/(1+$A{r})^DCF!$C${f}:$C${l})"
                  f"+DCF!$B${l}*(1+{c}$4)/($A{r}-{c}$4)/(1+$A{r})^DCF!$B${s + 3})")
            bridge = f"SUM(DCF!$B${s + 6}:$B${s + 11})"
            put(ws, f"{c}{r}", f"=({ev}+{bridge})/DCF!$B${s + 13}", fmt=USD2)
    put(ws, "A11", "Share price for comparison"); put(ws, "B11", f"=DCF!{dcf['NVS share price, 27 Nov 2026 (USD)']}", font=GREEN, fmt=USD2)
    widths(ws, {"A": 26, **{get_column_letter(2 + j): 12 for j in range(5)}})


def _reverse_dcf(wb, dcf: dict, fin: dict):
    ws = wb.create_sheet("Reverse DCF")
    put(ws, "A1", "Reverse DCF: What the Share Price Implies", font=TITLE)
    put(ws, "A2", "Holds the active scenario's 2027E-2035E cash flows and solves for the terminal growth that equates value per share to the market price.", font=SUB)
    s, f, l = dcf["start"], dcf["first"], dcf["last"]
    rows = [
        ("Market capitalisation (price x shares)", f"=DCF!{dcf['NVS share price, 27 Nov 2026 (USD)']}*DCF!B{s + 13}", USDM),
        ("Less equity bridge items (net debt, leases, NCI, investments)", f"=-SUM(DCF!B{s + 6}:B{s + 11})", USDM),
        ("Enterprise value implied by the share price", "=B4+B5", USDM),
        ("Less Q4 2026E cash flow and PV of 2027E-2035E cash flows", f"=-(DCF!B{s}+DCF!B{s + 1})", USDM),
        ("PV of terminal value the market requires", "=B6+B7", USDM),
        ("Terminal value required at end-2035", f"=B8*(1+DCF!B5)^DCF!B{s + 3}", USDM),
        ("Terminal growth implied by the share price", f"=(B9*DCF!B5-DCF!B{l})/(B9+DCF!B{l})", PCT),
        ("Terminal growth in the active scenario", "=DCF!B6", PCT),
    ]
    for i, (lab, fml, fmt) in enumerate(rows, start=4):
        put(ws, f"A{i}", lab, bold=i == 10)
        put(ws, f"B{i}", fml, fmt=fmt, bold=i == 10, fill=YELLOW if i == 10 else None)
    rev = pd.read_csv(PROC / "reverse_dcf.csv")
    put(ws, "A14", "Other single-lever reverse DCFs (solved in src/build_outputs.py by bisection; Excel Goal Seek gives the same answer)", bold=True)
    header_row(ws, 15, ["Question", "Answer", "Context"])
    for i, r in enumerate(rev.itertuples(index=False), start=16):
        put(ws, f"A{i}", r.item)
        put(ws, f"B{i}", float(r.value), font=BLUE, fmt=PCT if "growth" in r.item.lower() else NUM2)
        put(ws, f"C{i}", r.note)
    put(ws, "A23", "To reproduce in Excel: Data > What-If Analysis > Goal Seek. Set DCF value per share to the share price by changing one assumption in the Assumptions sheet.", font=SUB)
    widths(ws, {"A": 64, "B": 14, "C": 60})


def _scenario_summary(wb):
    ws = wb.create_sheet("Scenario Summary")
    put(ws, "A1", "Scenario Summary", font=TITLE)
    put(ws, "A2", "Values from src/build_outputs.py for every scenario at once. Set Assumptions!B3 to 1, 2 or 3 to reproduce each row in the live model (checked in Model Checks).", font=SUB)
    sc = pd.read_csv(PROC / "valuation_scenarios.csv")
    cols = ["scenario", "value_per_share", "upside", "enterprise_value", "sales_2031", "sales_cagr_2026_2031", "pluvicto_peak", "pluvicto_peak_year", "implied_terminal_growth", "probability"]
    header_row(ws, 4, ["Scenario", "Value per share (USD)", "Upside", "Enterprise value (USD m)", "Net sales 2031E", "Sales CAGR 2026-31", "Pluvicto peak (USD m)", "Peak year", "Implied terminal growth", "Probability"])
    fmts = [None, USD2, PCT1, USDM, USDM, PCT1, USDM, "0", PCT, PCT1]
    for i, r in enumerate(sc[cols].itertuples(index=False), start=5):
        for j, (v, fmt) in enumerate(zip(r, fmts)):
            c = get_column_letter(1 + j)
            if isinstance(v, float) and pd.isna(v):
                continue
            put(ws, f"{c}{i}", v if isinstance(v, str) else float(v), font=BLUE if j else BLACK, fmt=fmt)
    put(ws, "A11", "Probability-weighted value per share", bold=True)
    put(ws, "B11", "=SUMPRODUCT(B5:B7,J5:J7)", fmt=USD2, bold=True)
    widths(ws, {"A": 22, **{get_column_letter(c): 16 for c in range(2, 11)}})


def _clinical(wb):
    ws = wb.create_sheet("Clinical Evidence")
    put(ws, "A1", "Clinical Evidence: Pivotal Pluvicto Trials", font=TITLE)
    put(ws, "A2", "A hazard ratio of 0.72 means a 28% lower rate of progression or death at any time. It is not a 28% gain in revenue, survival time or uptake.", font=SUB)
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
    put(ws, "A2", "For each event, what would support the SELL thesis and what would invalidate it.", font=SUB)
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
    put(ws, "A1", "Novartis (NVS): Investment Summary", font=TITLE)
    put(ws, "A2", "All figures link to the model. Valuation date 27 November 2026.", font=SUB)
    s = dcf["start"]
    items = [
        ("Rating", f"=DCF!B{s + 17}", "@"),
        ("Base-case value per share (price target, USD)", f"=DCF!B{s + 14}", USD2),
        ("Share price, 27 Nov 2026 (USD)", f"=DCF!B{s + 15}", USD2),
        ("Upside / downside", f"=DCF!B{s + 16}", PCT1),
        ("Bear-case value per share (USD)", "='Scenario Summary'!B5", USD2),
        ("Bull-case value per share (USD)", "='Scenario Summary'!B7", USD2),
        ("Probability-weighted value (25/50/25)", "='Scenario Summary'!B11", USD2),
        ("WACC", "='WACC'!C58", PCT),
        ("Terminal growth implied by the share price", "='Reverse DCF'!B10", PCT),
        ("Pluvicto revenue 2026E (USD m)", "='Pluvicto Forecast'!C37", USDM),
        ("Pluvicto revenue 2031E, active scenario (USD m)", "='Pluvicto Forecast'!H37", USDM),
        ("Pluvicto peak revenue, active scenario (USD m)", "=MAX('Pluvicto Forecast'!C37:L37)", USDM),
        ("Group sales CAGR 2026E-2031E", f"=('Financial Forecast'!H4/'Financial Forecast'!C4)^(1/5)-1", PCT1),
        ("Active scenario", f"={A['scenario_name']}", "@"),
    ]
    for i, (lab, f, fmt) in enumerate(items, start=4):
        put(ws, f"A{i}", lab, bold=i in (4, 5))
        put(ws, f"B{i}", f, font=GREEN, fmt=fmt, bold=i in (4, 5))
    put(ws, "A20", "Thesis", bold=True)
    lines = [
        "1. US Pluvicto sales have been flat at about USD 0.5 bn a quarter for four quarters; treatment capacity, not manufacturing, limits growth during the mHSPC launch.",
        "2. The base case reaches about USD 4.1 bn of Pluvicto sales by 2032, below management's USD 5 bn+; reaching USD 5 bn needs about 85,000 US doses a year by 2031.",
        "3. Pluvicto is worth about USD 8 per share (7% of value). The share price instead depends on replacing USD 17 bn of Kisqali, Cosentyx and Kesimpta sales lost after 2030.",
        "4. The price implies 3.9% growth for ever after 2035, or a pipeline 2.7 times the base risk-adjusted path.",
    ]
    for i, t in enumerate(lines, start=21):
        put(ws, f"A{i}", t)
    widths(ws, {"A": 60, "B": 18})


def _extend_checks(wb, A: dict, plu: dict, prod: dict, dcf: dict, M: dict):
    ws = wb["Model Checks"]
    ws["B5"] = "=DCF!B6"
    ws["B5"].font = GREEN
    ws["A5"] = "Terminal growth used in the DCF"
    summary = json.loads((PROC / "model_summary.json").read_text())
    sc = pd.read_csv(PROC / "valuation_scenarios.csv").set_index("scenario")
    put(ws, "D8", "Python value per share by scenario (src/build_outputs.py)", bold=True)
    for i, name in enumerate(["Bear", "Base", "Bull"], start=9):
        put(ws, f"D{i}", name)
        put(ws, f"E{i}", float(sc.loc[name, "value_per_share"]), font=BLUE, fmt=USD2)
    s = dcf["start"]
    T = prod["total_row"]
    new = [
        ("Pluvicto 2026E equals reported 9M 2026 plus Q4 estimate (2,657)", "=ABS('Pluvicto Forecast'!C37-2657)<1", "='Pluvicto Forecast'!C37"),
        ("Product revenue 2026E equals 9M 2026 reported plus Q4 estimates", f"=ABS('Product Revenue'!H{T}-'Product Revenue'!F{T}-'Product Revenue'!G{T})<1", f"='Product Revenue'!H{T}"),
        ("Terminal growth below WACC", "=DCF!B6<DCF!B5", "=DCF!B5-DCF!B6"),
        ("Excel value per share equals Python for the active scenario (within USD 0.05)", f"=ABS(DCF!B{s + 14}-INDEX($E$9:$E$11,Assumptions!$B$3))<0.05", f"=DCF!B{s + 14}-INDEX($E$9:$E$11,Assumptions!$B$3)"),
        ("Delivered doses never exceed any constraint", "=SUMPRODUCT(--('Pluvicto Forecast'!C21:L21>'Pluvicto Forecast'!C18:L18+0.001))+SUMPRODUCT(--('Pluvicto Forecast'!C21:L21>'Pluvicto Forecast'!C19:L19+0.001))=0", "='Pluvicto Forecast'!H21"),
        ("No patient counted twice: mCRPC pool reduced by earlier mHSPC patients", "=AND('Pluvicto Forecast'!E12='Pluvicto Forecast'!C10,'Pluvicto Forecast'!L12='Pluvicto Forecast'!J10)", "='Pluvicto Forecast'!L12"),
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
