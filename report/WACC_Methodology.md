# Novartis Cost of Capital: Method, Inputs and Results

**Valuation date:** 27 November 2026 (NYSE close)
**Currency:** US dollars
**Model files:** `financial_model/Novartis_Valuation.xlsx` (sheets `Market Data`, `Beta`, `WACC`, `WACC Sensitivity`, `Model Checks`) and `notebooks/03_cost_of_capital.ipynb`

## Summary

| | Low | Base | High |
|---|---|---|---|
| Risk-free rate (10-year Treasury) | 4.94% | 4.94% | 4.94% |
| Beta (Blume adjusted) | 0.539 | 0.656 | 0.699 |
| Equity risk premium | 4.41% | 4.92% | 5.42% |
| **Cost of equity** | **7.32%** | **8.16%** | **8.73%** |
| Pre-tax cost of debt | 5.34% | 5.58% | 5.77% |
| Tax rate | 16.5% | 16.5% | 16.5% |
| After-tax cost of debt | 4.46% | 4.66% | 4.81% |
| Weight of equity / debt | 86.5% / 13.5% | 86.5% / 13.5% | 86.5% / 13.5% |
| **WACC** | **6.93%** | **7.69%** | **8.20%** |

The base WACC of 7.69% sits close to Damodaran's January 2026 cost of capital for the US pharmaceutical industry (7.85%) and between a replication of Bloomberg's default method (7.15%) and a third-party estimate from Alpha Spread (8.42%). Beta is the input that separates these figures; every other input moves WACC by less than 0.25 percentage points across reasonable ranges.

**Why it matters for the valuation.** At a 2.5% terminal growth rate, the terminal value multiple, 1 / (WACC − g), is 19.3x at the base WACC, 22.6x at the low case and 17.5x at the high case. The low case would raise terminal value by 17% and the high case would cut it by 9%. The DCF should therefore be presented with the WACC range, not a single rate.

## 1. Replacing Bloomberg with public data

The project plan called for Bloomberg's `WACC` and `BETA` functions. Each input was rebuilt from a public source, with the method documented so it can be compared line by line with the terminal later.

| Input | Bloomberg | Public source used | Source ID |
|---|---|---|---|
| Risk-free rate | Government bond yield | US Treasury daily par yield curve | S03 |
| Beta | `BETA`: adjusted beta, two years of weekly returns against the local index by default | Own regressions on Yahoo Finance prices; peer bottom-up beta | S07, CALC |
| Equity risk premium | Bloomberg's own country risk premium | Damodaran implied ERP; Kroll recommended ERP | S05, S08 |
| Capital structure | Market capitalisation and book debt | NVS price; Q3 2026 Interim Financial Report | S07, S01 |
| Cost of debt | Government yield plus a credit spread | ICE BofA AA US Corporate yield and spread (FRED); Novartis 2036 notes; Damodaran rating spreads | S04, S01, S06 |
| Tax rate | Effective tax rate | Novartis core and IFRS tax rates for 9M 2026 | S01 |

The one Bloomberg input that cannot be reproduced is its equity risk premium, which Bloomberg derives from its own model of expected market returns. The `WACC` sheet in the Excel model has blank yellow cells to record the terminal figures and a column that calculates the difference from the base case.

## 2. Risk-free rate: 4.94%

The 10-year US Treasury par yield on 27 November 2026 was 4.94% (20-year 5.36%, 30-year 5.33%). The 10-year maturity is used because:

* it is close to the duration of the explicit forecast period;
* Damodaran's implied ERP is measured against it, so the two inputs are consistent;
* Bloomberg's WACC function also uses a 10-year government yield.

The rate is in US dollars because the forecast cash flows are in US dollars (Section 9).

## 3. Beta: 0.656 base

### Regression results

Returns are total returns unless stated, the Sandoz spin-off week (4 October 2023) is removed, and the window ends on the valuation date.

| Estimate | Raw beta | Std error | R² | Observations | Adjusted beta |
|---|---|---|---|---|---|
| Bloomberg default replication (S&P 500, 2y weekly, price returns) | 0.312 | 0.144 | 0.04 | 104 | 0.539 |
| S&P 500, 2y weekly | 0.281 | 0.141 | 0.04 | 104 | 0.518 |
| S&P 500, 5y weekly | 0.387 | 0.073 | 0.10 | 259 | 0.589 |
| S&P 500, 5y monthly | 0.400 | 0.161 | 0.10 | 59 | 0.598 |
| MSCI ACWI, 2y weekly | 0.429 | 0.143 | 0.08 | 104 | 0.618 |
| **MSCI ACWI, 5y weekly** | **0.503** | **0.075** | **0.15** | **259** | **0.667** |
| MSCI ACWI, 5y monthly | 0.551 | 0.162 | 0.17 | 59 | 0.699 |
| MSCI World, 5y weekly | 0.494 | 0.074 | 0.15 | 259 | 0.661 |
| SIX listing vs SMI, 2y weekly (CHF) | 1.163 | 0.105 | 0.54 | 104 | 1.109 |
| SIX listing vs SMI, 5y monthly (CHF) | 0.872 | 0.117 | 0.49 | 60 | 0.914 |

