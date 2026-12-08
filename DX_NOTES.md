# Reducto API, SDK, & Studio — Developer and User Experience Notes (`DX_NOTES.md`)

Evidence-backed product, SDK, and Solution Engineering feedback captured while building and benchmarking the **LP Quarterly Earnings Automation Pipeline** on `reductoai==0.27.0` against `AMZN-Q4-2024-Earnings-Release.pdf` (13 pp.) and `_10-Q-Q3-2024-As-Filed.pdf` (Apple Form 10-Q, 28 pp.). Every item below was verified live against the Reducto V3 API or via direct SDK introspection.

---

## Part I — `SDK/API Ergonomics`

### 1. PyPI Distribution vs. Import Namespace Mismatch (`reductoai` vs. `reducto`)
- **Category:** `SDK/API Ergonomics` (`Quick Win`)
- **Reproducible Evidence:** Installing the official V3 Python SDK requires `uv add reductoai` / `pip install reductoai` (resolved to `reductoai==0.27.0`), whereas importing the client in Python requires `from reducto import Reducto`.
- **Customer / SE Impact:** Trips developers and AI coding agents during initial `pyproject.toml` scaffolding when inferring PyPI package names from `import reducto` snippets.
- **Concrete Product Proposal:** Prepend `# pip install reductoai` to all Studio "Export to Python" snippets and `llms.txt` templates, and document the `reductoai -> reducto` namespace mapping at the top of SDK quickstarts.

### 2. Endpoint Input Parameter & Copy-Pasted TypedDict Docstring Inconsistency (`input` vs. `document_url`)
- **Category:** `SDK/API Ergonomics` (`Quick Win`)
- **Reproducible Evidence:** Introspecting `reductoai==0.27.0` (`reducto.types.parse_run_params.SyncParseConfig`, `extract_run_params.SyncExtractConfig`, `classify_run_params.ClassifyRunParams` vs. `edit_run_params.EditRunParams`):
  - `parse.run`, `extract.run`, `classify.run`, and `split.run` accept `input=...`.
  - `edit.run` requires `document_url=...` and `edit_instructions=...`.
  - Meanwhile, the `input` attribute docstring in `SyncParseConfig`, `SyncExtractConfig`, and `ClassifyRunParams` reads: *"For edit pipelines, this should be a string containing the edit instructions"* — even though `edit.run` does not accept `input`.
- **Customer / SE Impact:** Breaks uniform pipeline wrappers across Reducto primitives and confuses developers relying on IDE hover docstrings and static type-checkers.
- **Concrete Product Proposal:** Standardize `edit.run` to accept `input` (retaining `document_url` as a deprecated alias) and scope OpenAPI field descriptions per endpoint.

### 3. `citations.numerical_confidence=True` Places Scores Under `granular_confidence.extract_confidence`
- **Category:** `SDK/API Ergonomics` (`Quick Win`)
- **Reproducible Evidence:** Calling `client.extract.run(input="jobid://8778cc92-0713-453f-aadc-5416ed72361c", settings={"citations": {"enabled": True, "numerical_confidence": True}})` returns `response_type="v3_extract"` where each citation dictionary contains `"confidence": "high"` and `"granular_confidence": {"extract_confidence": 0.995, "parse_confidence": 1.0}`, with **no** `numerical_confidence` key on the citation object itself.
- **Customer / SE Impact:** Developers enabling `numerical_confidence=True` naturally read `citation.get("numerical_confidence")` and silently receive `None`, leading them to believe numeric confidence scoring failed or is unsupported.
- **Concrete Product Proposal:** Either populate `citation["numerical_confidence"]` as an alias for `granular_confidence.extract_confidence`, or rename/document the response path explicitly in `ExtractSettingsParam.Citations` docstrings and typed V3 citation Pydantic models.

### 4. Missing First-Party Pydantic v2 Citation Unwrapper & Scalar-Leaf Schema Compiler
- **Category:** `SDK/API Ergonomics` (`Strategic Differentiator`)
- **Reproducible Evidence:** When `settings.citations.enabled=True` in V3 Extract:
  1. The input JSON Schema passed to `instructions.schema` must define scalar leaves (`number | null`, `string | null`) so Reducto's citation engine wraps each leaf in `{"value": ..., "citations": [...]}`. Passing a Pydantic provenance wrapper model (`CitedNumber` with `bbox`/`page` fields) directly via `.model_json_schema()` would instruct the LLM to hallucinate coordinates.
  2. Every leaf in the returned JSON — including plain metadata strings/booleans like `company_name: str` or `has_quantitative_guidance: bool` — comes back wrapped in `{"value": ..., "citations": [...]}`, failing `Model.model_validate(res.result[0])` without custom recursive unwrapping (`schemas/common.py`).
