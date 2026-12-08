# Output Validation Methodology & Audit Findings

This document details the validation steps used to verify the generated deliverables (`out/AMZN_Q4_2024.xlsx`, `out/AAPL_FQ3_2024.xlsx`, `out/LP_Portfolio_Comp_Master.xlsx`, and `out/validation_report.json`) against the source filings (`AMZN-Q4-2024-Earnings-Release.pdf` and `_10-Q-Q3-2024-As-Filed.pdf`) and the four reporting requirements:

1. **Prioritize clarity and consistency across periods.**
2. **Where data is disclosed as YoY change only, include both percentage and actual value if derivable.**
3. **Do not include narrative or editorial commentary—just the facts.**
4. **If data in the quarterly earnings report is missing in the source document, omit it from the generated report.**

---

## 1. Step-by-Step Validation Procedure

### Step 1: Structural & Metadata Workbook Inspection (`openpyxl`, `data_only=False`)
- Loaded all three generated Excel workbooks (`out/AMZN_Q4_2024.xlsx`, `out/AAPL_FQ3_2024.xlsx`, `out/LP_Portfolio_Comp_Master.xlsx`) with `openpyxl.load_workbook(..., data_only=False)` so raw Excel formulas were preserved rather than cached display values.
- Verified worksheet inventory (`Financials`, `Segments`, `Cash Flow`, `Guidance`, `Notes`), row/column dimensions, freeze panes (`A5`), `AutoFilter` ranges, merged cell ranges, chart series references, number formats, and font color conventions (`#0000FF` for extracted source literals vs. `#000000` for derived formulas).

```bash
.venv/bin/python -c "
import openpyxl
for xlsx in ['out/AMZN_Q4_2024.xlsx', 'out/AAPL_FQ3_2024.xlsx', 'out/LP_Portfolio_Comp_Master.xlsx']:
    wb = openpyxl.load_workbook(xlsx, data_only=False)
    for s in wb.sheetnames:
        ws = wb[s]
        print(xlsx, s, ws.max_row, ws.max_column, ws.auto_filter.ref, len(ws.merged_cells.ranges))
"
```

### Step 2: Cell-by-Cell Formula & Literal Dump
- Dumped every populated cell coordinate (`Row`, `Column`, raw literal or `=...` formula string, number format, and font color tag) across all five tabs of each workbook into a structured text audit log.
- Audited every formula expression directly rather than trusting summary pass/fail counts:
  - Checked numerator/denominator cell references on margin, mix, tax rate, and YoY `%` formulas.
  - Checked column-header alignment (`Current Quarter`, `Prior-Year Quarter`, `YoY Change ($)`, `YoY Change (%)`, `Cumulative (FY / 9M)`, `Prior Cumulative`, `Cum YoY (%)`, `Period Scope`) against the actual time horizon of each row's value.

### Step 3: Full Source-PDF Page-Indexed Text Extraction & Table Cross-Check (`pymupdf`)
- Extracted full page-by-page text from `AMZN-Q4-2024-Earnings-Release.pdf` (13 pages) and `_10-Q-Q3-2024-As-Filed.pdf` (28 pages) via `pymupdf`.
- Cross-checked every financial statement table, comparative period column, supplemental schedule, MD&A table, and footnote against the rendered workbook rows to detect:
  - **Dropped statement rows** (e.g., Amazon p. 6 `Equity-method investment activity, net of tax`; Amazon p. 5 `Principal repayments of financing obligations`; Apple p. 8 `Repayments of commercial paper, net`; Apple p. 4 & p. 19 `Products` vs. `Services` Cost of Sales and Gross Margin).
  - **Dropped comparative period columns** (e.g., Amazon p. 5 Q4 2023 `$1,235M` and FY 2023 `$4,596M` PPE sales/incentives proceeds; `Segments` cumulative `FY` and `9M` columns; `Cash Flow` prior-year financing outflows and comparative Balance Sheet balances).
  - **Period & unit misalignments** (e.g., Amazon p. 10 12-month `TTM` cash flows placed into `Current Quarter` / `Prior-Year Quarter` columns with `Period Scope = Q4 2024`; Apple p. 20 rounded `$26.0B` Q3 share repurchase used instead of p. 7 exact `$26,221M` vs. `$18,140M`; mixed `millions` vs. `thousands` share counts in `LP_Portfolio_Comp_Master.xlsx`).

