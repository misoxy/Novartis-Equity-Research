# Model Revisions, November 2026 Review

The review asked whether the thesis matched the model, whether the timing was consistent, what the disclosed manufacturing capacity covers, how patients move between lines, how well the model was validated, and what evidence supports the pipeline and terminal value. Each correction below was applied in turn to the previous model (value per share, USD). The earlier methods can be rerun through the `legacy` switches in `src/model.py`; `src/build_outputs.py` writes the bridge to `data/processed/model_revisions_bridge.csv`.

| Step | Bear | Base | Bull |
|---|---|---|---|
| Previous model | 69.3 | 114.6 | 162.5 |
| RLT capacity treated as global and shared with Lutathera | 69.3 | 114.6 | 161.3 |
| mHSPC patients removed from the mCRPC pool on actual treatment | 69.3 | 114.6 | 161.3 |
| Cash flows discounted to the 30 Sep balance sheet date, equity rolled forward | 69.2 | 114.4 | 161.2 |
| Terminal cash flow with steady-state working capital | 64.7 | 110.3 | 157.9 |
| Bottom-up risk-adjusted pipeline replaces the top-down path | 63.0 | 106.2 | 151.5 |

The rating is unchanged at SELL. The corrections lowered value in every scenario, and the bull case is now below the share price.

## 1. Thesis and model outputs

The previous summary said treatment capacity, not manufacturing, limited Pluvicto. In the base case US treatment capacity binds only in 2027; demand is the limit in every other year. The plateau in US sales since Q4 2025 is better explained by demand: the hold-out test (section 5) reproduces 2026 sales with uptake held flat and no capacity limit. The thesis now says the plateau reflects demand after the March 2025 pre-taxane label was fully in place, that capacity matters mainly in the bull case, and that Pluvicto does not drive the valuation.

## 2. Timing of the valuation

Previously, cash flows were discounted from the share price date (27 November 2026) while debt, cash and shares were taken at 30 September 2026, and a full quarter of Q4 2026 cash flow was added undiscounted. All cash flows from 1 October 2026 are now discounted to 30 September 2026 at mid-period (Q4 2026 at 0.126 years, each later year at mid-year), so they match the balance sheet in the bridge. The equity value is then carried forward 58 days to 27 November 2026 at the 8.16% cost of equity; Novartis pays its dividend in March, so nothing is distributed in between. Effect: about USD -0.1 per share.

## 3. Manufacturing capacity

`data/assumptions.csv` described the 250,000 doses as installed US capacity. Novartis's own statements describe network capacity: "more than 250,000 doses" across its RLT manufacturing sites (rltnow.novartis.com, 2026) and capacity of 250,000 doses from four active facilities in the US and Europe (release of 5 January 2024). The figure covers every site and every RLT, including Lutathera. The model now compares the share of that global capacity available to Pluvicto (80% utilisation, 80% allocation) with global Pluvicto demand, US and rest of world together. When demand exceeds it, both regions are scaled back pro rata. No per-site capacity is disclosed, so each announced US site (Denton, Winter Park) still adds an assumed 25,000 doses; the 2024 Japan and China sites are excluded because no capacity or start date was found. The source register entry claiming "nearly 60,000 RLT doses produced in the US in 2025" could not be found on the cited page and was removed. Effect: none in the base or bear case; in the bull case the network binds from 2031 (USD -1.3 per share).

## 4. Patients moving from mHSPC to mCRPC

Patients were removed from the mCRPC pool two years after mHSPC on the basis of demand, before any capacity limit. They are now removed on the basis of patients who actually received a PSMA RLT: those lost to competitors plus Pluvicto patients after any capacity shortfall. Patients whose mHSPC demand was not met stay in the later-line pool. Effect: negligible in the base case; USD +0.04 in the bull case.

## 5. Validation

The hold-out error is -5.24% (predicted USD 1,422 m against reported USD 1,501 m for 9M 2026 US sales). The test is out of sample in data terms only. The structural inputs were set in November 2026 with the 2026 results known, and doses per patient and the gross-to-net discount appear on both sides and cancel, so the test checks only the eligible pool and the price. It is described as a consistency check, not an independent forecast test. The unused input `mcrpc_uptake_2025` (35.5%), which disagreed with the 40.4% uptake in the test, was removed.

## 6. Pipeline

The previous pipeline was a top-down path reaching USD 16.0 bn by 2035 with no asset-level support. It is replaced by `data/pipeline_assets.csv`: the ten late-stage assets Novartis lists with multi-billion peak sales guidance (Meet Novartis Management, 19 November 2026, slide 13) plus remibrutinib in relapsing MS, which sits inside the USD 8 bn Rhapsido guidance but is not in the Rhapsido brand path. Each asset uses:

- peak sales from management guidance, reading multi-billion as USD 2 bn, the lowest value consistent with the wording (pelabresib split 40% EU, filed, and 60% US, awaiting MANIFEST-3; remibrutinib in MS at USD 8 bn less the modelled CSU and CIndU path);
- the probability of FDA approval for its disease area and phase from BIO, Informa and QLS, Clinical Development Success Rates 2011-2020 (Figure 5b);
- launch one year after the first planned submission in the Q3 2026 report or the investor deck, and a linear six-year ramp.

Del-desiran carries Phase II odds and a one-year delay after its Phase III missed its primary endpoint. Pelacarsen is excluded after HORIZON missed. Assets without peak guidance, Phase I projects and future deals are not in the explicit forecast and enter only through terminal growth. The build gives USD 5.1 bn in 2030 and USD 12.6 bn in 2035. Effect: USD -4.1 per share in the base case.

## 7. Terminal value

The terminal value grew 2035 free cash flow, which includes a working capital release because sales fall in 2035 (USD 0.6 bn in the previous model, USD 1.0 bn now), at 2% for ever. It now grows 2035 cash flow before working capital and deducts the working capital that 2% growth needs. Terminal growth stays at 2.0%, with its basis stated: below 2.15% US breakeven inflation and below management's long-term mid-single-digit ambition. Two cross-checks are reported: the implied exit multiple (11.6x 2035 EBITDA against 15.25x for US pharmaceuticals, Damodaran, January 2026) and the implied return on new capital (55%, which is generous). Effect: USD -4.1 per share.

## 8. Other changes

- Evidence types are shown next to each input in the dashboard, report and Excel (reported actual, management guidance, external evidence, analyst assumption).
- Bloomberg consensus for 2030 and 2035, as shown by Novartis, is compared with the model (`data/consensus_sales.csv`).
- New reverse-DCF outputs: the WACC that justifies the price (5.9%) and the value with 2035 sales at consensus (USD 129).
- The Excel model gains Pipeline, Consensus and Revisions sheets; `src/check_workbook.py` recalculates it in each scenario and confirms it matches Python to within USD 0.01 per share.