- **Customer / SE Impact:** Every Python customer building cited Pydantic pipelines has to write ~150 lines of custom JSON-schema rewriting and `@model_validator(mode="before")` unwrapping boilerplate.
- **Concrete Product Proposal:** Ship `reducto.pydantic.Cited[T]` (a generic Pydantic v2 annotated type that serializes as scalar `T` in `instructions.schema` and automatically parses `{value, citations}` into `.value`, `.page`, `.bbox`, `.extract_confidence` on response validation).

### 5. Dual Extract Response Union (`V3Extract` vs. `ExtractResponse`) & Nullable `usage.credits`
- **Category:** `SDK/API Ergonomics` (`Quick Win`)
- **Reproducible Evidence:** In `reducto.types.extract_run_response`, `ExtractRunResponse` is a union of `ExtractResponse` (`response_type="extract"`, top-level `.citations`) and `V3Extract` (`response_type="v3_extract"`, inline `{value, citations}` leaves, no `.citations` attribute), with an inline SDK comment: *"The API returns ExtractResponse (response_type 'extract') for accounts not on V3 extract, though the spec lists only V3ExtractResponse for this endpoint."* Similarly, `ParseUsage.credits` and `ExtractUsage.credits` are `Optional[float] = None`, omitted on accounts migrated to the new usage-based pricing model (`usage_breakdown` populated instead).
- **Customer / SE Impact:** Client-side spend fuses and citation parsers tested in a credit-billed trial Studio workspace can raise `AttributeError` or `TypeError` (`Decimal + None`) when deployed into a usage-billed production org.
- **Concrete Product Proposal:** Provide a unified `response.normalized_usage()` helper returning pages, fields, reported credits, and implied list cost regardless of account billing tier.

---

## Part II — `SE POC Velocity`

### 6. `jobid://` Multi-Schema Chaining Still Bills Full-Document Pages per `extract.run` Pass
- **Category:** `SE POC Velocity` (`Strategic Differentiator`)
- **Reproducible Evidence:** After parsing `AMZN` once (`job_id=8778cc92-0713-453f-aadc-5416ed72361c`, `13.0` credits) and `AAPL` once (`job_id=ceccb920-ed9a-4074-b45c-299590057dcd`, `28.0` credits), each `client.extract.run(input=f"jobid://{job_id}")` invocation without `page_range` billed `2.0 credits/page` across the entire document (`26.0` credits/pass on AMZN; `56.0` credits/pass on AAPL). Splitting a workbook into 5 per-tab `extract.run` calls would burn `410` extract credits (`10 credits/page`) vs. `164` extract credits when consolidated into 2 modular passes.
- **Customer / SE Impact:** SEs naturally design modular per-sheet schemas during POCs ("Parse once, Extract N schemas via `jobid://`") assuming `jobid://` makes additional narrow extracts near-free, and can unexpectedly multiply per-filing extract spend by `N`.
- **Concrete Product Proposal:** Support multi-schema batching in a single `extract.run` call (`instructions={"schemas": {"financials": ..., "segments": ...}}`) or discount `jobid://` extract calls proportionally when `Parse` was already billed separately (`1 credit/page` extract-only delta vs. `2 credits/page` parse-included rate).

### 7. Mutually Exclusive `return_citations=True` + `merge_tables=True` Rejects Split Footnote Tables (`HTTP 400`)
- **Category:** `SE POC Velocity` (`Strategic Differentiator`)
- **Reproducible Evidence:** Running `client.parse.run` on Apple Form 10-Q Note 4 (`_10-Q-Q3-2024-As-Filed.pdf`, `page_range={"start": 10, "end": 11}`) with `settings={"model": "r-1", "return_citations": True}` and `formatting={"merge_tables": True}` immediately fails with:
  `HTTP 400 BadRequestError — {'error': {'code': 400, 'name': 'INVALID_CONFIG', 'message': "Invalid configuration for 'return_citations': is not supported with merge_tables"}}`.