### Step 4: Extracted Fixture (`JSON`) vs. Schema (`schemas/`) vs. Renderer (`src/excel_writer.py`) Differential Audit
- Loaded the saved Pydantic v2 extraction bundles (`tests/fixtures/amzn_extracted.json` and `tests/fixtures/aapl_extracted.json`) and compared every populated field against `schemas/*.py` and `src/excel_writer.py`.
- Classified each data gap into one of two root causes:
  1. **Schema-level omissions:** Fields present in the source PDFs that were never modeled in `schemas/` (e.g., `q_prior_ppe_sales_and_incentives_proceeds`, `cum_prior_ppe_sales_and_incentives_proceeds`, prior-period financing & Balance Sheet comparatives, operating income FX dollar impacts, Q1 2024 `$143,313M` revenue benchmark).
  2. **Writer-level drops:** Fields already extracted into `tests/fixtures/*_extracted.json` that `src/excel_writer.py` silently ignored (e.g., `equity_method_investment_net`, `q_fx_impact_millions`, `cum_net_sales` / `cum_operating_income` on segments and categories, `q_financing_obligations_principal_repayments`, `product_cost_of_sales`, `mda_products_gross_margin`, and disclosed operating/gross margins).

### Step 5: Deterministic Arithmetic & Sign-Convention Formula Verification
- Evaluated the rendered Excel formulas in Python against source PDF values across all comparative columns and negative-value edge cases:
  - **Caught `$4,596M` FY 2023 Net CapEx & Derived FCF error (`AMZN` `Cash Flow` Rows 8–10):** Because prior-period PPE proceeds (`$1,235M` Q4 23; `$4,596M` FY 23) were omitted, `H9` (`=IF(ISBLANK(H7),"",H7)`) set FY 2023 Net CapEx equal to **Gross** CapEx (`$52,729M`) instead of **Net** CapEx (`$48,133M`). That caused `H10` (FY 2023 Derived FCF) to evaluate to `$32,217M` instead of `$36,813M`—contradicting `H11` (`$36,813M` Disclosed TTM FCF) one row below it and inflating `I10` (`Cum YoY %`) from `+3.8%` to `+18.6%`. Meanwhile, Q4 2023 Net CapEx (`$13,353M`) and Q4 2023 Derived FCF (`$29,112M`) were left blank.
  - **Caught negative-expense YoY `%` sign inversion (`src/excel_writer.py` `_yoy_pct_formula`):** Using `(Current - Prior) / ABS(Prior)` on negative-signed expense rows inverted the sign of YoY changes (`AMZN` `Provision for Income Taxes` `-2,325` vs. `-3,062` yielded `+24.1%` for a `24.1%` tax *decrease*, and `-9,265` vs. `-7,120` yielded `-30.1%` for a `30.1%` FY tax *increase*; `AAPL` `Segments` reconciling R&D `-8,006` vs. `-7,442` yielded `-7.6%` for a `+7.6%` R&D *increase*).
  - **Caught YoY-only KPI column misplacement (`AMZN` `Financials` Row 40):** `KPI: WW paid units -- Y/Y growth` (`11.0%`) was placed in `Col E` (`Current Quarter`) instead of `Col H` (`YoY Change (%)`), omitted Q4 2023's `12%`, and put a `(E40-F40)/ABS(F40)` percentage-of-a-percentage formula in `Col H`.