Adjusted beta = 0.67 × raw beta + 0.33 (Blume adjustment, the same one Bloomberg applies).

### Interpretation

* **The S&P 500 explains very little of Novartis's return.** R² is below 10%, so S&P 500 betas of 0.3 to 0.4 are imprecise: the 95% confidence interval for the two-year estimate runs from roughly 0.03 to 0.59.
* **The global index fits better.** Against MSCI ACWI, R² roughly doubles and the beta rises to about 0.5. Novartis is a Swiss company with 59% of 9M 2026 sales outside the US, and its shareholders hold globally diversified portfolios, so a global index is the more relevant market.
* **Beta has drifted down.** The rolling two-year beta fell from around 1.0 in 2018 to about 0.3 against the S&P 500 and about 0.4 against MSCI ACWI today. Part of this is real (Novartis became a focused innovative medicines company after separating Alcon in 2019 and Sandoz in 2023). Part reflects an S&P 500 led by a small group of technology stocks whose returns have little to do with drug sales.
* **The SMI beta is not comparable.** Novartis is one of the three largest SMI constituents alongside Roche and Nestlé, so a regression on the SMI partly regresses Novartis on itself. Bloomberg's default beta for `NOVN SW Equity` will therefore look very different from `NVS US Equity`.

### Peer bottom-up beta

Twelve large-cap innovative pharma companies were regressed on the same basis (MSCI ACWI, five years weekly): Eli Lilly, Johnson & Johnson, AbbVie, Roche, Merck & Co., AstraZeneca, Amgen, Novo Nordisk, Pfizer, Sanofi, Bristol-Myers Squibb and GSK. Raw betas range from 0.25 (Johnson & Johnson) to 0.86 (Novo Nordisk), with a median of 0.479.

Each was unlevered with the Hamada formula, βu = βL / [1 + (1 − t) × D/E], using a 21% tax rate and market-value debt to equity. The median unlevered beta is 0.415. Relevered at Novartis's market-value D/E of 0.156 and 16.5% tax rate, it gives a raw beta of 0.469 and an adjusted beta of 0.644.

### Selection

| Case | Beta | Basis |
|---|---|---|
| Low | 0.539 | Bloomberg default method for `NVS US Equity` |
| Base | 0.656 | Average of Novartis's own adjusted beta (0.667) and the adjusted bottom-up beta (0.644) |
| High | 0.699 | MSCI ACWI, five years monthly, adjusted |

The two base inputs come from independent data (one company versus twelve peers) and agree within 0.03, which supports the estimate. Damodaran's industry beta for Drugs (Pharmaceutical), 0.89 unlevered in the US and 0.96 globally, is not used because it averages hundreds of small and mid-cap drug developers whose returns depend on individual trials.

## 4. Equity risk premium: 4.92% base

| Estimate | ERP on a 10-year basis | Notes |
|---|---|---|
| Damodaran implied ERP, 1 November 2026 | 4.41% | Backed out of S&P 500 prices and expected cash flows; measured against a 4.94% 10-year Treasury |
| Kroll recommended US ERP, reaffirmed 2 September 2026 | 5.42% | Kroll recommends 5.0% paired with the spot 20-year Treasury (5.36%). Adding the 0.42 point gap between the 20-year and 10-year yields restates it on a 10-year basis |
| Damodaran implied ERP plus Novartis country risk | 5.20% | Adds the sales-weighted country risk premium of Novartis's markets in excess of the US (Section 4.1) |

**Base:** average of the two market-wide estimates (Damodaran and Kroll) = 4.92%.
**Low:** lowest estimate = 4.41%. **High:** highest estimate = 5.42%.

Damodaran's figure is a forward-looking market-implied premium; Kroll's is a practitioner recommendation widely used in valuation work. Averaging them avoids depending on either method.

### 4.1 Sales-weighted country risk

| Region (Novartis reporting) | Sales 9M 2026 (USD m) | Weight | Country risk premium |
|---|---|---|---|
| United States | 17,342 | 41.2% | 0.23% |
| Europe | 12,929 | 30.8% | 1.04% |
| Asia/Africa/Australasia | 8,877 | 21.1% | 1.81% |
| Canada and Latin America | 2,895 | 6.9% | 3.32% |
| **Weighted** | **42,043** | | **1.02%** |

