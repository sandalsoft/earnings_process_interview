"""Reducto V3 SDK wrapper with SHA-256 job caching, spend-cap fuse, and JSONL telemetry."""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
from reducto import Reducto

from schemas import (
    CoreFinancialsAndGuidancePayload,
    DocumentExtractionBundle,
    ExtractionProvenance,
    SegmentsAndCashFlowPayload,
    to_reducto_extract_schema,
    unwrap_cited_payload,
)
from src.config import (
    LIST_PRICE_PER_1K_PAGES,
    PARSE_CACHE_FILE,
    TELEMETRY_FILE,
    PipelineConfig,
)

FILING_CLASSIFICATION_CATEGORIES: list[dict[str, Any]] = [
    {
        "category": "earnings_release",
        "criteria": [
            "Quarterly or full-year corporate earnings press release",
            "Contains unaudited financial statements, supplemental schedules, and/or forward guidance",
        ],
    },
    {
        "category": "form_10_q",
        "criteria": [
            "SEC Form 10-Q quarterly report",
            "Contains Condensed Consolidated Financial Statements, Notes to Financial Statements, and MD&A",
        ],
    },
    {
        "category": "form_10_k",
        "criteria": [
            "SEC Form 10-K annual report",
            "Contains audited annual financial statements and Item 7 MD&A",
        ],
    },
]

SYSTEM_PROMPT_CORE_FINANCIALS = """You are an institutional financial analyst extracting audited/unaudited figures from a single corporate filing.
STRICT RULES:
1. Prefer exact Condensed/Consolidated Financial Statement table figures (in $ millions, including Statements of Operations and Statements of Shareholders' Equity) over rounded headline or MD&A prose (in $ billions). Capture headline rounded billions ONLY in the dedicated `headline_*_billions` fields.
2. Verify exact column headers and chronological direction (`2023 -> 2024` vs `2024 -> 2023`, and `Three Months Ended` vs `Nine Months Ended` / `Twelve Months Ended` / `TTM`). Never pull TTM or YoY % columns into 3-month quarterly fields, and never duplicate TTM Operating Cash Flow or TTM Free Cash Flow inside `operational_kpis`.
3. Preserve negative signs for parenthesized losses or unfavorable FX impacts (e.g., `(419)` -> `-419`, `(265)` -> `-265`, `$0.9B` unfavorable FX impact on sales -> `-900`). For `income_tax_provision`, normalize sign consistently so tax expense is positive and a net tax benefit is negative.
4. For `stock_based_compensation_expense`, extract EXPENSED stock-based compensation from the Statements of Cash Flows, Supplemental SBC schedule, or Share-Based Compensation Footnote (e.g., Note 9) — NEVER use the Common Stock / APIC line from the Statement of Shareholders' Equity.
5. For `OperationalKPI`, classify `period_scope` (`Q_3M`, `CUM_YTD_OR_FY`, `TTM_12M`, `POINT_IN_TIME`) and `metric_kind` (`level`, `yoy_growth_only`, `ratio_or_share_pct`) accurately. When a metric is disclosed ONLY as a YoY % growth rate without underlying unit counts (e.g., 'WW paid units -- Y/Y growth' 11%), set `metric_kind = "yoy_growth_only"`, leave `value` and `prior_value` `null`, and place the percentage in `yoy_pct_disclosed`.
6. FACTS ONLY — ZERO NARRATIVE, PUFFERY, OR SAFE-HARBOR BOILERPLATE:
   - In `qualitative_highlights`, BAN all promotional superlatives ('fastest speeds ever', 'record-breaking', 'largest ever', 'most successful yet', 'biggest in over a decade', 'world's largest', 'most-watched debut ever'). Extract only concrete, verifiable facts: named customer agreements, new cloud regions, specific hardware/software launches, and quantified operational figures (e.g., Thursday Night Football 13.2M average viewers, +11% YoY).
   - In `qualitative_outlook_and_risks`, BAN all generic SEC safe-harbor forward-looking disclaimers ('subject to substantial uncertainty', 'actual results could differ', 'inherently unpredictable'), macro risk lists, generic seasonality paragraphs, and subjective 'the Company believes' prose. Include ONLY specific factual disclosures with concrete numbers, statutory thresholds, dividend rates, or scheduled ruling/adoption dates (leave `[]` if none exist beyond quantitative guidance).
7. Never invent or interpolate undisclosed metrics. Leave missing fields `null`."""