### Step 6: YoY-Only Derivability Audit & Narrative/Editorial Text Scan
- Checked every YoY-change-only disclosure in both filings (`AMZN` pp. 1–3, 10–12; `AAPL` pp. 17–20) to verify whether base-period actuals or exact FX dollar impacts were disclosed elsewhere in the document:
  - Identified derivable actuals that were omitted: `AMZN` consolidated constant-currency Net Sales (`~$188.7B` Q4 / `~$640.3B` FY from p. 1 `$0.9B` / `$2.3B` FX headwinds), `AMZN` exact `$M` constant-currency Operating Income (`$21,189M` consolidated from p. 10 `$14M` FX impact; `$9,305M` NA, `$1,309M` Intl, `$10,575M` AWS from p. 11 FX impacts), `AMZN` Q1 2025 Net Sales guidance YoY `$M` change (`+$7,687M` to `+$12,187M` vs. p. 10 Q1 2024 `$143,313M`), and `AMZN` p. 2 *Thursday Night Football* (`13.2M` viewers, `+11%` YoY).
  - Confirmed which YoY-only `%` metrics have **no** derivable actual base anywhere in the source PDF (`WW paid units` `+11%`, `Kindle devices sold` `+30%`, `U.S. Prime same-day/overnight items` `>65%`).
- Scanned all text cells across all 5 tabs for narrative/editorial violations, flagging promotional PR superlatives (`Financials` highlights), generic SEC safe-harbor legal boilerplate (`Guidance` risks/outlook), merged prose inside numeric columns (`AAPL` `Guidance` Row 6), and self-referential Reducto pipeline/credit commentary (Row 2 subtitles and `Notes`).

### Step 7: Root-Cause Analysis of Existing `src/validate.py` Coverage
- Inspected `src/validate.py` (24 checks, `0 FAIL`) to determine why existing automated validation did not catch these defects:
  1. `src/validate.py` validates `DocumentExtractionBundle` JSON objects in memory and never inspects the rendered `.xlsx` formulas or cell coordinates produced by `src/excel_writer.py`.
  2. Cash flow checks only tested **current-period** TTM FCF (`115,877 - (82,999 - 5,341) == 38,219`), skipping **prior-period** TTM FCF (`84,946 - (52,729 - 4,596) == 36,813`) and FCF Variants 2 & 3.
  3. Income statement checks for `AMZN` stopped at `Operating Income`, skipping the `Pre-Tax Income + Tax Provision + Equity-Method Activity == Net Income` tie-out.

---

## 2. Summary Matrix of Verified Issues

