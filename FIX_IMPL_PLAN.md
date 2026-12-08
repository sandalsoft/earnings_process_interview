# Fix Implementation Plan

This implementation plan addresses every formula defect, period-consistency gap, YoY-only derivable actual omission, dropped disclosed line item, and narrative/editorial text violation identified in `VALIDATION.md`, and explicitly flags items that cannot be resolved by code changes alone.

---

## Phase 1: Schema & Extraction Prompt Updates (`schemas/` & `src/client.py`)

### 1.1 `schemas/cash_flow.py` — Complete Comparative Cash Flow & Balance Sheet Fields
- **Add missing prior-period CapEx proceeds fields** to `CashFlowLiquiditySchema`:
  - `q_prior_ppe_sales_and_incentives_proceeds: CitedNumber` (Amazon Q4 2023 p. 5: `$1,235M`).
  - `cum_prior_ppe_sales_and_incentives_proceeds: CitedNumber` (Amazon FY 2023 p. 5: `$4,596M`).
- **Add missing financing cash flow lines & prior-period comparatives:**
  - `q_prior_long_term_debt_repayments: CitedNumber` (Amazon Q4 2023: `$290M`) and `cum_prior_long_term_debt_repayments: CitedNumber` (Amazon FY 2023: `$3,676M`; Apple 9M FY23: `$11,151M`).
  - `q_prior_finance_lease_principal_repayments: CitedNumber` (`$779M`) and `cum_prior_finance_lease_principal_repayments: CitedNumber` (`$4,384M`).
  - `q_prior_financing_obligations_principal_repayments: CitedNumber` (`$73M`) and `cum_prior_financing_obligations_principal_repayments: CitedNumber` (`$271M`).
  - `cum_commercial_paper_repayments_net: CitedNumber` (Apple 9M FY24 p. 8 & Note 7 p. 13: `$2,985M`) and `cum_prior_commercial_paper_repayments_net: CitedNumber` (Apple 9M FY23: `$5,971M`).
  - `cum_prior_common_stock_repurchased_cfs: CitedNumber` (Apple 9M FY23 p. 8: `$56,547M`) and `cum_prior_dividends_paid_cfs: CitedNumber` (Apple 9M FY23 p. 8: `$11,267M`).
- **Add comparative prior-period Balance Sheet & ending cash fields:**
  - `bs_prior_period_date: str | None` (e.g., `"2023-12-31"` for Amazon YoY vs. `"2023-09-30"` for Apple Form 10-Q fiscal year-end).
  - `cfs_prior_ending_cash_and_restricted_cash`, `bs_prior_cash_and_cash_equivalents`, `bs_prior_current_marketable_securities`, `bs_prior_non_current_marketable_securities`, `prior_restricted_marketable_securities_amount` (Apple Note 4 fn 2: `$13,800M`), `bs_prior_commercial_paper`, `bs_prior_current_term_debt`, `bs_prior_long_term_debt`, and `bs_prior_long_term_lease_liabilities`.

### 1.2 `schemas/financials.py` — Ex-FX Actuals, Disclosed Rates & KPI Scope Typing
- **Constant-currency (`Ex-FX`) & disclosed rate fields:**
  - On `FinancialsSchema`: add `disclosed_cum_net_sales_ex_fx_yoy_pct: CitedNumber` (Amazon FY 2024: `11%`) and `cum_fx_impact_millions: CitedNumber` (Amazon FY 2024 p. 1: `-2300`).
  - On `IncomeStatementPeriod`: add `disclosed_operating_income_ex_fx_yoy_pct: CitedNumber` (Amazon p. 10: Q4 `60%`, TTM `86%`), `operating_income_fx_impact_millions: CitedNumber` (Amazon p. 10: Q4 `14`, Q4 23 `85`), and `disclosed_effective_tax_rate_pct: CitedNumber` (Apple p. 20: `15.9%`, `12.5%`, `15.8%`, `14.6%`).
