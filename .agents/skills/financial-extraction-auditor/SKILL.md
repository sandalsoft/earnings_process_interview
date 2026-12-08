---
name: financial-extraction-auditor
description: >-
  Design issuer-agnostic schemas, audit extracted financial statements and KPIs
  against accounting tie-outs, classify variances, and synthesize actionable
  API/UX feedback for document extraction pipelines. Use when working with 10-Q,
  10-K, earnings releases, LP portfolio tear sheets, financial PDF parsing,
  workbook generation, or document AI solution engineering evaluations.
---

# financial-extraction-auditor

Audit financial document extractions, design multi-issuer schemas, verify accounting identities, and turn pipeline edge cases into structured product and DX feedback.

## When to Use

- Designing Pydantic or JSON schemas to extract financial statements, segments, cash flows, or guidance across multiple issuers.
- Auditing extracted JSON, CSV, or Excel workbooks against source PDFs (10-Q, 10-K, earnings releases, LP reports).
- Writing deterministic accounting reconciliation checks that separate extraction errors from legitimate GAAP reporting variances.
- Synthesizing technical DX, UX, and SE workflow feedback after testing a document parsing or extraction API.

## Steps

### 1. Profile the Source Documents First

Inspect document structure before writing schemas or validation logic because financial filings vary widely across issuers and filing types:

- **Classify issuer, filing type, and calendar:** Record company name, ticker, filing type (earnings release vs. Form 10-Q/10-K), fiscal period label, and period-end date. Never assume calendar quarters match fiscal quarters.
- **Detect column chronology and period scope:** Check whether columns run oldest-to-newest or newest-to-oldest left-to-right, and whether cash flow or supplemental tables report quarterly, year-to-date (6M/9M), full-year, or trailing-twelve-month (TTM) figures.
- **Check unit multipliers per table and row:** Statements typically report dollars in millions while share counts appear in thousands and EPS in exact dollars. Headline prose often rounds to billions. Prefer statement-table units over rounded headline prose.

### 2. Enforce Issuer-Agnostic Schema Design

Structure extraction schemas so a single pipeline handles any public comparable without hard-coded company fields:

- **Attach provenance to every extracted metric:** Require `value`, `unit`, `period_label`, `period_end`, `is_derived`, `citation_page`, `citation_bbox`, and `source_snippet`.
- **Model segments and product categories as arrays:** Use dynamic arrays of objects (`segment_name`, `classification_basis`, `net_sales`, `operating_income`, `yoy_growth_pct`) rather than fixed segment keys. Add an explicit `unallocated_reconciliation_items` array because many filers exclude corporate expenses or R&D from reportable segment operating income.
- **Disambiguate overloaded financial terms in field descriptions:** Specify expensed SBC from the Cash Flow Statement or SBC footnote rather than APIC credits on the Equity Statement (which can include capitalized SBC). Capture the verbatim FCF definition footnote when disclosed; mark FCF as derived (`OCF - CapEx`) when undisclosed, or omit if period cash flows are absent. Distinguish cash-settled buybacks (Cash Flow Statement) from trade-date repurchases including excise taxes (Equity Statement). Check financial instrument footnotes for restricted marketable securities or escrow balances before summing cash and marketable securities into unrestricted liquidity.
- **Preserve sign conventions and ranges:** Instruct extraction prompts to treat parenthesized numbers as negative values and model forward guidance as `{low, high, unit, assumptions_and_fx_caveats}` where empty values are permitted when no quantitative guidance exists.

### 3. Run Deterministic Four-State Accounting Validation

Use `Decimal` arithmetic rather than floating-point math, and classify every check into one of four states so legitimate accounting differences are never silently overwritten:

- **`PASS`:** Extracted figures satisfy exact within-table or cross-table identities within +/- 1 unit of rounding tolerance (e.g., `Gross Margin == Net Sales - Cost of Sales`, `Sum(Segments Net Sales) == Consolidated Net Sales`, `Assets == Liabilities + Equity`).
- **`DERIVED`:** Metric was not explicitly labeled in the filing and was computed via an auditable Excel formula from verified inputs (e.g., operating margin %, segment revenue mix %, or YTD FCF).
- **`EXPLAINED_VARIANCE`:** Two figures appear to conflict at surface level due to standard GAAP treatment and require a footnote rather than a "fix" (e.g., Cash Flow ending cash including restricted cash vs. Balance Sheet unrestricted cash; sum of segment operating income vs. consolidated operating income bridged by unallocated R&D/corporate items; headline rounded billions vs. statement millions).
- **`FAIL`:** Arithmetic mismatch that indicates column shift, sign inversion, OCR kerning error, or dropped rows. Trigger re-extraction or flag for human review.

### 4. Format Workbooks for Institutional Auditability

- Put extracted source inputs in blue font (`#0000FF`) and derived metrics as live Excel formulas (`=D5/D4`) in black font (`#000000`), never static pre-computed Python floats.
- Include source page, verbatim snippet, and deep-link citation per row, plus a dedicated `Notes` tab documenting fiscal calendars, FCF definitions, explained GAAP variances, and intentionally omitted fields (with reasons).

### 5. Capture High-Signal DX and SE Product Feedback

Log API, SDK, and UI observations while building, structured for engineering and product leadership:

- **Format each item with four fields:** **Observation** (reproducible behavior on specific pages/tables), **Customer / SE Impact** (why it slows POCs, breaks trust, or increases cost), **Concrete Proposal** (API parameter, UI workflow, or SDK ergonomic fix), and **Priority / Effort** (Quick Win vs. Strategic Differentiator).
- **Test high-value friction seams:** Cross-page table continuations with citations enabled, parameter consistency across endpoints, token/credit estimation before running dense multi-period tables, Studio-to-SDK code export fidelity, and downstream spreadsheet editing workflows.

## Gotchas

- **Silent column drift on wide supplemental tables:** Six-quarter or multi-period tables with TTM and YoY % columns frequently cause extractors to pull TTM values into quarterly fields. Require column header text verification in extraction prompts and cross-check against primary statements.
- **Forcing missing numbers:** Never interpolate quarterly cash flows from a 9-month 10-Q cash flow statement unless prior 6-month filings are explicitly provided in scope. Omit undisclosed figures and log the omission reason.
- **Sign-flip YoY percentages:** When an operating segment flips from a prior-period loss to a current-period profit, percentage growth is undefined or misleading. Flag sign flips explicitly (`Loss-to-Profit`) rather than outputting negative percentage growth.
