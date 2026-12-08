"""Issuer-agnostic Income Statement, EPS, and Key Business Metrics extraction schema."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from schemas.common import CitedHighlight, CitedNumber, ReductoBaseModel


class ExpenseLineItem(ReductoBaseModel):
    """Single operating expense row from the Condensed/Consolidated Statement of Operations."""

    line_label: str = Field(
        description="Exact row label as printed under 'Operating expenses:' on the Statement of Operations (e.g., 'Cost of sales', 'Fulfillment', 'Technology and infrastructure', 'Sales and marketing', 'General and administrative', 'Other operating expense (income), net', or 'Research and development', 'Selling, general and administrative')."
    )
    amount: CitedNumber = Field(
        description="Dollar amount in $ millions for this period column. Preserve negative sign if printed in parentheses."
    )


class IncomeStatementPeriod(ReductoBaseModel):
    """One comparative column of the Condensed/Consolidated Statement of Operations ($ millions except EPS/shares)."""

    period_label: str = Field(
        description="Explicit period header for this column (e.g., 'Q4 2024', 'Q4 2023', 'FY 2024', 'FY 2023', 'Fiscal Q3 2024', 'Fiscal Q3 2023', '9M FY2024', '9M FY2023')."
    )
    product_net_sales: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Net product sales / Products net sales from the primary Statement of Operations table in $ millions (null if not broken out).",
    )
    service_net_sales: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Net service sales / Services net sales from the primary Statement of Operations table in $ millions (null if not broken out).",
    )
    total_net_sales: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Total net sales / Total revenue from the primary Statement of Operations table in $ millions (prefer exact statement table millions over rounded headline billions).",
    )
    product_cost_of_sales: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Products cost of sales in $ millions if broken out separately on the Statement of Operations (e.g., Apple Products cost of sales); otherwise null.",
    )
    service_cost_of_sales: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Services cost of sales in $ millions if broken out separately on the Statement of Operations (e.g., Apple Services cost of sales); otherwise null.",
    )
    cost_of_sales_total: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Total cost of sales / Cost of revenue in $ millions from the Statement of Operations.",
    )
    gross_margin_dollars: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Total gross margin / gross profit in $ millions ONLY IF explicitly printed as a labeled line on the Statement of Operations or MD&A table (e.g., Apple 'Total gross margin'). Leave null if the issuer does not print a Gross Margin line (e.g., Amazon).",
    )
    mda_products_gross_margin: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Products gross margin in $ millions from MD&A gross margin table if explicitly disclosed (e.g., Apple MD&A p. 19); otherwise null.",
    )
    mda_services_gross_margin: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Services gross margin in $ millions from MD&A gross margin table if explicitly disclosed (e.g., Apple MD&A p. 19); otherwise null.",
    )
    disclosed_gross_margin_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Total gross margin percentage (e.g., 46.3 for 46.3%) ONLY IF explicitly printed in the filing (such as MD&A Gross Margin table). Leave null if not explicitly printed.",
    )
    opex_breakdown: list[ExpenseLineItem] = Field(
        default_factory=list,
        description="Every individual line item printed inside the 'Operating expenses:' block that sums directly to 'Total operating expenses' on the Statement of Operations. Note: For Amazon, 'Operating expenses:' includes Cost of sales plus Fulfillment, Technology and infrastructure, Sales and marketing, General and administrative, and Other operating expense (income), net. For Apple, 'Operating expenses:' sits below Gross margin and includes Research and development plus Selling, general and administrative.",
    )
    total_operating_expenses: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Printed 'Total operating expenses' subtotal in $ millions on the Statement of Operations.",
    )
    operating_income: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Consolidated Operating income in $ millions from the Statement of Operations.",
    )
    disclosed_operating_margin_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Consolidated operating margin (% of net sales, e.g., 11.3 for 11.3%) ONLY IF explicitly printed in the filing or supplemental financial tables (e.g., Amazon p. 10 'Operating income — % of net sales'). Leave null if not explicitly printed (e.g., Apple).",
    )
    total_non_operating_income_expense: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Total non-operating income (expense) / Other income/(expense), net in $ millions bridging Operating income to Income before income taxes. Preserve exact column alignment and negative signs for parenthesized numbers!",
    )
    pretax_income: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Income before income taxes in $ millions from the Statement of Operations.",
    )
    income_tax_provision: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Provision for income taxes in $ millions (preserve sign convention printed on statement).",
    )
    equity_method_investment_net: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Equity-method investment activity, net of tax in $ millions if present on Statement of Operations; otherwise null.",
    )
    net_income: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Consolidated Net income in $ millions from the Statement of Operations.",
    )
    eps_basic: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Basic earnings per share in exact USD per share (e.g., 1.90 or 1.40) from the Statement of Operations.",
    )
    eps_diluted: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Diluted earnings per share in exact USD per share (e.g., 1.86 or 1.40) from the Statement of Operations.",
    )
    weighted_avg_shares_basic: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Weighted-average basic shares used in computing EPS, in the exact unit printed on the Statement of Operations (millions for Amazon, thousands for Apple).",
    )
    dilutive_share_equivalents: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Dilutive effect of share-based awards from the EPS footnote (e.g., Apple Note 10 p. 14 'Dilutive effect of share-based awards' 60,654 thousand shares) if disclosed; otherwise null.",
    )
    weighted_avg_shares_diluted: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Weighted-average diluted shares used in computing EPS, in the exact unit printed on the Statement of Operations (millions for Amazon, thousands for Apple).",
    )
    stock_based_compensation_expense: CitedNumber = Field(
        default_factory=CitedNumber,
        description="CRITICAL DISAMBIGUATION: Extract EXPENSED stock-based compensation in $ millions from the Statements of Cash Flows, Supplemental Financial Information SBC summary, or Share-Based Compensation Footnote (e.g., Apple Note 9 p. 14 'Total share-based compensation expense'). NEVER extract the Common Stock / APIC line from the Statement of Shareholders' Equity (which includes capitalized SBC).",
    )


class OperationalKPI(ReductoBaseModel):
    """Issuer-specific operational or capital-return KPI disclosed in supplemental tables or MD&A."""

    metric_name: str = Field(
        description="Clear factual KPI label (e.g., 'Worldwide Paid Units YoY Growth', 'Third-Party Seller Unit Mix %', 'Worldwide Shipping Costs', 'Employees (Full- & Part-Time)', 'Quarterly Cash Dividend Declared per Share', 'Quarterly Common Stock Repurchased (Open Market)')."
    )
    period_label: str = Field(
        description="Fiscal period for this KPI (e.g., 'Q4 2024', 'Fiscal Q3 2024')."
    )
    value: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Numeric value of the KPI as printed.",
    )
    prior_value: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year comparative numeric value if disclosed; otherwise null.",
    )
    yoy_pct_disclosed: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed YoY % change for this KPI (e.g., 11 for 11%, 4 for 4%, 2 for 2%) if printed; otherwise null.",
    )
    unit: Literal[
        "usd_millions",
        "usd_billions",
        "usd_per_share",
        "shares_thousands",
        "percent",
        "count",
    ] = Field(
        description="Measurement unit of `value`."
    )


class FinancialsSchema(ReductoBaseModel):
    """Complete P&L, EPS, SBC, and Key Business Metrics extraction across comparative periods."""

    shares_unit: Literal["millions", "thousands"] = Field(
        description="Unit multiplier printed on the Statement of Operations for weighted-average share counts ('millions' for Amazon p. 6; 'thousands' for Apple p. 4)."
    )
    current_quarter: IncomeStatementPeriod = Field(
        description="Most recent 3-month fiscal quarter column from the Statement of Operations (e.g., Three Months Ended Dec 31, 2024 for AMZN; Three Months Ended June 29, 2024 for AAPL). Verify exact column headers carefully!"
    )
    prior_year_quarter: IncomeStatementPeriod = Field(
        description="Prior-year comparative 3-month fiscal quarter column from the Statement of Operations (e.g., Three Months Ended Dec 31, 2023 for AMZN; Three Months Ended July 1, 2023 for AAPL)."
    )
    cumulative_period: IncomeStatementPeriod | None = Field(
        default=None,
        description="Current cumulative multi-quarter / full-year column from the Statement of Operations (Twelve Months Ended Dec 31, 2024 for AMZN; Nine Months Ended June 29, 2024 for AAPL).",
    )
    prior_year_cumulative: IncomeStatementPeriod | None = Field(
        default=None,
        description="Prior-year comparative cumulative column from the Statement of Operations (Twelve Months Ended Dec 31, 2023 for AMZN; Nine Months Ended July 1, 2023 for AAPL).",
    )
    disclosed_q_net_sales_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Explicitly disclosed quarterly Total Net Sales YoY % growth (e.g., 10 for 10% on Amazon p. 1/10; 5 for 5% on Apple MD&A p. 17) if printed.",
    )
    disclosed_q_net_sales_ex_fx_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Explicitly disclosed quarterly constant-currency (ex-FX) Net Sales YoY % growth (e.g., 11 for 11% on Amazon p. 1/10) if printed; otherwise null.",
    )
    q_fx_impact_millions: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed quarterly foreign-exchange impact on net sales in $ millions (e.g., -900 or 900 unfavorable FX impact on Amazon p. 1 / -$704M on p. 10) if quantified; otherwise null.",
    )
    disclosed_cum_net_sales_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Explicitly disclosed cumulative (FY or 9M) Total Net Sales YoY % growth (e.g., 11 for Amazon FY24; 1 for Apple 9M FY24 on p. 17) if printed.",
    )
    headline_q_net_sales_billions: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Rounded headline prose quarterly net sales in $ billions IF printed in an earnings release narrative (e.g., 187.8 for '$187.8 billion' on Amazon p. 1). Null for Form 10-Q filings without headline billions prose.",
    )
    headline_q_operating_income_billions: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Rounded headline prose quarterly operating income in $ billions IF printed in an earnings release narrative (e.g., 21.2 for '$21.2 billion' on Amazon p. 1). Null if absent.",
    )
    operational_kpis: list[OperationalKPI] = Field(
        default_factory=list,
        description="Disclosed operational or capital-return KPIs ONLY IF present in the source filing. For Amazon p. 12: Worldwide paid units YoY growth (11%), Third-party seller unit mix (62%), Worldwide shipping costs ($28,549M, +4% YoY), Full- and part-time employees (1,556,000, +2% YoY). For Apple: do NOT fabricate unit volumes or employee headcount (absent in 10-Q); extract disclosed Q3 quarterly cash dividend per share ($0.25) and Q3 open-market share repurchases ($26.0B or 138,773k shares on p. 20 / Part II Item 2 p. 25).",
    )
    qualitative_highlights: list[CitedHighlight] = Field(
        default_factory=list,
        description="3 to 6 concise, strictly factual business/product/partnership highlights disclosed in the filing (e.g., AWS customer wins, Trainium2/Nova/Project Rainier for Amazon; Apple Intelligence announcement and Services drivers for Apple). No editorial commentary.",
    )