| Rule / Category | Workbook Location | Defect Found | Source PDF Ground Truth |
|---|---|---|---|
| **1. Period Consistency & Math** | `AMZN` `Cash Flow` `F8:I10` | Prior PPE proceeds omitted; `H9` uses Gross CapEx (`$52,729M`) instead of Net CapEx (`$48,133M`); `H10` Derived FCF = `$32,217M` (`+18.6%` YoY) vs. `H11` `$36,813M` (`+3.8%` YoY); `F9:F10` blank | `AMZN` p. 5 & p. 10: Q4 23 PPE proceeds `$1,235M` (Net CapEx `$13,353M`, FCF `$29,112M`); FY 23 PPE proceeds `$4,596M` (Net CapEx `$48,133M`, FCF `$36,813M`, `+3.8%` YoY) |
| **1. Period Consistency & Signs** | `AMZN` `Financials` `R24`; `AAPL` `Segments` `R12:R13` | `(Cur - Prior)/ABS(Prior)` inverts YoY `%` sign on negative expense lines (`AMZN` Q4 tax `-24.1%` shown as `+24.1%`, FY tax `+30.1%` shown as `-30.1%`; `AAPL` bridge R&D `+7.6%` shown as `-7.6%`) | `AMZN` p. 6 tax provision `$(2,325)M` vs. `$(3,062)M` (`-24.1%`), FY `$(9,265)M` vs. `$(7,120)M` (`+30.1%`); `AAPL` p. 15 R&D `$(8,006)M` vs. `$(7,442)M` (`+7.6%`) |
| **1. Period Scope Clarity** | `AMZN` `Financials` `R35:R38` | 12-month `TTM` OCF and 3 `TTM` FCF metrics placed in `Current Quarter` (`Col E`) / `Prior-Year Quarter` (`Col F`) with `Period Scope = Q4 2024` | `AMZN` p. 10: All four rows are 12-month `TTM` metrics, not 3-month Q4 figures |
| **1. Period Coverage Across Tabs** | `Segments` (all); `Cash Flow` `R16:R25` | `Segments` omits `FY 2024` / `9M FY2024` cumulative columns; `Cash Flow` omits `3M YoY (%)` and prior-year debt/lease/buyback/dividend/Balance Sheet comparatives | `AMZN` pp. 5, 8, 9 & `AAPL` pp. 6, 8, 9, 15, 17–18 disclose full cumulative segment/category columns and prior-period cash flow & balance sheet comparatives |
| **1. Unit & Duplicate Consistency** | `AMZN` `Financials` `R10, R13`; `AAPL` `R31`; `Master` `E:J` | `AMZN` `Cost of Sales` (`$98,893M`) printed twice; `AAPL` Q3 buybacks in `$B` (`26`) with no prior period; `Master` mixes `millions` and `thousands` share counts in same columns | `AAPL` p. 7 Equity Statement discloses exact `$M` buybacks (`$26,221M` vs. `$18,140M` 3M; `$70,611M` vs. `$56,368M` 9M) |
| **2. YoY-Only + Derivable Actuals** | `AMZN` `Financials` `R9`; `Segments` | `R9` shows only `11.0%` in `H9` (omits FY `11%`, `-$0.9B`/`-$2.3B` FX impact, and `~$188.7B`/`~$640.3B` ex-FX sales); omits p. 10–11 ex-FX OpInc `%` and exact `$M` derivable actuals | `AMZN` p. 1 (`$0.9B` Q4 / `$2.3B` FY FX impact), p. 10 (`+60%` ex-FX OpInc, `$14M` FX → `$21,189M`), p. 11 (NA `$(49)M` → `$9,305M`, Intl `$6M` → `$1,309M`, AWS `$57M` → `$10,575M`) |
| **2. YoY-Only Column Placement** | `AMZN` `Financials` `R40`; `Guidance` `R6` | `WW paid units` YoY `%` (`11.0%`) placed in `Col E` (`Current Quarter`), Q4 23 `12%` omitted, formula in `Col H` blank; `Guidance` `I6` omits Q1 24 `$143,313M` sales benchmark | `AMZN` p. 12 (`WW paid units -- Y/Y growth`: `11%` Q4 24, `12%` Q4 23; base count undisclosed); p. 10 (`Q1 2024 WW net sales = $143,313M`) |
| **3. No Narrative / Editorial Text** | All sheets `R2`; `Financials` `R44:R48`; `Guidance` `R10:R16`; `Notes` | PR superlatives (*"fastest speeds ever"*, *"record-breaking"*), full paragraphs of SEC safe-harbor legal boilerplate, and Reducto job/credit/marketing commentary | Brief requires strictly factual reporting without narrative filler or editorial meta-commentary |
| **4. Missing vs. Disclosed Data** | `AMZN` `Financials` `R23:R26`; `Cash Flow`; `AAPL` `Guidance` `R6` | Disclosed lines omitted (`AMZN` equity-method `$(20)M`/`$(101)M`, financing obligations `$422M`/`$669M`; `AAPL` commercial paper repayments `$(2,985)M`, Products/Services COS & GM); `AAPL` `Guidance` `R6` merges prose across numeric bounds with `Derived / Formula` tag | Disclosed lines are printed on `AMZN` pp. 5–6 and `AAPL` pp. 4, 8, 19; truly missing `AAPL` 10-Q items (3M cash flows, quantitative guidance, leases, units, headcount) are properly unpopulated |
