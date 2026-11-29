# Model Revision History

The model has been reviewed twice. Each change below was applied in turn, so its effect on value per share is visible. Earlier methods can be rerun through the `legacy` switches in `src/model.py`; `src/build_outputs.py` writes the bridge to `data/processed/model_revisions_bridge.csv`.

| Review | Change | Bear ($) | Base ($) | Bull ($) |
|---|---|---|---|---|
| | Original model | 69.3 | 114.6 | 162.5 |
| First | Manufacturing capacity treated as global and shared with Lutathera | 69.3 | 114.6 | 161.3 |
| First | mHSPC patients removed from the mCRPC pool on actual treatment | 69.3 | 114.6 | 161.3 |
| First | Cash flows discounted to the 30 September balance sheet date, equity rolled forward | 69.2 | 114.4 | 161.2 |
| First | Terminal cash flow with steady-state working capital | 64.7 | 110.3 | 157.9 |
| First | Bottom-up risk-adjusted pipeline replaces the top-down path | 63.0 | 106.2 | 151.5 |
| Second | Terminal reinvestment set by a 22.5% return on new capital | 63.0 | 102.7 | 142.8 |

The model's view was SELL before and after each change. No assumption was chosen to keep that conclusion.

## Second review

### Terminal reinvestment and the return on new capital

Previous assumption: the terminal cash flow grew 2035 cash flow before working capital at 2.0% and deducted only the working capital that growth needs. Net reinvestment was whatever capex and deal spending exceeded depreciation and amortisation.

Problem: growth, reinvestment and the return on new capital are linked. Growing at g with a return r on new investment requires reinvesting g / r of after-tax operating profit (NOPAT). The previous method implied a 55% return on new capital in the base case, more than double Novartis's own return on invested capital. In the bull case, capex and deals were below depreciation and amortisation, so the terminal year assumed 2% growth with negative net reinvestment.

Revised assumption: terminal cash flow = NOPAT x (1 + g) x (1 - g / r), with r = 22.5%.

Rationale and source: 22.5% is the average of Novartis's return on invested capital in 2024 (21.7%) and 2025 (23.4%), measured as IFRS operating income after tax over average equity plus net debt (Form 20-F 2025; `data/processed/historical_metrics.csv`). It assumes new investment earns what the existing business earns. Because R&D is expensed within operating profit, this measured return probably overstates returns on new capital rather than understates them.

Effect: base value $106.2 to $102.7; bull $151.5 to $142.8; bear unchanged at $63.0 (its previous method happened to imply 22.5%). Values under alternative returns:

| Return on new capital after 2035 | Bear ($) | Base ($) | Bull ($) |
|---|---|---|---|
| Equal to the WACC (growth adds no value) | 56 | 91 | 127 |
| 10% | 59 | 95 | 132 |
| 15% | 61 | 100 | 139 |
| 22.5% (base) | 63 | 103 | 143 |
| 30% | 64 | 104 | 145 |

The reverse DCF now solves a quadratic for implied growth, because higher growth also needs more reinvestment. Implied growth at the share price rises from 4.4% to 5.0%; the implied WACC moves from 5.9% to 5.8%.

### Presentation and interpretation, no effect on value

- The US sales plateau is described as a demand hypothesis supported by the model, not as an established cause.
- The 5.24% prediction error is described as a historical consistency check, not out-of-sample validation.
- PSMAfore: the crossover-adjusted survival result (HR 0.59) is labelled exploratory, and the text no longer implies that crossover caused the non-significant result.
- Hazard ratios are explained as relative event rates under proportional hazards, separately from the commercial interpretation.
- Consensus is identified as Bloomberg consensus as of 27 October 2026, reproduced in Novartis's presentation of 19 November 2026, not taken from a Bloomberg Terminal.
- The pipeline's restricted coverage is identified as a likely contributor to the gap to consensus.
- Scenario weights of 25/50/25 are described as subjective. Full-company and Pluvicto-only scenarios are shown separately.
- The reverse DCF outputs are described as alternative single-variable solutions rather than market expectations.

