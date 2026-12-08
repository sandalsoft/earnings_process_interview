"""Issuer-agnostic Cash Flow, Free Cash Flow variants, Liquidity, Restricted Assets, and Debt/Lease schema."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from schemas.common import CitedNumber, CitedText, ReductoBaseModel


class FCFVariant(ReductoBaseModel):
    """Explicitly disclosed Free Cash Flow measure and its verbatim footnote definition."""

    variant_name: str = Field(
        description="Exact label of the disclosed Free Cash Flow metric (e.g., 'Free cash flow (TTM)', 'Free cash flow less principal repayments of finance leases and financing obligations (TTM)', 'Free cash flow less equipment finance leases and principal repayments of all other finance leases and financing obligations (TTM)')."
    )
    period_scope: Literal["Q_3M", "YTD_9M", "FY_12M", "TTM_12M"] = Field(
        description="Time horizon of this disclosed FCF metric (e.g., 'TTM_12M')."
    )
    current_value: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Current period disclosed FCF value in $ millions (prefer exact p. 10 table millions over rounded p. 2 billions).",
    )
    prior_value: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year comparative TTM/period disclosed FCF value in $ millions.",
    )
    disclosed_yoy_pct: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed YoY % change if printed.",
    )
    verbatim_definition: CitedText = Field(
        default_factory=CitedText,
        description="Verbatim definition text from the filing footnote explaining how management defines this FCF variant (e.g., Amazon p. 10 footnotes 3, 4, 5).",
    )


class CashFlowLiquiditySchema(ReductoBaseModel):
    """Cash flows, CapEx, FCF definitions, Balance Sheet liquidity, restricted securities, and debt/leases."""

    has_quarterly_cash_flow_column: bool = Field(
        description="True ONLY IF the filing prints a 3-month quarterly cash flow column (e.g., Amazon p. 5 'Three Months Ended December 31'). False if the Cash Flow Statement only presents Nine Months / YTD figures (e.g., Apple Form 10-Q p. 8)."
    )
    cumulative_period_scope: Literal["FY_12M", "TTM_12M", "YTD_9M", "YTD_6M"] = Field(
        description="Period scope of the primary cumulative cash flow column ('FY_12M' for Amazon Twelve Months Ended Dec 31, 2024; 'YTD_9M' for Apple Nine Months Ended June 29, 2024)."
    )

    # Quarterly cash flows (MUST remain null for 9M-only Form 10-Q!)
    q_operating_cash_flow: CitedNumber = Field(
        default_factory=CitedNumber,
        description="3-month quarterly Operating Cash Flow in $ millions ONLY IF a 3-month cash flow column is printed (Amazon Q4 2024: $45,636M). CRITICAL RULE: If the filing only presents a Nine-Month Cash Flow Statement (as in Apple's Form 10-Q), leave this null — NEVER fabricate or divide by 3!",
    )
    q_prior_operating_cash_flow: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year 3-month quarterly Operating Cash Flow in $ millions if printed (Amazon Q4 2023: $42,465M); null if 9M-only.",
    )
    q_gross_capex_ppe_purchases: CitedNumber = Field(
        default_factory=CitedNumber,
        description="3-month quarterly Purchases/Payments for property and equipment in $ millions as a positive expenditure magnitude (Amazon Q4 2024: $27,834M; Apple Q3: null). Leave null if 9M-only!",
    )
    q_prior_gross_capex_ppe_purchases: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year 3-month quarterly Purchases of property and equipment in $ millions (Amazon Q4 2023: $14,588M; Apple: null).",
    )
    q_ppe_sales_and_incentives_proceeds: CitedNumber = Field(
        default_factory=CitedNumber,
        description="3-month quarterly Proceeds from property and equipment sales and incentives in $ millions if printed on Cash Flow Statement (Amazon Q4 2024: $1,782M; Apple: null).",
    )

    # Cumulative (FY 12M / TTM 12M / 9M YTD) cash flows
    cum_operating_cash_flow: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Cumulative (12M FY/TTM or 9M YTD) Operating Cash Flow in $ millions (Amazon 12M FY24: $115,877M; Apple 9M FY24: $91,443M).",
    )
    cum_prior_operating_cash_flow: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year cumulative (12M FY/TTM or 9M YTD) Operating Cash Flow in $ millions (Amazon 12M FY23: $84,946M; Apple 9M FY23: $88,945M).",
    )
    cum_gross_capex_ppe_purchases: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Cumulative (12M FY or 9M YTD) Purchases / Payments for acquisition of property, plant and equipment in $ millions as a positive number (Amazon 12M FY24: $82,999M; Apple 9M FY24: $6,539M).",
    )
    cum_prior_gross_capex_ppe_purchases: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Prior-year cumulative Purchases / Payments for acquisition of property, plant and equipment in $ millions as a positive number (Amazon 12M FY23: $52,729M; Apple 9M FY23: $8,796M).",
    )
    cum_ppe_sales_and_incentives_proceeds: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Cumulative Proceeds from property and equipment sales and incentives in $ millions if printed on Cash Flow Statement (Amazon 12M FY24: $5,341M; Apple: null).",
    )
    net_capex_disclosed_ttm: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed 'Purchases of property and equipment, net of proceeds from sales and incentives' in $ millions if printed in supplemental FCF reconciliation table (Amazon TTM Q4 24 p. 10: $77,658M; Apple: null).",
    )
    free_cash_flow_variants: list[FCFVariant] = Field(
        default_factory=list,
        description="Every explicitly labeled Free Cash Flow metric printed in the filing along with its verbatim footnote definition (3 TTM FCF variants on Amazon p. 2 & p. 10: $38,219M, $35,507M, $36,211M). Leave empty `[]` if the filing does not explicitly label Free Cash Flow (e.g., Apple Form 10-Q).",
    )

    # Cash Flow vs. Balance Sheet Cash & Marketable Securities Liquidity
    cfs_ending_cash_and_restricted_cash: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Ending 'Cash, cash equivalents, and restricted cash' at end of period on the Statement of Cash Flows in $ millions (Amazon p. 5: $82,312M; Apple p. 8: $26,635M).",
    )
    bs_cash_and_cash_equivalents: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Ending 'Cash and cash equivalents' on the Consolidated Balance Sheet in $ millions (Amazon p. 9: $78,779M; Apple p. 6: $25,565M).",
    )
    bs_current_marketable_securities: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Ending current 'Marketable securities' on the Consolidated Balance Sheet in $ millions (Amazon p. 9: $22,423M; Apple p. 6: $36,236M).",
    )
    bs_non_current_marketable_securities: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Ending non-current 'Marketable securities' on the Consolidated Balance Sheet in $ millions if present (Apple p. 6: $91,240M; Amazon: null).",
    )
    restricted_marketable_securities_amount: CitedNumber = Field(
        default_factory=CitedNumber,
        description="CRITICAL FOOTNOTE CHECK: Check Financial Instruments / Marketable Securities footnotes (e.g., Apple Note 4 Footnote 2 on p. 11 and Note 6 Income Taxes on p. 13) for any marketable securities restricted from general use or held in escrow (convert $ billions to $ millions if needed, e.g., '$14.1 billion' -> 14100). Leave null if none disclosed.",
    )
    restricted_securities_footnote: CitedText = Field(
        default_factory=CitedText,
        description="Verbatim explanation of any restricted marketable securities or escrow funds from the footnotes (e.g., Apple Note 4 fn 2 / Note 6 State Aid Decision escrow fund of $14.1 billion); null if none.",
    )

    # Balance Sheet totals for deterministic accounting identity checks
    bs_total_current_assets: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Total current assets on the Balance Sheet at period end in $ millions (Amazon p. 9: $190,867M; Apple p. 6: $125,435M).",
    )
    bs_total_non_current_assets: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Total non-current assets on the Balance Sheet at period end in $ millions if printed as a subtotal (Apple p. 6: $206,177M; Amazon: null).",
    )
    bs_total_assets: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Total assets on the Balance Sheet at period end in $ millions (Amazon p. 9: $624,894M; Apple p. 6: $331,612M).",
    )
    bs_total_current_liabilities: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Total current liabilities on the Balance Sheet at period end in $ millions (Amazon p. 9: $179,431M; Apple p. 6: $131,624M).",
    )
    bs_current_term_debt: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Current portion of term debt on the Balance Sheet at period end in $ millions if separately stated (Apple p. 6 'Term debt' under Current liabilities: $12,114M; Amazon: null).",
    )
    bs_commercial_paper: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Commercial paper balance on the Balance Sheet at period end in $ millions if separately stated (Apple p. 6: $2,994M; Amazon: null).",
    )
    bs_long_term_debt: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Non-current Long-term debt / Term debt carrying amount on the Balance Sheet at period end in $ millions (Amazon p. 9: $52,623M; Apple p. 6 non-current 'Term debt': $86,196M).",
    )
    bs_long_term_lease_liabilities: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Non-current Long-term lease liabilities on the Balance Sheet at period end in $ millions ONLY IF printed (Amazon p. 9: $78,277M; Apple: null — omit if not separately disclosed on Balance Sheet or notes).",
    )
    bs_other_long_term_liabilities: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Other non-current / Other long-term liabilities on the Balance Sheet at period end in $ millions (Amazon p. 9: $28,593M; Apple p. 6: $47,084M).",
    )
    bs_total_liabilities: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Printed 'Total liabilities' subtotal on the Balance Sheet at period end in $ millions if printed (Apple p. 6: $264,904M; null on Amazon p. 9 where non-current liability lines are listed without a 'Total liabilities' row).",
    )
    bs_total_stockholders_equity: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Total stockholders' / shareholders' equity on the Balance Sheet at period end in $ millions (Amazon p. 9: $285,970M; Apple p. 6: $66,708M).",
    )
    bs_total_liabilities_and_equity: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Total liabilities and stockholders'/shareholders' equity on the Balance Sheet at period end in $ millions (Amazon p. 9: $624,894M; Apple p. 6: $331,612M).",
    )
    footnote_total_term_debt_billions: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Total term debt carrying amount in $ billions if summarized in the Debt footnote (e.g., Apple Note 7 p. 13 'total carrying amount of $98.3 billion' -> 98.3); null if absent.",
    )

    # Financing repayments, capital returns, and off-balance-sheet commitments
    q_long_term_debt_repayments: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Quarterly repayments of long-term debt in $ millions as positive outflow magnitude if 3M CFS is printed (Amazon Q4 24 p. 5: $2,500M; Apple: null).",
    )
    cum_long_term_debt_repayments: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Cumulative (12M FY or 9M YTD) repayments of long-term / term debt in $ millions as positive outflow magnitude (Amazon FY24 p. 5: $13,061M; Apple 9M FY24 p. 8: $7,400M).",
    )
    q_finance_lease_principal_repayments: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Quarterly principal repayments of finance leases in $ millions as positive outflow magnitude if printed (Amazon Q4 24 p. 5: $333M; Apple: null).",
    )
    cum_finance_lease_principal_repayments: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Cumulative principal repayments of finance leases in $ millions as positive outflow magnitude if printed (Amazon FY24 p. 5: $2,029M; Apple: null).",
    )
    q_financing_obligations_principal_repayments: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Quarterly principal repayments of financing obligations in $ millions if printed (Amazon Q4 24 p. 5: $422M; Apple: null).",
    )
    cum_financing_obligations_principal_repayments: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Cumulative principal repayments of financing obligations in $ millions if printed (Amazon FY24 p. 5: $683M; Apple: null).",
    )
    cum_common_stock_repurchased_cfs: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Cumulative cash paid for repurchases of common stock on the Cash Flow Statement in $ millions as positive outflow magnitude if any (Apple 9M FY24 p. 8: $69,866M; Amazon: null/0).",
    )
    cum_dividends_paid_cfs: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Cumulative payments for dividends and dividend equivalents on the Cash Flow Statement in $ millions as positive outflow magnitude if any (Apple 9M FY24 p. 8: $11,372M; Amazon: null/0).",
    )
    off_balance_sheet_purchase_obligations_billions: CitedNumber = Field(
        default_factory=CitedNumber,
        description="Disclosed off-balance-sheet manufacturing or contractual purchase obligations in $ billions from MD&A Liquidity section if stated (e.g., Apple p. 20 '$38.4 billion' manufacturing purchase obligations -> 38.4); otherwise null.",
    )