SYSTEM_PROMPT_SEGMENTS_CASHFLOW = """You are an institutional financial analyst extracting Segment Information, Disaggregated Revenue, Cash Flows, Liquidity, and Balance Sheet obligations from a single corporate filing.
STRICT RULES:
1. Verify exact column headers (`Three Months Ended` vs `Nine Months Ended` / `Twelve Months Ended` / `TTM`, and current period vs prior comparative period). Extract BOTH current-period AND prior-period comparative figures across segments, disaggregated revenue categories, cash flows (including PPE sales/incentives proceeds and financing repayments), and Balance Sheet liquidity/debt lines.
2. Preserve negative signs for parenthesized losses, unfavorable FX operating income impacts, or corporate reconciling deductions (e.g., `(419)` -> `-419`; North America operating income FX impact `(49)` -> `-49`; unallocated `Research and development expense (8,006)` -> `-8006` and `Other corporate expenses, net (1,737)` -> `-1737`). Record cash outflow repayments (CapEx, debt/commercial paper/lease/financing-obligation repayments, buybacks, dividends) as positive outflow magnitudes as instructed in each field description.
3. If the Statement of Cash Flows only reports a Nine-Month YTD period (as in a Form 10-Q), set `has_quarterly_cash_flow_column = false` and leave ALL `q_*` quarterly cash flow and quarterly CapEx fields `null`. Never divide 9-month figures by 3 or fabricate quarterly cash flows!
4. Record `bs_prior_period_date` accurately from the comparative Balance Sheet column header (e.g., `'2023-12-31'` for YoY annual comparative vs. `'2023-09-30'` for SEC Form 10-Q prior fiscal year-end comparative). Check Financial Instruments / Marketable Securities footnotes (e.g., Note 4 Footnote 2 and Note 6 Income Taxes) for both current and prior restricted marketable securities held in escrow (`$14.1 billion` -> `14100`, `$13.8 billion` -> `13800`).
5. Leave undisclosed balance sheet lines (such as lease liabilities when not separately stated on a Form 10-Q Balance Sheet) `null`."""


class CreditFuseExceededError(RuntimeError):
    """Raised when session credit usage reaches or exceeds MAX_CREDITS_PER_RUN."""


@dataclass
class CachedParseJob:
    """Metadata and cached artifact path for a completed Reducto Parse job."""

    cache_key: str
    pdf_name: str
    pdf_sha256: str
    file_id: str
    job_id: str
    model: str
    studio_link: str | None
    num_pages: int
    credits: float
    duration_s: float
    created_at: str
    raw_parse_path: str

    @property
    def job_uri(self) -> str:
        return f"jobid://{self.job_id}"


@dataclass
class ExtractCallResult:
    """Normalized return object from a Reducto V3 Extract invocation."""

    schema_name: str
    job_id: str | None
    studio_link: str | None
    response_type: str
    duration_s: float
    num_pages: int
    num_fields: int
    credits: float
    estimated_list_usd: float
    payload: dict[str, Any]
    top_level_citations: Any | None = None
    confidence: str | None = None