- **Scope & kind metadata on `OperationalKPI`:**
  - Add `period_scope: Literal["Q_3M", "CUM_YTD_OR_FY", "TTM_12M", "POINT_IN_TIME"]` so `TTM` metrics cannot be mislabeled as `Q4 2024` or written into `3M` columns.
  - Add `metric_kind: Literal["level", "yoy_growth_only", "ratio_or_share_pct"]` so YoY-only `%` disclosures (`WW paid units -- Y/Y growth`) route to `YoY Change (%)` rather than `Current Quarter` level cells.
  - Add `cum_value: CitedNumber` and `cum_prior_value: CitedNumber` and instruct prompts to prefer exact `$M` multi-period statement figures (e.g., Apple p. 7 Equity Statement common stock repurchased `$26,221M` vs. `$18,140M` 3M and `$70,611M` vs. `$56,368M` 9M; dividends declared per share `$0.25` vs. `$0.24` 3M and `$0.73` vs. `$0.70` 9M) over rounded `$B` MD&A prose.

### 1.3 `schemas/segments.py` — Segment Ex-FX Operating Income Fields
- Add `q_operating_income_fx_impact_millions: CitedNumber` and `q_disclosed_operating_income_ex_fx_yoy_pct: CitedNumber` to `SegmentMetricRow` (Amazon p. 11: North America `$(49)M` / `44%`, International `$6M`, AWS `$57M` / `48%`).

### 1.4 `schemas/guidance.py` & `src/client.py` — Benchmarks & Fact-Only Prompt Enforcement
- Add `prior_period_revenue_benchmark: CitedNumber` to `GuidanceSchema` (Amazon p. 10 Q1 2024 net sales: `$143,313M`).
- Update `SYSTEM_PROMPT_CORE_FINANCIALS` in `src/client.py` plus field descriptions on `qualitative_highlights` and `qualitative_outlook_and_risks`:
  - **Ban promotional superlatives** (*"fastest speeds ever"*, *"record-breaking"*, *"biggest in over a decade"*, *"world's largest"*); require atomic factual items (named AWS customer agreements on p. 3, new AWS Regions, product launches, and quantified operational figures such as *Thursday Night Football* `13.2M` average viewers / `+11%` YoY).
  - **Ban generic SEC safe-harbor legal boilerplate**, seasonality disclaimers, and subjective `"believes"` prose from `Guidance`; keep only concrete factual disclosures with specific thresholds, amounts, or dates (e.g., `$0.25/sh` dividend & annual dividend policy, ECJ Q4 2024 State Aid ruling schedule, EU DMA `10%` statutory fine cap).

---

## Phase 2: Workbook Renderer Fixes (`src/excel_writer.py`)

### 2.1 Fix Expense Sign Conventions & YoY `%` Formulas
- Normalize P&L `Provision for Income Taxes` sign convention consistently across issuers (positive for tax expense, negative for tax benefit) so `AMZN` and `AAPL` follow identical sign semantics on `Financials`.
- Add `_yoy_expense_magnitude_pct_formula(cur_cell, prior_cell)` (`=(ABS(cur)-ABS(prior))/ABS(prior)`) for negative-signed reconciling deduction lines (`AAPL` `Segments` Note 11 `Research and development expense` `-8,006` vs. `-7,442` → `+7.6%`; `Other corporate expenses, net` `-1,737` vs. `-1,650` → `+5.3%`).
- Keep `_yoy_pct_formula` with `Loss-to-Profit` / `Profit-to-Loss` guards strictly for signed profit/income lines (e.g., `International` operating income `-419` → `+1,315` and `Non-Operating Income / (Expense)` `-265` → `+142`).

### 2.2 Fix `Financials` Tab
1. **Eliminate duplicate `Cost of Sales` on `AMZN`:** Skip `cost of sales` inside the `opex_breakdown` loop when `Cost of Sales` has already been rendered above `Implied Gross Profit`, while keeping `Total Operating Expenses (As Reported)` intact.
2. **Render dropped disclosed P&L rows:**
   - Render `Equity-method investment activity, net of tax` (`AMZN` `$(20)M` Q4 24, `$0` Q4 23, `$(101)M` FY 24, `$(12)M` FY 23) between `Provision for Income Taxes` and `Net Income` whenever non-null so the P&L ties visually down to `Net Income`.
   - Render `Products Cost of Sales` and `Services Cost of Sales` (`AAPL` p. 4) and MD&A `Products Gross Margin` / `Services Gross Margin` (`$M` and `%`, `AAPL` p. 19) when present.
