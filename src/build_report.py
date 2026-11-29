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

NAVY = colors.HexColor("#0f2747")
BLUE = colors.HexColor("#2a78d6")
RED = colors.HexColor("#e34948")
LIGHT = colors.HexColor("#eef4fd")
RULE = colors.HexColor("#c3c2b7")
INK2 = colors.HexColor("#52514e")

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=14, textColor=NAVY, spaceAfter=4, spaceBefore=0)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=10.5, textColor=NAVY, spaceAfter=2, spaceBefore=6)
BODY = ParagraphStyle("B", parent=ss["Normal"], fontName="Helvetica", fontSize=8.6, leading=11.4, alignment=TA_LEFT, spaceAfter=3)
SMALL = ParagraphStyle("S", parent=BODY, fontSize=7.2, leading=9, textColor=INK2)
BUL = ParagraphStyle("BL", parent=BODY, leftIndent=10, bulletIndent=0, spaceAfter=2)
CELL = ParagraphStyle("C", parent=BODY, fontSize=7.4, leading=9, spaceAfter=0)
CELLB = ParagraphStyle("CB", parent=CELL, fontName="Helvetica-Bold")
WHITE = ParagraphStyle("W", parent=BODY, textColor=colors.white, fontSize=9)
WHITEB = ParagraphStyle("WB", parent=WHITE, fontName="Helvetica-Bold", fontSize=17, leading=20)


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
    canvas.drawString(1.6 * cm, 1.0 * cm, "Novartis AG (NVS) | Independent equity research | Valuation date 27 November 2026")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build():
    S = json.loads((PROC / "model_summary.json").read_text())
    W = json.loads((PROC / "wacc_summary.json").read_text())
    sc = pd.read_csv(PROC / "valuation_scenarios.csv").set_index("scenario")
    fin = {s: pd.read_csv(PROC / f"financial_forecast_{s}.csv", index_col=0) for s in ["base"]}["base"]
    plu = pd.read_csv(PROC / "pluvicto_forecast_base.csv", index_col=0)
    plu.columns = plu.columns.astype(int)
    plu = plu.drop(index="us_binding_constraint").apply(pd.to_numeric)
    hist = pd.read_csv(PROC / "historical_metrics.csv", index_col=0)
    sens = pd.read_csv(PROC / "dcf_sensitivity_wacc_growth.csv", index_col=0)
    bridge = pd.read_csv(PROC / "dcf_bridge_base.csv").set_index("item")["value"]
    rev = pd.read_csv(PROC / "reverse_dcf.csv")
    req = pd.read_csv(PROC / "pluvicto_5bn_requirements.csv").set_index("year")
    val = pd.read_csv(PROC / "pluvicto_validation.csv").set_index("item")["value"]
    cat = pd.read_csv(DATA / "catalysts.csv")
    clin = pd.read_csv(DATA / "clinical_evidence.csv")

    mcap = S["share_price"] * 1888.6
    ev_mkt = mcap + 34370 + 1961 + 336 - 1600
    story = []
    cw = A4[0] - 3.2 * cm

    # Page 1: investment summary
    hero = Table([[Paragraph("Novartis AG (NYSE: NVS)", WHITEB), Paragraph("<b>Rating: SELL</b>", ParagraphStyle("r", parent=WHITE, fontSize=12, alignment=2))],
                  [Paragraph("From clinical efficacy to commercial value: a capacity-constrained Pluvicto forecast and DCF valuation", WHITE),
                   Paragraph(f"Price target USD {S['price_target']} | Price USD {S['share_price']:.2f} | {S['upside_to_target']:+.0%}", ParagraphStyle("r2", parent=WHITE, alignment=2))]],
                 colWidths=[cw * 0.62, cw * 0.38])
    hero.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                              ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story += [hero, Spacer(1, 6)]
    facts = [
        ["Valuation date", "27 Nov 2026", "Market cap", f"USD {mcap / 1000:,.0f} bn", "Base value / share", f"USD {S['base_value_per_share']:.2f}"],
        ["Shares outstanding", "1,888.6 m", "Enterprise value (market)", f"USD {ev_mkt / 1000:,.0f} bn", "Bear / bull value", f"USD {S['bear_value']:.0f} / {S['bull_value']:.0f}"],
        ["WACC", f"{W['wacc_base']:.2%}", "EV / 2026E core op. income", f"{ev_mkt / fin.loc[2026, 'core_operating_income']:.1f}x", "Implied terminal growth", f"{S['implied_terminal_growth']:.1%}"],
        ["Credit rating", "Aa3 / AA-", "Net debt (30 Sep 2026)", "USD 37.4 bn", "Pluvicto value / share", f"USD {S['pluvicto_value_per_share']:.0f}"],
    ]
    t = Table([[Paragraph(c, CELLB if j % 2 == 0 else CELL) for j, c in enumerate(r)] for r in facts], colWidths=[cw / 6] * 6)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("LINEBELOW", (0, 0), (-1, -2), 0.3, colors.white),
                           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    story += [t, Spacer(1, 6)]
    story.append(p("Investment summary", H1))
    story.append(p(
        f"We initiate on Novartis with a <b>SELL</b> rating and a price target of <b>USD {S['price_target']}</b>, "
        f"{abs(S['upside_to_target']):.0%} below the USD {S['share_price']:.2f} close on 27 November 2026. The target is our base-case DCF value. "
        "Pluvicto, Novartis's PSMA-targeted radioligand therapy, is clinically proven and still growing outside the US, but our patient and capacity model "
        "shows that management's USD 5 bn+ peak sales ambition requires a bull case. More importantly, Pluvicto is too small to carry the share price, "
        "which already discounts a near-complete replacement of the sales Novartis loses when Kisqali, Cosentyx and Kesimpta lose US exclusivity between 2029 and 2031."))
    story += bullets([
        "<b>US Pluvicto sales have stalled.</b> After rising 75% in Q4 2025 on the pre-taxane label, US sales held at USD 491-506 m in each of the four quarters to Q3 2026. "
        "Manufacturing has spare capacity, so the limit is treatment capacity: sites, nuclear medicine staff and referrals.",
        f"<b>USD 5 bn is a bull case.</b> Our base case peaks at USD {S['pluvicto_peak_base'] / 1000:.1f} bn in 2032. Reaching USD 5 bn in 2031 needs about "
        f"{round(req.loc[2031, 'required_us_doses'], -3):,.0f} US doses a year against about {round(req.loc[2031, 'base_us_doses'], -3):,.0f} in our base case.",
        f"<b>Pluvicto is worth about USD {S['pluvicto_value_per_share']:.0f} a share</b> ({S['pluvicto_share_of_value']:.0%} of our value). Moving Pluvicto alone from bear to bull changes the "
        f"value by USD {sc.loc['Pluvicto bull only', 'value_per_share'] - sc.loc['Pluvicto bear only', 'value_per_share']:.0f}.",
        f"<b>The price already assumes success.</b> USD {S['share_price']:.2f} requires {S['implied_terminal_growth']:.1%} growth for ever after 2035 (base 2.0%), "
        f"or risk-adjusted pipeline sales {S['implied_pipeline_multiple']:.1f} times our base path.",
    ])
    story.append(img("valuation_football_field.png", 15.5))
    kt = [["USD m", "2025A", "2026E", "2027E", "2028E", "2031E", "2035E"]]
    hs = 54532
    kt.append(["Net sales", f"{hs:,.0f}"] + [f"{fin.loc[y, 'net_sales']:,.0f}" for y in [2026, 2027, 2028, 2031, 2035]])
    kt.append(["Core operating income", "21,889"] + [f"{fin.loc[y, 'core_operating_income']:,.0f}" for y in [2026, 2027, 2028, 2031, 2035]])
    kt.append(["Free cash flow to the firm", "11,953*"] + [f"{fin.loc[y, 'fcff']:,.0f}" for y in [2026, 2027, 2028, 2031, 2035]])
    kt.append(["Pluvicto net sales", "1,994"] + [f"{plu.loc['total_revenue', y]:,.0f}" for y in [2026, 2027, 2028, 2031, 2035]])
    story.append(table(kt, [cw * 0.28] + [cw * 0.12] * 6))
    story.append(p("*2025A unlevered free cash flow after licensing and acquisitions (reconciled on page 5). Sources: Novartis 2025 Form 20-F, Q3 2026 report; author's estimates.", SMALL))
    story.append(PageBreak())

    # Page 2: business and industry
    story.append(p("Business and industry", H1))
    story.append(p(
        "Novartis is a pure-play innovative medicines company after separating Alcon (2019) and Sandoz (2023). 2025 net sales were USD 54.5 bn, "
        "up 8% (FY2023: USD 45.4 bn), with a core operating margin of 40.1%. Growth came from in-house launches: between 2023 and 2025 Kisqali added "
        "USD 2.7 bn, Kesimpta USD 2.3 bn, Cosentyx USD 1.7 bn, Pluvicto USD 1.0 bn and Scemblix USD 0.9 bn, more than offsetting generic erosion of "
        "Promacta and Tasigna. 2026 is the exclusivity trough: US generic Entresto (mid-2025) cut 9M 2026 Entresto sales by 44% and group sales grew only 2%."))
    hm = [["", "FY2023", "FY2024", "FY2025", "9M 2026"]]
    labels = {"net_sales": ("Net sales (USD m)", "{:,.0f}"), "sales_growth": ("Sales growth", "{:.1%}"), "operating_margin_ifrs": ("IFRS operating margin", "{:.1%}"),
              "core_operating_margin": ("Core operating margin", "{:.1%}"), "rd_intensity": ("R&amp;D / sales", "{:.1%}"), "capex_intensity": ("Capex / sales", "{:.1%}"),
              "fcf_margin": ("FCF margin (company definition)", "{:.1%}"), "roic": ("ROIC", "{:.1%}"), "net_debt_to_ebitda": ("Net debt / EBITDA (x)", "{:.2f}")}
    for k, (lab, f) in labels.items():
        hm.append([lab] + ["" if pd.isna(hist.loc[k, c]) else f.format(hist.loc[k, c]) for c in ["fy2023", "fy2024", "fy2025", "nine_m_2026"]])
    story.append(table(hm, [cw * 0.36, cw * 0.16, cw * 0.16, cw * 0.16, cw * 0.16]))
    story.append(p(
        "<b>IFRS versus core.</b> The 9M 2026 IFRS operating margin fell to 25.8% because of a USD 1.9 bn impairment of del-desiran, acquired with Avidity "
        "Biosciences for about USD 12 bn in February 2026, while the core margin held at 40.1%. Our DCF uses core operating income less amortization and cash "
        "non-core charges, so the two definitions are never mixed. <b>Leverage</b> rose from USD 21.9 bn of net debt at end-2025 to USD 37.4 bn after Avidity, "
        "the USD 9.1 bn dividend and USD 4.7 bn of buybacks; at about 1.6x trailing core EBITDA it remains comfortable for an AA- credit."))
    story.append(p("Management outlook and the exclusivity cliff", H2))
    story.append(p(
        "On 19 November 2026 Novartis guided to a +5% constant-currency sales CAGR for 2026-2031 and a return to a 40%+ core margin by 2029, and raised peak "
        "guidance for Kesimpta (USD 8 bn), Scemblix and Leqvio (USD 5 bn each). Nine in-market assets, including Pluvicto, carry USD 3-10 bn peak potential. "
        "The 2025 Form 20-F lists US exclusivity expiring in 2029 for Cosentyx and 2031 for Kisqali and Kesimpta. In our base case those three brands fall from "
        "USD 24.6 bn of sales in 2030 to USD 6.4 bn in 2035, close to the USD 23.9 bn to 7.2 bn reported from the investor event. Our base CAGR to 2031 is "
        f"{S['sales_cagr_2026_2031_base']:.1%}, below guidance, and sales decline after 2031 despite a risk-adjusted pipeline reaching USD 16 bn by 2035."))
    story.append(img("group_revenue_base.png", 14.5))
    story.append(p("Radiopharmaceutical landscape", H2))
    story.append(p(
        "To our knowledge Pluvicto remains the only PSMA radioligand therapy approved in the US. Curium's Lu-177 PSMA-I&amp;T met its ECLIPSE primary endpoint in November 2024; we found "
        "no approval yet and assume competing RLTs take 10% of demand by 2030 (5-20% across scenarios). Novartis's moat is its supply chain: three operating "
        "US sites with more than 250,000 doses of capacity, more than 99% of doses delivered on the planned day, and new sites in Denton, Texas (operational 2028) "
        "and Winter Park, Florida. Novartis's own actinium-based AAA817 is in development for prostate cancer."))
    story.append(PageBreak())

    # Page 3: clinical and patient market
    story.append(p("Clinical evidence and the addressable patient population", H1))
    ct = [["Trial", "Setting", "N", "rPFS HR", "Overall survival", "Status"]]
    for r in clin.itertuples(index=False):
        ct.append([r.trial, r.setting, f"{r.patients_randomised:,}", str(r.rpfs_hazard_ratio), r.os_result, r.regulatory_status])
    story.append(table(ct, [cw * 0.1, cw * 0.25, cw * 0.06, cw * 0.13, cw * 0.28, cw * 0.18]))
    story.append(p(
        "<b>Clinical reading.</b> Each trial moved Pluvicto into an earlier, larger population. VISION established a clear survival benefit in the last line. "
        "PSMAfore doubled the rPFS but its final overall survival was not significant (HR 0.91) because 60% of control patients crossed over. PSMAddition "
        "(1,144 patients) cut the risk of progression or death by 28% in hormone-sensitive disease, with an immature survival trend (HR 0.80)."))
    story.append(p(
        "<b>Commercial reading.</b> A 28% reduction in hazard is not a 28% gain in revenue, survival time or uptake. In mHSPC Pluvicto is added to ARPI-based "
        "regimens that urologists already prescribe, requires PSMA PET and a nuclear medicine referral, and is given over up to six cycles. Adoption, not "
        "efficacy, is the swing factor."))
    story.append(p("Patient funnel (US, base case)", H2))
    fn = [["", "2026E", "2027E", "2029E", "2031E"],
          ["New mCRPC patients"] + [f"{plu.loc['us_mcrpc_incident', y]:,.0f}" for y in [2026, 2027, 2029, 2031]],
          ["Eligible mCRPC (PSMA+, fit, less earlier mHSPC-treated)"] + [f"{plu.loc['us_mcrpc_eligible', y]:,.0f}" for y in [2026, 2027, 2029, 2031]],
          ["mCRPC uptake"] + [f"{plu.loc['us_mcrpc_uptake', y]:.0%}" for y in [2026, 2027, 2029, 2031]],
          ["New mHSPC patients"] + [f"{plu.loc['us_mhspc_incident', y]:,.0f}" for y in [2026, 2027, 2029, 2031]],
          ["Eligible mHSPC (PSMA+, suitable)"] + [f"{plu.loc['us_mhspc_eligible', y]:,.0f}" for y in [2026, 2027, 2029, 2031]],
          ["mHSPC uptake"] + [f"{plu.loc['us_mhspc_uptake', y]:.0%}" for y in [2026, 2027, 2029, 2031]],
          ["US dose demand"] + [f"{plu.loc['us_dose_demand', y]:,.0f}" for y in [2026, 2027, 2029, 2031]]]
    story.append(table(fn, [cw * 0.44] + [cw * 0.14] * 4))
    story.append(p(
        "Sources: 333,830 new US prostate cancer cases in 2026 (ACS); 42,970 incident mCRPC cases modelled for 2020 (Scher et al., PLoS One 2015), grown 1.5% a year; "
        "6.8% of new cases metastatic at diagnosis (CEBP 2023) plus about 18,000 men who develop metastases after local treatment; 87% PSMA-positive at VISION "
        "screening; real-world median of 3 to 4 doses per patient (PRECISION, PSMA-REACH, US cohorts). Patients treated in mHSPC are removed from the mCRPC pool two "
        "years later so nobody is counted twice. 2026 uptake is calibrated to reported US sales.", SMALL))
    story.append(img("pluvicto_quarterly_sales.png", 13.5))
    story.append(PageBreak())

    # Page 4: revenue forecast
    story.append(p("Capacity-constrained revenue forecast", H1))
    story.append(p(
        "Delivered doses each year are the lowest of dose demand, US treatment capacity and the manufacturing capacity available to Pluvicto. Revenue is delivered "
        f"doses times the net price (USD {plu.loc['us_net_price', 2026]:,.0f} per dose in the US in 2026, after an assumed 15% gross-to-net on the USD 51,168 list price; "
        "USD 20,000 outside the US). Treatment capacity is not disclosed; we set it at 48,000 US doses in 2026, just above the observed run rate, and grow it 10% a "
        "year in the base case (5% bear, 18% bull). Manufacturing uses Novartis's >250,000-dose network at 80% utilisation and an 80% Pluvicto allocation, plus "
        "the Texas and Florida sites."))
    story.append(img("pluvicto_capacity_base.png", 14))
    story.append(p(
        "<b>Findings.</b> Manufacturing never binds: Pluvicto can draw on more than twice the doses the base case needs, so new plants alone do not add revenue. "
        "Treatment capacity binds in 2027 as mHSPC demand arrives on top of a flat mCRPC business, and in the bull case it binds every year from 2027 to 2030 "
        "and caps the upside. Pluvicto reaches "
        f"USD {plu.loc['total_revenue', 2031] / 1000:.1f} bn in 2031 and peaks at USD {S['pluvicto_peak_base'] / 1000:.1f} bn in 2032 before US exclusivity loss (2034) and a "
        "possible Medicare price reset (from 2033)."))
    v1 = [["Validation (calibrate on FY2025, test on 9M 2026)", ""],
          ["Uptake on the time-weighted 2025 eligible pool", f"{val['Uptake on the time-weighted eligible pool, 2025']:.1%}"],
          ["Predicted 9M 2026 US sales (USD m)", f"{val['Predicted 9M 2026 US sales (USD m)']:,.0f}"],
          ["Reported 9M 2026 US sales (USD m)", f"{val['Actual 9M 2026 US sales (USD m)']:,.0f}"],
          ["Error", f"{val['Prediction error']:+.1%}"]]
    v2 = [["What USD 5 bn requires (70% US)", "2029", "2031", "2033"],
          ["US doses needed"] + [f"{req.loc[y, 'required_us_doses']:,.0f}" for y in [2029, 2031, 2033]],
          ["US doses, base case"] + [f"{req.loc[y, 'base_us_doses']:,.0f}" for y in [2029, 2031, 2033]],
          ["Rest-of-world doses needed"] + [f"{req.loc[y, 'required_row_doses']:,.0f}" for y in [2029, 2031, 2033]],
          ["Rest-of-world doses, base"] + [f"{req.loc[y, 'base_row_doses']:,.0f}" for y in [2029, 2031, 2033]]]
    story.append(Table([[table(v1, [cw * 0.33, cw * 0.12]), table(v2, [cw * 0.25, cw * 0.08, cw * 0.08, cw * 0.08])]],
                       colWidths=[cw * 0.47, cw * 0.53], style=[("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(Spacer(1, 4))
    story.append(img("pluvicto_revenue_scenarios.png", 13))
    story.append(p(
        "Scenarios change the drivers, not the total: bear assumes 15% peak mHSPC uptake, 3.3 doses per mCRPC patient, -3% annual US price, 20% loss to "
        "competitors and 5% capacity growth; bull assumes 35% mHSPC uptake, 4.0 doses, +1% price, 5% competitive loss and 18% capacity growth.", SMALL))
    story.append(PageBreak())

    # Page 5: valuation
    story.append(p("Valuation", H1))
    story.append(p(
        f"<b>Cost of capital.</b> WACC is {W['wacc_base']:.2%} (range {W['wacc_low']:.2%} to {W['wacc_high']:.2%}), built without Bloomberg: 10-year Treasury "
        f"{W['risk_free_rate']:.2%}; beta {W['beta_base']:.3f} (Novartis's five-year weekly beta against MSCI ACWI averaged with a 12-company peer bottom-up beta, "
        f"Blume adjusted); equity risk premium {W['erp_base']:.2%} (average of Damodaran's 4.41% implied premium and Kroll's 5.0% restated to a 10-year basis); "
        f"pre-tax cost of debt {W['kd_base']:.2%} (ICE BofA AA yield); market-value weights 86.5% equity, 13.5% debt."))
    story.append(p(
        "<b>Cash flows.</b> FCFF = EBIT x (1 - 17% tax) + depreciation and amortization - capex (3.4% of sales) - licensing and bolt-on deals (5%) - working capital "
        "(19.7% of incremental sales). EBIT is core operating income less amortization (5.5% of sales) and cash non-core charges. Company-defined FCF of USD 17.6 bn "
        "in 2025 becomes about USD 12.0 bn of unlevered FCF after adding back after-tax interest and deducting USD 5.1 bn of licensing and acquisitions and USD 1.1 bn of "
        "share-based pay. Cash flows are discounted mid-year from 27 November 2026; terminal growth is 2.0% after 2035."))
    br = [["Equity bridge, base case (USD m)", ""]]
    for item in ["Q4 2026E free cash flow to the firm", "PV of FCFF 2027E to 2035E", "PV of terminal value", "Enterprise value",
                 "Less net debt at market value (bonds at fair value)", "Less lease liabilities", "Less non-controlling interests",
                 "Add financial investments", "Equity value"]:
        br.append([item, f"{bridge[item]:,.0f}"])
    br.append(["Value per share (USD)", f"{bridge['Value per share (USD)']:.2f}"])
    scn = [["Scenario", "Value (USD)", "vs price", "Sales CAGR 26-31", "Pluvicto peak (USD bn)"]]
    for name in ["Bear", "Base", "Bull", "Pluvicto bear only", "Pluvicto bull only"]:
        r = sc.loc[name]
        scn.append([name, f"{r.value_per_share:.0f}", f"{r.upside:+.0%}", f"{r.sales_cagr_2026_2031:.1%}", f"{r.pluvicto_peak / 1000:.1f}"])
    scn.append(["Probability-weighted (25/50/25)", f"{S['probability_weighted_value']:.0f}", f"{S['probability_weighted_value'] / S['share_price'] - 1:+.0%}", "", ""])
    story.append(Table([[table(br, [cw * 0.33, cw * 0.12]), table(scn, [cw * 0.19, cw * 0.08, cw * 0.07, cw * 0.09, cw * 0.1])]],
                       colWidths=[cw * 0.47, cw * 0.53], style=[("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(Spacer(1, 5))
    sv = [["WACC \\ terminal growth"] + [f"{float(c):.1%}" for c in sens.columns]]
    for i, row in sens.iterrows():
        sv.append([f"{float(i):.2%}"] + [f"{v:.0f}" for v in row.values])
    rv = [["Reverse DCF: what USD 154.08 implies", ""]]
    for r in rev.itertuples(index=False):
        rv.append([r.item, f"{r.value:.1%}" if "growth" in r.item.lower() else f"{r.value:.1f}"])
    story.append(Table([[table(sv, [cw * 0.13] + [cw * 0.066] * 5), table(rv, [cw * 0.42, cw * 0.08])]],
                       colWidths=[cw * 0.47, cw * 0.53], style=[("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(p("Sensitivity values are USD per share for the base case.", SMALL))
    ff = [["Base case (USD m)", "2026E", "2027E", "2029E", "2031E", "2033E", "2035E"]]
    for key, lab, fmt in [("net_sales", "Net sales", "{:,.0f}"), ("core_margin", "Core operating margin", "{:.1%}"), ("ebit", "EBIT", "{:,.0f}"),
                          ("nopat", "NOPAT", "{:,.0f}"), ("bd_reinvestment", "Licensing and bolt-on deals", "{:,.0f}"), ("fcff", "Free cash flow to the firm", "{:,.0f}")]:
        ff.append([lab] + [fmt.format(fin.loc[y, key]) for y in [2026, 2027, 2029, 2031, 2033, 2035]])
    story.append(Spacer(1, 4))
    story.append(table(ff, [cw * 0.28] + [cw * 0.12] * 6))
    story.append(p(
        f"<b>Interpretation.</b> Terminal value is {S['terminal_share_of_ev']:.0%} of enterprise value, so the valuation is a judgement on what Novartis earns "
        "after its patent cliff. Only the bull case (USD 163) or a combination of the lowest WACC and 3% terminal growth reaches the share price. Raising the core "
        f"margin cannot close the gap: it would take about {rev.iloc[1]['value']:.0f} percentage points in every year. The market is effectively paying for a pipeline about "
        f"{S['implied_pipeline_multiple']:.1f} times our risk-adjusted path, a bet on Phase II and III results that are not yet known, rather than on Pluvicto."))
    story.append(PageBreak())

    # Page 6: catalysts, risks, conclusion
    story.append(p("Catalysts, risks and conclusion", H1))
    cr = [["Catalyst", "Timing", "Supports SELL if", "Invalidates SELL if"]]
    for r in cat.itertuples(index=False):
        cr.append([r.catalyst, r.timing, r.supports_thesis_if, r.invalidates_thesis_if])
    story.append(table(cr, [cw * 0.2, cw * 0.17, cw * 0.315, cw * 0.315], font=7))
    story.append(p("Key risks to the SELL rating", H2))
    story += bullets([
        "<b>Pipeline delivery.</b> Novartis guides to 35+ potentially submission-enabling readouts by 2031 and ten late-stage assets with multi-billion-dollar peak guidance. Two or three large wins would close much of the gap to the share price.",
        "<b>Faster treatment-site growth.</b> If US capacity grows at 18% a year and mHSPC adoption reaches 35%, Pluvicto peaks at about USD 7 bn (bull case), adding about USD 6 a share.",
        "<b>Capital allocation.</b> Large acquisitions or continued buybacks funded by debt could bridge the post-2030 gap faster than organic launches.",
        "<b>Valuation regime.</b> Defensive large-cap pharma can trade on yield and stability for long periods regardless of DCF value.",
    ])
    story.append(p("Limitations", H2))
    story += bullets([
        "Treatment capacity is inferred from the four-quarter US sales plateau, which could also reflect demand saturation. The scenarios bracket both readings.",
        "Net prices, doses per patient and rest-of-world access are estimates; Medicare Part B claims data (data.cms.gov) block automated download, so utilisation is taken from Novartis's reported US sales.",
        "Brand forecasts outside Pluvicto use growth paths and generic erosion curves rather than patient models; the pipeline is a single risk-adjusted line.",
        "Beta for large-cap pharma is estimated imprecisely (R-squared of 4% to 17%); the WACC range is tested explicitly.",
    ])
    story.append(p("Conclusion", H2))
    story.append(p(
        f"Pluvicto is a genuine clinical and commercial success, but its growth is now limited by how fast the US treatment system can absorb patients, and even "
        f"our bull case adds only modestly to a company whose value rests on replacing USD 17 bn of expiring sales. At USD {S['share_price']:.2f} the market already "
        f"prices a successful replacement. We rate Novartis <b>SELL</b> with a price target of <b>USD {S['price_target']}</b>. We would revisit the call if US Pluvicto "
        "sales exceed USD 0.65 bn in a quarter during 2027, if late-stage readouts lift the risk-adjusted pipeline well above USD 16 bn by 2035, or if the shares fall "
        "towards USD 120."))
    story.append(Spacer(1, 6))
    story.append(p(
        "Model and data: financial_model/Novartis_Valuation.xlsx (Excel, formula-driven, three scenarios; Excel and Python agree to within USD 0.01 per share), "
        "notebooks 01-04, data/sources.csv (every input with source, page and evidence type). Interactive dashboard: novartis-equity-research.streamlit.app. "
        "Principal sources: Novartis 2025 Form 20-F, Q4 2025 and Q1-Q3 2026 interim reports, media releases of 19 Nov 2026 and 25 Feb 2026; FDA approval notice "
        "(31 Jul 2026); US Treasury; FRED; A. Damodaran; Kroll; ACS Cancer Statistics 2026; NEJM 2021 (VISION); Lancet 2024 and Annals of Oncology 2025 (PSMAfore).", SMALL))

    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.6 * cm,
                            title="Novartis AG (NVS): Equity Research", author="Novartis equity research project")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Saved {OUT}")


if __name__ == "__main__":
    build()