def sha256_file(path: Path) -> str:
    """Compute hex SHA-256 digest of a file on disk."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _stable_json_hash(obj: Any) -> str:
    encoded = json.dumps(obj, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:12]


class ReductoPipelineClient:
    """Cost-guarded wrapper around `reducto.Reducto` enforcing parse-once / extract-many."""

    def __init__(
        self,
        config: PipelineConfig,
        *,
        parse_cache_file: Path = PARSE_CACHE_FILE,
        telemetry_file: Path = TELEMETRY_FILE,
    ) -> None:
        self.config = config
        self.parse_cache_file = parse_cache_file
        self.telemetry_file = telemetry_file
        self.max_credits = config.max_credits_per_run
        self.credits_used = Decimal("0")

        self.config.cache_dir.mkdir(parents=True, exist_ok=True)
        self.config.out_dir.mkdir(parents=True, exist_ok=True)
        self.telemetry_file.parent.mkdir(parents=True, exist_ok=True)

        # Avoid sandboxed/unwritable SSLKEYLOGFILE errors when httpx initializes SSLContext
        ssl_keylog = os.environ.get("SSLKEYLOGFILE")
        if ssl_keylog:
            try:
                with open(ssl_keylog, "a", encoding="utf-8"):
                    pass
            except OSError:
                os.environ.pop("SSLKEYLOGFILE", None)

        self._client = Reducto(api_key=config.reducto_api_key, timeout=240.0)
        self._cache_data = self._load_cache()

    @property
    def raw_client(self) -> Reducto:
        return self._client

    def _load_cache(self) -> dict[str, Any]:
        if self.parse_cache_file.exists():
            try:
                data = json.loads(self.parse_cache_file.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    data.setdefault("uploads", {})
                    data.setdefault("parses", {})
                    data.setdefault("classifications", {})
                    data.setdefault("extracts", {})
                    return data
            except json.JSONDecodeError:
                pass
        return {"uploads": {}, "parses": {}, "classifications": {}, "extracts": {}}

    def _save_cache(self) -> None:
        self.parse_cache_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.parse_cache_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._cache_data, indent=2, sort_keys=True), encoding="utf-8")
        tmp.replace(self.parse_cache_file)

    def _check_fuse_pre_call(self, operation: str, estimated_min_credits: Decimal = Decimal("1")) -> None:
        if self.credits_used + estimated_min_credits > self.max_credits:
            raise CreditFuseExceededError(
                f"Credit fuse triggered before '{operation}': session credits {self.credits_used} "
                f"+ {estimated_min_credits} would exceed MAX_CREDITS_PER_RUN={self.max_credits}."
            )

    def _record_spend_and_telemetry(
        self,
        *,
        operation: str,
        doc_name: str,
        pdf_sha256: str,
        model: str,
        cache_hit: bool,
        job_id: str | None,
        studio_link: str | None,
        duration_s: float,
        num_pages: int,
        num_fields: int,
        reported_credits: float | None,
        estimated_list_usd: Decimal,
        extra: dict[str, Any] | None = None,
    ) -> float:
        """Update session credit counter and append one JSONL telemetry record."""
        if cache_hit:
            effective_credits = Decimal("0")
        elif reported_credits is not None:
            effective_credits = Decimal(str(round(reported_credits, 4)))
        else:
            # Fallback credit equivalent for usage-billed accounts where usage.credits is None
            # (~100 credits per $1 list price => $10/1k pages = 1 credit/page for r-1 parse)
            effective_credits = (estimated_list_usd * Decimal("100")).quantize(Decimal("0.01"))

        self.credits_used += effective_credits

        record: dict[str, Any] = {
            "timestamp_utc": datetime.now(UTC).isoformat(),
            "operation": operation,
            "doc_name": doc_name,
            "pdf_sha256_prefix": pdf_sha256[:12],
            "model": model,
            "cache_hit": cache_hit,
            "job_id": job_id,
            "studio_link": studio_link,
            "duration_s": round(duration_s, 3),
            "num_pages": num_pages,
            "num_fields": num_fields,
            "reported_credits": reported_credits,
            "effective_credits": float(effective_credits),
            "estimated_list_usd": float(estimated_list_usd.quantize(Decimal("0.0001"))),
            "session_cumulative_credits": float(self.credits_used),
        }
        if extra:
            record["extra"] = extra

        with self.telemetry_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

        if self.credits_used > self.max_credits:
            raise CreditFuseExceededError(
                f"Credit fuse exceeded after '{operation}': session used {self.credits_used} "
                f"credits > MAX_CREDITS_PER_RUN={self.max_credits}."
            )

        return float(effective_credits)

    def upload_document(self, pdf_path: Path, *, use_cache: bool = True) -> tuple[str, str]:
        """Upload PDF once and return `(file_id, pdf_sha256)`."""
        digest = sha256_file(pdf_path)
        if use_cache and digest in self._cache_data["uploads"]:
            cached_file_id = self._cache_data["uploads"][digest]["file_id"]
            return cached_file_id, digest

        self._check_fuse_pre_call("upload", Decimal("0"))
        t0 = time.perf_counter()
        upload_res = self._client.upload(file=pdf_path)
        dt = time.perf_counter() - t0

        self._cache_data["uploads"][digest] = {
            "file_id": upload_res.file_id,
            "pdf_name": pdf_path.name,
            "uploaded_at": datetime.now(UTC).isoformat(),
        }
        self._save_cache()

        self._record_spend_and_telemetry(
            operation="upload",
            doc_name=pdf_path.name,
            pdf_sha256=digest,
            model="upload",
            cache_hit=False,
            job_id=upload_res.file_id,
            studio_link=None,
            duration_s=dt,
            num_pages=0,
            num_fields=0,
            reported_credits=0.0,
            estimated_list_usd=Decimal("0"),
        )
        return upload_res.file_id, digest

    def classify_document(
        self,
        pdf_path: Path,
        *,
        classification_schema: list[dict[str, Any]],
        input_uri: str | None = None,
        page_range: dict[str, int] | None = None,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """Classify document type/issuer via `client.classify.run` with local caching."""
        digest = sha256_file(pdf_path)
        schema_hash = _stable_json_hash({"schema": classification_schema, "page_range": page_range})
        cache_key = f"{digest}:classify:{schema_hash}"

        if use_cache and cache_key in self._cache_data["classifications"]:
            cached = self._cache_data["classifications"][cache_key]
            self._record_spend_and_telemetry(
                operation="classify",
                doc_name=pdf_path.name,
                pdf_sha256=digest,
                model="default",
                cache_hit=True,
                job_id=cached.get("job_id"),
                studio_link=None,
                duration_s=0.0,
                num_pages=cached.get("num_pages", 0),
                num_fields=0,
                reported_credits=0.0,
                estimated_list_usd=Decimal("0"),
            )
            return cached

        if input_uri is None:
            input_uri, _ = self.upload_document(pdf_path, use_cache=use_cache)

        self._check_fuse_pre_call("classify", Decimal("1"))
        kwargs: dict[str, Any] = {
            "input": input_uri,
            "classification_schema": classification_schema,
        }
        if page_range is not None:
            kwargs["page_range"] = page_range

        t0 = time.perf_counter()
        res = self._client.classify.run(**kwargs)
        dt = time.perf_counter() - t0

        num_pages = res.usage.num_pages if res.usage else 5
        reported_credits = res.usage.credits if res.usage else None
        est_usd = (Decimal(num_pages) / Decimal("1000")) * LIST_PRICE_PER_1K_PAGES["classify"]

        effective_credits = self._record_spend_and_telemetry(
            operation="classify",
            doc_name=pdf_path.name,
            pdf_sha256=digest,
            model="default",
            cache_hit=False,
            job_id=res.job_id,
            studio_link=None,
            duration_s=dt,
            num_pages=num_pages,
            num_fields=res.usage.num_categories if res.usage else len(classification_schema),
            reported_credits=reported_credits,
            estimated_list_usd=est_usd,
        )

        category = getattr(res.result, "category", None)
        if category is None and hasattr(res.result, "url"):
            fetched = httpx.get(res.result.url, timeout=60.0).json()
            category = fetched.get("category")

        payload = {
            "job_id": res.job_id,
            "category": category,
            "num_pages": num_pages,
            "credits": effective_credits,
            "duration_s": round(dt, 3),
            "response_confidence": (
                res.response_confidence.model_dump() if res.response_confidence else None
            ),
        }
        self._cache_data["classifications"][cache_key] = payload
        self._save_cache()
        return payload

    def parse_document(
        self,
        pdf_path: Path,
        *,
        model: str = "r-1",
        table_output_format: str = "dynamic",
        add_page_markers: bool = True,
        merge_tables: bool = False,
        return_citations: bool = False,
        page_range: dict[str, int] | None = None,
        use_cache: bool = True,
    ) -> CachedParseJob:
        """Parse PDF once (or load cached `job_id`) and persist full chunks to `.cache/`."""
        digest = sha256_file(pdf_path)
        opts = {
            "table_output_format": table_output_format,
            "add_page_markers": add_page_markers,
            "merge_tables": merge_tables,
            "return_citations": return_citations,
            "page_range": page_range,
        }
        opts_hash = _stable_json_hash(opts)
        cache_key = f"{digest}:{model}:{opts_hash}"

        if use_cache and cache_key in self._cache_data["parses"]:
            entry = self._cache_data["parses"][cache_key]
            raw_path = Path(entry["raw_parse_path"])
            if raw_path.exists():
                job = CachedParseJob(**entry)
                self._record_spend_and_telemetry(
                    operation="parse",
                    doc_name=pdf_path.name,
                    pdf_sha256=digest,
                    model=model,
                    cache_hit=True,
                    job_id=job.job_id,
                    studio_link=job.studio_link,
                    duration_s=0.0,
                    num_pages=job.num_pages,
                    num_fields=0,
                    reported_credits=0.0,
                    estimated_list_usd=Decimal("0"),
                )
                return job

        file_id, _ = self.upload_document(pdf_path, use_cache=use_cache)
        self._check_fuse_pre_call(f"parse({model})", Decimal("5"))

        settings: dict[str, Any] = {"model": model}
        if return_citations:
            settings["return_citations"] = True
        if page_range is not None:
            settings["page_range"] = page_range

        formatting: dict[str, Any] = {
            "table_output_format": table_output_format,
            "add_page_markers": add_page_markers,
            "merge_tables": merge_tables,
        }

        t0 = time.perf_counter()
        res = self._client.parse.run(
            input=file_id,
            settings=settings,
            formatting=formatting,
        )
        dt = time.perf_counter() - t0

        price_key = "parse_r1_mini" if model == "r-1-mini" else "parse_r1"
        est_usd = (Decimal(res.usage.num_pages) / Decimal("1000")) * LIST_PRICE_PER_1K_PAGES[price_key]

        effective_credits = self._record_spend_and_telemetry(
            operation="parse",
            doc_name=pdf_path.name,
            pdf_sha256=digest,
            model=model,
            cache_hit=False,
            job_id=res.job_id,
            studio_link=res.studio_link,
            duration_s=dt,
            num_pages=res.usage.num_pages,
            num_fields=0,
            reported_credits=res.usage.credits,
            estimated_list_usd=est_usd,
        )

        # Normalize FullResult vs URLResult so raw parse chunks are always inspectable locally
        raw_dump = res.model_dump()
        if getattr(res.result, "type", None) == "url" and getattr(res.result, "url", None):
            fetched_result = httpx.get(res.result.url, timeout=120.0).json()
            raw_dump["fetched_url_result"] = fetched_result

        raw_parse_file = self.config.cache_dir / f"parse_{digest[:12]}_{model}_{opts_hash}.json"
        raw_parse_file.write_text(json.dumps(raw_dump, indent=2), encoding="utf-8")

        job = CachedParseJob(
            cache_key=cache_key,
            pdf_name=pdf_path.name,
            pdf_sha256=digest,
            file_id=file_id,
            job_id=res.job_id,
            model=model,
            studio_link=res.studio_link,
            num_pages=res.usage.num_pages,
            credits=effective_credits,
            duration_s=round(dt, 3),
            created_at=datetime.now(UTC).isoformat(),
            raw_parse_path=str(raw_parse_file),
        )
        self._cache_data["parses"][cache_key] = asdict(job)
        self._save_cache()
        return job

    def extract_from_job(
        self,
        input_uri: str,
        *,
        schema_name: str,
        json_schema: dict[str, Any],
        system_prompt: str,
        doc_name: str,
        pdf_sha256: str = "",
        citations_enabled: bool = True,
        numerical_confidence: bool = True,
        deep_extract: bool = False,
        page_range: dict[str, int] | list[int] | None = None,
        use_cache: bool = True,
    ) -> ExtractCallResult:
        """Run `client.extract.run` against `jobid://{job_id}` (no chunking when citations enabled)."""
        mode_label = "deep_extract" if deep_extract else "standard_extract"
        cache_spec = {
            "input_uri": input_uri,
            "schema_name": schema_name,
            "json_schema": json_schema,
            "system_prompt": system_prompt,
            "citations_enabled": citations_enabled,
            "numerical_confidence": numerical_confidence,
            "deep_extract": deep_extract,
            "page_range": page_range,
        }
        cache_key = f"{input_uri}:{schema_name}:{_stable_json_hash(cache_spec)}"
        if use_cache and cache_key in self._cache_data["extracts"]:
            entry = self._cache_data["extracts"][cache_key]
            raw_ext_path = Path(entry["raw_extract_path"])
            if raw_ext_path.exists():
                saved = json.loads(raw_ext_path.read_text(encoding="utf-8"))
                self._record_spend_and_telemetry(
                    operation=f"extract:{schema_name}",
                    doc_name=doc_name,
                    pdf_sha256=pdf_sha256,
                    model=mode_label,
                    cache_hit=True,
                    job_id=saved.get("job_id"),
                    studio_link=saved.get("studio_link"),
                    duration_s=0.0,
                    num_pages=saved.get("num_pages", 0),
                    num_fields=saved.get("num_fields", 0),
                    reported_credits=0.0,
                    estimated_list_usd=Decimal("0"),
                )
                return ExtractCallResult(**saved)

        self._check_fuse_pre_call(f"extract:{schema_name}({mode_label})", Decimal("2"))

        settings: dict[str, Any] = {
            "deep_extract": deep_extract,
        }
        if citations_enabled:
            # Per Reducto V3 rules: never pass chunking options alongside citations.enabled=True
            settings["citations"] = {
                "enabled": True,
                "numerical_confidence": numerical_confidence,
                "parent_block": "bbox_only",
            }
        if page_range is not None:
            settings["page_range"] = page_range

        instructions: dict[str, Any] = {
            "schema": json_schema,
            "system_prompt": system_prompt,
        }

        t0 = time.perf_counter()
        res = self._client.extract.run(
            input=input_uri,
            instructions=instructions,
            settings=settings,
        )
        dt = time.perf_counter() - t0

        price_key = "extract_deep" if deep_extract else "extract_standard"
        est_usd = (Decimal(res.usage.num_pages) / Decimal("1000")) * LIST_PRICE_PER_1K_PAGES[price_key]

        effective_credits = self._record_spend_and_telemetry(
            operation=f"extract:{schema_name}",
            doc_name=doc_name,
            pdf_sha256=pdf_sha256,
            model=mode_label,
            cache_hit=False,
            job_id=res.job_id,
            studio_link=res.studio_link,
            duration_s=dt,
            num_pages=res.usage.num_pages,
            num_fields=res.usage.num_fields,
            reported_credits=res.usage.credits,
            estimated_list_usd=est_usd,
        )

        # Normalize V3Extract vs ExtractResponse and URLResult vs inline list/dict
        raw_result: Any = res.result
        if hasattr(raw_result, "url") and getattr(raw_result, "url", None):
            raw_result = httpx.get(raw_result.url, timeout=120.0).json()
        elif hasattr(raw_result, "model_dump"):
            raw_result = raw_result.model_dump()

        if isinstance(raw_result, list):
            payload = raw_result[0] if len(raw_result) == 1 and isinstance(raw_result[0], dict) else {"items": raw_result}
        elif isinstance(raw_result, dict):
            payload = raw_result
        else:
            payload = {"value": raw_result}

        top_citations: Any | None = getattr(res, "citations", None)
        if top_citations is not None and hasattr(top_citations, "url") and getattr(top_citations, "url", None):
            top_citations = httpx.get(top_citations.url, timeout=120.0).json()
        elif top_citations is not None and hasattr(top_citations, "model_dump"):
            top_citations = top_citations.model_dump()

        result_obj = ExtractCallResult(
            schema_name=schema_name,
            job_id=res.job_id,
            studio_link=res.studio_link,
            response_type=res.response_type,
            duration_s=round(dt, 3),
            num_pages=res.usage.num_pages,
            num_fields=res.usage.num_fields,
            credits=effective_credits,
            estimated_list_usd=float(est_usd.quantize(Decimal("0.0001"))),
            payload=payload,
            top_level_citations=top_citations,
            confidence=getattr(res, "confidence", None),
        )
        raw_ext_path = self.config.cache_dir / f"extract_{schema_name}_{_stable_json_hash(cache_spec)}.json"
        raw_ext_path.write_text(json.dumps(asdict(result_obj), indent=2), encoding="utf-8")
        self._cache_data["extracts"][cache_key] = {
            "job_id": res.job_id,
            "schema_name": schema_name,
            "mode": mode_label,
            "credits": effective_credits,
            "raw_extract_path": str(raw_ext_path),
        }
        self._save_cache()
        return result_obj


def extract_document_bundle(
    client: ReductoPipelineClient,
    pdf_path: Path,
    *,
    parse_model: str = "r-1",
    deep_extract: bool = False,
    use_cache: bool = True,
) -> DocumentExtractionBundle:
    """Execute Classify -> Parse-Once -> 2-Pass Cited `jobid://` Extract -> Pydantic v2 Bundle."""
    credits_before = client.credits_used

    cls_res = client.classify_document(
        pdf_path,
        classification_schema=FILING_CLASSIFICATION_CATEGORIES,
        page_range={"start": 1, "end": 3},
        use_cache=use_cache,
    )
    parse_job = client.parse_document(
        pdf_path,
        model=parse_model,
        table_output_format="dynamic",
        add_page_markers=True,
        use_cache=use_cache,
    )

    pass1 = client.extract_from_job(
        parse_job.job_uri,
        schema_name=f"core_financials_guidance_{parse_model}",
        json_schema=to_reducto_extract_schema(CoreFinancialsAndGuidancePayload),
        system_prompt=SYSTEM_PROMPT_CORE_FINANCIALS,
        doc_name=pdf_path.name,
        pdf_sha256=parse_job.pdf_sha256,
        citations_enabled=True,
        numerical_confidence=True,
        deep_extract=deep_extract,
        use_cache=use_cache,
    )
    pass1_unwrapped = unwrap_cited_payload(pass1.payload, pass1.top_level_citations)
    core_obj = CoreFinancialsAndGuidancePayload.model_validate(pass1_unwrapped)

    pass2 = client.extract_from_job(
        parse_job.job_uri,
        schema_name=f"segments_cashflow_{parse_model}",
        json_schema=to_reducto_extract_schema(SegmentsAndCashFlowPayload),
        system_prompt=SYSTEM_PROMPT_SEGMENTS_CASHFLOW,
        doc_name=pdf_path.name,
        pdf_sha256=parse_job.pdf_sha256,
        citations_enabled=True,
        numerical_confidence=True,
        deep_extract=deep_extract,
        use_cache=use_cache,
    )
    pass2_unwrapped = unwrap_cited_payload(pass2.payload, pass2.top_level_citations)
    seg_cf_obj = SegmentsAndCashFlowPayload.model_validate(pass2_unwrapped)

    credits_delta = float(client.credits_used - credits_before)
    total_attributed_credits = round(
        cls_res.get("credits", 0.0) + parse_job.credits + pass1.credits + pass2.credits, 2
    )

    provenance = ExtractionProvenance(
        source_pdf=pdf_path.name,
        pdf_sha256=parse_job.pdf_sha256,
        classify_category=str(cls_res.get("category") or core_obj.classification.document_type),
        classify_job_id=cls_res.get("job_id"),
        parse_job_id=parse_job.job_id,
        parse_studio_link=parse_job.studio_link,
        parse_model=parse_model,
        num_pages=parse_job.num_pages,
        extract_job_ids={
            "core_financials_guidance": pass1.job_id,
            "segments_cashflow": pass2.job_id,
        },
        extract_studio_links={
            "core_financials_guidance": pass1.studio_link,
            "segments_cashflow": pass2.studio_link,
        },
        total_credits_used=total_attributed_credits if credits_delta == 0 else round(credits_delta, 2),
        extracted_at_utc=datetime.now(UTC).isoformat(),
    )

    return DocumentExtractionBundle(
        provenance=provenance,
        classification=core_obj.classification,
        financials=core_obj.financials,
        segments=seg_cf_obj.segments,
        cash_flow=seg_cf_obj.cash_flow,
        guidance=core_obj.guidance,
    )