## First review

### 1. Thesis and model outputs

The original summary said treatment capacity, not manufacturing, limited Pluvicto. In the base case US treatment capacity binds only in 2027; demand is the limit in every other year. The thesis now states that, and that capacity matters mainly in the bull case.

### 2. Timing of the valuation

Cash flows were discounted from the share price date (27 November 2026), while debt, cash and shares were taken at 30 September 2026, and a full quarter of Q4 2026 cash flow was added undiscounted. All cash flows from 1 October 2026 are now discounted to 30 September 2026 at mid-period, matching the balance sheet. The equity value is then carried forward 58 days to 27 November 2026 at the 8.16% cost of equity; Novartis pays its dividend in March, so nothing is distributed in between. Effect: about -$0.1 per share.

### 3. Manufacturing capacity

`data/assumptions.csv` described the 250,000 doses as installed US capacity. Novartis describes network capacity: "more than 250,000 doses" across its radioligand manufacturing sites (rltnow.novartis.com, 2026) and 250,000 doses from four facilities in the US and Europe (release of 5 January 2024). The figure covers every site and every radioligand therapy, including Lutathera. The model now compares the share available to Pluvicto (80% utilisation, 80% allocation) with global Pluvicto demand, US and rest of world together, scaling both back pro rata when demand exceeds it. No site capacities are disclosed, so each announced US site (Denton, Winter Park) adds an assumed 25,000 doses; the 2024 Japan and China sites are excluded because no capacity or start date was found. A source note claiming "nearly 60,000 RLT doses produced in the US in 2025" could not be found on the cited page and was removed. Effect: none in the bear or base case; in the bull case the network binds from 2031 (-$1.3 per share).

### 4. Patients moving from mHSPC to mCRPC

Patients were removed from the mCRPC pool two years after mHSPC on the basis of demand, before any capacity limit. They are now removed on the basis of patients who actually received a PSMA radioligand therapy: those lost to competitors plus Pluvicto patients after any capacity shortfall. Effect: negligible in the base case; +$0.04 in the bull case.

### 5. Validation

The error is stated as -5.24% (predicted $1,422m against reported $1,501m for nine-month 2026 US sales). The unused input `mcrpc_uptake_2025` (35.5%), which disagreed with the 40.4% uptake in the test, was removed.

### 6. Pipeline

The top-down path reaching $16.0bn by 2035 had no asset-level support. It was replaced by `data/pipeline_assets.csv`: the ten late-stage assets Novartis lists with multi-billion peak sales guidance (Meet Novartis Management, 19 November 2026, slide 13), plus remibrutinib in relapsing multiple sclerosis, which sits inside the $8bn Rhapsido guidance but not in the Rhapsido brand path. Each asset uses peak sales from management guidance (multi-billion read as $2bn, the lowest value consistent with the wording), the BIO 2011 to 2020 probability of approval for its disease area and phase, launch one year after the first planned submission, and a linear six-year ramp. Del-desiran carries Phase II odds and a one-year delay after its Phase III missed its primary endpoint; pelacarsen is excluded after HORIZON missed. Effect: -$4.1 per share in the base case.

### 7. Terminal working capital

The terminal value grew 2035 free cash flow, which included a working capital release because sales fall in 2035 ($0.6bn in the original model). It was changed to grow cash flow before working capital and deduct the working capital that growth needs. Effect: -$4.1 per share. The second review replaced this method with the return-on-capital approach above.

### 8. Other changes

- Evidence types are shown next to each input in the dashboard, report and Excel model.
- Consensus for 2030 and 2035 is compared with the model (`data/consensus_sales.csv`).
- The Excel model gained Pipeline, Consensus and Revisions sheets; `src/check_workbook.py` recalculates it in each scenario and compares it with Python.
