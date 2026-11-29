# From Clinical Efficacy to Commercial Value

**A capacity-constrained revenue forecast and equity valuation of Novartis AG (NYSE: NVS)**

Can Novartis convert the growing clinical demand for Pluvicto (lutetium Lu 177 vipivotide tetraxetan) into sustainable revenue and cash flow, and does its market valuation reflect the opportunities and risks of radioligand therapy?

The project tests management's USD 5 billion peak sales potential for Pluvicto with a patient-based forecast that is limited by manufacturing and treatment capacity, then values the whole company with a DCF. The primary audience is institutional equity investors.

## Status (valuation date 27 November 2026)

| Module | Status | Output |
|---|---|---|
| Cost of capital (WACC) | Complete | Base WACC 7.69%, range 6.93% to 8.20% |
| Historical financial analysis | In progress | |
| Patient-based Pluvicto forecast | In progress | |
| DCF, scenarios, reverse DCF | Not started | |
| Rating and price target | After the valuation | |

## Repository structure

```
novartis-equity-research/
├── app.py                          Streamlit dashboard
├── requirements.txt                Packages for the dashboard (used by Streamlit Cloud)
├── requirements-analysis.txt       Extra packages for the notebooks and data downloads
├── data/
│   ├── sources.csv                 Source register: every input with source, page, date and evidence type
│   ├── raw/                        Downloaded data (not committed; rebuild with src/download_data.py)
│   └── processed/                  Tables produced by the notebooks, read by the app
├── financial_model/
│   └── Novartis_Valuation.xlsx     Excel model (cost of capital sheets so far)
├── notebooks/
│   └── 03_cost_of_capital.ipynb    Beta, cost of debt, ERP and WACC
├── src/
│   ├── cost_of_capital.py          Shared calculations (beta regressions, WACC, bond yield)
│   ├── download_data.py            Refreshes every public dataset
│   └── build_workbook.py           Builds the cost of capital sheets in Excel
├── figures/                        Charts used in the report
└── report/
    └── WACC_Methodology.md         Method, inputs, results and comparison with Bloomberg's approach
```

Planned additions: `notebooks/01_financial_analysis.ipynb`, `notebooks/02_patient_forecast.ipynb`, `notebooks/04_valuation_sensitivity.ipynb` and the final report `report/Novartis_Equity_Research.pdf`.

## Cost of capital without a Bloomberg Terminal

| Input | Public source | Base value |
|---|---|---|
| Risk-free rate | US Treasury 10-year par yield | 4.94% |
| Beta | Own regressions (NVS vs MSCI ACWI) averaged with a 12-company peer bottom-up beta, Blume adjusted | 0.656 |
| Equity risk premium | Average of Damodaran's implied ERP (4.41%) and Kroll's 5.0% restated to a 10-year basis (5.42%) | 4.92% |
| Pre-tax cost of debt | ICE BofA AA US Corporate effective yield (Novartis is Aa3/AA-) | 5.58% |
| Tax rate | Novartis core tax rate, 9M 2026 | 16.5% |
| Weights | Market value of equity; debt at fair value including leases | 86.5% / 13.5% |

See [report/WACC_Methodology.md](report/WACC_Methodology.md) for the full method, the comparison with Bloomberg's default method and the reasons the estimates differ.

## How to run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-analysis.txt
```

Refresh the data (prices, Treasury yields, FRED series, Damodaran files):

```bash
python src/download_data.py
```

Then update any changed values in `data/sources.csv`, run `notebooks/03_cost_of_capital.ipynb` from top to bottom, and rebuild the Excel sheets:

```bash
python src/build_workbook.py --overwrite
```

`--overwrite` replaces the workbook, so only use it before other sheets have been added by hand.

Run the dashboard locally:

```bash
streamlit run app.py
```

## Evidence types

Every model input in `data/sources.csv` is classified so that reported facts can be told apart from estimates:

* **Reported actual**: published historical result (for example, Q3 2026 net debt)
* **Management guidance**: company expectation (for example, Pluvicto peak sales potential)
* **External evidence**: independent market or regulatory data (for example, Treasury yields)
* **Analyst assumption**: my own estimate, with the method stated (for example, the bottom-up beta)

## Data policy

Raw downloads in `data/raw/` are not committed. Some providers (Yahoo Finance, ICE via FRED) do not allow redistribution, so the repository holds only derived results and the scripts to rebuild the raw data. No Bloomberg data is published.

*Independent student research for educational purposes. Not investment advice.*
