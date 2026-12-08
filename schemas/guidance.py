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
        description="Explicit caveats, FX headwind assumptions, calendar/Leap-Year comparability notes, and exclusion assumptions stated in the guidance section (e.g., ~$2.1B / 150 bps unfavorable FX impact; ~$1.5B Q1 2024 Leap Year net sales impact; assumes no additional business acquisitions, restructurings, or legal settlements).",
    )
    qualitative_outlook_and_risks: list[CitedHighlight] = Field(
        default_factory=list,
        description="Strictly factual forward-looking commentary, dividend intent, gross-margin volatility notes, or material legal/regulatory contingencies disclosed in the filing (e.g., for Apple: gross margin volatility commentary p. 19, $0.25/sh quarterly dividend and intent to increase dividend annually p. 20, ECJ State Aid final decision expected later in calendar 2024 p. 13, EU Digital Markets Act investigation potential fine up to 10% of worldwide annual net sales p. 22).",
    )