Country risk premiums are Damodaran's July 2026 figures, GDP-weighted within each region. The weighted premium is 0.79 points above the US figure, which gives the 5.20% estimate. It is kept as evidence for the upper half of the range rather than added to the base case, because Novartis's earnings in higher-risk markets are diversified across many countries and its investors are global.

## 5. Capital structure at market values

| USD m, 30 September 2026 unless stated | Value |
|---|---|
| Share price, 27 Nov 2026 (USD) | 154.08 |
| Shares outstanding (m) | 1,888.6 |
| **Market value of equity** | **290,995** |
| Financial debt, book (non-current 36,699 + current 9,650) | 46,349 |
| Fair value adjustment on bonds (37,400 fair value − 40,404 carrying) | (3,004) |
| Lease liabilities (1,683 + 278) | 1,961 |
| **Debt at market value** | **45,306** |
| Weight of equity / debt | 86.5% / 13.5% |
| Net debt, company definition (reconciles to reported USD 37.4 bn) | 37,374 |

* **Fair value of debt.** The Q3 report discloses that the bonds' fair value was USD 37.4 bn against a carrying amount of USD 40.4 bn. Older low-coupon bonds trade below par after the rise in yields, so book value overstates the market claim of debt holders.
* **Leases.** Lease liabilities are not in Novartis's net debt definition but are included here. Under IFRS 16, lease payments sit in financing cash flows, so an FCFF built from IFRS statements is measured before them. The DCF equity bridge must deduct the same USD 1,961 m.
* **Leverage has risen.** Net debt increased from USD 21.9 bn at the end of 2025 to USD 37.4 bn after the Avidity Biosciences acquisition (completed 27 February 2026). Bond issuance raised USD 12.9 bn in the first nine months of 2026: USD 11.0 bn notional in US dollars, used to repay the acquisition bridge loan, and EUR 1.7 bn in euros. The debt weight is still modest, so the WACC is driven mainly by the cost of equity.
* **Share count.** The 30 September figure is used. Buybacks after that date reduce the count slightly; the effect on the debt weight is below 0.1 percentage point.

## 6. Cost of debt: 5.58% pre-tax base

