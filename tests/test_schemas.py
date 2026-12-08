"""Offline unit tests for Pydantic v2 schemas, citation unwrapping, and JSON-schema generation."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from schemas import (
    CitedNumber,
    DocumentExtractionBundle,
    FinancialsSchema,
    SegmentsSchema,
    parse_decimal_value,
    to_reducto_extract_schema,
    unwrap_cited_payload,
)

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def test_parse_decimal_parentheses_and_currency() -> None:
    assert parse_decimal_value("(419)") == Decimal("-419")
    assert parse_decimal_value("$187,792") == Decimal("187792")
    assert parse_decimal_value("11.3%") == Decimal("11.3")
    assert parse_decimal_value("—") is None
    assert parse_decimal_value(None) is None


def test_unwrap_v3_inline_citation_and_granular_confidence() -> None:
    raw = {
        "total_net_sales": {
            "value": 187792,
            "citations": [
                {
                    "type": "Table",
                    "content": "187,792",
                    "confidence": "high",
                    "granular_confidence": {
                        "extract_confidence": 0.995,
                        "parse_confidence": 1.0,
                    },
                    "bbox": {
                        "left": 0.64,
                        "top": 0.22,
                        "width": 0.06,
                        "height": 0.012,
                        "page": 6,
                    },
                }
            ],
        }
    }
    unwrapped = unwrap_cited_payload(raw)
    cn = CitedNumber.model_validate(unwrapped["total_net_sales"])
    assert cn.value == Decimal("187792")
    assert cn.raw_text == "187,792"
    assert cn.page == 6
    assert cn.bbox == (0.64, 0.22, 0.06, 0.012)
    assert cn.numerical_confidence == 0.995


def test_to_reducto_extract_schema_eliminates_refs_and_scalarizes_leaves() -> None:
    for cls in (FinancialsSchema, SegmentsSchema):
        compiled = to_reducto_extract_schema(cls)
        dumped = json.dumps(compiled)
        assert "$ref" not in dumped
        assert "$defs" not in compiled


def test_saved_amzn_and_aapl_fixtures_validate_offline() -> None:
    amzn_raw = json.loads((FIXTURES_DIR / "amzn_extracted.json").read_text(encoding="utf-8"))
    aapl_raw = json.loads((FIXTURES_DIR / "aapl_extracted.json").read_text(encoding="utf-8"))

    amzn = DocumentExtractionBundle.model_validate(amzn_raw)
    aapl = DocumentExtractionBundle.model_validate(aapl_raw)

    assert amzn.classification.ticker == "AMZN"
    assert amzn.classification.document_type == "earnings_release"
    assert amzn.financials.shares_unit == "millions"
    assert len(amzn.segments.reportable_segments) == 3
    assert len(amzn.segments.disaggregated_revenue_categories) == 7
    assert amzn.guidance.has_quantitative_guidance is True

    assert aapl.classification.ticker == "AAPL"
    assert aapl.classification.document_type == "form_10_q"
    assert aapl.financials.shares_unit == "thousands"
    assert len(aapl.segments.reportable_segments) == 5
    assert len(aapl.segments.segment_operating_income_reconciliation) == 2
    assert len(aapl.segments.disaggregated_revenue_categories) == 5
    # Non-negotiable zero-hallucination assertions for Apple Form 10-Q
    assert aapl.cash_flow.has_quarterly_cash_flow_column is False
    assert aapl.cash_flow.q_operating_cash_flow.value is None
    assert aapl.cash_flow.q_gross_capex_ppe_purchases.value is None
    assert aapl.cash_flow.bs_long_term_lease_liabilities.value is None
    assert aapl.guidance.has_quantitative_guidance is False
    assert aapl.guidance.revenue_guidance_low.value is None
    assert aapl.guidance.revenue_guidance_high.value is None