3. **Cite disclosed margins & tax rates + standardize `pp` change columns:**
   - Where margin or effective tax rate `%` is explicitly printed in the source (`AMZN` p. 10 `11.3%` / `7.8%` / `10.8%` operating margin; `AAPL` p. 19 `46.3%` / `44.5%` / `46.2%` / `43.8%` gross margin `%` and p. 20 `15.9%` / `12.5%` / `15.8%` / `14.6%` effective tax rate), write the blue cited literal; use black derived formulas only where undisclosed.
   - Standardize percentage-point change formulas (`=Cur - Prior`, formatted as `+0.0" pp";(0.0" pp");"-"`) across **all** `%` rows (`Gross Margin %`, `Operating Margin %`, `Effective Tax Rate %`, `SBC % of Net Sales`) for both quarterly and cumulative periods.
4. **Normalize share count units in `LP_Portfolio_Comp_Master.xlsx`:**
   - Convert share counts to `millions` in the Master comparable workbook (`=raw_thousands/1000` when `shares_unit == "thousands"`, or display a normalized `Weighted-Average Shares (millions)` row) so `AutoFilter` columns share identical units across `AMZN` and `AAPL`.
5. **Render YoY-only `%` + derivable actuals cleanly & fix KPI column placement:**
   - Expand `Constant-Currency (Ex-FX) Net Sales` into:
     - `Disclosed Net Sales YoY Growth (Ex-FX)` (`11.0%` in `Col H` for Q4; `11.0%` in `Col K` for FY),
     - `Disclosed FX Impact on Net Sales` (`-$900M` [`-$0.9B` rounded] in Q4; `-$2,300M` [`-$2.3B` rounded] in FY), and
     - `Implied Constant-Currency Net Sales (Derived, $0.1B Rounded)` (`=E8-E_FX` → `~$188,692M` / `$188.7B` Q4; `~$640,259M` / `$640.3B` FY).
   - Add `Constant-Currency (Ex-FX) Operating Income` (`+60.0%` Q4 / `+86.0%` FY YoY `%`, `+$14M` favorable FX impact, and exact derived `$21,189M` Q4 constant-currency operating income `=E_OpInc - E_OpInc_FX`).
   - Route `metric_kind == "yoy_growth_only"` (`WW paid units -- Y/Y growth`) so `11.0%` is written to `Col H` (`YoY Change (%)`), `Cols E–G` remain blank (`Actual volume undisclosed in source`), and no `(E-F)/ABS(F)` formula is generated.
   - Remove the four duplicate `TTM` OCF/FCF rows from `Financials` quarterly columns (they are already covered on `Cash Flow`).

### 2.3 Fix `Segments` Tab
- Add cumulative period columns (`Cum Net Sales`, `Prior Cum Net Sales`, `Cum Sales YoY (%)`, `Cum Op. Income`, `Prior Cum Op. Income`, `Cum Op. Inc YoY (%)`, `Cum Op. Margin (%)`) alongside the quarterly columns, rendering `AMZN` `FY 2024` vs. `FY 2023` segments and `AAPL` `9M FY2024` vs. `9M FY2023` segments, Note 11 corporate bridge, and disaggregated product categories.
- Render disclosed segment operating margins (`AMZN` p. 11: `8.0%`, `3.0%`, `36.9%`), disclosed segment/category ex-FX sales YoY `%`, and `AMZN` segment FX operating income impacts + derived constant-currency segment operating income (`NA $9,305M`, `Intl $1,309M`, `AWS $10,575M`).

### 2.4 Fix `Cash Flow` Tab
- Populate `F8` (`$1,235M`) and `H8` (`$4,596M`) on `Proceeds from Property & Equipment Sales and Incentives`.
- Fix `Net CapEx` (`Row 9`) to compute all four periods:
  - `E9`: `=E7-IF(ISNUMBER(E8),E8,0)` (`$26,052M`)
  - `F9`: `=IF(ISBLANK(F7),"",F7-IF(ISNUMBER(F8),F8,0))` (`$13,353M`)
  - `G9`: `=G7-IF(ISNUMBER(G8),G8,0)` (`$77,658M`)
  - `H9`: `=IF(ISBLANK(H7),"",H7-IF(ISNUMBER(H8),H8,0))` (`$48,133M`)
- Fix `Free Cash Flow — Derived` (`Row 10`) to compute `F10` (`=IF(OR(ISBLANK(F6),ISBLANK(F9)),"",F6-F9)` → `$29,112M`) and `H10` (`$36,813M`, matching `H11 = $36,813M` and correcting `Cum YoY %` from `+18.6%` to `+3.8%`), and add a `3M YoY (%)` column next to `Prior Quarter (3M)`.
- Render `Principal repayments of financing obligations` (`AMZN` Q4 `$422M` vs. `$73M`; FY `$669M` vs. `$271M`), `AAPL` `Repayments of commercial paper, net` (`9M $2,985M` vs. `$5,971M`), and all prior-period financing and Balance Sheet comparatives (explicitly labeling `AAPL` Balance Sheet comparative delta as `9M Change vs. 2023-09-30` rather than `YoY %`).

