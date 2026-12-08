"""Issuer-agnostic Forward Guidance and Qualitative Outlook/Risks schema."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from schemas.common import CitedHighlight, CitedNumber, CitedText, ReductoBaseModel


class GuidanceSchema(ReductoBaseModel):
    """Forward quantitative guidance ranges (when issued) plus FX/calendar assumptions and qualitative outlook."""

    has_quantitative_guidance: bool = Field(
        description="True ONLY IF the filing explicitly states numerical forward-period revenue or operating income guidance ranges (e.g., Amazon p. 3 'First Quarter 2025 Guidance'). False for SEC Form 10-Q filings that contain no quantitative forward revenue/profit guidance (e.g., Apple Form 10-Q)."
    )
    guidance_period_label: str | None = Field(
        default=None,
        description="Target future fiscal period for quantitative guidance (e.g., 'Q1 2025'); null if `has_quantitative_guidance` is False.",
    )
    guidance_unit: Literal["usd_millions", "usd_billions"] | None = Field(
        default="usd_millions",
        description="Normalize quantitative monetary guidance bounds into 'usd_millions' (e.g., '$151.0 billion' -> 151000, '$155.5 billion' -> 155500) so workbook units match the primary statements; null if no quantitative guidance.",
    )
    revenue_guidance_low: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Lower bound of forward net sales / revenue guidance normalized to $ millions (e.g., '$151.0 billion' -> 151000). Leave null if not disclosed!",
    )
    revenue_guidance_high: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Upper bound of forward net sales / revenue guidance normalized to $ millions (e.g., '$155.5 billion' -> 155500). Leave null if not disclosed!",
    )
    revenue_yoy_pct_low: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Lower bound of forward revenue YoY % growth guidance (e.g., 5 for 5%). Leave null if not disclosed!",
    )
    revenue_yoy_pct_high: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Upper bound of forward revenue YoY % growth guidance (e.g., 9 for 9%). Leave null if not disclosed!",
    )
    prior_period_revenue_benchmark: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year comparative period actual net sales / revenue in $ millions corresponding to `guidance_period_label` if disclosed anywhere in the filing or supplemental tables (e.g., for Amazon Q1 2025 guidance, extract exact Q1 2024 Worldwide net sales $143,313M from p. 10 'Worldwide (WW) net sales' Q1 2024 column). Leave null if `has_quantitative_guidance` is False or prior benchmark is not in the document!",
    )
    expected_fx_impact_bps_or_millions: CitedText = Field(
        default_factory=CitedText,
        description="Verbatim FX impact assumption embedded in forward revenue guidance if disclosed (e.g., 'unfavorable impact of approximately $2.1 billion or 150 basis points'); null if absent.",
    )
    operating_income_guidance_low: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Lower bound of forward operating income guidance normalized to $ millions (e.g., '$14.0 billion' -> 14000). Leave null if not disclosed!",
    )
    operating_income_guidance_high: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Upper bound of forward operating income guidance normalized to $ millions (e.g., '$18.0 billion' -> 18000). Leave null if not disclosed!",
    )
    prior_period_operating_income_benchmark: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year comparative period operating income cited in the guidance paragraph normalized to $ millions (e.g., '$15.3 billion in first quarter 2024' -> 15300). Leave null if not disclosed!",
    )
    fx_and_calendar_assumptions: list[CitedText] = Field(
        default_factory=list,
        description="Concise, strictly factual FX headwind assumptions, calendar/Leap-Year comparability figures, and structural scope assumptions stated directly in the quantitative guidance bullets (e.g., 'Anticipates unfavorable FX impact of ~$2.1 billion or 150 basis points', 'Q1 2024 Leap Year added ~$1.5 billion in net sales', 'Assumes no additional business acquisitions, restructurings, or legal settlements'). Strip editorial adjectives like 'unusually large' or 'as a reminder'. Leave empty `[]` if no quantitative guidance section exists.",
    )
    qualitative_outlook_and_risks: list[CitedHighlight] = Field(
        default_factory=list,
        description=(
            "Concrete, specific factual disclosures with quantified thresholds, dollar amounts, dividend rates, or scheduled legal/accounting dates ONLY. "
            "STRICT BAN ON BOILERPLATE & OPINIONS: NEVER extract generic SEC safe-harbor forward-looking disclaimers ('subject to substantial uncertainty', 'actual results could differ', 'inherently unpredictable'), macro risk lists (inflation, interest rates, recessionary fears, litigation outcomes), generic seasonality statements ('historically experienced higher net sales in first quarter'), or subjective management 'believes' prose ('believes gross margins will be subject to volatility', 'believes cash balances will be sufficient'). "
            "If an earnings release's forward section only contains quantitative guidance + safe-harbor legal boilerplate (like Amazon pp. 3-4), return an EMPTY list `[]` here! "
            "For filings with concrete factual items (like Apple Form 10-Q), include ONLY specific facts with numbers/dates: (1) $0.25/share quarterly dividend and annual dividend increase policy (p. 20), (2) European Court of Justice State Aid final decision expected in Q4 calendar 2024 regarding the $14.1B escrow fund (p. 13), (3) EU Digital Markets Act investigation statutory maximum fine cap of up to 10% of annual worldwide net sales (p. 22), (4) ASU 2023-09 income tax disclosure standard adoption in Q4 FY2026 (p. 20)."
        ),
    )
