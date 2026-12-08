"""Issuer-agnostic Reportable Segments, Corporate Reconciliation, and Product Category schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from schemas.common import CitedNumber, ReductoBaseModel


class SegmentMetricRow(ReductoBaseModel):
    """Dynamic reportable segment entry (works for North America/Intl/AWS or Americas/Europe/Greater China/etc.)."""

    segment_name: str = Field(
        description="Exact reportable segment name as disclosed in the Segment Information table or footnote (e.g., 'North America', 'International', 'AWS' for Amazon; 'Americas', 'Europe', 'Greater China', 'Japan', 'Rest of Asia Pacific' for Apple)."
    )
    q_net_sales: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Current 3-month quarter net sales for this segment in $ millions.",
    )
    q_prior_net_sales: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year comparative 3-month quarter net sales for this segment in $ millions.",
    )
    q_disclosed_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed quarterly net sales YoY % change for this segment (e.g., 10 for 10%, -7 for (7)%) if printed in segment/MD&A tables; otherwise null.",
    )
    q_disclosed_ex_fx_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed quarterly net sales YoY % change excluding FX impact if printed (e.g., Amazon p. 11); otherwise null.",
    )
    q_disclosed_sales_mix_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed segment share of consolidated quarterly net sales in % (e.g., 62, 23, 15 on Amazon p. 8) ONLY IF explicitly printed; otherwise null.",
    )
    q_operating_income: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Current 3-month quarter segment operating income (loss) in $ millions. Preserve negative signs for parenthesized losses!",
    )
    q_prior_operating_income: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year comparative 3-month quarter segment operating income (loss) in $ millions. CRITICAL: Preserve negative signs for parenthesized operating losses such as `(419)` -> `-419`!",
    )
    q_disclosed_operating_margin_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed quarterly segment operating margin (% of segment net sales, e.g., 8.0, 3.0, 36.9 on Amazon p. 11) ONLY IF explicitly printed; otherwise null.",
    )
    q_operating_income_fx_impact_millions: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed quarterly foreign-exchange impact (favorable positive, unfavorable parenthesized negative) on this segment's operating income in $ millions if printed (e.g., Amazon p. 11 Q4 2024: North America -49, International 6, AWS 57); otherwise null.",
    )
    q_disclosed_operating_income_ex_fx_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed quarterly segment operating income YoY % growth excluding FX impact if printed (e.g., Amazon p. 11 Q4 2024: North America 44, International null/N/A, AWS 48); otherwise null.",
    )
    cum_net_sales: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Cumulative period (FY 12M or 9M YTD) net sales for this segment in $ millions.",
    )
    cum_prior_net_sales: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year cumulative period (FY 12M or 9M YTD) net sales for this segment in $ millions.",
    )
    cum_disclosed_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed cumulative (FY 12M or 9M YTD) segment net sales YoY % change if printed (e.g., Amazon p. 8: 10, 9, 19; Apple p. 17: 2, 6, -10, 2, 0); otherwise null.",
    )
    cum_disclosed_ex_fx_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed cumulative (FY 12M or 9M YTD) segment net sales YoY % change excluding FX if printed (e.g., Amazon p. 1 International FY24 ex-FX sales growth: 10); otherwise null.",
    )
    cum_operating_income: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Cumulative period (FY 12M or 9M YTD) segment operating income (loss) in $ millions. Preserve negative signs for parenthesized losses!",
    )
    cum_prior_operating_income: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year cumulative period (FY 12M or 9M YTD) segment operating income (loss) in $ millions. Preserve negative signs for parenthesized losses!",
    )
    cum_disclosed_operating_margin_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed cumulative / TTM segment operating margin (% of segment net sales, e.g., Amazon p. 11 TTM Q4 2024: 6.4, 2.7, 37.0) ONLY IF explicitly printed; otherwise null.",
    )


class ReconciliationLine(ReductoBaseModel):
    """Unallocated corporate expense/income row bridging sum of segment operating income to consolidated operating income."""

    label: str = Field(
        description="Exact footnote reconciliation line label (e.g., 'Research and development expense', 'Other corporate expenses, net' in Apple Note 11 p. 15)."
    )
    q_amount: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Current 3-month quarter reconciling amount in $ millions, signed so that `sum(segment_operating_income) + sum(reconciliation_lines) == consolidated_operating_income` (i.e., parenthesized corporate expenses `(8,006)` and `(1,737)` MUST be negative `-8006` and `-1737`).",
    )
    q_prior_amount: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year 3-month quarter reconciling amount in $ millions (negative for parenthesized corporate deductions).",
    )
    cum_amount: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Cumulative period (FY or 9M) reconciling amount in $ millions (negative for parenthesized corporate deductions).",
    )
    cum_prior_amount: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year cumulative period reconciling amount in $ millions (negative for parenthesized corporate deductions).",
    )


class CategoryRevenueRow(ReductoBaseModel):
    """Disaggregated revenue by product/service group (secondary revenue cut)."""

    category_name: str = Field(
        description="Exact disaggregated product/service category name (for Amazon p. 12: 'Online stores', 'Physical stores', 'Third-party seller services', 'Advertising services', 'Subscription services', 'AWS', 'Other'; for Apple Note 2 p. 9 / MD&A p. 18: 'iPhone', 'Mac', 'iPad', 'Wearables, Home and Accessories', 'Services')."
    )
    q_net_sales: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Current 3-month quarter net sales for this category in $ millions. Verify column header is the 3-month quarter (e.g., Q4 2024 or Three Months Ended June 29, 2024), NOT TTM or YoY %!",
    )
    q_prior_net_sales: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year comparative 3-month quarter net sales for this category in $ millions.",
    )
    q_disclosed_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed quarterly YoY % change for this category (e.g., -1, 2, 24, -2, 14 on Apple p. 18; 7, 8, 9, 18, 10, 19, 17 on Amazon p. 12) if printed; otherwise null.",
    )
    q_disclosed_ex_fx_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed quarterly YoY % change excluding FX impact if printed (e.g., Amazon p. 12); otherwise null.",
    )
    cum_net_sales: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Cumulative period (9M YTD or FY 12M) net sales for this category in $ millions if disclosed; otherwise null.",
    )
    cum_prior_net_sales: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year cumulative period net sales for this category in $ millions if disclosed; otherwise null.",
    )


class SegmentsSchema(ReductoBaseModel):
    """Complete reportable segments, operating income bridge, and disaggregated category revenue."""

    segment_basis: Literal["business_and_geographic", "geographic", "product_line", "other"] = Field(
        description="Basis on which management organizes reportable segments ('business_and_geographic' for Amazon NA/Intl/AWS; 'geographic' for Apple Americas/Europe/Greater China/Japan/Rest of Asia Pacific)."
    )
    reportable_segments: list[SegmentMetricRow] = Field(
        default_factory=list,
        description="All reportable operating segments disclosed by the issuer (3 segments for Amazon p. 8/11; 5 geographic segments for Apple Note 11 p. 15 & MD&A p. 17). Do NOT include total/consolidated subtotal rows inside this array.",
    )
    disclosed_total_segment_operating_income_q: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Printed 'Total segment operating income' subtotal for the current quarter if a separate subtotal line is printed before corporate reconciling items (e.g., $35,095M in Apple Note 11 p. 15; or $21,203M in Amazon p. 8).",
    )
    segment_operating_income_reconciliation: list[ReconciliationLine] = Field(
        default_factory=list,
        description="Unallocated corporate expense/income items bridging Total Segment Operating Income to Consolidated Operating Income. For Apple Note 11 p. 15, extract 'Research and development expense' (-8,006 in Q3) and 'Other corporate expenses, net' (-1,737 in Q3). Leave empty `[]` when reportable segments sum directly to consolidated operating income (as in Amazon).",
    )
    consolidated_net_sales_q: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Consolidated quarterly total net sales in $ millions printed at the bottom of the segment table.",
    )
    consolidated_operating_income_q: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Consolidated quarterly operating income in $ millions printed at the bottom of the segment or segment-reconciliation table.",
    )
    disaggregated_revenue_categories: list[CategoryRevenueRow] = Field(
        default_factory=list,
        description="Secondary disaggregated net sales breakdown by product/service group summing to Consolidated Net Sales (7 net sales groups on Amazon p. 12; 5 product/service categories on Apple Note 2 p. 9 / MD&A p. 18). Exclude the 'Total net sales' row.",
    )