### 2.5 Fix `Guidance` & `Notes` Tabs
- On `AMZN` `Guidance` Row 6 (`Net Sales Guidance Range`), populate `Prior Benchmark` (`Col I`) with Q1 2024 Net Sales (`$143,313M` from p. 10) and add derived YoY `$M` change bounds (`=F6-I6` → `+$7,687M` low; `=G6-I6` → `+$12,187M` high), keeping the `~$2.1B` / `150 bps` FX assumption in the dedicated Assumptions rows.
- When `has_quantitative_guidance` is `False` (`AAPL`), omit the merged prose placeholder row (`E6:I6`) and its `Derived / Formula` label cleanly.
- Replace all Row 2 worksheet subtitles with neutral, factual unit/color legends (`"Amounts in USD millions except per-share amounts and share counts as labeled. Blue = source literal; Black = formula."`).
- Remove Reducto job IDs, Studio links, API credit spend, and editorial phrases (*"confirming zero column drift"*, *"Zero-Hallucination Policy"*) from the LP-facing `Notes` tab (retaining provenance/credit telemetry exclusively in `out/run_telemetry.jsonl` and `out/validation_report.json`).

---

## Phase 3: Validation Engine, Fixtures & Test Suite (`src/validate.py`, `tests/`, `src/benchmark.py`)

1. **`src/validate.py` — Expand Deterministic Accounting Checks:**
   - Add `Pre-Tax Income + Income Tax Provision + Equity-Method Investment Activity == Net Income` check (quarter and cumulative).
   - Add **Prior-Year TTM FCF** tie-out (`84,946 - (52,729 - 4,596) == 36,813`) and **Amazon FCF Variants 2 & 3** tie-outs (`38,219 - 2,043 - 669 == 35,507` and `38,219 - 572 - 767 - 669 == 36,211`).
   - Add **Cumulative Segment Sales & Operating Income** tie-outs (`FY 2024` for `AMZN`; `9M FY2024` for `AAPL`).
2. **`tests/test_excel_writer.py` & `tests/test_validate.py` — Workbook Regression Assertions:**
   - Evaluate and assert that `AMZN` `Cash Flow` prior-cumulative Derived FCF equals Disclosed prior TTM FCF (`$36,813M`) and Q4 2023 Derived FCF equals `$29,112M`.
   - Assert negative-signed reconciling expense rows yield positive YoY `%` when expense magnitude increases (`AAPL` Note 11 R&D `+7.6%`).
   - Assert no `TTM` metric is placed in a `Current Quarter` column with a `3M` quarter scope, and no `yoy_growth_only` KPI sits in a `Current Quarter` level column.
   - Assert zero occurrences of boilerplate safe-harbor disclaimers, PR superlatives, or Reducto job/credit strings in generated `.xlsx` cells.
3. **Fixture Refresh & End-to-End Verification:**
   - Update `src/benchmark.py` for any renamed/added schema fields.
   - Run `make run` (reusing cached `jobid://` parse IDs) to populate newly added `CitedNumber` fields into `tests/fixtures/amzn_extracted.json` and `tests/fixtures/aapl_extracted.json`.
   - Run `make test` (offline with `REDUCTO_API_KEY` unset) to verify all schema, reconciliation, and workbook assertions pass.

---

## Flagged Limitations: Issues That Cannot Be Addressed (or Fully Resolved) by Code Changes Alone

1. **Undisclosed Actual Counts Behind YoY-Only `%` Metrics (Underdetermined in Source PDFs):**
   - **Affected items:** `AMZN` `WW paid units -- Y/Y growth` (`+11%` Q4 2024 / `+12%` Q4 2023, p. 12), `Kindle devices sold` (`+30%` YoY, p. 2), and `U.S. Prime same-day/overnight items delivered` (`>65%` YoY, p. 2).
   - **Why code cannot resolve it:** Neither `AMZN-Q4-2024-Earnings-Release.pdf` nor any supplemental schedule discloses current or prior absolute unit volumes. Code will place the `%` values in `YoY Change (%)` and mark the actual level as omitted (`undisclosed base`), which satisfies *"include both percentage and actual value **if derivable**,"* but cannot compute actual unit counts without external data or fabrication.

