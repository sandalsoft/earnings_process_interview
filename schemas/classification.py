"""Upfront issuer, filing type, fiscal calendar, and column chronology classification schema."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from schemas.common import ReductoBaseModel


class FilingClassification(ReductoBaseModel):
    """Issuer-agnostic metadata extracted from the cover/header pages of a financial PDF."""

    company_name: str = Field(
        description="Official legal name of the reporting company (e.g., 'Amazon.com, Inc.', 'Apple Inc.')."
    )
    ticker: str = Field(
        description="Primary stock exchange ticker symbol in uppercase (e.g., 'AMZN', 'AAPL'). Infer standard NASDAQ/NYSE ticker for the named registrant if not printed on page 1."
    )
    document_type: Literal["earnings_release", "form_10_q", "form_10_k", "other"] = Field(
        description="Type of financial document: 'earnings_release' for quarterly/annual earnings press releases, 'form_10_q' for SEC Form 10-Q quarterly filings, 'form_10_k' for SEC Form 10-K annual filings."
    )
    primary_quarter_label: str = Field(
        description="Explicit fiscal period label for the most recent 3-month quarter reported. Always preserve 'Fiscal' when the company's fiscal year differs from the calendar year (e.g., 'Q4 2024' for Amazon ended Dec 31, 2024; 'Fiscal Q3 2024' for Apple ended June 29, 2024)."
    )
    prior_year_quarter_label: str = Field(
        description="Explicit label for the prior-year comparative 3-month quarter (e.g., 'Q4 2023' or 'Fiscal Q3 2023')."
    )
    secondary_cumulative_label: str | None = Field(
        default=None,
        description="Explicit label for the cumulative multi-quarter or full-year period in the primary statements (e.g., 'FY 2024' for full-year twelve months ended Dec 31, 2024; '9M FY2024' for Nine Months Ended June 29, 2024). Null if none.",
    )
    prior_year_cumulative_label: str | None = Field(
        default=None,
        description="Explicit label for the prior-year comparative cumulative period (e.g., 'FY 2023' or '9M FY2023').",
    )
    period_end_date: str = Field(
        description="ISO-8601 date (YYYY-MM-DD) on which the primary reported fiscal quarter ended (e.g., '2024-12-31' or '2024-06-29')."
    )
    filing_or_release_date: str | None = Field(
        default=None,
        description="ISO-8601 date (YYYY-MM-DD) when the earnings release was issued or the Form 10-Q was signed/filed (e.g., '2025-02-06' or '2024-08-01').",
    )
    table_column_chronology: Literal["oldest_to_newest", "newest_to_oldest"] = Field(
        description="Left-to-right chronological ordering of comparative year columns in the primary Statement of Operations ('oldest_to_newest' if 2023 is left of 2024; 'newest_to_oldest' if 2024 is left of 2023)."
    )
    cash_flow_statement_scope: Literal["quarterly_and_full_year", "nine_months_ytd_only", "six_months_ytd_only", "full_year_only"] = Field(
        description="Period coverage presented on the Condensed/Consolidated Statements of Cash Flows. Form 10-Q Q3 filings typically present 'nine_months_ytd_only' without a 3-month cash flow column."
    )
    currency: str = Field(
        default="USD",
        description="Reporting currency ISO code (e.g., 'USD').",
    )
    primary_table_unit: Literal["millions", "thousands", "billions"] = Field(
        default="millions",
        description="Default monetary unit scale in the primary financial statements (typically 'millions').",
    )
    calendar_comparability_note: str | None = Field(
        default=None,
        description="Any fiscal calendar or period-length comparability disclosure (e.g., Apple Note 1 fiscal year 2024 spanning 52 weeks vs. fiscal year 2023 spanning 53 weeks; or Amazon Leap Year extra day in Q1 2024 adding ~$1.5B net sales).",
    )
