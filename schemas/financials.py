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
        description="Products gross margin in $ millions from MD&A gross margin table if explicitly disclosed (e.g., Apple MD&A p. 19: $21,761M 3M24, $21,448M 3M23, $84,241M 9M24, $84,205M 9M23); otherwise null.",
    )
    mda_services_gross_margin: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Services gross margin in $ millions from MD&A gross margin table if explicitly disclosed (e.g., Apple MD&A p. 19: $17,917M 3M24, $14,965M 3M23, $52,563M 9M24, $44,516M 9M23); otherwise null.",
    )
    mda_products_gross_margin_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Products gross margin percentage (e.g., 35.3 for 35.3%) ONLY IF explicitly printed in MD&A Gross Margin table (e.g., Apple p. 19: 35.3%, 35.4%, 37.5%, 36.5%); otherwise null.",
    )
    mda_services_gross_margin_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Services gross margin percentage (e.g., 74.0 for 74.0%) ONLY IF explicitly printed in MD&A Gross Margin table (e.g., Apple p. 19: 74.0%, 70.5%, 73.8%, 70.8%); otherwise null.",
    )
    disclosed_gross_margin_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Total gross margin percentage (e.g., 46.3 for 46.3%) ONLY IF explicitly printed in the filing (such as Apple MD&A p. 19: 46.3%, 44.5%, 46.2%, 43.8%). Leave null if not explicitly printed.",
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
        description="Consolidated operating margin (% of net sales, e.g., 11.3 for 11.3%) ONLY IF explicitly printed in the filing or supplemental financial tables (e.g., Amazon p. 10 'Operating margin — % of WW net sales': Q4 24 11.3%, Q4 23 7.8%; 'Operating margin — TTM % of WW net sales': FY 24 10.8%, FY 23 6.4%). Leave null if not explicitly printed (e.g., Apple).",
    )
    disclosed_operating_income_ex_fx_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed constant-currency (excluding FX) Operating Income YoY % growth if explicitly printed (e.g., Amazon p. 10 'Operating income — Y/Y growth, excluding F/X' Q4 24: 60, Q4 23: 379; 'Operating income — TTM Y/Y growth, excluding F/X' FY/TTM 24: 86, FY/TTM 23: 197); otherwise null.",
    )
    operating_income_fx_impact_millions: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed foreign-exchange dollar impact (favorable positive, unfavorable negative) on consolidated Operating Income in $ millions if printed in supplemental schedules (e.g., Amazon p. 10 'F/X impact — favorable': Q4 24: 14, Q4 23: 85; null for cumulative TTM if not printed); otherwise null.",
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
        description="Provision for income taxes in $ millions. Normalize sign consistently so tax expense is positive and a net tax benefit is negative (e.g., Amazon Q4 24 tax expense `(2,325)` -> 2325, Q4 23 `(3,062)` -> 3062, FY24 `(9,265)` -> 9265, FY23 `(7,120)` -> 7120; Apple Q3 24: 4046, Q3 23: 2852, 9M 24: 14875, 9M 23: 12699).",
    )
    disclosed_effective_tax_rate_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Explicitly printed Effective Tax Rate percentage (e.g., 15.9 for 15.9%) from MD&A or tax footnotes ONLY IF printed (e.g., Apple MD&A p. 20: Q3 24 15.9%, Q3 23 12.5%, 9M 24 15.8%, 9M 23 14.6%); null if not explicitly printed (e.g., Amazon).",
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
    """Issuer-specific operational or capital-return KPI disclosed in supplemental tables or Statements of Equity/MD&A."""

    metric_name: str = Field(
        description="Clear factual KPI label (e.g., 'Worldwide Paid Units YoY Growth', 'Third-Party Seller Unit Mix (% of WW Paid Units)', 'Worldwide Shipping Costs', 'Employees (Full- & Part-Time)', 'Cash Dividends Declared per Share', 'Common Stock Repurchased (Statements of Shareholders Equity)'). Do NOT duplicate TTM Operating Cash Flow or TTM Free Cash Flow variants here (those belong on the Cash Flow schema)."
    )
    period_label: str = Field(
        description="Exact period label matching `period_scope` (e.g., 'Q4 2024', 'As of Dec 31, 2024', 'Fiscal Q3 2024', 'As of June 29, 2024'). Never label a TTM metric as a 3-month quarter!"
    )
    period_scope: Literal["Q_3M", "CUM_YTD_OR_FY", "TTM_12M", "POINT_IN_TIME"] = Field(
        default="Q_3M",
        description="Time horizon of `value`: 'Q_3M' for 3-month quarterly flows/rates (shipping costs, unit mix %, paid units YoY %, quarterly dividends/buybacks), 'POINT_IN_TIME' for period-end headcount or remaining repurchase authorization, 'CUM_YTD_OR_FY' if cumulative-only, 'TTM_12M' if trailing-12-month.",
    )
    metric_kind: Literal["level", "yoy_growth_only", "ratio_or_share_pct"] = Field(
        default="level",
        description="Semantic kind of metric: 'yoy_growth_only' when the filing ONLY discloses a YoY % growth rate without disclosing underlying absolute unit volume (e.g., Amazon p. 12 'WW paid units -- Y/Y growth' 11%); 'ratio_or_share_pct' when the metric itself is a share/mix percentage level (e.g., 'WW seller unit mix -- % of WW paid units' 62% vs 61%); 'level' for absolute dollar, per-share, share-count, or headcount amounts.",
    )
    value: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Current quarter (or point-in-time) numeric value of the KPI. CRITICAL: If `metric_kind == 'yoy_growth_only'` (no absolute volume disclosed), leave `value` null and put the YoY % rate in `yoy_pct_disclosed`!",
    )
    prior_value: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year comparative quarter (or prior point-in-time) numeric value if disclosed; leave null if `metric_kind == 'yoy_growth_only'` or undisclosed.",
    )
    cum_value: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Cumulative period (9M YTD or FY 12M) numeric value if disclosed in multi-period statements (e.g., Apple p. 7 Equity Statement 9M FY24 common stock repurchased $70,611M and 9M FY24 dividends declared per share $0.73); otherwise null.",
    )
    cum_prior_value: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year cumulative period (9M YTD or FY 12M) numeric value if disclosed (e.g., Apple p. 7 Equity Statement 9M FY23 common stock repurchased $56,368M and 9M FY23 dividends declared per share $0.70); otherwise null.",
    )
    yoy_pct_disclosed: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed quarterly YoY % change for this KPI (e.g., 11 for 11% on 'WW paid units -- Y/Y growth', 4 for 4% on 'WW shipping costs', 2 for 2% on 'Employees') if printed; otherwise null.",
    )
    unit: Literal[
        "usd_millions",
        "usd_billions",
        "usd_per_share",
        "shares_thousands",
        "percent",
        "count",
    ] = Field(
        description="Measurement unit of the KPI."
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
        description="Disclosed quarterly foreign-exchange impact on consolidated net sales normalized to $ millions, signed so unfavorable FX headwind is negative and favorable FX tailwind is positive (e.g., Amazon p. 1 '$0.9 billion unfavorable impact' in Q4 2024 -> -900); null if not quantified.",
    )
    disclosed_cum_net_sales_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Explicitly disclosed cumulative (FY or 9M) Total Net Sales YoY % growth (e.g., 11 for Amazon FY24; 1 for Apple 9M FY24 on p. 17) if printed.",
    )
    disclosed_cum_net_sales_ex_fx_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Explicitly disclosed cumulative (FY 12M or 9M YTD) constant-currency (ex-FX) Net Sales YoY % growth (e.g., 11 for 11% on Amazon FY 2024 p. 1 & p. 10) if printed; otherwise null.",
    )
    cum_fx_impact_millions: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed cumulative (FY 12M or 9M YTD) foreign-exchange impact on consolidated net sales normalized to $ millions, signed so unfavorable FX headwind is negative (e.g., Amazon p. 1 Full Year 2024 '$2.3 billion unfavorable impact' -> -2300); null if not quantified.",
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
        description=(
            "Disclosed operational or capital-return KPIs ONLY IF present in the source filing (DO NOT include TTM Operating Cash Flow or TTM Free Cash Flow variants here — those belong exclusively in Cash Flow). "
            "For Amazon p. 12: (1) Worldwide paid units YoY growth (`metric_kind='yoy_growth_only'`, `yoy_pct_disclosed=11`, `value=null`, `unit='percent'`), "
            "(2) Worldwide seller unit mix (`metric_kind='ratio_or_share_pct'`, `value=62`, `prior_value=61`, `unit='percent'`), "
            "(3) Worldwide shipping costs (`metric_kind='level'`, `value=28549`, `prior_value=27326`, `yoy_pct_disclosed=4`, `unit='usd_millions'`), "
            "(4) Employees full-time and part-time (`period_scope='POINT_IN_TIME'`, `metric_kind='level'`, `value=1556000`, `prior_value=1525000`, `yoy_pct_disclosed=2`, `unit='count'`). "
            "For Apple: do NOT fabricate unit volumes or employee headcount (absent in 10-Q); PREFER exact $M multi-period statement figures from p. 7 Condensed Consolidated Statements of Shareholders' Equity over rounded MD&A $B prose: "
            "(1) Common stock repurchased (`value=26221`, `prior_value=18140` for 3M; `cum_value=70611`, `cum_prior_value=56368` for 9M, positive magnitudes in `unit='usd_millions'`), "
            "(2) Dividends and dividend equivalents declared per share or RSU (`value=0.25`, `prior_value=0.24` for 3M; `cum_value=0.73`, `cum_prior_value=0.70` for 9M, `unit='usd_per_share'`), "
            "(3) Part II Item 2 p. 25 open-market shares purchased in Q3 (`value=138773`, `unit='shares_thousands'`) and remaining repurchase authorization (`period_scope='POINT_IN_TIME'`, `value=114074`, `unit='usd_millions'`)."
        ),
    )
    qualitative_highlights: list[CitedHighlight] = Field(
        default_factory=list,
        description=(
            "3 to 6 concise, atomic, strictly factual operational/product/customer items disclosed in the filing. "
            "STRICT ANTI-EDITORIAL / ANTI-PUFFERY RULE: NEVER include promotional superlatives or PR puffery ('fastest speeds ever', 'record-breaking', 'largest ever', 'most successful yet', 'biggest in over a decade', 'world's largest', 'most-watched debut ever', 'plethora'). "
            "Extract ONLY verifiable factual items: named customer agreements (e.g., Amazon p. 3 new AWS agreements with U.S. Army, Intuit, PayPal, Northrop Grumman, Medtronic, Reddit, etc.), new cloud regions (AWS Asia Pacific Thailand and AWS Mexico Central), concrete product releases (EC2 Trn2 Trainium2 general availability, Amazon Nova models, Amazon Haul; Apple Intelligence, iPad Pro/Air, iOS 18/macOS Sequoia), and quantified operational metrics with exact figures (e.g., Thursday Night Football Season 3 full-season average 13.2M viewers, +11% YoY vs. 2023, peak 24.7M viewers)."
        ),
    )
