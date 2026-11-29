# From Clinical Efficacy to Commercial Value

**A capacity-constrained revenue forecast and equity valuation of Novartis AG (NYSE: NVS)**

**Live dashboard:** [novartis-equity-research.streamlit.app](https://novartis-equity-research.streamlit.app)

## Conclusion (valuation date 27 November 2026)

| | |
|---|---|
| Rating | **SELL** |
| Price target (base-case DCF) | **USD 115** |
| Share price | USD 154.08 (-25%) |
| Bear / base / bull | USD 69 / 115 / 163 |
| WACC / terminal growth | 7.69% / 2.0% |
| Terminal growth implied by the price | 3.9% |
| Pluvicto peak sales, base case | USD 4.1 bn (management: USD 5 bn+) |
| Pluvicto value per share | about USD 8 (7% of value) |

1. **US Pluvicto sales have stalled** at about USD 0.5 bn a quarter for four quarters. Manufacturing has spare capacity, so the limit is treatment capacity: sites, nuclear medicine staff and referrals.
2. **USD 5 bn is a bull case.** It needs about 85,000 US doses a year by 2031 against about 68,000 in the base case.
3. **Pluvicto is too small to move the stock.** The value depends on replacing about USD 17 bn of Kisqali, Cosentyx and Kesimpta sales lost after 2030.
4. **The price already assumes that replacement succeeds:** 3.9% growth for ever after 2035, or a pipeline 2.7 times the base risk-adjusted path.

## Deliverables

| File | What it is |
|---|---|
| [report/Novartis_Equity_Research.pdf](report/Novartis_Equity_Research.pdf) | Six-page equity research report |
| [report/Novartis_Pitch_Deck.pptx](report/Novartis_Pitch_Deck.pptx) | Six-slide investment pitch with speaker notes |
| [report/Pitch_QA.md](report/Pitch_QA.md) | Answers to the hard questions an interviewer will ask |
| [report/WACC_Methodology.md](report/WACC_Methodology.md) | Cost of capital without a Bloomberg Terminal |
| [financial_model/Novartis_Valuation.xlsx](financial_model/Novartis_Valuation.xlsx) | Excel model, 19 sheets, every forecast cell a formula; scenario switch in Assumptions!B3 |
| [app.py](app.py) | Streamlit dashboard (deployed at the link above) |

## Repository structure

```
novartis-equity-research/
├── app.py                              Streamlit dashboard
├── requirements.txt                    Packages for the dashboard (used by Streamlit Cloud)
├── requirements-analysis.txt           Extra packages for notebooks, data downloads and documents
├── data/
│   ├── sources.csv                     Source register: every input with value, page, date, URL and evidence type
│   ├── assumptions.csv                 Bear, base and bull drivers with rationale
│   ├── brand_assumptions.csv           Brand history, US share, exclusivity years and growth paths
│   ├── pipeline_and_margin_paths.csv   Risk-adjusted pipeline and core margin paths
│   ├── historical_financials.csv       FY2023 to 9M 2026 reported figures
│   ├── pluvicto_quarterly_sales.csv    US and rest-of-world quarterly sales
│   ├── clinical_evidence.csv           VISION, PSMAfore, PSMAddition
│   ├── catalysts.csv                   Catalyst tracker with thesis-supporting and invalidating outcomes
│   ├── raw/                            Downloads (not committed; rebuild with src/download_data.py)
│   └── processed/                      Model outputs read by the app, report and Excel checks
├── financial_model/Novartis_Valuation.xlsx
├── notebooks/
│   ├── 01_financial_analysis.ipynb     Historical metrics and what drives them
│   ├── 02_patient_forecast.ipynb       Pluvicto patient and capacity model, validation, USD 5 bn test
│   ├── 03_cost_of_capital.ipynb        Beta, ERP, cost of debt, WACC
│   └── 04_valuation.ipynb              Brand forecast, FCFF, DCF, scenarios, sensitivity, reverse DCF
├── src/
│   ├── model.py                        Forecast and valuation engine (one source of truth)
│   ├── cost_of_capital.py              Beta regressions and WACC helpers
│   ├── build_outputs.py                Runs every scenario and writes data/processed
│   ├── build_workbook.py               Builds the Excel model (with build_model_sheets.py)
│   ├── build_report.py                 Builds the PDF report
│   ├── figures.py                      Report charts
│   ├── download_data.py                Refreshes all public data
│   └── deck/build_deck.js              Builds the pitch deck (pptxgenjs)
├── figures/                            Charts used in the report and notebooks
└── report/
```

## Method in brief

* **Pluvicto:** eligible patients counted in mutually exclusive lines (mHSPC, then mCRPC with mHSPC-treated patients removed two years later), converted to dose demand, capped at the lower of US treatment capacity and manufacturing capacity, times net price per dose; rest of world modelled separately. 2026 is calibrated to reported sales; a model calibrated on FY2025 predicts 9M 2026 US sales within 5%.
* **Group:** 16 brands forecast separately with US and ex-US exclusivity loss from the 2025 Form 20-F, a declining remaining portfolio and a risk-adjusted pipeline.
* **Cash flow:** core operating income less amortization and cash non-core charges, taxed at 17%, plus D&A, less capex, licensing and bolt-on deals (5% of sales) and working capital.
* **Valuation:** mid-year DCF from the valuation date, equity bridge at 30 September 2026 with bonds at fair value and leases as debt. Excel and Python agree to within USD 0.01 per share in all three scenarios.
* **Cost of capital:** built without Bloomberg; see [report/WACC_Methodology.md](report/WACC_Methodology.md).

## How to run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-analysis.txt
```

```bash
python src/download_data.py
```

Update any changed inputs in `data/sources.csv` and `data/assumptions.csv`, run the notebooks, then rebuild the outputs:

```bash
python src/build_outputs.py
```

```bash
python src/build_workbook.py --overwrite
```

```bash
python src/build_report.py
```

```bash
streamlit run app.py
```

## Evidence types

Every input in `data/sources.csv` and `data/assumptions.csv` is labelled: **Reported actual** (published results), **Management guidance** (company expectations), **External evidence** (independent or regulatory data) or **Analyst assumption** (my estimate, with the method stated).

## Data policy

Raw downloads in `data/raw/` are not committed because some providers (Yahoo Finance, ICE via FRED) do not allow redistribution. No Bloomberg data is used or published.
