"""Build report/Novartis_Equity_Research.pdf from the model outputs.

    python src/build_report.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
DATA = ROOT / "data"
FIG = ROOT / "figures"
OUT = ROOT / "report" / "Novartis_Equity_Research.pdf"

NAVY = colors.HexColor("#1f3a5f")
LIGHT = colors.HexColor("#f4f6f9")
RULE = colors.HexColor("#c5ccd6")
INK2 = colors.HexColor("#5a6475")

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=14, textColor=NAVY, spaceAfter=4, spaceBefore=0)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=10.5, textColor=NAVY, spaceAfter=2, spaceBefore=6)
BODY = ParagraphStyle("B", parent=ss["Normal"], fontName="Helvetica", fontSize=8.6, leading=11.4, alignment=TA_LEFT, spaceAfter=3)
SMALL = ParagraphStyle("S", parent=BODY, fontSize=7.2, leading=9, textColor=INK2)
BUL = ParagraphStyle("BL", parent=BODY, leftIndent=10, bulletIndent=0, spaceAfter=2)
CELL = ParagraphStyle("C", parent=BODY, fontSize=7.4, leading=9, spaceAfter=0)
CELLB = ParagraphStyle("CB", parent=CELL, fontName="Helvetica-Bold")
TITLE = ParagraphStyle("T", parent=BODY, fontName="Helvetica-Bold", fontSize=16, leading=19, textColor=NAVY, spaceAfter=1)
SUBT = ParagraphStyle("ST", parent=BODY, fontSize=9, textColor=INK2, spaceAfter=4)


def p(t, st=BODY):
    return Paragraph(t, st)


def bullets(items):
    return [Paragraph(t, BUL, bulletText="•") for t in items]


def table(rows, widths, header=True, bold_last=False, font=7.4):
    data = [[c if isinstance(c, Paragraph) else Paragraph(str(c), CELLB if (header and i == 0) else CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, hAlign="LEFT")
    style = [
        ("FONTSIZE", (0, 0), (-1, -1), font), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, NAVY), ("LINEBELOW", (0, -1), (-1, -1), 0.4, RULE),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), LIGHT))
    t.setStyle(TableStyle(style))
    return t


def img(name, width_cm):
    path = FIG / name
    from PIL import Image as PILImage
    w, h = PILImage.open(path).size
    return Image(str(path), width=width_cm * cm, height=width_cm * cm * h / w)


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(INK2)
    canvas.drawString(1.6 * cm, 1.0 * cm, "Novartis Equity Research | Novartis AG (NVS) | Share price date 27 November 2026; balance sheet 30 September 2026")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build():
    S = json.loads((PROC / "model_summary.json").read_text())
    W = json.loads((PROC / "wacc_summary.json").read_text())
    sc = pd.read_csv(PROC / "valuation_scenarios.csv").set_index("scenario")
    fin = pd.read_csv(PROC / "financial_forecast_base.csv", index_col=0)
    plu = pd.read_csv(PROC / "pluvicto_forecast_base.csv", index_col=0)
    plu.columns = plu.columns.astype(int)
    plu = plu.drop(index="us_binding_constraint").apply(pd.to_numeric)
    hist = pd.read_csv(PROC / "historical_metrics.csv", index_col=0)
    sens = pd.read_csv(PROC / "dcf_sensitivity_wacc_growth.csv", index_col=0)
    bridge = pd.read_csv(PROC / "dcf_bridge_base.csv").set_index("item")["value"]
    rev = pd.read_csv(PROC / "reverse_dcf.csv")
    req = pd.read_csv(PROC / "pluvicto_5bn_requirements.csv").set_index("year")
    val = pd.read_csv(PROC / "pluvicto_validation.csv").set_index("item")["value"]
    cons = pd.read_csv(PROC / "consensus_comparison.csv")
    term = pd.read_csv(PROC / "terminal_checks.csv").set_index("item")["value"]
    revs = pd.read_csv(PROC / "model_revisions_bridge.csv")
    pipe_in = pd.read_csv(DATA / "pipeline_assets.csv")
    pipe = pd.read_csv(PROC / "pipeline_forecast_base.csv", index_col=0)
    cat = pd.read_csv(DATA / "catalysts.csv")
    clin = pd.read_csv(DATA / "clinical_evidence.csv")

    mcap = S["share_price"] * 1888.6
    ev_mkt = mcap + 34370 + 1961 + 336 - 1600
    story = []
    cw = A4[0] - 3.2 * cm
    ret = S["base_value_per_share"] / S["share_price"] - 1
    plu_range = S["pluvicto_bull_only_value"] - S["pluvicto_bear_only_value"]

    # Page 1: investment view
    story.append(p("Novartis Equity Research", TITLE))
    story.append(p(f"Novartis AG (NYSE: NVS). Rating: {S['rating']}. DCF value USD {S['base_value_per_share']:.0f} against a share price of USD {S['share_price']:.2f} "
                   f"({ret:+.0%}). Pharmaceuticals, Switzerland. USD.", SUBT))
    facts = [
        ["Share price, 27 Nov 2026", f"USD {S['share_price']:.2f}", "Market capitalisation", f"USD {mcap / 1000:,.0f} bn", "Base-case DCF value", f"USD {S['base_value_per_share']:.2f}"],
        ["Shares outstanding", "1,888.6 m", "Enterprise value (market)", f"USD {ev_mkt / 1000:,.0f} bn", "Bear / bull value", f"USD {S['bear_value']:.0f} / {S['bull_value']:.0f}"],
        ["WACC", f"{W['wacc_base']:.2%}", "EV / 2026E core operating income", f"{ev_mkt / fin.loc[2026, 'core_operating_income']:.1f}x",
         "Growth implied by the price", f"{S['implied_terminal_growth']:.1%}"],
        ["Credit rating", "Aa3 / AA-", "Net debt, 30 Sep 2026", "USD 37.4 bn", "Pluvicto value per share", f"USD {S['pluvicto_value_per_share']:.0f}"],
    ]
    t = Table([[Paragraph(c, CELLB if j % 2 == 0 else CELL) for j, c in enumerate(r)] for r in facts], colWidths=[cw / 6] * 6)
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.4, RULE), ("LINEBELOW", (0, 0), (-1, -2), 0.3, RULE),
                           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    story += [t, Spacer(1, 6)]
    story.append(p("Investment view", H1))
    story.append(p(
        f"We rate Novartis {S['rating']}. Our base-case DCF value of USD {S['base_value_per_share']:.0f} per share is {abs(ret):.0%} below the "
        f"USD {S['share_price']:.2f} close on 27 November 2026, and the share price is above our bull case of USD {S['bull_value']:.0f}. "
        "The valuation turns on what Novartis earns after Kisqali, Cosentyx and Kesimpta lose US exclusivity between 2029 and 2031. "
        "Pluvicto, the subject of our detailed revenue model, is a successful product but does not change the conclusion."))
    story += bullets([
        f"The exclusivity losses are not replaced in our forecast. The ten late-stage assets with multi-billion peak sales guidance, plus remibrutinib in multiple sclerosis, "
        f"add USD {S['pipeline_2035_base'] / 1000:.1f} bn of risk-adjusted sales by 2035. Group sales fall from USD {S['sales_2031_base'] / 1000:.0f} bn in 2031 to "
        f"USD {S['sales_2035_base'] / 1000:.0f} bn in 2035, against USD 64 bn in Bloomberg consensus.",
        f"The price requires {S['implied_terminal_growth']:.1%} annual growth after 2035, or a {S['implied_wacc']:.1%} discount rate against our {S['wacc']:.2%}. "
        f"With 2035 sales lifted to consensus, our value is USD {S['consensus_2035_value_per_share']:.0f}, still {1 - S['consensus_2035_value_per_share'] / S['share_price']:.0%} below the price.",
        f"Pluvicto is worth about USD {S['pluvicto_value_per_share']:.0f} per share. Running it on our bear or bull inputs, with the rest of Novartis unchanged, gives "
        f"USD {S['pluvicto_bear_only_value']:.0f} to USD {S['pluvicto_bull_only_value']:.0f}, a range of USD {plu_range:.0f}.",
        f"US Pluvicto sales have been flat at about USD 0.5 bn a quarter since Q4 2025. We read this as demand: our base case reaches a USD {S['pluvicto_peak_base'] / 1000:.1f} bn "
        f"peak in {S['pluvicto_peak_year_base']}, US treatment capacity binds only in 2027, and management's USD 5 bn+ requires our bull case.",
    ])
    story.append(img("valuation_football_field.png", 15.5))
    kt = [["USD m", "2025A", "2026E", "2027E", "2028E", "2031E", "2035E"]]
    kt.append(["Net sales", "54,532"] + [f"{fin.loc[y, 'net_sales']:,.0f}" for y in [2026, 2027, 2028, 2031, 2035]])
    kt.append(["Core operating income", "21,889"] + [f"{fin.loc[y, 'core_operating_income']:,.0f}" for y in [2026, 2027, 2028, 2031, 2035]])
    kt.append(["Free cash flow to the firm", "11,953*"] + [f"{fin.loc[y, 'fcff']:,.0f}" for y in [2026, 2027, 2028, 2031, 2035]])
    kt.append(["Pluvicto net sales", "1,994"] + [f"{plu.loc['total_revenue', y]:,.0f}" for y in [2026, 2027, 2028, 2031, 2035]])
    story.append(table(kt, [cw * 0.28] + [cw * 0.12] * 6))
    story.append(p("2025A: reported (Form 20-F 2025). *Unlevered free cash flow after licensing and acquisitions, reconciled on page 6. Estimates are the author's.", SMALL))
    story.append(PageBreak())

    # Page 2: business, guidance and consensus
    story.append(p("Business, guidance and consensus", H1))
    story.append(p(
        "Novartis is a pure-play innovative medicines company after separating Alcon (2019) and Sandoz (2023). Reported 2025 net sales were USD 54.5 bn, "
        "up 8% (FY2023: USD 45.4 bn), with a core operating margin of 40.1%. Growth came from in-house launches: between 2023 and 2025 Kisqali added "
        "USD 2.7 bn, Kesimpta USD 2.3 bn, Cosentyx USD 1.7 bn, Pluvicto USD 1.0 bn and Scemblix USD 0.9 bn, more than offsetting generic erosion of "
        "Promacta and Tasigna. 2026 is the largest exclusivity loss in the company's history: US generic Entresto cut 9M 2026 Entresto sales by 44%."))
    hm = [["", "FY2023", "FY2024", "FY2025", "9M 2026"]]
    labels = {"net_sales": ("Net sales (USD m)", "{:,.0f}"), "sales_growth": ("Sales growth", "{:.1%}"), "operating_margin_ifrs": ("IFRS operating margin", "{:.1%}"),
              "core_operating_margin": ("Core operating margin", "{:.1%}"), "rd_intensity": ("R&amp;D / sales", "{:.1%}"), "capex_intensity": ("Capex / sales", "{:.1%}"),
              "fcf_margin": ("FCF margin (company definition)", "{:.1%}"), "roic": ("ROIC", "{:.1%}"), "net_debt_to_ebitda": ("Net debt / EBITDA (x)", "{:.2f}")}
    for k, (lab, f) in labels.items():
        hm.append([lab] + ["" if pd.isna(hist.loc[k, c]) else f.format(hist.loc[k, c]) for c in ["fy2023", "fy2024", "fy2025", "nine_m_2026"]])
    story.append(table(hm, [cw * 0.36, cw * 0.16, cw * 0.16, cw * 0.16, cw * 0.16]))
    story.append(p("Reported actuals: Form 20-F 2025 and Q3 2026 interim report. Core measures are non-IFRS.", SMALL))
    story.append(p(
        "The 9M 2026 IFRS operating margin fell to 25.8% after a USD 1.9 bn impairment of del-desiran, acquired with Avidity Biosciences in February 2026, "
        "while the core margin held at 40.1%. Our DCF uses core operating income less amortisation and cash non-core charges, so the two definitions are not mixed. "
        "Net debt rose from USD 21.9 bn at end-2025 to USD 37.4 bn after Avidity, the dividend and buybacks."))
    story.append(p("Guidance, consensus and our forecast", H2))
    story.append(p(
        f"Management guides to a +5% constant-currency sales CAGR for 2026 to 2031, a core margin of 40%+ by 2029 and mid-single-digit growth after 2031 "
        f"(19 November 2026). Our base case grows sales at {S['sales_cagr_2026_2031_base']:.1%} a year to 2031. Bloomberg consensus, as shown by Novartis, has sales "
        "of USD 70.4 bn in 2030 and USD 64.2 bn in 2035. We are close to consensus in 2030 and well below it in 2035."))
    cc = [["USD bn", "Consensus 2030", "Model 2030", "Consensus 2035", "Model 2035"]]
    for line in ["Kisqali", "Kesimpta", "Cosentyx", "Rest of portfolio", "Total net sales"]:
        r30 = cons[(cons.year == 2030) & (cons.line == line)].iloc[0]
        r35 = cons[(cons.year == 2035) & (cons.line == line)].iloc[0]
        cc.append([line, f"{r30.consensus_usd_bn:.1f}", f"{r30.model_base_usd_bn:.1f}", f"{r35.consensus_usd_bn:.1f}", f"{r35.model_base_usd_bn:.1f}"])
    story.append(table(cc, [cw * 0.32] + [cw * 0.17] * 4))
    story.append(p("Consensus: Bloomberg at 27 Oct 2026 as shown in Meet Novartis Management 2026, slide 15 (external evidence). Model: author's base case.", SMALL))
    story.append(p(
        "The 2035 gap sits in the rest of the portfolio. Our forecast counts only named pipeline assets with peak sales guidance; consensus is likely to include "
        "assets without guidance and future acquisitions. Our forecast also erodes Kisqali faster after 2031 than consensus does."))
    story.append(img("group_revenue_base.png", 14.5))
    story.append(PageBreak())

    # Page 3: Pluvicto clinical and patients
    story.append(p("Pluvicto: clinical evidence and patients", H1))
    ct = [["Trial", "Setting", "N", "rPFS HR", "Overall survival", "Status"]]
    for r in clin.itertuples(index=False):
        ct.append([r.trial, r.setting, f"{r.patients_randomised:,}", str(r.rpfs_hazard_ratio), r.os_result, r.regulatory_status])
    story.append(table(ct, [cw * 0.1, cw * 0.25, cw * 0.06, cw * 0.13, cw * 0.28, cw * 0.18]))
    story.append(p(
        "Each trial moved Pluvicto into an earlier, larger population. VISION established a survival benefit in the last line. PSMAfore doubled radiographic "
        "progression-free survival, but final overall survival was not significant (HR 0.91) because 60% of control patients crossed over. PSMAddition cut the risk "
        "of progression or death by 28% in hormone-sensitive disease, with an immature survival trend (HR 0.80). A 28% reduction in hazard is not a 28% gain in "
        "revenue or uptake: in mHSPC Pluvicto is added to regimens urologists already prescribe and needs PSMA PET and a nuclear medicine referral."))
    story.append(p("US patient funnel, base case", H2))
    yy = [2026, 2027, 2029, 2031]
    fn = [["", "2026E", "2027E", "2029E", "2031E"],
          ["New mCRPC patients"] + [f"{plu.loc['us_mcrpc_incident', y]:,.0f}" for y in yy],
          ["Eligible mCRPC (PSMA-positive, fit, less patients treated in mHSPC)"] + [f"{plu.loc['us_mcrpc_eligible', y]:,.0f}" for y in yy],
          ["mCRPC uptake"] + [f"{plu.loc['us_mcrpc_uptake', y]:.0%}" for y in yy],
          ["New mHSPC patients"] + [f"{plu.loc['us_mhspc_incident', y]:,.0f}" for y in yy],
          ["Eligible mHSPC (PSMA-positive, suitable)"] + [f"{plu.loc['us_mhspc_eligible', y]:,.0f}" for y in yy],
          ["mHSPC uptake"] + [f"{plu.loc['us_mhspc_uptake', y]:.0%}" for y in yy],
          ["US dose demand"] + [f"{plu.loc['us_dose_demand', y]:,.0f}" for y in yy]]
    story.append(table(fn, [cw * 0.44] + [cw * 0.14] * 4))
    story.append(p(
        "External evidence: 333,830 new US prostate cancer cases in 2026 (ACS); 42,970 incident mCRPC cases modelled for 2020 (Scher et al., 2015), grown 1.5% a year; "
        "6.8% of new cases metastatic at diagnosis (CEBP 2023); 87% PSMA-positive at VISION screening; real-world median of 3 to 4 doses per patient. Analyst "
        "assumptions: fitness shares, uptake and doses in mHSPC. Patients actually treated in mHSPC, after any capacity limit, leave the mCRPC pool two years later. "
        "2026 uptake is calibrated to reported US sales.", SMALL))
    story.append(img("pluvicto_quarterly_sales.png", 13.5))
    story.append(PageBreak())

    # Page 4: Pluvicto forecast and value
    story.append(p("Pluvicto: forecast, capacity and value to Novartis", H1))
    story.append(p(
        "US doses are the lower of patient demand and US treatment capacity. US and rest-of-world doses together are then limited by the share of Novartis's global "
        "radioligand (RLT) network available to Pluvicto. Novartis states the network has capacity of more than 250,000 doses; that figure covers every site "
        "worldwide and every RLT, including Lutathera, so it is not US capacity for Pluvicto (management statement). We apply 80% utilisation and an 80% Pluvicto "
        "share, and add 25,000 doses for each announced US site (Denton 2028, Winter Park); site capacities are not disclosed (analyst assumption). US treatment "
        "capacity is not disclosed either; we set it at 48,000 doses in 2026, just above modelled demand, growing 10% a year (5% bear, 18% bull)."))
    story.append(img("pluvicto_capacity_bull.png", 15))
    story.append(p(
        f"In the base case treatment capacity binds only in 2027 and the global network never binds; demand is the limit in every other year. In the bull case "
        f"treatment capacity binds from 2027 to 2030 and the network binds from {S['manufacturing_years_bull'][0]}, unless Novartis adds more capacity than the two "
        f"announced US sites. Base-case Pluvicto sales reach USD {plu.loc['total_revenue', 2031] / 1000:.1f} bn in 2031 and peak at USD {S['pluvicto_peak_base'] / 1000:.1f} bn "
        "before US exclusivity loss (2034) and a possible Medicare price reset (from 2033)."))
    pv = [["Pluvicto inputs (rest of Novartis at base)", "Peak sales (USD bn)", "2031E sales (USD bn)", "Group value (USD)", "Change (USD)"]]
    for lab, key in [("Bear", "Pluvicto bear only"), ("Base", "Base"), ("Bull", "Pluvicto bull only")]:
        r = sc.loc[key]
        pv.append([lab, f"{r.pluvicto_peak / 1000:.1f}", f"{r.pluvicto_2031 / 1000:.1f}", f"{r.value_per_share:.1f}",
                   f"{r.value_per_share - sc.loc['Base', 'value_per_share']:+.1f}"])
    v1 = [["Hold-out test (FY2025 calibration, 9M 2026 test)", ""],
          ["Predicted 9M 2026 US sales (USD m)", f"{val['Predicted 9M 2026 US sales (USD m)']:,.0f}"],
          ["Reported 9M 2026 US sales (USD m)", f"{val['Actual 9M 2026 US sales (USD m)']:,.0f}"],
          ["Error", f"{val['Prediction error']:.2%}"]]
    story.append(Table([[table(pv, [cw * 0.2, cw * 0.09, cw * 0.09, cw * 0.08, cw * 0.07]), table(v1, [cw * 0.3, cw * 0.1])]],
                       colWidths=[cw * 0.57, cw * 0.43], style=[("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(Spacer(1, 4))
    story.append(p(
        f"<b>Value.</b> Pluvicto's bear-to-bull range moves group value by USD {plu_range:.0f} per share, a fifth of the USD "
        f"{S['share_price'] - S['base_value_per_share']:.0f} gap between our value and the price. Reaching USD 5 bn in 2031 needs about "
        f"{round(req.loc[2031, 'required_us_doses'], -3):,.0f} US doses against {round(req.loc[2031, 'base_us_doses'], -3):,.0f} in our base case."))
    story.append(p(
        f"<b>Validation.</b> With uptake calibrated on FY2025 and held flat, the model predicts 9M 2026 US sales {abs(val['Prediction error']):.2%} below the reported figure. "
        "The test is out of sample in data terms only: the inputs were set in November 2026 with the 2026 results known, and doses per patient and the "
        "gross-to-net discount cancel. It is a consistency check rather than an independent test. It does show that 2026 sales are explained by demand on a "
        "patient pool that stopped expanding once the March 2025 pre-taxane label was fully in place, without any capacity ceiling."))
    story.append(PageBreak())

    # Page 5: pipeline and terminal value
    story.append(p("Pipeline and terminal value", H1))
    story.append(p(
        "We forecast the pipeline asset by asset. Peak sales follow management guidance (Meet Novartis Management, 19 November 2026), reading multi-billion as "
        "USD 2 bn, the lowest value consistent with the wording. Probabilities are the BIO 2011-2020 likelihoods of FDA approval by disease area and phase "
        "(external evidence). Each asset ramps linearly to peak over six years from launch (analyst assumption). Del-desiran carries Phase II odds after its "
        "Phase III missed its primary endpoint; pelacarsen is excluded after HORIZON missed."))
    pt = [["Asset", "Status, November 2026", "Launch", "Peak (USD m)", "Probability", "2035E (USD m)"]]
    for i, r in enumerate(pipe_in.itertuples(index=False)):
        pt.append([r.asset, r.status_nov_2026, str(r.launch_year), f"{r.peak_usd_m:,.0f}", f"{r.probability_of_approval:.0%}", f"{pipe.iloc[i]['2035']:,.0f}"])
    pt.append(["Total", "", "", "", "", f"{pipe['2035'].sum():,.0f}"])
    story.append(table(pt, [cw * 0.16, cw * 0.44, cw * 0.08, cw * 0.11, cw * 0.1, cw * 0.11], font=7))
    story.append(p(
        "Not in the explicit forecast: assets without peak guidance (for example zigakibart), Phase I projects and future acquisitions. Licensing and bolt-on spending "
        "of 5% of sales is still deducted, because assets bought after 2026 would mostly launch after 2035; their revenue enters only through terminal growth."))
    story.append(p("Terminal value", H2))
    story.append(p(
        f"Terminal value is {S['terminal_share_of_ev']:.0%} of enterprise value. It grows 2035 cash flow before working capital by 2.0% and deducts the working "
        "capital that growth requires; using raw 2035 cash flow would have capitalised that year's working capital release, as sales still fall in 2035. "
        "Terminal growth of 2.0% is below US 10-year breakeven inflation (2.15%) and below management's long-term mid-single-digit ambition (analyst assumption)."))
    tc = [["Cross-check", "Value", "Reference"],
          ["Terminal value / 2035E EBITDA", f"{term['Terminal value / 2035E EBITDA']:.1f}x", "US pharmaceuticals 15.25x (Damodaran, Jan 2026)"],
          ["Net reinvestment rate, terminal year", f"{term['Net reinvestment rate in the terminal year']:.1%}", "Capex, deals and working capital less D&amp;A, over NOPAT"],
          ["Return on new capital implied by 2.0% growth", f"{term['Return on new capital implied by 2.0% growth']:.0%}", "Growth divided by the reinvestment rate"],
          ["Terminal growth implied by the share price", f"{S['implied_terminal_growth']:.1%}", "Base 2.0%"]]
    story.append(table(tc, [cw * 0.38, cw * 0.12, cw * 0.5]))
    story.append(p(
        "The exit multiple is below the sector average, consistent with a business still absorbing exclusivity losses in 2035. The implied return on new "
        "capital is high, so on that measure the terminal value is generous rather than conservative."))
    story.append(PageBreak())

    # Page 6: valuation
    story.append(p("Valuation", H1))
    story.append(p(
        f"<b>Cost of capital.</b> WACC is {W['wacc_base']:.2%} (range {W['wacc_low']:.2%} to {W['wacc_high']:.2%}), built without Bloomberg: 10-year Treasury "
        f"{W['risk_free_rate']:.2%}; beta {W['beta_base']:.3f} (five-year weekly beta against MSCI ACWI averaged with a 12-company peer beta, Blume adjusted); "
        f"equity risk premium {W['erp_base']:.2%} (Damodaran implied 4.41% and Kroll 5.0% restated to a 10-year basis); pre-tax cost of debt {W['kd_base']:.2%} "
        "(ICE BofA AA yield); market-value weights of 86.5% equity and 13.5% debt. Cost of equity is 8.16%."))
    story.append(p(
        "<b>Cash flows.</b> FCFF = EBIT x (1 - 17% tax) + depreciation and amortisation - capex (3.4% of sales) - licensing and bolt-on deals (5%) - working capital "
        "(19.7% of incremental sales). EBIT is core operating income less amortisation (5.5% of sales) and cash non-core charges. Reported 2025 free cash flow "
        "of USD 17.6 bn (company definition) becomes about USD 12.0 bn of unlevered cash flow after licensing, acquisitions and share-based pay."))
    story.append(p(
        "<b>Timing.</b> Cash flows from Q4 2026 onwards are discounted to 30 September 2026, the date of the debt, cash and share count in the bridge, at mid-period. "
        "The resulting equity value is carried forward 58 days to 27 November 2026 at the cost of equity; no dividend falls in between."))
    br = [["Equity bridge, base case (USD m)", ""]]
    for item in ["PV of Q4 2026E FCFF at 30 Sep 2026", "PV of FCFF 2027E to 2035E", "PV of terminal value", "Enterprise value at 30 Sep 2026",
                 "Less net debt at market value (bonds at fair value)", "Less lease liabilities", "Less non-controlling interests",
                 "Add financial investments", "Equity value at 30 Sep 2026", "Equity value at 27 Nov 2026"]:
        br.append([item, f"{bridge[item]:,.0f}"])
    br.append(["Value per share (USD)", f"{bridge['Value per share (USD)']:.2f}"])
    scn = [["Case", "Value (USD)", "vs price", "Sales 2035E (USD bn)"]]
    for name in ["Bear", "Base", "Bull", "Pluvicto bear only", "Pluvicto bull only"]:
        r = sc.loc[name]
        scn.append([name, f"{r.value_per_share:.0f}", f"{r.upside:+.0%}", f"{r.sales_2035 / 1000:.1f}"])
    scn.append(["Probability-weighted (25/50/25)", f"{S['probability_weighted_value']:.0f}", f"{S['probability_weighted_value'] / S['share_price'] - 1:+.0%}", ""])
    story.append(Table([[table(br, [cw * 0.34, cw * 0.11]), table(scn, [cw * 0.24, cw * 0.09, cw * 0.08, cw * 0.12])]],
                       colWidths=[cw * 0.46, cw * 0.54], style=[("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(Spacer(1, 5))
    sv = [["WACC \\ growth"] + [f"{float(c):.1%}" for c in sens.columns]]
    for i, row in sens.iterrows():
        sv.append([f"{float(i):.2%}"] + [f"{v:.0f}" for v in row.values])
    rv = [["What USD 154.08 implies (base cash flows)", ""]]
    for r in rev.itertuples(index=False):
        low = r.item.lower()
        if "pluvicto" in low or "gap" in low:
            continue
        rv.append([r.item, f"{r.value:.1%}" if ("growth" in low or "wacc" in low) else (f"USD {r.value:.0f}" if "usd" in low else f"{r.value:.1f}")])
    story.append(Table([[table(sv, [cw * 0.12] + [cw * 0.064] * 5), table(rv, [cw * 0.44, cw * 0.09])]],
                       colWidths=[cw * 0.45, cw * 0.55], style=[("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(p("Sensitivity values are USD per share for the base case; every cell is below the share price.", SMALL))
    ki = [["Key input", "Base", "Basis"],
          ["US Pluvicto net price per dose, 2026", "USD 43,500", "List price USD 51,168 (reported) less 15% gross-to-net (analyst assumption)"],
          ["RLT network capacity", "250,000+ doses", "Management statement; global and all RLTs"],
          ["Exclusivity dates", "2029 to 2034 (US)", "Reported, Form 20-F 2025"],
          ["Pipeline peak sales and probabilities", "USD 2 bn per asset", "Management guidance; BIO 2011-2020 (external evidence)"],
          ["Core margin path", "40.5% peak (2029-31)", "Management guidance of 40%+ by 2029"],
          ["Remaining portfolio", "-4% a year", "Analyst assumption; -3.8% in 2026E"],
          ["Terminal growth", "2.0%", "Analyst assumption"]]
    story.append(Spacer(1, 3))
    story.append(table(ki, [cw * 0.32, cw * 0.18, cw * 0.5]))
    story.append(PageBreak())

    # Page 7: risks, catalysts, revisions, conclusion
    story.append(p("Risks, catalysts and model revisions", H1))
    story += bullets([
        f"<b>Pipeline.</b> Novartis expects more than 35 potentially submission-enabling readouts by 2031. The price needs about {S['implied_pipeline_multiple']:.1f} times our named-asset pipeline.",
        "<b>Unmodelled assets and deals.</b> Assets without guidance, Phase I projects and acquisitions could close part of the gap to consensus.",
        f"<b>Discount rate.</b> The price is consistent with our cash flows at a {S['implied_wacc']:.1%} WACC; a lower risk-free rate or risk premium would raise our value.",
        "<b>Exclusivity.</b> Later generic or biosimilar entry for Kisqali, Cosentyx or Kesimpta than the 20-F dates would add value.",
    ])
    cr = [["Catalyst", "Timing", "Supports the view if", "Weakens the view if"]]
    for r in cat.itertuples(index=False):
        cr.append([r.catalyst, r.timing, r.supports_thesis_if, r.invalidates_thesis_if])
    story.append(table(cr, [cw * 0.2, cw * 0.17, cw * 0.315, cw * 0.315], font=6.8))
    story.append(p("Model revisions", H2))
    story.append(p("Corrections made in the November 2026 review, applied in turn (value per share, USD). Rationale in report/Model_Revisions.md.", SMALL))
    rt = [["Step", "Bear", "Base", "Bull"]]
    for r in revs.itertuples(index=False):
        rt.append([r.step, f"{r.bear_value:.1f}", f"{r.base_value:.1f}", f"{r.bull_value:.1f}"])
    story.append(table(rt, [cw * 0.64, cw * 0.12, cw * 0.12, cw * 0.12], font=7))
    story.append(p("Limitations", H2))
    story += bullets([
        "Treatment capacity and site-level manufacturing capacity are not disclosed; both are analyst assumptions tested across scenarios.",
        "Net prices, doses per patient and rest-of-world access are estimates; Medicare Part B claims data could not be downloaded automatically.",
        "Brands outside Pluvicto use growth paths and erosion curves rather than patient models; pipeline peaks read multi-billion as USD 2 bn.",
        "Beta for large-cap pharma is estimated imprecisely (R-squared of 4% to 17%); the WACC range is tested explicitly.",
    ])
    story.append(p("Conclusion", H2))
    story.append(p(
        f"Novartis faces exclusivity losses on its three largest growth brands between 2029 and 2031, and the named pipeline does not replace them in our forecast. "
        f"At USD {S['share_price']:.2f} the market prices growth or a discount rate that our evidence does not support, and even consensus 2035 sales give a value of "
        f"USD {S['consensus_2035_value_per_share']:.0f}. We rate the shares {S['rating']} with a DCF value of USD {S['base_value_per_share']:.0f}. We would revisit the view "
        f"on positive Phase III results for abelacimab, ianalumab or 225Ac-PSMA-617, on delivery of the 2031 guidance, or at a share price below about "
        f"USD {S['base_value_per_share'] / 0.9:.0f}."))
    story.append(Spacer(1, 4))
    story.append(p(
        "Model and data: financial_model/Novartis_Valuation.xlsx (formula-driven, three scenarios; Excel and Python agree to within USD 0.01 per share), notebooks 01 to 04, "
        "data/sources.csv (every input with source and evidence type). Dashboard: novartis-equity-research.streamlit.app. Principal sources: Novartis Form 20-F 2025, "
        "Q4 2025 and Q1 to Q3 2026 interim reports, Meet Novartis Management 2026 presentation and release (19 Nov 2026); FDA (31 Jul 2026); US Treasury; FRED; "
        "A. Damodaran; Kroll; BIO 2021; ACS Cancer Statistics 2026; NEJM 2021 (VISION); Lancet 2024 (PSMAfore).", SMALL))

    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.6 * cm,
                            title="Novartis Equity Research", author="Novartis Equity Research", subject="Novartis AG (NYSE: NVS): equity research report")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Saved {OUT}")


if __name__ == "__main__":
    build()