2. **Exact `$1M`-Precision Constant-Currency (`Ex-FX`) Net Sales for `AMZN` (Source Rounding Limit):**
   - **Affected items:** `AMZN` Consolidated ex-FX Net Sales (`+11%` Q4 & FY, pp. 1, 10), International Segment ex-FX Net Sales (`+9%`, pp. 1, 11), and the 7 Disaggregated Revenue Category ex-FX growth rates (p. 12).
   - **Why code cannot resolve it to `$1M` precision:** While `AMZN` pp. 10–11 prints exact `$M` FX impacts for Operating Income (`$14M` consolidated, `$(49)M` NA, `$6M` Intl, `$57M` AWS), allowing `$1M`-exact constant-currency operating income derivation, `AMZN` only discloses **1-decimal `$B` rounded FX impacts** for consolidated Net Sales (`$0.9B` Q4; `$2.3B` FY on p. 1) and **zero dollar FX impacts** for segment or category Net Sales (only integer-rounded `%` rates). Code can derive `$0.1B`-approximate consolidated ex-FX Net Sales (`~$188.7B` Q4 / `~$640.3B` FY) with an explicit rounding note, but cannot recover exact `$1M` ex-FX revenue figures.

3. **Undisclosed `AAPL` 3-Month Cash Flows, Quantitative Guidance, Leases, Full-Year Totals & Unit/Headcount KPIs (Absent From Source Filing):**
   - **Affected items:** `AAPL` 3-month Q3 Operating Cash Flow, CapEx, and Free Cash Flow; next-quarter quantitative revenue/operating income guidance; balance sheet lease liabilities; 12-month totals; hardware unit shipments; employee headcount.
   - **Why code cannot populate them:** `_10-Q-Q3-2024-As-Filed.pdf` presents a `Nine Months Ended` Cash Flow Statement only (p. 8). Deriving 3-month Q3 cash flows requires subtracting 6-month YTD cash flows from Apple's Q2 FY2024 Form 10-Q, which is not in the source document set. Per the brief's missing-data rule, these must remain omitted.

4. **Cross-Issuer Fiscal Calendar, Cumulative Horizon (`12M` vs. `9M`) & Balance-Sheet Date Asymmetry:**
   - **Affected items:** Comparing `AMZN` (`Q4 2024` & `FY 2024 [12M]` ended `2024-12-31`; Balance Sheet vs. `2023-12-31` [`12M` YoY]) alongside `AAPL` (`Fiscal Q3 2024` & `9M FY2024` ended `2024-06-29`, 52-week FY24 vs. 53-week FY23; SEC Form 10-Q Balance Sheet vs. `2023-09-30` [`9M` YTD delta, not `12M` YoY]) in `LP_Portfolio_Comp_Master.xlsx`.
   - **Why code cannot align the underlying periods:** SEC Form 10-Q rules mandate comparing interim Balance Sheets to the prior fiscal year-end (`2023-09-30`), and the two sample filings cover different quarters and cumulative horizons (`12M` vs. `9M`). Code can make every period header and comparative scope explicit (`9M Change vs. FY23 End` vs. `12M YoY`) and keep issuer charts separate, but cannot align the underlying reporting periods without additional filings.

5. **Live Reducto Extract API Pass Required to Populate Newly Added Schema Fields:**
   - **Affected items:** Newly added `CitedNumber` fields not yet present in `tests/fixtures/amzn_extracted.json` or `tests/fixtures/aapl_extracted.json` (e.g., `AMZN` prior-period PPE proceeds `$1,235M` / `$4,596M`, pp. 10–11 operating income ex-FX `%` and `$M` FX impacts, p. 10 Q1 2024 `$143,313M` revenue benchmark, `AAPL` p. 8 commercial paper repayments, p. 7 `$M` 3M/9M share repurchases, and prior-period cash flow/balance sheet comparatives).
   - **Why offline code edits alone are insufficient:** Code changes immediately fix all formula bugs, sign inversions, editorial text, and writer-dropped fields already present in `tests/fixtures/*_extracted.json`, but populating newly added schema fields with authentic Reducto bounding boxes and confidence scores requires running `make run` with `REDUCTO_API_KEY` and network access (chaining off the already-cached `jobid://` parse jobs).