- **Customer / SE Impact:** Financial filings (10-Q/10-K footnotes, multi-page schedule of investments) are the #1 use case requiring **both** cross-page table merging **and** cell-level audit citations. Forcing customers to choose one or the other complicates compliance demos.
- **Concrete Product Proposal:** Preserve per-cell `{page, bbox}` provenance inside merged table blocks (`cell_citations` carrying each cell's original `1-indexed` `page` number) so `merge_tables=True` and `return_citations=True` work together seamlessly.

### 8. Missing Pre-Flight Credit & Latency Estimator (`dry_run`) Before Running `deep_extract=True`
- **Category:** `SE POC Velocity` (`Quick Win`)
- **Reproducible Evidence:** In our 4-way benchmark (`src/benchmark.py`), `r-1` + Standard Extract completed all 41 pages (2 passes/doc) in `86.26s` total with `24/24` accounting checks passing (`214.0` total credits including Classify + Parse). Running `deep_extract=True` on just **6 dense pages** (Amazon pp. 10–12 and Apple pp. 10–11, 15) consumed `24.0` credits (`4 credits/page`) and took `166.60s` wall-clock latency for the exact same `24/24` accuracy. Meanwhile, `r-1-mini` + Standard Extract also achieved `24/24` at `0.1 credits/page` parse cost (`177.1` total credits, `87.39s`).
- **Customer / SE Impact:** Without a pre-flight cost/field-density check (especially given the >100 fields/page surcharge rule and 2x `deep_extract` multiplier), customers either over-provision `deep_extract=True` everywhere (doubling cost and latency unnecessarily) or fear testing wide schemas.
- **Concrete Product Proposal:** Add `settings={"dry_run": True}` (or `client.extract.estimate(...)`) returning `{num_pages, schema_leaf_count, surcharge_applicable, estimated_credits, recommended_mode}`.

---

## Part III — `End-Customer UX`

### 9. Split Multi-Page 10-Q Footnote Context Without `merge_tables` (Apple Note 4 pp. 10–11)
- **Category:** `End-Customer UX` (`Quick Win`)
- **Reproducible Evidence:** In cached `r-1` parse job `ceccb920-ed9a-4074-b45c-299590057dcd` (`_10-Q-Q3-2024-As-Filed.pdf`), Note 4 (*Financial Instruments*) splits across PDF pages 10 and 11: page 10 renders the `June 29, 2024` marketable securities table, while page 11 renders the comparative `September 30, 2023` table followed by Footnote `(2)` disclosing **`$14.1 billion`** of marketable securities restricted in the State Aid Decision escrow fund.
- **Customer / SE Impact:** When an analyst previews table chunks page-by-page in Studio or scopes `page_range` too tightly (e.g., page 10 only), the trailing footnote `(2)` on page 11 is detached from the current-period table on page 10 — risking an overstatement of Apple's unrestricted liquidity (`$153,041M` gross vs. `$138,941M` unrestricted).
- **Concrete Product Proposal:** Link superscript footnote markers (`(1)`, `(2)`, `(3)`) inside parsed `Table` HTML cells to trailing `Footer`/`Text` footnote blocks on the current or immediately following page (`block.extra.linked_footnotes`).

### 10. Institutional Financial Delivery Gap: Native Formula-Aware Spreadsheet & Visual Audit Export
- **Category:** `End-Customer UX` (`Strategic Differentiator`)
- **Reproducible Evidence:** Portfolio managers and financial analysts cannot consume raw JSON in investment committee workflows: they require Wall Street Excel conventions (`#0000FF` blue literal inputs with hover cell citations, `#000000` black live `=SUM(...)` / margin formulas, `Loss-to-Profit` sign-flip guards on cases like Amazon International `-$419M -> +$1,315M`, and an explicit `EXPLAINED_VARIANCE` reconciliation tab for GAAP ASC 230 restricted cash and unallocated Note 11 corporate expenses).
- **Customer / SE Impact:** Every financial services customer currently rebuilds custom `openpyxl` + `PyMuPDF` post-processing layers (`src/excel_writer.py`, `src/annotate_pdf.py`, `src/validate.py`) during POCs to prove auditability to non-technical stakeholders.
- **Concrete Product Proposal:** Add a Studio "Export Audited `.xlsx` + Highlighted `.pdf`" button (and SDK `reducto-finance` template) that pairs extracted `{value, citations}` leaves with user-defined cross-field tie-out expressions (`PASS` / `EXPLAINED_VARIANCE` / `FAIL`) out of the box.


### 8. `SDK/API Ergonomics` — Cited Extract Returns `{"value": null, "citations": []}` on Required Non-Nullable `boolean` Schema Fields (`Quick Win`)
- **Reproducible Evidence:** Calling `client.extract.run(input="jobid://ceccb927-...", instructions={"schema": CoreFinancialsAndGuidancePayload_json_schema}, settings={"citations": {"enabled": True, "numerical_confidence": True}})` against `_10-Q-Q3-2024-As-Filed.pdf` (28 pp.) where `GuidanceSchema.has_quantitative_guidance` is declared as `"type": "boolean"` (required, non-nullable) returned `{"value": null, "citations": []}` when no forward guidance section existed in the Form 10-Q to cite, triggering a Pydantic v2 `bool_type` `ValidationError` on `model_validate`.
- **Customer / SE Impact:** Issuer-agnostic financial schemas rely on required boolean presence discriminators (`has_quantitative_guidance`, `has_quarterly_cash_flow_column`) to distinguish absent 10-Q sections from extraction failures. Returning `null` for non-nullable booleans under `citations.enabled=True` crashes strict Pydantic v2 validation in production pipelines unless custom pre-validators coerce `None -> False`.
- **Concrete Product Proposal:** Preserve strict JSON Schema non-nullability on `"type": "boolean"` fields when `citations.enabled=True` (emitting `{"value": false, "citations": []}` when negative presence is inferred across the document), and ship a first-party `reducto.pydantic.validate_cited(Model, response)` helper that unwraps `{value, citations}` leaves while honoring Pydantic field types and defaults.
