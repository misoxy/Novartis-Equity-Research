# Novartis Equity Research

**Question.** Novartis guides to 5% annual sales growth to 2031 and has built a radioligand franchise around Pluvicto. Is the share price supported by the cash flows the business is likely to generate once its largest brands lose exclusivity?

**Conclusion.** On base-case assumptions the model values Novartis at $103 per share against a share price of $154.08 on 27 November 2026, an implied downside of 33%. The model's view is therefore SELL. The market price is above every value in the range tested (bear $63, bull $143).

**Principal finding.** The valuation depends on what replaces Kisqali, Cosentyx and Kesimpta after their US exclusivity ends in 2029 to 2031. Their sales fall from $24.6bn in 2030 to $6.4bn in 2035 in the base case, while 13 named pipeline assets add $12.6bn of risk-adjusted sales. Pluvicto, modelled patient by patient, moves group value by only $9 per share between its bear and bull cases, against a $51 gap to the price.

| | |
|---|---|
| Dashboard | [novartis-equity-research.streamlit.app](https://novartis-equity-research.streamlit.app) |
| Equity research report | [report/Novartis_Equity_Research.pdf](report/Novartis_Equity_Research.pdf) |
| Valuation workbook | [financial_model/Novartis_Valuation.xlsx](financial_model/Novartis_Valuation.xlsx) |
| Investment presentation | [report/Novartis_Pitch_Deck.pptx](report/Novartis_Pitch_Deck.pptx) |
| Interview preparation | [report/Pitch_QA.md](report/Pitch_QA.md) |
| Model revision history | [report/Model_Revisions.md](report/Model_Revisions.md) |
| Cost of capital method | [report/WACC_Methodology.md](report/WACC_Methodology.md) |

## Key figures

| | Value |
|---|---|
| Share price, 27 Nov 2026 | $154.08 |
| Base-case DCF fair value | $103 |
| Bear / bull (full-company scenarios) | $63 / $143 |
| Pluvicto bear / bull, rest of Novartis at base | $99 / $108 |
| WACC / terminal growth / return on new capital | 7.69% / 2.0% / 22.5% |
| Perpetual growth implied by the price | 5.0% |
| WACC implied by the price | 5.8% |
| Value with 2035 sales at consensus | $124 |
| Group sales 2035, model vs consensus | $50.4bn vs $64.2bn |

The implied growth rate and WACC are alternative single-variable solutions, each found by holding every other assumption constant. They are not a measure of what the market actually expects. Consensus figures are Bloomberg consensus as of 27 October 2026, reproduced by Novartis in its Meet Novartis Management presentation (19 November 2026); they were taken from that public presentation, not from a Bloomberg Terminal.

## Approach

- **Pluvicto.** US patients are counted in two treatment lines, converted to dose demand and limited by US treatment capacity. US and rest-of-world doses together are then limited by the share of Novartis's global manufacturing capacity available to Pluvicto. In the base case, capacity binds only in 2027; the flat US sales since late 2025 are treated as a demand plateau, which is a hypothesis consistent with the data rather than a proven cause.
- **Group.** Sixteen brands are forecast with US and ex-US exclusivity dates from the 2025 Form 20-F. The pipeline covers 13 named late-stage assets, using management's peak sales guidance and BIO's 2011 to 2020 approval rates. Early-stage programmes, assets without peak guidance and future acquisitions are not in the explicit forecast, which is a likely reason the model sits below consensus in 2035.
- **Valuation.** Mid-period DCF to the 30 September 2026 balance sheet date, carried forward to 27 November 2026 at the cost of equity. The terminal value funds 2.0% growth at a 22.5% return on new capital, the average of Novartis's 2024 and 2025 return on invested capital. The WACC was built without a Bloomberg Terminal.
- **Evidence labels.** Every input in `data/` is labelled as a reported actual, management guidance, external evidence or an analyst assumption.

The model has been challenged and revised twice; [report/Model_Revisions.md](report/Model_Revisions.md) sets out each change and its effect on value.

## Repository structure

```
app.py                      Streamlit dashboard
data/                       Inputs: sources, assumptions, brands, pipeline assets, consensus, clinical evidence, catalysts
data/processed/             Model outputs read by the dashboard, report, deck and Excel checks
financial_model/            Excel workbook
notebooks/                  01 financial analysis, 02 Pluvicto forecast, 03 cost of capital, 04 valuation
src/model.py                Forecast and valuation engine
src/build_outputs.py        Runs every scenario, the revision bridge and the deck data
src/build_workbook.py       Builds the Excel workbook (with build_model_sheets.py)
src/check_workbook.py       Recalculates the workbook and compares it with Python
src/build_report.py         Builds the PDF report
src/figures.py              Report charts
src/deck/build_deck.js      Builds the presentation
report/                     Report, presentation, Q&A, revision history, WACC note
.github/                    Scheduled visit that stops the dashboard going to sleep
```

## Reproducing the results

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-analysis.txt
```

```bash
python src/download_data.py
```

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

`check_workbook.py` recalculates the Excel model in each scenario and confirms that value per share and implied growth match the Python model. Raw downloads in `data/raw/` are not committed because some providers do not allow redistribution.

---

Independent research prepared for educational purposes. It is not personalised investment advice.