| Method | Pre-tax | Working |
|---|---|---|
| **ICE BofA AA US Corporate effective yield (base)** | **5.58%** | Novartis is rated Aa3 (Moody's) and AA- (S&P); 26 Nov 2026 |
| 10-year Treasury + AA spread | 5.66% | 4.94% + 0.72% option-adjusted spread |
| Novartis new-issue spread (high) | 5.77% | 4.900% notes due 2036 priced at 99.719, a 4.94% yield, about 0.83 points over the 10-year Treasury in the issue window; applied to today's Treasury |
| Synthetic rating (low) | 5.34% | Core operating income / interest = 13.3x (IFRS 8.5x), which maps to Aaa/AAA in Damodaran's table; 0.40% spread |
| Historical rate (not used) | 4.25% | Annualised 9M interest expense / average financial debt; reflects coupons fixed when rates were lower |

The AA index yield is used as the base because it is an observable market rate for Novartis's credit quality on the valuation date. The new-issue spread is higher because it includes the concession paid on a USD 11 bn deal and because AA spreads have widened from 0.53% in the issue window to 0.72%. The exact pricing date of the 2026 notes is not disclosed, so this estimate uses the average Treasury yield over the window in which the bonds were issued.

**Tax rate.** The base case uses the 9M 2026 core tax rate of 16.5%, the same rate the forecast applies to operating profit. Most USD bonds are issued by Novartis Capital Corporation in the US, where the federal rate is 21%, so the true interest tax shield may be larger. Using 21% lowers WACC by about 0.03 points.

## 7. Sensitivity

Each 0.1 change in beta moves WACC by about 0.43 percentage points (86.5% equity weight × 4.92% ERP). Each 0.5 point change in the ERP moves it by about 0.28 points at the base beta. The full beta and ERP grid is in the `WACC Sensitivity` sheet and in `figures/wacc_sensitivity_heatmap.png`.

## 8. Comparison with Bloomberg's method and published estimates

| Estimate | WACC | Main reason for the difference from the base case |
|---|---|---|
| This project, base case | 7.69% | |
| Bloomberg method, public data | 7.15% | Beta of 0.539 from a two-year S&P 500 regression; book debt weights; IFRS tax rate of 19.3%. ERP set to this project's base because Bloomberg's own premium is proprietary |
| Alpha Spread (accessed 29 Nov 2026) | 8.42% | Beta of 0.9, method not disclosed; ERP 4.3%; risk-free rate 4.93%; debt weight 11.25% |
| Damodaran, US pharma industry (Jan 2026) | 7.85% | Industry average that includes small drug developers with higher betas |
| Damodaran, global pharma industry (Jan 2026) | 9.22% | Higher average beta and higher equity risk premiums for companies in riskier markets |

**Explanation of differences.** Beta accounts for nearly all of the spread. Alpha Spread's ERP (4.3%) is lower than the base case, yet its WACC is 0.73 points higher because its beta is 0.25 higher. The Bloomberg-method figure is lower for the opposite reason. Cost of debt, debt weight and tax rate together account for less than 0.1 point of any difference.

## 9. Currency consistency

The forecast is in US dollars, so every rate is in US dollars. Novartis reports in USD and its NYSE-listed ADR represents one ordinary share, which keeps the valuation in one currency.

The Swiss 10-year government yield was 0.51% in October 2026. Using it as the risk-free rate with USD cash flows would produce a WACC of about 3.9% and overstate the value of the company, because USD cash flows carry higher expected inflation (10-year breakeven 2.15%) and a higher real rate (10-year TIPS 2.73%) than CHF. If a CHF valuation is ever needed, the USD WACC should be converted with the yield differential: (1 + 7.69%) × (1 + 0.51%) / (1 + 4.94%) − 1 = 3.14%, and applied only to CHF cash flows.

## 10. Limitations

* Regression betas for large-cap pharma are imprecise (R² of 4% to 17%), so the beta range matters more than any single estimate.
* Peer market capitalisation and debt come from a Yahoo Finance snapshot; total debt includes leases, and debt in EUR, GBP, CHF and DKK was converted at 27 November 2026 exchange rates.
* The ERP is an estimate, not an observable price. Damodaran and Kroll use different methods and different reference maturities.
* The cost of debt uses an index of AA-rated bonds with an average maturity that may differ from Novartis's debt.
* The share count and balance sheet are as of 30 September 2026, two months before the valuation date. The DCF therefore discounts cash flows to 30 September and carries the equity value forward to 27 November at the 8.16% cost of equity (report/Model_Revisions.md, section 2).
* The capital structure is held constant. If Novartis keeps adding debt for acquisitions, the debt weight and the beta would both rise.

## 11. When Bloomberg access returns

1. `NVS US Equity BETA <GO>`: record raw and adjusted beta, the index and the window. Compare with the "Bloomberg default replication" row (0.312 raw, 0.539 adjusted).
2. `NVS US Equity WACC <GO>`: record the risk-free rate, country risk premium, beta, cost of debt, tax rate and weights in column F of the `WACC` sheet.
3. Use column G of that sheet and Section 8 to explain each difference.
4. Do not publish the Bloomberg values in the public repository; publish only the comparison and the reasons.

## Sources

| ID | Source |
|---|---|
| S01 | Novartis, Q3 2026 Interim Financial Report, 27 October 2026. https://www.novartis.com/sites/novartis_com/files/q3-2026-interim-financial-report-en.pdf |
| S02 | Novartis, media release "Novartis delivered sales growth and core margin expansion in Q3, raised FY core operating income guidance", 27 October 2026. https://www.novartis.com/news/media-releases/novartis-delivered-sales-growth-and-core-margin-expansion-q3-raised-fy-core-operating-income-guidance |
| S03 | US Department of the Treasury, Daily Treasury Par Yield Curve Rates, 27 November 2026. https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve&field_tdr_date_value=2026 |
| S04 | Federal Reserve Bank of St. Louis, FRED: DGS10, BAMLC0A2CAAEY, BAMLC0A2CAA, BAMLC0A1CAAAEY, BAMLC0A3CAEY, T10YIE, DFII10, IRLTLT01CHM156N. https://fred.stlouisfed.org |
| S05 | A. Damodaran, implied equity risk premium, 1 November 2026. https://pages.stern.nyu.edu/~adamodar/New_Home_Page/home.htm |
| S06 | A. Damodaran, datasets: betas, betaGlobal, wacc, waccGlobal, ratings (January 2026); ctryprem (July 2026). https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datacurrent.html |
| S07 | Yahoo Finance daily prices and company snapshots, downloaded with yfinance on 29 November 2026. https://finance.yahoo.com |
| S08 | Kroll, "Kroll Cost of Capital Recommendations Updated to Use Spot Risk-Free Rates", September 2026. https://www.kroll.com/en/reports/cost-of-capital/recommended-us-equity-risk-premium-and-corresponding-risk-free-rates |
| S09 | Alpha Spread, Novartis AG (NVS) discount rate, accessed 29 November 2026. https://www.alphaspread.com/security/nyse/nvs/discount-rate |

The full variable-level register, with page references, is in `data/sources.csv`.
