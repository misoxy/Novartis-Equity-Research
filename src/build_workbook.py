"""Build the starting Excel model: financial_model/Novartis_Valuation.xlsx

The workbook holds the cost of capital sheets. Later sheets (revenue model, DCF)
are added in Excel by hand, so this script will not overwrite an existing file
unless you pass --overwrite.

    python src/build_workbook.py              # first build
    python src/build_workbook.py --overwrite  # rebuild after refreshing the data

Inputs come from data/sources.csv and the outputs of notebooks/03_cost_of_capital.ipynb.
Every calculated cell is an Excel formula, so the model recalculates when an input changes.

Colour code (standard banking convention)
    blue text    hard-coded input
    black text   formula on the same sheet
    green text   link to another sheet
    yellow fill  key assumption or a cell for you to fill in
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.cost_of_capital import load_register  # noqa: E402

OUT = ROOT / "financial_model" / "Novartis_Valuation.xlsx"
PROC = ROOT / "data" / "processed"

FONT = "Arial"
BLUE = Font(name=FONT, size=10, color="0000FF")
BLACK = Font(name=FONT, size=10, color="000000")
GREEN = Font(name=FONT, size=10, color="008000")
BOLD = Font(name=FONT, size=10, bold=True)
TITLE = Font(name=FONT, size=14, bold=True)
SUB = Font(name=FONT, size=10, italic=True, color="595959")
HEAD = Font(name=FONT, size=10, bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="1F3864")
SECTION_FILL = PatternFill("solid", fgColor="D9E1F2")
YELLOW = PatternFill("solid", fgColor="FFFF00")
THIN = Side(style="thin", color="BFBFBF")
TOP_BORDER = Border(top=Side(style="thin", color="000000"))

PCT = '0.00%;(0.00%);"-"'
PCT1 = '0.0%;(0.0%);"-"'
USDM = '#,##0;(#,##0);"-"'
USD2 = '$#,##0.00;($#,##0.00);"-"'
NUM2 = '0.00;(0.00);"-"'
NUM3 = '0.000;(0.000);"-"'
MULT = '0.0"x"'


def ref(ws, cell: str, absolute: bool = True) -> str:
    col = "".join(c for c in cell if c.isalpha())
    row = "".join(c for c in cell if c.isdigit())
    c = f"${col}${row}" if absolute else cell
    return f"'{ws.title}'!{c}"


def put(ws, cell, value, font=BLACK, fmt=None, fill=None, bold=False, comment=None, align=None):
    c = ws[cell]
    c.value = value
    c.font = Font(name=FONT, size=10, bold=bold, color=font.color) if bold else font
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    if comment:
        c.comment = Comment(comment, "Model")
    if align:
        c.alignment = align
    return c


def header_row(ws, row, labels, start_col=1):
    for i, lab in enumerate(labels):
        c = ws.cell(row=row, column=start_col + i, value=lab)
        c.font = HEAD
        c.fill = HEAD_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def section(ws, row, text, width=8):
    for col in range(1, width + 1):
        ws.cell(row=row, column=col).fill = SECTION_FILL
    c = ws.cell(row=row, column=1, value=text)
    c.font = BOLD


def widths(ws, mapping):
    for col, w in mapping.items():
        ws.column_dimensions[col].width = w


def build(overwrite: bool) -> None:
    if OUT.exists() and not overwrite:
        sys.exit(f"{OUT} already exists. Use --overwrite to rebuild it (this replaces any manual edits).")

    register, inp = load_register()
    reg = register.set_index("variable")
    summary = json.loads((PROC / "wacc_summary.json").read_text())
    betas = pd.read_csv(PROC / "beta_estimates_nvs.csv")
    peers = pd.read_csv(PROC / "beta_peers.csv")

    wb = Workbook()

    # Contents
    ws = wb.active
    ws.title = "Contents"
    put(ws, "A1", "Novartis Equity Research: Valuation Model for Novartis AG (NYSE: NVS)", font=TITLE)
    put(ws, "A2", "Pluvicto forecast with treatment and manufacturing limits, group forecast, WACC and DCF. Share price date 27 November 2026. USD millions unless stated.", font=SUB)
    put(ws, "A4", "Colour code", bold=True)
    put(ws, "A5", "1,234", font=BLUE); put(ws, "B5", "Hard-coded input taken from a source in the Sources sheet")
    put(ws, "A6", "1,234", font=BLACK); put(ws, "B6", "Formula on the same sheet")
    put(ws, "A7", "1,234", font=GREEN); put(ws, "B7", "Link to another sheet")
    put(ws, "A8", "", fill=YELLOW); put(ws, "B8", "Key assumption, or a cell for you to fill in (Bloomberg comparison)")
    put(ws, "A10", "Sheet", bold=True); put(ws, "B10", "Purpose", bold=True)
    guide = [
        ("Dashboard", "Rating, DCF value, scenario values and the investment view"),
        ("Revisions", "Value bridge for each correction made in the November 2026 review"),
        ("Sources", "Source register: every input with value, period, publication date, URL and evidence type"),
        ("Market Data", "Hand-collected inputs used by the model (prices, balance sheet, yields, ERP)"),
        ("Historical Financials", "FY2023 to FY2025 and 9M 2026 reported figures with fundamental metrics"),
        ("Product Revenue", "Brand history and forecast, split US and ex-US with exclusivity loss by year"),
        ("Clinical Evidence", "VISION, PSMAfore and PSMAddition results and what they mean commercially"),
        ("Pluvicto Forecast", "Patient-based demand, US treatment capacity, global RLT manufacturing, revenue to 2035"),
        ("Pipeline", "Named late-stage assets: guided peak sales, probability of approval, launch ramp"),
        ("Assumptions", "Bear, base and bull drivers with the active-scenario switch in cell B3"),
        ("Financial Forecast", "Sales, core and IFRS operating profit, free cash flow to the firm"),
        ("Beta", "Regression betas from Python, Blume adjustment, peer bottom-up beta, beta selection"),
        ("WACC", "Capital structure, cost of debt and ERP evidence, Low/Base/High WACC, Bloomberg comparison"),
        ("WACC Sensitivity", "WACC across beta and equity risk premium"),
        ("DCF", "Enterprise value at 30 Sep 2026, equity bridge, roll-forward, value per share, terminal cross-checks"),
        ("Sensitivity", "Value per share across WACC and terminal growth"),
        ("Reverse DCF", "Terminal growth, WACC and other assumptions implied by the share price"),
        ("Scenario Summary", "Bear, base, bull and Pluvicto-only values side by side"),
        ("Consensus", "Model sales against Bloomberg consensus for 2030 and 2035"),
        ("Catalysts", "Events to monitor, with what would support or invalidate the thesis"),
        ("Model Checks", "Reconciliations to reported figures and Excel against Python"),
    ]
    for i, (s, p) in enumerate(guide, start=11):
        put(ws, f"A{i}", s); put(ws, f"B{i}", p)
    put(ws, "A34", "To refresh: run src/download_data.py, update data/sources.csv and data/assumptions.csv, run the notebooks, "
                   "then python src/build_outputs.py, python src/build_workbook.py --overwrite and python src/check_workbook.py.", font=SUB)
    widths(ws, {"A": 22, "B": 110})

    # Sources
    ws = wb.create_sheet("Sources")
    cols = ["source_id", "variable", "value", "unit", "geography", "period", "publication_date",
            "source_url", "evidence_type", "notes"]
    header_row(ws, 1, cols)
    for r, row in enumerate(register[cols].itertuples(index=False), start=2):
        for c, v in enumerate(row, start=1):
            cell = ws.cell(row=r, column=c, value=v if pd.notna(v) else "")
            cell.font = BLACK
            cell.alignment = Alignment(vertical="top", wrap_text=c in (8, 10))
    widths(ws, {"A": 9, "B": 38, "C": 12, "D": 14, "E": 16, "F": 18, "G": 14, "H": 50, "I": 18, "J": 80})
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:J{len(register) + 1}"

    # Market Data
    ws = wb.create_sheet("Market Data")
    put(ws, "A1", "Market Data and Reported Inputs", font=TITLE)
    put(ws, "A2", "Blue cells are inputs copied from the source register. Percentages are stored as decimals.", font=SUB)
    header_row(ws, 4, ["Input", "Value", "Unit", "Period", "Source ID", "Evidence type", "Note"])
    groups = [
        ("Equity", ["share_price_nvs", "shares_outstanding", "credit_rating"]),
        ("Debt and cash, 30 September 2026 (USD m)", [
            "financial_debt_noncurrent", "financial_debt_current", "lease_liabilities_noncurrent",
            "lease_liabilities_current", "bonds_carrying_amount", "bonds_fair_value", "cash_and_equivalents",
            "marketable_securities", "net_debt_reported", "total_financial_debt_reported",
            "financial_debt_noncurrent_2025", "financial_debt_current_2025"]),
        ("Income statement, nine months 2026 (USD m)", [
            "interest_expense_9m", "operating_income_9m", "core_operating_income_9m", "core_tax_rate_9m",
            "ifrs_tax_rate_9m"]),
        ("Interest rates", [
            "ust_10y", "ust_20y", "ust_30y", "ust_10y_q1_2026_average", "ice_aa_corporate_yield",
            "ice_aa_corporate_oas", "ice_aa_corporate_oas_q1_2026_average", "ice_aaa_corporate_yield",
            "ice_a_corporate_yield", "synthetic_spread_aaa", "nvs_2036_bond_coupon", "nvs_2036_bond_issue_price",
            "breakeven_inflation_10y", "tips_10y_real_yield", "swiss_10y_yield"]),
        ("Equity risk premium and country risk", [
            "erp_damodaran_implied", "erp_kroll_recommended", "crp_united_states", "crp_western_europe_gdp_weighted",
            "crp_asia_africa_australasia_gdp_weighted", "crp_canada_latin_america_gdp_weighted"]),
        ("Net sales by region, nine months 2026 (USD m)", [
            "sales_9m_us", "sales_9m_europe", "sales_9m_asia_africa_australasia", "sales_9m_canada_latin_america",
            "net_sales_9m"]),
        ("Benchmarks", [
            "damodaran_pharma_unlevered_beta_us", "damodaran_pharma_unlevered_beta_global",
            "damodaran_pharma_wacc_us", "damodaran_pharma_wacc_global", "alpha_spread_wacc"]),
    ]
    label = {
        "share_price_nvs": "NVS share price (ADR, NYSE close)", "shares_outstanding": "Shares outstanding (m)",
        "credit_rating": "Credit rating (Moody's / S&P)",
        "financial_debt_noncurrent": "Non-current financial debts", "financial_debt_current": "Current financial debts and derivatives",
        "lease_liabilities_noncurrent": "Lease liabilities, non-current", "lease_liabilities_current": "Lease liabilities, current",
        "bonds_carrying_amount": "Bonds, carrying amount", "bonds_fair_value": "Bonds, fair value",
        "cash_and_equivalents": "Cash and cash equivalents", "marketable_securities": "Marketable securities, time deposits, derivatives",
        "net_debt_reported": "Net debt as reported (rounded)", "total_financial_debt_reported": "Total financial debt as reported (rounded)",
        "financial_debt_noncurrent_2025": "Non-current financial debts, 31 Dec 2025", "financial_debt_current_2025": "Current financial debts, 31 Dec 2025",
        "interest_expense_9m": "Interest expense", "operating_income_9m": "Operating income (IFRS)",
        "core_operating_income_9m": "Core operating income (non-IFRS)", "core_tax_rate_9m": "Core tax rate",
        "ifrs_tax_rate_9m": "IFRS effective tax rate",
        "ust_10y": "US Treasury 10-year", "ust_20y": "US Treasury 20-year", "ust_30y": "US Treasury 30-year",
        "ust_10y_q1_2026_average": "US Treasury 10-year, average over Q1 2026 bond issue window",
        "ice_aa_corporate_yield": "ICE BofA AA US Corporate effective yield", "ice_aa_corporate_oas": "ICE BofA AA US Corporate OAS",
        "ice_aa_corporate_oas_q1_2026_average": "ICE BofA AA OAS, Q1 2026 issue window average",
        "ice_aaa_corporate_yield": "ICE BofA AAA US Corporate effective yield", "ice_a_corporate_yield": "ICE BofA A US Corporate effective yield",
        "synthetic_spread_aaa": "Damodaran default spread, Aaa/AAA synthetic rating",
        "nvs_2036_bond_coupon": "Novartis 2036 notes, coupon", "nvs_2036_bond_issue_price": "Novartis 2036 notes, issue price (% of par)",
        "breakeven_inflation_10y": "US 10-year breakeven inflation", "tips_10y_real_yield": "US 10-year TIPS real yield",
        "swiss_10y_yield": "Swiss 10-year government yield",
        "erp_damodaran_implied": "Damodaran implied ERP (S&P 500)", "erp_kroll_recommended": "Kroll recommended US ERP (vs 20-year)",
        "crp_united_states": "Country risk premium, United States", "crp_western_europe_gdp_weighted": "Country risk premium, Western Europe (GDP weighted)",
        "crp_asia_africa_australasia_gdp_weighted": "Country risk premium, Asia/Africa/Australasia (GDP weighted)",
        "crp_canada_latin_america_gdp_weighted": "Country risk premium, Canada and Latin America (GDP weighted)",
        "sales_9m_us": "United States", "sales_9m_europe": "Europe", "sales_9m_asia_africa_australasia": "Asia/Africa/Australasia",
        "sales_9m_canada_latin_america": "Canada and Latin America", "net_sales_9m": "Total net sales",
        "damodaran_pharma_unlevered_beta_us": "Damodaran pharma unlevered beta, US", "damodaran_pharma_unlevered_beta_global": "Damodaran pharma unlevered beta, global",
        "damodaran_pharma_wacc_us": "Damodaran pharma WACC, US", "damodaran_pharma_wacc_global": "Damodaran pharma WACC, global",
        "alpha_spread_wacc": "Alpha Spread NVS WACC (third party)",
    }
    M = {}
    r = 5
    for title, keys in groups:
        section(ws, r, title, 7)
        r += 1
        for k in keys:
            row = reg.loc[k]
            unit = str(row["unit"])
            v = inp[k]
            fmt = PCT if unit == "%" else (USD2 if "USD per" in unit else (NUM3 if unit == "beta" else (NUM2 if unit == "% of par" else ("#,##0.0" if unit == "million shares" else USDM))))
            put(ws, f"A{r}", label.get(k, k))
            put(ws, f"B{r}", v, font=BLUE, fmt=fmt)
            put(ws, f"C{r}", "decimal (%)" if unit == "%" else unit)
            put(ws, f"D{r}", str(row["period"]))
            put(ws, f"E{r}", str(row["source_id"]))
            put(ws, f"F{r}", str(row["evidence_type"]))
            put(ws, f"G{r}", str(row["notes"])[:250])
            M[k] = ref(ws, f"B{r}")
            r += 1
        r += 1
    widths(ws, {"A": 58, "B": 13, "C": 16, "D": 22, "E": 10, "F": 20, "G": 100})
    ws.freeze_panes = "B5"

    # Beta
    wb_beta = wb.create_sheet("Beta")
    ws = wb_beta
    put(ws, "A1", "Beta Estimation", font=TITLE)
    put(ws, "A2", "Regression outputs (blue) come from notebooks/03_cost_of_capital.ipynb. Adjustments and selection are formulas.", font=SUB)
    put(ws, "A4", "Blume adjustment: adjusted = weight x raw + (1 - weight) x 1.0", bold=True)
    put(ws, "A5", "Weight on raw beta")
    put(ws, "B5", 0.67, font=BLUE, fmt=NUM2, fill=YELLOW, comment="Blume (1971). Bloomberg's Adjusted Beta uses 0.67 on the raw beta and 0.33 on 1.0.")
    blume_w = ref(ws, "B5")
    put(ws, "A6", "Tax rate used to unlever peers")
    put(ws, "B6", 0.21, font=BLUE, fmt=PCT1, fill=YELLOW, comment="US federal statutory rate. Changing it moves the bottom-up beta by about 0.01.")
    peer_tax = ref(ws, "B6")

    r0 = 8
    section(ws, r0, "Novartis regression betas (valuation date 27 Nov 2026)", 11)
    header_row(ws, r0 + 1, ["Estimate", "Stock", "Market", "Years", "Frequency", "Returns", "Raw beta", "Std error",
                            "R squared", "Observations", "Adjusted beta"])
    beta_rows = {}
    for i, b in enumerate(betas.itertuples(index=False), start=r0 + 2):
        put(ws, f"A{i}", b.estimate)
        put(ws, f"B{i}", b.stock)
        put(ws, f"C{i}", {"^GSPC": "S&P 500 (price)", "SPY": "S&P 500", "ACWI": "MSCI ACWI", "URTH": "MSCI World", "^SSMI": "SMI"}.get(b.market, b.market))
        put(ws, f"D{i}", int(b.window_years))
        put(ws, f"E{i}", b.frequency)
        put(ws, f"F{i}", b.price_basis)
        put(ws, f"G{i}", round(float(b.raw_beta), 4), font=BLUE, fmt=NUM3)
        put(ws, f"H{i}", round(float(b.std_error), 4), font=BLUE, fmt=NUM3)
        put(ws, f"I{i}", round(float(b.r_squared), 4), font=BLUE, fmt=NUM3)
        put(ws, f"J{i}", int(b.observations), font=BLUE)
        put(ws, f"K{i}", f"={blume_w}*G{i}+(1-{blume_w})*1", fmt=NUM3)
        beta_rows[b.estimate] = i
    end_nvs = r0 + 1 + len(betas)

    p0 = end_nvs + 2
    section(ws, p0, "Peer group, regression against MSCI ACWI, 5 years weekly (market data: Yahoo Finance, 27 Nov 2026)", 11)
    header_row(ws, p0 + 1, ["Ticker", "Company", "Market cap (USD m)", "Total debt (USD m)", "D/E", "Raw beta",
                            "Std error", "R squared", "Unlevered beta"])
    first = p0 + 2
    for i, p in enumerate(peers.itertuples(index=False), start=first):
        put(ws, f"A{i}", p.ticker)
        put(ws, f"B{i}", p.company)
        put(ws, f"C{i}", round(float(p.market_cap_usd_m), 0), font=BLUE, fmt=USDM)
        put(ws, f"D{i}", round(float(p.total_debt_usd_m), 0), font=BLUE, fmt=USDM)
        put(ws, f"E{i}", f"=D{i}/C{i}", fmt=NUM3)
        put(ws, f"F{i}", round(float(p.beta_raw), 4), font=BLUE, fmt=NUM3)
        put(ws, f"G{i}", round(float(p.std_error), 4), font=BLUE, fmt=NUM3)
        put(ws, f"H{i}", round(float(p.r_squared), 4), font=BLUE, fmt=NUM3)
        put(ws, f"I{i}", f"=F{i}/(1+(1-{peer_tax})*E{i})", fmt=NUM3)
    last = first + len(peers) - 1
    m = last + 1
    put(ws, f"A{m}", "Median", bold=True)
    for col in "EFI":
        put(ws, f"{col}{m}", f"=MEDIAN({col}{first}:{col}{last})", fmt=NUM3, bold=True)
    ws[f"A{m}"].border = TOP_BORDER

    s0 = m + 2
    section(ws, s0, "Beta selection", 11)
    nvs_row = beta_rows["MSCI ACWI, 5y weekly"]
    put(ws, f"A{s0+1}", "Novartis D/E at market values (from WACC sheet)")
    put(ws, f"A{s0+2}", "Novartis tax rate (core)")
    put(ws, f"B{s0+2}", f"={M['core_tax_rate_9m']}", font=GREEN, fmt=PCT1)
    put(ws, f"A{s0+3}", "Peer median unlevered beta")
    put(ws, f"B{s0+3}", f"=I{m}", fmt=NUM3)
    put(ws, f"A{s0+4}", "Bottom-up beta, relevered at Novartis D/E (raw)")
    put(ws, f"B{s0+4}", f"=B{s0+3}*(1+(1-B{s0+2})*B{s0+1})", fmt=NUM3)
    put(ws, f"A{s0+5}", "Bottom-up beta, Blume adjusted")
    put(ws, f"B{s0+5}", f"={blume_w}*B{s0+4}+(1-{blume_w})*1", fmt=NUM3)
    put(ws, f"A{s0+6}", "Novartis own beta, MSCI ACWI 5y weekly, Blume adjusted")
    put(ws, f"B{s0+6}", f"=K{nvs_row}", fmt=NUM3)
    put(ws, f"A{s0+8}", "Low: Bloomberg default method (S&P 500, 2y weekly, adjusted)", bold=True)
    put(ws, f"B{s0+8}", f"=K{beta_rows['Bloomberg default replication']}", fmt=NUM3, fill=YELLOW)
    put(ws, f"A{s0+9}", "Base: average of own and bottom-up adjusted betas", bold=True)
    put(ws, f"B{s0+9}", f"=AVERAGE(B{s0+5},B{s0+6})", fmt=NUM3, fill=YELLOW)
    put(ws, f"A{s0+10}", "High: MSCI ACWI, 5y monthly, adjusted", bold=True)
    put(ws, f"B{s0+10}", f"=K{beta_rows['MSCI ACWI, 5y monthly']}", fmt=NUM3, fill=YELLOW)
    put(ws, f"A{s0+12}", "Reference: Damodaran pharma unlevered beta (global), relevered and adjusted")
    put(ws, f"B{s0+12}", f"={blume_w}*({M['damodaran_pharma_unlevered_beta_global']}*(1+(1-B{s0+2})*B{s0+1}))+(1-{blume_w})*1",
        fmt=NUM3, comment="Industry average across 1,260 drug companies including small caps. Shown for context, not used.")
    BETA = {"low": ref(ws, f"B{s0+8}"), "base": ref(ws, f"B{s0+9}"), "high": ref(ws, f"B{s0+10}")}
    de_cell_beta = f"B{s0+1}"
    widths(ws, {"A": 58, "B": 36, "C": 18, "D": 18, "E": 12, "F": 12, "G": 10, "H": 10, "I": 14, "J": 13, "K": 14})

    # WACC
    ws = wb.create_sheet("WACC")
    put(ws, "A1", "Weighted Average Cost of Capital (USD)", font=TITLE)
    put(ws, "A2", "Valuation date 27 November 2026. Market-value weights. All rates in USD to match the USD cash flow forecast.", font=SUB)

    # Capital structure
    section(ws, 4, "1. Capital structure at market values (USD m)", 8)
    rows = [
        ("Share price (USD per ADR)", f"={M['share_price_nvs']}", USD2, GREEN),
        ("Shares outstanding (m)", f"={M['shares_outstanding']}", NUM2, GREEN),
        ("Market value of equity", "=B5*B6", USDM, BLACK),
        ("Financial debt, book", f"={M['financial_debt_noncurrent']}+{M['financial_debt_current']}", USDM, GREEN),
        ("Fair value adjustment on bonds", f"={M['bonds_fair_value']}-{M['bonds_carrying_amount']}", USDM, GREEN),
        ("Lease liabilities", f"={M['lease_liabilities_noncurrent']}+{M['lease_liabilities_current']}", USDM, GREEN),
        ("Debt at market value", "=B8+B9+B10", USDM, BLACK),
        ("Total capital", "=B7+B11", USDM, BLACK),
        ("Weight of equity, E/(D+E)", "=B7/B12", PCT, BLACK),
        ("Weight of debt, D/(D+E)", "=B11/B12", PCT, BLACK),
        ("Debt to equity, D/E", "=B11/B7", NUM3, BLACK),
        ("Net debt, company definition (excludes leases)", f"=B8-{M['cash_and_equivalents']}-{M['marketable_securities']}", USDM, GREEN),
        ("Debt at book value incl. leases (for Bloomberg method)", "=B8+B10", USDM, BLACK),
    ]
    for i, (lab, f, fmt, font) in enumerate(rows, start=5):
        put(ws, f"A{i}", lab)
        put(ws, f"B{i}", f, font=font, fmt=fmt)
    put(ws, "C9", "Bonds trade below carrying value because older low-coupon issues were priced before yields rose.", font=SUB)
    put(ws, "C10", "Included as debt: IFRS 16 puts lease payments in financing, so the DCF must also deduct leases in the equity bridge.", font=SUB)
    wb_beta[de_cell_beta] = "='WACC'!$B$15"
    wb_beta[de_cell_beta].font = GREEN
    wb_beta[de_cell_beta].number_format = NUM3

    # Cost of debt
    section(ws, 19, "2. Pre-tax cost of debt evidence", 8)
    header_row(ws, 20, ["Method", "Pre-tax yield", "Working"])
    put(ws, "A21", "AA corporate yield (base)")
    put(ws, "B21", f"={M['ice_aa_corporate_yield']}", font=GREEN, fmt=PCT)
    put(ws, "C21", "ICE BofA AA US Corporate effective yield, 26 Nov 2026; Novartis is rated Aa3/AA-")
    put(ws, "A22", "10-year Treasury + AA spread")
    put(ws, "B22", f"={M['ust_10y']}+{M['ice_aa_corporate_oas']}", font=GREEN, fmt=PCT)
    put(ws, "A23", "Novartis 2036 notes, yield at issue")
    put(ws, "B23", f"=RATE(20,{M['nvs_2036_bond_coupon']}*100/2,-{M['nvs_2036_bond_issue_price']},100)*2", font=GREEN, fmt=PCT)
    put(ws, "C23", "Semi-annual coupon, 10 years, issue price from Q3 2026 report p.43")
    put(ws, "A24", "Issue spread over 10-year Treasury at the time")
    put(ws, "B24", f"=B23-{M['ust_10y_q1_2026_average']}", font=GREEN, fmt=PCT)
    put(ws, "A25", "Novartis new-issue spread applied to today's Treasury (high)")
    put(ws, "B25", f"={M['ust_10y']}+B24", font=GREEN, fmt=PCT)
    put(ws, "A26", "Interest coverage, core operating income / interest")
    put(ws, "B26", f"={M['core_operating_income_9m']}/{M['interest_expense_9m']}", font=GREEN, fmt=MULT)
    put(ws, "A27", "Interest coverage, IFRS operating income / interest")
    put(ws, "B27", f"={M['operating_income_9m']}/{M['interest_expense_9m']}", font=GREEN, fmt=MULT)
    put(ws, "A28", "Synthetic rating: Treasury + Aaa/AAA spread (low)")
    put(ws, "B28", f"={M['ust_10y']}+{M['synthetic_spread_aaa']}", font=GREEN, fmt=PCT)
    put(ws, "C28", "Damodaran table: coverage above 8.5x maps to Aaa/AAA for large non-financial firms")
    put(ws, "A29", "Historical rate, annualised interest / average debt (not used)")
    put(ws, "B29", f"={M['interest_expense_9m']}*4/3/AVERAGE(B8,{M['financial_debt_noncurrent_2025']}+{M['financial_debt_current_2025']})",
        font=GREEN, fmt=PCT)
    put(ws, "C29", "Backward looking: reflects coupons set when rates were lower")

    # ERP
    section(ws, 31, "3. Equity risk premium evidence (10-year Treasury basis)", 8)
    header_row(ws, 32, ["Estimate", "ERP", "Working"])
    put(ws, "A33", "Damodaran implied ERP, 1 Nov 2026")
    put(ws, "B33", f"={M['erp_damodaran_implied']}", font=GREEN, fmt=PCT)
    put(ws, "A34", "Kroll recommended ERP, restated to 10-year basis")
    put(ws, "B34", f"={M['erp_kroll_recommended']}+({M['ust_20y']}-{M['ust_10y']})", font=GREEN, fmt=PCT)
    put(ws, "C34", "Kroll pairs 5.0% with the 20-year yield; adds the 20y minus 10y gap so it can sit on a 10-year risk-free rate")
    put(ws, "A35", "Damodaran implied ERP + sales-weighted country risk above US")
    put(ws, "B35", "=B33+(F45-D41)", fmt=PCT)
    put(ws, "C35", "See country risk table below")
    put(ws, "A36", "Low (lowest estimate)", bold=True)
    put(ws, "B36", "=MIN(B33:B35)", fmt=PCT)
    put(ws, "A37", "Base (average of Damodaran and Kroll)", bold=True)
    put(ws, "B37", "=AVERAGE(B33,B34)", fmt=PCT, fill=YELLOW)
    put(ws, "A38", "High (highest estimate)", bold=True)
    put(ws, "B38", "=MAX(B33:B35)", fmt=PCT)

    header_row(ws, 40, ["Region (Novartis reporting)", "Sales 9M 2026 (USD m)", "Sales weight", "Country risk premium", "", "Weighted CRP"])
    regions = [("United States", "sales_9m_us", "crp_united_states"),
               ("Europe", "sales_9m_europe", "crp_western_europe_gdp_weighted"),
               ("Asia/Africa/Australasia", "sales_9m_asia_africa_australasia", "crp_asia_africa_australasia_gdp_weighted"),
               ("Canada and Latin America", "sales_9m_canada_latin_america", "crp_canada_latin_america_gdp_weighted")]
    for i, (name, s_key, c_key) in enumerate(regions, start=41):
        put(ws, f"A{i}", name)
        put(ws, f"B{i}", f"={M[s_key]}", font=GREEN, fmt=USDM)
        put(ws, f"C{i}", f"=B{i}/SUM($B$41:$B$44)", fmt=PCT1)
        put(ws, f"D{i}", f"={M[c_key]}", font=GREEN, fmt=PCT)
        put(ws, f"F{i}", f"=C{i}*D{i}", fmt=PCT)
    put(ws, "A45", "Total", bold=True)
    put(ws, "B45", "=SUM(B41:B44)", fmt=USDM, bold=True)
    put(ws, "C45", "=SUM(C41:C44)", fmt=PCT1, bold=True)
    put(ws, "F45", "=SUM(F41:F44)", fmt=PCT, bold=True)

    # Scenarios
    section(ws, 47, "4. WACC", 8)
    header_row(ws, 48, ["Component", "Low", "Base", "High", "Bloomberg method (public data)",
                        "Bloomberg terminal (enter)", "Base minus terminal"])
    lines = ["Risk-free rate (10-year Treasury)", "Beta (adjusted)", "Equity risk premium", "Cost of equity",
             "Pre-tax cost of debt", "Tax rate", "After-tax cost of debt", "Weight of equity", "Weight of debt", "WACC"]
    for i, lab in enumerate(lines, start=49):
        put(ws, f"A{i}", lab, bold=(lab == "WACC"))
    tax = M["core_tax_rate_9m"]
    case = {
        "B": (BETA["low"], "$B$36", "$B$28"),
        "C": (BETA["base"], "$B$37", "$B$21"),
        "D": (BETA["high"], "$B$38", "$B$25"),
    }
    for col, (b, e, k) in case.items():
        put(ws, f"{col}49", f"={M['ust_10y']}", font=GREEN, fmt=PCT)
        put(ws, f"{col}50", f"={b}", font=GREEN, fmt=NUM3)
        put(ws, f"{col}51", f"={e}", fmt=PCT)
        put(ws, f"{col}52", f"={col}49+{col}50*{col}51", fmt=PCT)
        put(ws, f"{col}53", f"={k}", fmt=PCT)
        put(ws, f"{col}54", f"={tax}", font=GREEN, fmt=PCT1)
        put(ws, f"{col}55", f"={col}53*(1-{col}54)", fmt=PCT)
        put(ws, f"{col}56", "=$B$13", fmt=PCT1)
        put(ws, f"{col}57", "=$B$14", fmt=PCT1)
        put(ws, f"{col}58", f"={col}56*{col}52+{col}57*{col}55", fmt=PCT, bold=True)
    # Bloomberg method with public data
    put(ws, "E49", f"={M['ust_10y']}", font=GREEN, fmt=PCT)
    put(ws, "E50", f"={BETA['low']}", font=GREEN, fmt=NUM3)
    put(ws, "E51", "=$B$37", fmt=PCT, comment="Bloomberg uses its own country risk premium, which cannot be reproduced. This column uses the base ERP in its place.")
    put(ws, "E52", "=E49+E50*E51", fmt=PCT)
    put(ws, "E53", "=$B$21", fmt=PCT)
    put(ws, "E54", f"={M['ifrs_tax_rate_9m']}", font=GREEN, fmt=PCT1)
    put(ws, "E55", "=E53*(1-E54)", fmt=PCT)
    put(ws, "E56", "=B7/(B7+B17)", fmt=PCT1)
    put(ws, "E57", "=B17/(B7+B17)", fmt=PCT1)
    put(ws, "E58", "=E56*E52+E57*E55", fmt=PCT, bold=True)
    for i in range(49, 59):
        fmt = NUM3 if i == 50 else (PCT1 if i in (54, 56, 57) else PCT)
        put(ws, f"F{i}", None, font=BLUE, fmt=fmt, fill=YELLOW)
        put(ws, f"G{i}", f'=IF(F{i}="","",C{i}-F{i})', fmt=NUM3 if i == 50 else PCT)
    put(ws, "A59", "Bloomberg screens: NVS US Equity WACC <GO> and BETA <GO>. Enter values in column F when access returns.", font=SUB)

    # Benchmarks
    section(ws, 61, "5. Comparison with published estimates", 8)
    header_row(ws, 62, ["Estimate", "WACC", "Why it differs from the base case"])
    bench = [
        ("This project, base case", "=C58", "Global-index beta averaged with peers; ERP midway between market-implied and Kroll"),
        ("Bloomberg method, public data", "=E58", "Lower beta from a two-year S&P 500 regression; book debt weights; IFRS tax rate"),
        ("Alpha Spread (third party, 29 Nov 2026)", f"={M['alpha_spread_wacc']}", "Beta 0.9 (method not disclosed) and ERP 4.3%; beta explains most of the gap"),
        ("Damodaran, US pharma industry (Jan 2026)", f"={M['damodaran_pharma_wacc_us']}", "Industry average including small drug developers with higher betas"),
        ("Damodaran, global pharma industry (Jan 2026)", f"={M['damodaran_pharma_wacc_global']}", "Industry average with higher betas and higher ERPs for riskier markets"),
    ]
    for i, (lab, f, why) in enumerate(bench, start=63):
        put(ws, f"A{i}", lab)
        put(ws, f"B{i}", f, font=GREEN if "!" in f else BLACK, fmt=PCT)
        put(ws, f"C{i}", why)

    # Currency
    section(ws, 69, "6. Currency consistency", 8)
    put(ws, "A70", "Swiss 10-year government yield")
    put(ws, "B70", f"={M['swiss_10y_yield']}", font=GREEN, fmt=PCT)
    put(ws, "A71", "Base WACC converted to CHF terms")
    put(ws, "B71", f"=(1+C58)*(1+B70)/(1+{M['ust_10y']})-1", font=GREEN, fmt=PCT)
    put(ws, "C71", "Use only if discounting CHF cash flows")
    put(ws, "A72", "Wrong mix: CHF risk-free rate with USD cash flows")
    put(ws, "B72", "=C56*(B70+C50*C51)+C57*C55", fmt=PCT)
    put(ws, "C72", "Shown to illustrate the error; would overstate value substantially")
    widths(ws, {"A": 60, "B": 16, "C": 16, "D": 16, "E": 22, "F": 20, "G": 16})
    ws.freeze_panes = "B4"

    # WACC Sensitivity
    ws = wb.create_sheet("WACC Sensitivity")
    put(ws, "A1", "WACC Sensitivity to Beta and Equity Risk Premium", font=TITLE)
    put(ws, "A2", "Holds the base cost of debt, tax rate and market-value weights from the WACC sheet.", font=SUB)
    put(ws, "A4", "Beta (rows) / ERP (columns)", bold=True)
    erps = [0.04 + 0.0025 * j for j in range(9)]
    betas_grid = [round(0.45 + 0.05 * i, 2) for i in range(11)]
    for j, e in enumerate(erps):
        col = get_column_letter(2 + j)
        put(ws, f"{col}4", e, font=BLUE, fmt=PCT, bold=True)
    for i, b in enumerate(betas_grid):
        row = 5 + i
        put(ws, f"A{row}", b, font=BLUE, fmt=NUM2, bold=True)
        for j in range(len(erps)):
            col = get_column_letter(2 + j)
            put(ws, f"{col}{row}",
                f"='WACC'!$C$56*('WACC'!$C$49+$A{row}*{col}$4)+'WACC'!$C$57*'WACC'!$C$55", font=GREEN, fmt=PCT)
    put(ws, "A17", "Base case: beta and ERP from the WACC sheet", font=SUB)
    put(ws, "A18", "Base beta"); put(ws, "B18", "='WACC'!$C$50", font=GREEN, fmt=NUM3)
    put(ws, "A19", "Base ERP"); put(ws, "B19", "='WACC'!$C$51", font=GREEN, fmt=PCT)
    put(ws, "A20", "Base WACC"); put(ws, "B20", "='WACC'!$C$58", font=GREEN, fmt=PCT)
    widths(ws, {"A": 26, **{get_column_letter(2 + j): 10 for j in range(9)}})

    # Model Checks
    ws = wb.create_sheet("Model Checks")
    put(ws, "A1", "Model Checks", font=TITLE)
    put(ws, "A2", "Each check returns TRUE when it passes.", font=SUB)
    put(ws, "A4", "Tolerance for reconciliations (USD m)")
    put(ws, "B4", 100, font=BLUE, fmt=USDM, comment="Reported figures are rounded to USD 0.1 bn.")
    put(ws, "A5", "Terminal growth rate to be used in the DCF")
    put(ws, "B5", 0.025, font=BLUE, fmt=PCT1, fill=YELLOW, comment="Placeholder until the DCF sheet sets its own rate; link it there later.")
    put(ws, "A6", "Base WACC from Python notebook 03")
    put(ws, "B6", round(summary["wacc_base"], 6), font=BLUE, fmt=PCT,
        comment="data/processed/wacc_summary.json. Update when the notebook is rerun.")
    header_row(ws, 8, ["Check", "Result", "Detail"])
    checks = [
        ("Book financial debt matches reported USD 46.3 bn", f"=ABS('WACC'!$B$8-{M['total_financial_debt_reported']})<=$B$4", "='WACC'!$B$8"),
        ("Net debt matches reported USD 37.4 bn", f"=ABS('WACC'!$B$16-{M['net_debt_reported']})<=$B$4", "='WACC'!$B$16"),
        ("Weights add up to 100%", "=ABS('WACC'!$B$13+'WACC'!$B$14-1)<0.000001", "='WACC'!$B$13+'WACC'!$B$14"),
        ("Regional sales add up to 9M net sales", f"=ABS('WACC'!$B$45-{M['net_sales_9m']})<=1", "='WACC'!$B$45"),
        ("Low WACC <= Base WACC <= High WACC", "=AND('WACC'!$B$58<='WACC'!$C$58,'WACC'!$C$58<='WACC'!$D$58)", "='WACC'!$C$58"),
        ("Base WACC exceeds terminal growth", "='WACC'!$C$58>$B$5", "='WACC'!$C$58-$B$5"),
        ("Cost of equity exceeds after-tax cost of debt", "='WACC'!$C$52>'WACC'!$C$55", "='WACC'!$C$52-'WACC'!$C$55"),
        ("Excel base WACC equals Python within 0.01 percentage points", "=ABS('WACC'!$C$58-$B$6)<0.0001", "='WACC'!$C$58-$B$6"),
    ]
    for i, (lab, f, detail) in enumerate(checks, start=9):
        put(ws, f"A{i}", lab)
        put(ws, f"B{i}", f, font=GREEN)
        put(ws, f"C{i}", detail, font=GREEN, fmt=USDM if "B$8" in detail or "B$16" in detail or "B$45" in detail else PCT)
    last_check = 8 + len(checks)
    put(ws, f"A{last_check + 2}", "All checks pass", bold=True)
    put(ws, f"B{last_check + 2}", f"=AND(B9:B{last_check})", bold=True)
    widths(ws, {"A": 60, "B": 14, "C": 16})

    from src.build_model_sheets import add_model_sheets
    add_model_sheets(wb, M)

    for sheet in wb.worksheets:
        sheet.sheet_view.showGridLines = False
    # Excel recalculates every formula when the file is opened
    wb.calculation.fullCalcOnLoad = True
    wb.properties.creator = "Novartis Equity Research"
    wb.properties.lastModifiedBy = "Novartis Equity Research"
    wb.properties.title = "Novartis Equity Research: Valuation Model"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print(f"Saved {OUT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--overwrite", action="store_true")
    build(ap.parse_args().overwrite)
