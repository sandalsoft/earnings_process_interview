"""Issuer-agnostic Pydantic v2 schemas and unified bundle for LP quarterly earnings extraction."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from schemas.cash_flow import CashFlowLiquiditySchema, FCFVariant
from schemas.classification import FilingClassification
from schemas.common import (
    BoundingBox,
    CitedHighlight,
    CitedNumber,
    CitedText,
    PeriodScope,
    ReductoBaseModel,
    UnitScale,
    parse_decimal_value,
    to_reducto_extract_schema,
    unwrap_cited_payload,
)
from schemas.financials import ExpenseLineItem, FinancialsSchema, IncomeStatementPeriod, OperationalKPI
from schemas.guidance import GuidanceSchema
from schemas.segments import CategoryRevenueRow, ReconciliationLine, SegmentMetricRow, SegmentsSchema


class CoreFinancialsAndGuidancePayload(ReductoBaseModel):
    """Pass 1 modular extraction schema: Classification + Income Statement/KPIs + Forward Guidance."""

    classification: FilingClassification
    financials: FinancialsSchema
    guidance: GuidanceSchema


class SegmentsAndCashFlowPayload(ReductoBaseModel):
    """Pass 2 modular extraction schema: Reportable Segments/Categories + Cash Flow/Liquidity/Balance Sheet."""

    segments: SegmentsSchema
    cash_flow: CashFlowLiquiditySchema


class ExtractionProvenance(BaseModel):
    """Job-level Reducto provenance stored alongside every extracted filing bundle."""

    model_config = ConfigDict(extra="ignore")

    source_pdf: str
    pdf_sha256: str
    classify_category: str
    classify_job_id: str | None = None
    parse_job_id: str
    parse_studio_link: str | None = None
    parse_model: str = "r-1"
    num_pages: int
    extract_job_ids: dict[str, str | None] = {}
    extract_studio_links: dict[str, str | None] = {}
    total_credits_used: float = 0.0
    extracted_at_utc: str = ""


class DocumentExtractionBundle(BaseModel):
    """Complete validated extraction output for a single issuer filing."""

    model_config = ConfigDict(extra="ignore")

    provenance: ExtractionProvenance
    classification: FilingClassification
    financials: FinancialsSchema
    segments: SegmentsSchema
    cash_flow: CashFlowLiquiditySchema
    guidance: GuidanceSchema


__all__ = [
    "BoundingBox",
    "CashFlowLiquiditySchema",
    "CategoryRevenueRow",
    "CitedHighlight",
    "CitedNumber",
    "CitedText",
    "DocumentExtractionBundle",
    "ExpenseLineItem",
    "ExtractionProvenance",
    "FCFVariant",
    "FilingClassification",
    "FinancialsSchema",
    "GuidanceSchema",
    "IncomeStatementPeriod",
    "OperationalKPI",
    "PeriodScope",
    "ReconciliationLine",
    "SegmentMetricRow",
    "SegmentsSchema",
    "UnitScale",
    "parse_decimal_value",
    "to_reducto_extract_schema",
    "unwrap_cited_payload",
]
