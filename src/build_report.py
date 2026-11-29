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
    canvas.drawString(1.6 * cm, 1.0 * cm, "Novartis Equity Research | Independent research for educational purposes; not personalised investment advice")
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
    rev = pd.read_csv(PROC / "reverse_dcf.csv").set_index("item")["value"]
    req = pd.read_csv(PROC / "pluvicto_5bn_requirements.csv").set_index("year")
    val = pd.read_csv(PROC / "pluvicto_validation.csv").set_index("item")["value"]
    cons = pd.read_csv(PROC / "consensus_comparison.csv")
    term = pd.read_csv(PROC / "terminal_checks.csv").set_index("item")["value"]
    ronic = pd.read_csv(PROC / "terminal_ronic_sensitivity.csv")
    revs = pd.read_csv(PROC / "model_revisions_bridge.csv")
    pipe_in = pd.read_csv(DATA / "pipeline_assets.csv")
    pipe = pd.read_csv(PROC / "pipeline_forecast_base.csv", index_col=0)
    cat = pd.read_csv(DATA / "catalysts.csv")
    clin = pd.read_csv(DATA / "clinical_evidence.csv")

    price, fair = S["share_price"], S["base_value_per_share"]
    ret = fair / price - 1
    gap = price - fair
    plu_range = S["pluvicto_bull_only_value"] - S["pluvicto_bear_only_value"]
    mcap = price * 1888.6
    ev_mkt = mcap + 34370 + 1961 + 336 - 1600
    cons_2035 = S["consensus_2035_total_bn"]
    decline = (S["three_brands_2030"] - S["three_brands_2035"]) / 1000
    gap_2035 = cons_2035 - S["sales_2035_base"] / 1000
    story = []
    cw = A4[0] - 3.2 * cm

    def bn(v_m, dp=1):
        return f"${v_m / 1000:,.{dp}f}bn"

    # 1. Investment summary
    story.append(p("Novartis Equity Research", TITLE))
    story.append(p("Novartis AG (NYSE: NVS), pharmaceuticals. Prices as of 27 November 2026; balance sheet as of 30 September 2026. "
                   "All figures are in US dollars.", SUBT))
    facts = [
        ["Share price", f"${price:.2f}", "Base-case DCF fair value", f"${fair:.0f}", "Implied downside", f"{ret:.0%}"],
        ["Model view", S["rating"], "Bear / bull value", f"${S['bear_value']:.0f} / ${S['bull_value']:.0f}", "WACC", f"{W['wacc_base']:.2%}"],
        ["Market capitalisation", f"${mcap / 1000:,.0f}bn", "Net debt, 30 Sep 2026", "$37.4bn", "Growth implied by the price", f"{S['implied_terminal_growth']:.1%}"],
    ]
    t = Table([[Paragraph(c, CELLB if j % 2 == 0 else CELL) for j, c in enumerate(r)] for r in facts], colWidths=[cw / 6] * 6)
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.4, RULE), ("LINEBELOW", (0, 0), (-1, -2), 0.3, RULE),
                           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    story += [t, Spacer(1, 6)]
    story.append(p("Investment summary", H1))
    story.append(p(
        f"On base-case assumptions the model values Novartis at ${fair:.0f} per share, {abs(ret):.0%} below the share price of ${price:.2f}. "
        f"The model's conclusion is therefore {S['rating']}, subject to the assumptions set out in this report."))
    story.append(p(
        f"The valuation depends mainly on what happens after 2030. Kisqali, Cosentyx and Kesimpta lose US exclusivity between 2029 and 2031, and "
        f"their combined sales fall from {bn(S['three_brands_2030'])} in 2030 to {bn(S['three_brands_2035'])} in 2035 in the base case. "
        f"Thirteen named pipeline assets add {bn(S['pipeline_2035_base'])} of risk-adjusted sales by 2035. Group sales reach "
        f"{bn(S['sales_2035_base'])} in 2035, against published consensus of about ${cons_2035:.0f}bn."))
    story.append(p(
        f"Pluvicto, the subject of the detailed revenue model, does not change the conclusion. Its bear and bull cases move group value by "
        f"${plu_range:.0f} per share, while the gap to the share price is ${gap:.0f}."))
    story.append(p(
        f"The reverse DCF shows what would bring the value up to the price: {S['implied_terminal_growth']:.1%} perpetual growth after 2035 or a "
        f"{S['implied_wacc']:.1%} WACC, each with the other assumptions held constant. With 2035 sales lifted to consensus, the value is "
        f"${S['consensus_2035_value_per_share']:.0f}."))
    story.append(img("valuation_football_field.png", 15.5))
    kt = [["$m", "2025A", "2026E", "2027E", "2028E", "2031E", "2035E"]]
    kt.append(["Net sales", "54,532"] + [f"{fin.loc[y, 'net_sales']:,.0f}" for y in [2026, 2027, 2028, 2031, 2035]])
    kt.append(["Core operating income", "21,889"] + [f"{fin.loc[y, 'core_operating_income']:,.0f}" for y in [2026, 2027, 2028, 2031, 2035]])
    kt.append(["Free cash flow to the firm", "11,953*"] + [f"{fin.loc[y, 'fcff']:,.0f}" for y in [2026, 2027, 2028, 2031, 2035]])
    kt.append(["Pluvicto net sales", "1,994"] + [f"{plu.loc['total_revenue', y]:,.0f}" for y in [2026, 2027, 2028, 2031, 2035]])
    story.append(table(kt, [cw * 0.28] + [cw * 0.12] * 6))
    story.append(p("2025A is reported (Form 20-F 2025). *Unlevered free cash flow after licensing and acquisitions, reconciled in section 6. "
                   "Estimates are the author's.", SMALL))
    story.append(PageBreak())

    # 2. Business performance and market expectations
    story.append(p("Business performance and market expectations", H1))
    story.append(p(
        "Novartis is growing through the largest loss of exclusivity in its history. The model is close to consensus until 2030 and well below it after 2031."))
    story.append(p(
        "Reported net sales rose from $45.4bn in 2023 to $54.5bn in 2025, with a core operating margin of 40.1% in 2025. In-house launches drove the "
        "growth: between 2023 and 2025 Kisqali added $2.7bn of sales, Kesimpta $2.3bn, Cosentyx $1.7bn, Pluvicto $1.0bn and Scemblix $0.9bn. "
        "US generic competition cut Entresto sales by 44% in the first nine months of 2026."))
    hm = [["", "2023A", "2024A", "2025A", "9M 2026A"]]
    labels = {"net_sales": ("Net sales ($m)", "{:,.0f}"), "sales_growth": ("Sales growth", "{:.1%}"), "operating_margin_ifrs": ("IFRS operating margin", "{:.1%}"),
              "core_operating_margin": ("Core operating margin", "{:.1%}"), "rd_intensity": ("R&amp;D / sales", "{:.1%}"), "capex_intensity": ("Capex / sales", "{:.1%}"),
              "fcf_margin": ("Free cash flow margin (company definition)", "{:.1%}"), "roic": ("Return on invested capital", "{:.1%}"),
              "net_debt_to_ebitda": ("Net debt / EBITDA (x)", "{:.2f}")}
    for k, (lab, f) in labels.items():
        hm.append([lab] + ["" if pd.isna(hist.loc[k, c]) else f.format(hist.loc[k, c]) for c in ["fy2023", "fy2024", "fy2025", "nine_m_2026"]])
    story.append(table(hm, [cw * 0.40, cw * 0.15, cw * 0.15, cw * 0.15, cw * 0.15]))
    story.append(p("Reported figures from the Form 20-F 2025 and the Q3 2026 interim report. Core measures are non-IFRS.", SMALL))
    story.append(p(
        "The IFRS operating margin fell to 25.8% in the first nine months of 2026 after a $1.9bn impairment of del-desiran, acquired with Avidity "
        "Biosciences, while the core margin held at 40.1%. The cash flow forecast starts from core operating income and deducts amortisation and cash "
        "non-core charges, so the two measures are not mixed. Net debt rose from $21.9bn at the end of 2025 to $37.4bn after the Avidity acquisition, "
        "the dividend and share buybacks."))
    story.append(p("Guidance, consensus and the model", H2))
    story.append(p(
        f"Management guides to sales growth of 5% a year at constant currency from 2026 to 2031, a core margin of 40% or more by 2029 and mid-single-digit "
        f"growth after 2031. The model grows sales at {S['sales_cagr_2026_2031_base']:.1%} a year to 2031. The consensus figures below are Bloomberg "
        "consensus as of 27 October 2026, as reproduced by Novartis on slide 15 of its Meet Novartis Management presentation (19 November 2026). They "
        "were taken from that public presentation, not from a Bloomberg Terminal."))
    cc = [["$bn", "Consensus 2030", "Model 2030", "Consensus 2035", "Model 2035"]]
    for line in ["Kisqali", "Kesimpta", "Cosentyx", "Rest of portfolio", "Total net sales"]:
        r30 = cons[(cons.year == 2030) & (cons.line == line)].iloc[0]
        r35 = cons[(cons.year == 2035) & (cons.line == line)].iloc[0]
        cc.append([line, f"{r30.consensus_usd_bn:.1f}", f"{r30.model_base_usd_bn:.1f}", f"{r35.consensus_usd_bn:.1f}", f"{r35.model_base_usd_bn:.1f}"])
    story.append(table(cc, [cw * 0.32] + [cw * 0.17] * 4))
    story.append(p(
        f"Most of the ${gap_2035:.1f}bn gap in 2035 sits in the rest of the portfolio. Section 5 explains why the model's narrower pipeline coverage is "
        "a likely cause. The model also erodes Kisqali faster after its 2031 exclusivity loss than consensus does."))
    story.append(img("group_revenue_base.png", 14.5))
    story.append(PageBreak())

    # 3. Clinical evidence and commercial opportunity
    story.append(p("Clinical evidence and commercial opportunity", H1))
    story.append(p(
        "Each Phase III trial moved Pluvicto into an earlier and larger group of patients. The commercial question is now uptake rather than efficacy."))
    ct = [["Trial", "Setting", "N", "rPFS HR", "Overall survival", "US approval"]]
    for r in clin.itertuples(index=False):
        ct.append([r.trial, r.setting, f"{r.patients_randomised:,}", str(r.rpfs_hazard_ratio), r.os_result, r.regulatory_status])
    story.append(table(ct, [cw * 0.1, cw * 0.24, cw * 0.06, cw * 0.12, cw * 0.31, cw * 0.17]))
    story.append(p("Sources: Sartor et al., NEJM 2021 (VISION); Morris et al., Lancet 2024, and final analysis, Annals of Oncology 2025 (PSMAfore); "
                   "FDA approval notice, 31 July 2026 (PSMAddition).", SMALL))
    story.append(p(
        "VISION showed a statistically significant survival benefit in heavily pretreated patients (hazard ratio 0.62). PSMAfore improved "
        "radiographic progression-free survival before chemotherapy (hazard ratio 0.41), but the final overall survival result was not statistically "
        "significant (hazard ratio 0.91). Sixty per cent of control patients crossed over to Pluvicto, which makes the survival comparison difficult to "
        "interpret. An exploratory crossover-adjusted analysis gave a hazard ratio of 0.59, but such adjustments depend on strong assumptions and do not "
        "establish that crossover caused the non-significant result. PSMAddition reduced the rate of progression or death in hormone-sensitive disease "
        "(hazard ratio 0.72); its survival data are immature."))
    story.append(p(
        "A hazard ratio of 0.72 means that the rate of radiographic progression or death was about 28% lower in the Pluvicto arm during follow-up, "
        "assuming proportional hazards. It does not mean that 28% more patients benefit, or that sales rise by 28%. My commercial reading is that adoption "
        "in hormone-sensitive disease depends on urologists ordering PSMA PET scans and referring patients to nuclear medicine, because Pluvicto is added "
        "to treatment they already prescribe."))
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
        "External evidence: 333,830 new US prostate cancer cases in 2026 (American Cancer Society); 42,970 incident mCRPC cases modelled for 2020 "
        "(Scher et al., 2015), grown at 1.5% a year; 6.8% of new cases metastatic at diagnosis (CEBP 2023); 87% PSMA-positive at VISION screening; "
        "a real-world median of three to four doses per patient. Analyst assumptions: fitness shares, mHSPC uptake and doses. 2026 mCRPC uptake is "
        "calibrated to reported US sales.", SMALL))
    story.append(img("pluvicto_quarterly_sales.png", 13.0))
    story.append(PageBreak())

    # 4. Patient-based revenue forecast
    story.append(p("Patient-based revenue forecast", H1))
    tc_b, tc_bull, mf_bull = S["treatment_capacity_years_base"], S["treatment_capacity_years_bull"], S["manufacturing_years_bull"]
    story.append(p(
        f"In the base case, demand rather than capacity limits Pluvicto in every year except {', '.join(map(str, tc_b))}. Sales peak at "
        f"{bn(S['pluvicto_peak_base'])} in {S['pluvicto_peak_year_base']}, below management's ambition of $5bn or more, which requires the bull case."))
    story.append(p(
        "The forecast turns US patients into dose demand, caps US doses at the available treatment capacity, and then caps US and rest-of-world doses "
        "together at the share of Novartis's manufacturing network available to Pluvicto. Novartis states that the network can make more than 250,000 "
        "doses a year. That figure covers every site and every radioligand therapy, including Lutathera, so it is not US capacity for Pluvicto. Neither "
        "site capacities nor US treatment capacity are disclosed. I set treatment capacity at 48,000 doses in 2026, just above modelled demand, growing "
        "at 10% a year (5% bear, 18% bull), and assume each announced US site adds 25,000 doses."))
    story.append(img("pluvicto_capacity_bull.png", 14.5))
    story.append(p(
        f"In the bull case, treatment capacity binds from {tc_bull[0]} to {tc_bull[-1]} and the manufacturing share binds from {mf_bull[0]}, unless "
        f"Novartis adds more capacity than the two announced US sites. Reaching $5bn in 2031 needs about {round(req.loc[2031, 'required_us_doses'], -3):,.0f} "
        f"US doses a year, against {round(req.loc[2031, 'base_us_doses'], -3):,.0f} in the base case."))
    story.append(p(
        f"US sales have been close to $0.5bn a quarter since Q4 2025. I treat this as a demand plateau after the March 2025 pre-chemotherapy label had "
        f"been fully taken up. With uptake held at its 2025 rate, the model reproduces nine-month 2026 US sales to within {abs(val['Prediction error']):.2%}. "
        "That supports the hypothesis but does not prove it. Sales alone cannot separate demand from pricing, inventory, reimbursement, referral patterns "
        "or treatment capacity. The test is also a historical consistency check rather than independent validation: the structural assumptions were set "
        "with the 2026 results known, and doses per patient and the gross-to-net discount cancel out."))
    v1 = [["Historical consistency check", ""],
          ["Uptake on the 2025 eligible pool, time-weighted", f"{val['Uptake on the time-weighted eligible pool, 2025']:.1%}"],
          ["Predicted 9M 2026 US sales ($m)", f"{val['Predicted 9M 2026 US sales (USD m)']:,.0f}"],
          ["Reported 9M 2026 US sales ($m)", f"{val['Actual 9M 2026 US sales (USD m)']:,.0f}"],
          ["Error", f"{val['Prediction error']:.2%}"]]
    v2 = [["Doses needed for $5bn (70% US)", "2029", "2031", "2033"],
          ["US doses needed"] + [f"{req.loc[y, 'required_us_doses']:,.0f}" for y in [2029, 2031, 2033]],
          ["US doses, base case"] + [f"{req.loc[y, 'base_us_doses']:,.0f}" for y in [2029, 2031, 2033]],
          ["Rest-of-world doses needed"] + [f"{req.loc[y, 'required_row_doses']:,.0f}" for y in [2029, 2031, 2033]],
          ["Rest-of-world doses, base case"] + [f"{req.loc[y, 'base_row_doses']:,.0f}" for y in [2029, 2031, 2033]]]
    story.append(Table([[table(v1, [cw * 0.33, cw * 0.11]), table(v2, [cw * 0.26, cw * 0.08, cw * 0.08, cw * 0.08])]],
                       colWidths=[cw * 0.46, cw * 0.54], style=[("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(Spacer(1, 4))
    story.append(img("pluvicto_revenue_scenarios.png", 12.5))
    story.append(PageBreak())

    # 5. Group portfolio and pipeline
    story.append(p("Group portfolio and pipeline", H1))
    story.append(p(
        f"The named pipeline adds {bn(S['pipeline_2035_base'])} of risk-adjusted sales by 2035, less than the ${decline:.1f}bn decline in Kisqali, "
        "Cosentyx and Kesimpta sales between 2030 and 2035."))
    story.append(p(
        "The pipeline is forecast asset by asset for the ten late-stage assets Novartis lists with multi-billion peak sales guidance, plus remibrutinib in "
        "multiple sclerosis. Peak sales follow management guidance; where the guidance says only multi-billion, I use $2bn, the lowest value consistent "
        "with the wording. Probabilities of approval are BIO's 2011 to 2020 estimates by disease area and phase (external evidence). Launch years and a "
        "six-year linear ramp to peak are my assumptions. Del-desiran carries Phase II odds after its Phase III trial missed its primary endpoint, and "
        "pelacarsen is excluded after HORIZON missed."))
    pt = [["Asset", "Status, November 2026", "Launch", "Peak ($m)", "Probability", "2035E ($m)"]]
    for i, r in enumerate(pipe_in.itertuples(index=False)):
        pt.append([r.asset, r.status_nov_2026, str(r.launch_year), f"{r.peak_usd_m:,.0f}", f"{r.probability_of_approval:.0%}", f"{pipe.iloc[i]['2035']:,.0f}"])
    pt.append(["Total", "", "", "", "", f"{pipe['2035'].sum():,.0f}"])
    story.append(table(pt, [cw * 0.16, cw * 0.44, cw * 0.08, cw * 0.11, cw * 0.1, cw * 0.11], font=7))
    story.append(p(
        "This coverage is deliberately narrow. It leaves out early-stage programmes, assets without published peak sales guidance and future "
        "acquisitions, although licensing and bolt-on spending of 5% of sales is still deducted from cash flow. Assets bought after 2026 would mostly "
        "launch after 2035, so their value enters only through terminal growth. The narrow coverage is probably a large part of the "
        f"${gap_2035:.1f}bn gap to consensus in 2035. A higher consensus figure is not necessarily wrong: the gap measures how much the market "
        "attributes to assets the model does not yet count."))
    story.append(p(
        f"Lifting 2035 sales to consensus by scaling up the named pipeline gives a value of ${S['consensus_2035_value_per_share']:.0f} per share, still "
        f"below the price. The pipeline would need to be about {S['implied_pipeline_multiple']:.1f} times the named-asset forecast, with other "
        "assumptions unchanged, to justify the price."))
    story.append(Spacer(1, 8))

    # 6. Financial valuation
    story.append(p("Financial valuation", H1))
    story.append(p(
        f"The base-case DCF gives ${fair:.0f} per share. Every case tested, including the bull case and the most favourable combination of WACC and "
        "terminal growth, is below the share price. That statement covers the range tested, not every possible set of assumptions."))
    story.append(p(
        f"The WACC is {W['wacc_base']:.2%} (range {W['wacc_low']:.2%} to {W['wacc_high']:.2%}). I built it without a Bloomberg Terminal from the "
        f"10-year Treasury yield ({W['risk_free_rate']:.2%}), a beta of {W['beta_base']:.2f} that averages Novartis's own five-year weekly beta "
        f"against MSCI ACWI with a 12-company peer beta, an equity risk premium of {W['erp_base']:.2%} (Damodaran and Kroll), a pre-tax cost of debt "
        f"of {W['kd_base']:.2%} (ICE BofA AA yield) and market-value weights of 86.5% equity and 13.5% debt. The cost of equity is "
        f"{S['cost_of_equity']:.2%}."))
    story.append(p(
        "Free cash flow to the firm is EBIT after a 17% tax rate, plus depreciation and amortisation, less capex (3.4% of sales), licensing and "
        "bolt-on deals (5%) and working capital (19.7% of incremental sales). EBIT is core operating income less amortisation and cash non-core charges. "
        "Cash flows from October 2026 are discounted to 30 September 2026, the date of the debt, cash and share count in the bridge, and the equity value "
        "is carried forward 58 days to 27 November 2026 at the cost of equity. No dividend is paid between those dates."))
    tv_block = [p("Terminal value", H2)]
    tv_block.append(p(
        f"The terminal value is {S['terminal_share_of_ev']:.0%} of enterprise value, so its economics matter. Growth has to be paid for: if new "
        f"investment earns a return r, growing at g requires reinvesting g / r of after-tax operating profit. The terminal cash flow is therefore "
        f"NOPAT x (1 + g) x (1 - g / r). I use r = {S['return_on_new_capital']:.1%}, the average of Novartis's return on invested capital in 2024 and "
        f"2025, so 2.0% growth requires reinvesting {S['terminal_reinvestment_rate']:.1%} of NOPAT. The previous version of the model implied a 55% "
        "return in the base case and negative net reinvestment in the bull case, which I did not consider defensible. Terminal growth of 2.0% is below "
        "US breakeven inflation (2.15%) and below management's long-term ambition."))
    rt = [["Return on new capital after 2035", "Bear ($)", "Base ($)", "Bull ($)"]]
    for r in ronic.itertuples(index=False):
        rt.append([r.return_on_new_capital, f"{r.bear:.0f}", f"{r.base:.0f}", f"{r.bull:.0f}"])
    tv_block.append(table(rt, [cw * 0.52, cw * 0.16, cw * 0.16, cw * 0.16]))
    tv_block.append(p(
        f"The implied exit multiple is {term['Terminal value / 2035E EBITDA']:.1f}x 2035 EBITDA, below the 15.25x January 2026 average for US "
        "pharmaceutical companies (Damodaran). That is consistent with a business still absorbing exclusivity losses in 2035.", SMALL))
    story.append(KeepTogether(tv_block))
    br = [["Equity bridge, base case ($m)", ""]]
    for item in ["PV of Q4 2026E FCFF at 30 Sep 2026", "PV of FCFF 2027E to 2035E", "PV of terminal value", "Enterprise value at 30 Sep 2026",
                 "Less net debt at market value (bonds at fair value)", "Less lease liabilities", "Less non-controlling interests",
                 "Add financial investments", "Equity value at 30 Sep 2026", "Equity value at 27 Nov 2026"]:
        br.append([item, f"{bridge[item]:,.0f}"])
    br.append(["Value per share ($)", f"{bridge['Value per share (USD)']:.2f}"])
    scn = [["Full-company scenarios", "Value ($)", "vs price", "2035 sales ($bn)"]]
    for name in ["Bear", "Base", "Bull"]:
        r = sc.loc[name]
        scn.append([name, f"{r.value_per_share:.0f}", f"{r.upside:+.0%}", f"{r.sales_2035 / 1000:.1f}"])
    scn.append(["Weighted 25/50/25 (subjective)", f"{S['probability_weighted_value']:.0f}", f"{S['probability_weighted_value'] / price - 1:+.0%}", ""])
    scn.append(["Pluvicto only, rest at base", "Value ($)", "vs base", "Peak ($bn)"])
    for lab, key in [("Pluvicto bear", "Pluvicto bear only"), ("Pluvicto bull", "Pluvicto bull only")]:
        r = sc.loc[key]
        scn.append([lab, f"{r.value_per_share:.0f}", f"{r.value_per_share - fair:+.1f}", f"{r.pluvicto_peak / 1000:.1f}"])
    scn_t = table(scn, [cw * 0.25, cw * 0.09, cw * 0.08, cw * 0.11])
    scn_t.setStyle(TableStyle([("BACKGROUND", (0, 5), (-1, 5), LIGHT), ("FONTNAME", (0, 5), (-1, 5), "Helvetica-Bold"),
                               ("LINEBELOW", (0, 5), (-1, 5), 0.6, NAVY)]))
    story.append(Spacer(1, 4))
    story.append(Table([[table(br, [cw * 0.33, cw * 0.11]), scn_t]], colWidths=[cw * 0.46, cw * 0.54], style=[("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(p("Full-company scenarios move every driver together. The 25/50/25 weights are a judgement, not estimated probabilities. "
                   "Pluvicto-only cases change Pluvicto alone.", SMALL))
    sv = [["WACC \\ growth"] + [f"{float(c):.1%}" for c in sens.columns]]
    for i, row in sens.iterrows():
        sv.append([f"{float(i):.2%}"] + [f"{v:.0f}" for v in row.values])
    rv = [["Value needed to reach the price", ""],
          ["Terminal growth after 2035", f"{rev['Terminal growth after 2035']:.1%}"],
          ["WACC", f"{rev['WACC']:.1%}"],
          ["Core margin shift from 2027 (pp)", f"{rev['Core margin shift in every year from 2027 (percentage points)']:.1f}"],
          ["Multiple of the named pipeline", f"{rev['Multiple of the named-asset pipeline']:.1f}x"]]
    story.append(Spacer(1, 4))
    story.append(Table([[table(sv, [cw * 0.12] + [cw * 0.064] * 5), table(rv, [cw * 0.34, cw * 0.12])]],
                       colWidths=[cw * 0.46, cw * 0.54], style=[("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(p("Left: base-case value per share ($) by WACC and terminal growth. Right: each figure changes one assumption and holds the others "
                   "constant. They are alternative ways of reaching the price, not a measure of what the market actually expects.", SMALL))
    ki = [["Key input", "Base", "Basis"],
          ["US Pluvicto net price per dose, 2026", "$43,500", "List price $51,168 (external evidence) less an assumed 15% gross-to-net"],
          ["Manufacturing network capacity", "250,000+ doses", "Management statement; all sites and all radioligand therapies"],
          ["Exclusivity dates", "2029 to 2034 (US)", "Reported, Form 20-F 2025"],
          ["Pipeline peaks and probabilities", "$2bn per asset", "Management guidance; BIO 2011-2020 (external evidence)"],
          ["Core margin path", "40.5% peak, 2029-31", "Management guidance of 40% or more by 2029"],
          ["Remaining portfolio", "-4% a year", "Analyst assumption; -3.8% in 2026E"],
          ["Terminal growth / return on new capital", f"2.0% / {S['return_on_new_capital']:.1%}", "Analyst assumptions; return anchored to reported ROIC"]]
    story.append(Spacer(1, 3))
    story.append(table(ki, [cw * 0.32, cw * 0.18, cw * 0.5]))
    story.append(PageBreak())

    # 7. Risks, catalysts and conclusion
    story.append(p("Risks, catalysts and conclusion", H1))
    story.append(p("The view is most exposed to pipeline results, to assets the model does not count and to the discount rate."))
    story += bullets([
        f"Novartis expects more than 35 potentially submission-enabling readouts by 2031. Reaching the price through the pipeline alone would need "
        f"about {S['implied_pipeline_multiple']:.1f} times the named-asset forecast.",
        "Early-stage programmes, assets without peak guidance and acquisitions are not counted and could close part of the gap to consensus.",
        f"The price is consistent with the base-case cash flows at a {S['implied_wacc']:.1%} WACC, so a lower risk-free rate or equity risk premium "
        "would raise the value.",
        "Generic or biosimilar entry for Kisqali, Cosentyx or Kesimpta later than the 20-F dates would add value.",
    ])
    cr = [["Catalyst", "Timing", "Supports the view if", "Weakens the view if"]]
    for r in cat.itertuples(index=False):
        cr.append([r.catalyst, r.timing, r.supports_thesis_if, r.invalidates_thesis_if])
    story.append(table(cr, [cw * 0.2, cw * 0.17, cw * 0.315, cw * 0.315], font=6.8))
    story.append(p("Limitations", H2))
    story += bullets([
        "US treatment capacity and site-level manufacturing capacity are not disclosed; both are my assumptions, tested across scenarios.",
        "Net prices, doses per patient and rest-of-world access are estimates. Medicare Part B claims data could not be downloaded automatically, "
        "so utilisation comes from Novartis's reported US sales.",
        "Brands other than Pluvicto use growth paths and erosion curves rather than patient models.",
        "Large-cap pharmaceutical betas are estimated imprecisely (R-squared of 4% to 17%), so the WACC is tested as a range.",
    ])
    story.append(p("Model revisions", H2))
    story.append(p("The model was challenged twice and changed where the challenge held. Each change below was applied in turn; "
                   "report/Model_Revisions.md gives the reasons.", SMALL))
    rt = [["Change", "Bear", "Base", "Bull"]]
    for r in revs.itertuples(index=False):
        rt.append([r.step, f"{r.bear_value:.1f}", f"{r.base_value:.1f}", f"{r.bull_value:.1f}"])
    story.append(table(rt, [cw * 0.64, cw * 0.12, cw * 0.12, cw * 0.12], font=7))
    story.append(p("Conclusion", H2))
    story.append(p(
        f"Novartis faces exclusivity losses on its three largest growth brands between 2029 and 2031, and the named pipeline does not replace them in "
        f"the forecast. At ${price:.2f}, the price requires either faster long-term growth, a lower discount rate or more pipeline success than the model "
        f"assumes; even consensus 2035 sales give a value of ${S['consensus_2035_value_per_share']:.0f}. On these assumptions the model's view is "
        f"{S['rating']}, with a fair value of ${fair:.0f}. I would revisit it on positive Phase III results for abelacimab, ianalumab or 225Ac-PSMA-617, "
        f"on delivery of the 2031 guidance, or at a share price below about ${fair / 0.9:.0f}."))
    story.append(Spacer(1, 4))
    story.append(p(
        "Model and data: financial_model/Novartis_Valuation.xlsx (formula-driven, three scenarios; Excel and Python agree to within $0.01 per share), "
        "notebooks 01 to 04 and data/sources.csv. Dashboard: novartis-equity-research.streamlit.app. Principal sources: Novartis Form 20-F 2025, "
        "Q4 2025 and Q1 to Q3 2026 interim reports, Meet Novartis Management presentation and release (19 November 2026); FDA; US Treasury; FRED; "
        "A. Damodaran; Kroll; BIO 2021; American Cancer Society 2026; NEJM 2021; Lancet 2024. This is independent research prepared for educational "
        "purposes and is not personalised investment advice.", SMALL))

    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.6 * cm,
                            title="Novartis Equity Research", author="Novartis Equity Research",
                            subject="Novartis AG (NYSE: NVS): independent equity research")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Saved {OUT}")


if __name__ == "__main__":
    build()
