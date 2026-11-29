# From Clinical Efficacy to Commercial Value

**A patient-based Pluvicto forecast with treatment and manufacturing limits, and an equity valuation of Novartis AG (NYSE: NVS)**

**Dashboard:** [novartis-equity-research.streamlit.app](https://novartis-equity-research.streamlit.app)

## Conclusion (share price date 27 November 2026)

| | |
|---|---|
| Rating | **SELL** |
| Base-case DCF value | **USD 106** |
| Share price | USD 154.08 (-31%) |
| Bear / base / bull | USD 63 / 106 / 152 |
| Pluvicto bear only / bull only (rest of Novartis at base) | USD 103 / 112 |
| WACC / terminal growth | 7.69% / 2.0% |
| Growth implied by the price / WACC implied by the price | 4.4% / 5.9% |
| Value with 2035 sales at Bloomberg consensus | USD 129 |
| Pluvicto peak sales, base case | USD 4.1 bn in 2032 (management: USD 5 bn+) |

1. **The exclusivity losses are not replaced.** Kisqali, Cosentyx and Kesimpta lose US exclusivity between 2029 and 2031. The ten late-stage assets with multi-billion peak sales guidance, plus remibrutinib in multiple sclerosis, add USD 12.6 bn of risk-adjusted sales by 2035. Group sales fall to USD 50 bn in 2035 against USD 64 bn in consensus.
2. **The price is above every case we model.** It needs 4.4% growth for ever after 2035 or a 5.9% WACC. With 2035 sales at consensus, the value is USD 129.
3. **Pluvicto does not change the conclusion.** Its bear-to-bull range moves group value by USD 9 per share, against a USD 48 gap to the price.
4. **US Pluvicto sales have plateaued on demand.** US treatment capacity binds only in 2027 in the base case. USD 5 bn needs the bull case, where Novartis's global RLT network becomes the limit from 2031.

The corrections made in the November 2026 review, and their effect on value, are set out in [report/Model_Revisions.md](report/Model_Revisions.md).

## Deliverables

| File | What it is |
|---|---|
| [report/Novartis_Equity_Research.pdf](report/Novartis_Equity_Research.pdf) | Seven-page equity research report |
| [report/Novartis_Pitch_Deck.pptx](report/Novartis_Pitch_Deck.pptx) | Six-slide investment pitch with speaker notes |
| [report/Pitch_QA.md](report/Pitch_QA.md) | Answers to the questions an interviewer is likely to ask |
| [report/Model_Revisions.md](report/Model_Revisions.md) | Each correction from the November 2026 review, its rationale and value effect |
| [report/WACC_Methodology.md](report/WACC_Methodology.md) | Cost of capital without a Bloomberg Terminal |
| [financial_model/Novartis_Valuation.xlsx](financial_model/Novartis_Valuation.xlsx) | Excel model, 22 sheets, every forecast cell a formula; scenario switch in Assumptions!B3 |
| [app.py](app.py) | Streamlit dashboard (deployed at the link above) |

## Repository structure

```
novartis-equity-research/
├── app.py                              Streamlit dashboard
├── requirements.txt                    Packages for the dashboard (used by Streamlit Cloud)
├── requirements-analysis.txt           Extra packages for notebooks, data downloads and documents
├── data/
│   ├── sources.csv                     Source register: every input with value, page, date, URL and evidence type
│   ├── assumptions.csv                 Bear, base and bull drivers with evidence type and rationale
│   ├── brand_assumptions.csv           Brand history, US share, exclusivity years and growth paths
│   ├── pipeline_assets.csv             Named late-stage assets: guided peak, launch year, probability of approval
│   ├── core_margin_path.csv            Core operating margin path
│   ├── consensus_sales.csv             Bloomberg consensus for 2030 and 2035 as shown by Novartis
│   ├── historical_financials.csv       FY2023 to 9M 2026 reported figures
│   ├── pluvicto_quarterly_sales.csv    US and rest-of-world quarterly sales
│   ├── clinical_evidence.csv           VISION, PSMAfore, PSMAddition
│   ├── catalysts.csv                   Catalyst calendar with what would support or weaken the view
│   ├── raw/                            Downloads (not committed; rebuild with src/download_data.py)
│   └── processed/                      Model outputs read by the app, report, deck and Excel checks
├── financial_model/Novartis_Valuation.xlsx
├── notebooks/
│   ├── 01_financial_analysis.ipynb     Historical metrics and what drives them
│   ├── 02_patient_forecast.ipynb       Pluvicto patient and capacity model, validation, USD 5 bn test
│   ├── 03_cost_of_capital.ipynb        Beta, ERP, cost of debt, WACC
│   └── 04_valuation.ipynb              Pipeline, brand forecast, FCFF, DCF, scenarios, reverse DCF
├── src/
│   ├── model.py                        Forecast and valuation engine (one source of truth)
│   ├── cost_of_capital.py              Beta regressions and WACC helpers
│   ├── build_outputs.py                Runs every scenario, the revision bridge and the deck data
│   ├── build_workbook.py               Builds the Excel model (with build_model_sheets.py)
│   ├── check_workbook.py               Recalculates the Excel model in each scenario and compares it with Python
│   ├── build_report.py                 Builds the PDF report
│   ├── figures.py                      Report charts
│   ├── download_data.py                Refreshes all public data
│   └── deck/build_deck.js              Builds the pitch deck (pptxgenjs)
├── figures/                            Charts used in the report and notebooks
└── report/
```

## Method in brief

* **Pluvicto:** US patients counted in mutually exclusive lines (mHSPC, then mCRPC less patients actually treated in mHSPC two years earlier), converted to dose demand and limited by US treatment capacity. US and rest-of-world doses together are then limited by the share of Novartis's global RLT network available to Pluvicto. 2026 is calibrated to reported sales.
* **Group:** 16 brands forecast separately with US and ex-US exclusivity loss from the 2025 Form 20-F, a declining remaining portfolio and a pipeline of named assets (guided peak sales times BIO 2011-2020 probability of approval).
* **Cash flow:** core operating income less amortisation and cash non-core charges, taxed at 17%, plus D&A, less capex, licensing and bolt-on deals (5% of sales) and working capital.
* **Valuation:** mid-period DCF to the 30 September 2026 balance sheet date, equity bridge with bonds at fair value and leases as debt, equity carried forward to 27 November 2026 at the cost of equity. Terminal cash flow includes the working capital that growth requires. Excel and Python agree to within USD 0.01 per share in all three scenarios.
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

Update any changed inputs in `data/sources.csv` and the input files in `data/`, then rebuild:

```bash
python src/build_outputs.py
```

```bash
python src/build_workbook.py --overwrite
```

```bash
python src/check_workbook.py
```

```bash
python src/build_report.py
```

```bash
node src/deck/build_deck.js
```

```bash
streamlit run app.py
```

## Evidence types

Every input in `data/sources.csv`, `data/assumptions.csv` and `data/pipeline_assets.csv` is labelled: **Reported actual** (published results), **Management guidance** (company statements and expectations), **External evidence** (independent, regulatory or market data) or **Analyst assumption** (my estimate, with the method stated).

## Data policy

Raw downloads in `data/raw/` are not committed because some providers (Yahoo Finance, ICE via FRED) do not allow redistribution. No Bloomberg data is used or published; the consensus figures are those Novartis published in its own presentation.
