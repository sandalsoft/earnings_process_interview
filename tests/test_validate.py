"""Offline unit tests for the deterministic four-state Decimal accounting validation engine."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from schemas import DocumentExtractionBundle
from src.validate import validate_bundle

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def _load_bundle(slug: str) -> DocumentExtractionBundle:
    raw = json.loads((FIXTURES_DIR / f"{slug}_extracted.json").read_text(encoding="utf-8"))
    return DocumentExtractionBundle.model_validate(raw)


def test_amzn_all_12_checks_pass_with_zero_fails() -> None:
    amzn = _load_bundle("amzn")
    report = validate_bundle(amzn)
    assert len(report.checks) == 12
    assert report.fail_count == 0

    by_id = {c.check_id: c for c in report.checks}
    assert by_id["AMZN_REV_COMPONENTS_Q4"].status == "PASS"
    assert by_id["AMZN_REV_COMPONENTS_FY"].status == "PASS"
    assert by_id["AMZN_OPEX_SUM_Q4"].status == "PASS"
    assert by_id["AMZN_OPINC_IDENTITY_Q4"].status == "PASS"
    assert by_id["AMZN_SEG_SALES_SUM_Q4"].status == "PASS"
    assert by_id["AMZN_SEG_OPINC_SUM_Q4"].status == "PASS"
    assert by_id["AMZN_CATEGORY_SALES_SUM_Q4"].status == "PASS"
    assert by_id["AMZN_TTM_FCF_IDENTITY"].status == "PASS"
    assert by_id["AMZN_Q4_FCF_DERIVED"].status == "DERIVED"
    assert by_id["AMZN_Q4_FCF_DERIVED"].lhs_value == Decimal("19584")
    assert by_id["AMZN_BS_IDENTITY"].status == "PASS"
    assert by_id["AMZN_CASH_RESTRICTED_BRIDGE"].status == "EXPLAINED_VARIANCE"
    assert by_id["AMZN_CASH_RESTRICTED_BRIDGE"].difference == Decimal("3533")
    assert by_id["AMZN_HEADLINE_ROUNDING"].status == "EXPLAINED_VARIANCE"


def test_aapl_all_12_checks_pass_with_zero_fails() -> None:
    aapl = _load_bundle("aapl")
    report = validate_bundle(aapl)
    assert len(report.checks) == 12
    assert report.fail_count == 0

    by_id = {c.check_id: c for c in report.checks}
    assert by_id["AAPL_REV_COMPONENTS_Q3"].status == "PASS"
    assert by_id["AAPL_GROSS_MARGIN_Q3"].status == "PASS"
    assert by_id["AAPL_OPINC_AND_PRETAX_Q3"].status == "PASS"
    assert by_id["AAPL_EPS_RECONCILIATION_Q3"].status == "PASS"
    assert by_id["AAPL_SEG_SALES_SUM_Q3"].status == "PASS"
    assert by_id["AAPL_CATEGORY_SALES_SUM_Q3"].status == "PASS"
    assert by_id["AAPL_SEG_OPINC_BRIDGE_Q3"].status == "EXPLAINED_VARIANCE"
    assert by_id["AAPL_SEG_OPINC_BRIDGE_Q3"].difference == Decimal("9743")
    assert by_id["AAPL_BS_IDENTITY"].status == "PASS"
    assert by_id["AAPL_TERM_DEBT_FOOTNOTE_TIE"].status == "PASS"
    assert by_id["AAPL_LIQUIDITY_RESTRICTED_SECURITIES"].status == "EXPLAINED_VARIANCE"
    assert by_id["AAPL_LIQUIDITY_RESTRICTED_SECURITIES"].rhs_value == Decimal("138941")
    assert by_id["AAPL_CASH_RESTRICTED_BRIDGE"].status == "EXPLAINED_VARIANCE"
    assert by_id["AAPL_CASH_RESTRICTED_BRIDGE"].difference == Decimal("1070")
    assert by_id["AAPL_9M_FCF_DERIVED"].status == "DERIVED"
    assert by_id["AAPL_9M_FCF_DERIVED"].lhs_value == Decimal("84904")


def test_validation_catches_column_swap_or_hallucinated_10q_cashflow() -> None:
    # 1. Simulate raw PDF column-swap trap on Amazon Sales & marketing (13,124 -> 12,902)
    amzn = _load_bundle("amzn")
    for item in amzn.financials.current_quarter.opex_breakdown:
        if "sales" in item.line_label.lower():
            item.amount.value = Decimal("12902")
    amzn_rep = validate_bundle(amzn)
    amzn_by_id = {c.check_id: c for c in amzn_rep.checks}
    assert amzn_by_id["AMZN_OPEX_SUM_Q4"].status == "FAIL"

    # 2. Simulate hallucinated quarterly OCF on Apple 9M-only Form 10-Q
    aapl = _load_bundle("aapl")
    aapl.cash_flow.q_operating_cash_flow.value = Decimal("30481")
    aapl_rep = validate_bundle(aapl)
    aapl_by_id = {c.check_id: c for c in aapl_rep.checks}
    assert aapl_by_id["AAPL_9M_FCF_DERIVED"].status == "FAIL"
