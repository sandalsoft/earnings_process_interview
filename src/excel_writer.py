"""Institutional Wall Street Excel workbook writer (`openpyxl`).

Produces single-issuer workbooks (`AMZN_Q4_2024.xlsx`, `AAPL_FQ3_2024.xlsx`) and the
multi-issuer portfolio workbook (`LP_Portfolio_Comp_Master.xlsx`) with:
- Exact 5 required sheets: `Financials`, `Segments`, `Cash Flow`, `Guidance`, `Notes`
- Blue font (`#0000FF`) + cell provenance comments + PDF page hyperlinks for Reducto literals
- Black font (`#000000`) + live Excel formulas (`=...`) for all derived margins, YoY %, mixes, and bridges
- Native `openpyxl.chart.BarChart` charts (never blending distinct issuers into one series)
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from schemas import CitedNumber, CitedText, DocumentExtractionBundle
from src.validate import BundleValidationReport

REQUIRED_SHEETS = ("Financials", "Segments", "Cash Flow", "Guidance", "Notes")

FONT_FAMILY = "Calibri"
FONT_TITLE = Font(name=FONT_FAMILY, size=13, bold=True, color="0F172A")
FONT_SUBTITLE = Font(name=FONT_FAMILY, size=9, italic=True, color="475569")
FONT_HEADER = Font(name=FONT_FAMILY, size=10, bold=True, color="FFFFFF")
FONT_SECTION = Font(name=FONT_FAMILY, size=10, bold=True, color="0F172A")
FONT_LABEL = Font(name=FONT_FAMILY, size=10, bold=False, color="111827")
FONT_LABEL_BOLD = Font(name=FONT_FAMILY, size=10, bold=True, color="111827")
FONT_INPUT_BLUE = Font(name=FONT_FAMILY, size=10, bold=False, color="0000FF")
FONT_INPUT_BLUE_BOLD = Font(name=FONT_FAMILY, size=10, bold=True, color="0000FF")
FONT_FORMULA_BLACK = Font(name=FONT_FAMILY, size=10, bold=False, color="000000")
FONT_FORMULA_BLACK_BOLD = Font(name=FONT_FAMILY, size=10, bold=True, color="000000")
FONT_MUTED = Font(name=FONT_FAMILY, size=9, italic=True, color="64748B")
FONT_LINK = Font(name=FONT_FAMILY, size=9, underline="single", color="1D4ED8")

FILL_HEADER = PatternFill(fill_type="solid", fgColor="1E293B")
FILL_SECTION = PatternFill(fill_type="solid", fgColor="E2E8F0")
FILL_SUBTOTAL = PatternFill(fill_type="solid", fgColor="F8FAFC")
FILL_PASS = PatternFill(fill_type="solid", fgColor="DCFCE7")
FILL_VARIANCE = PatternFill(fill_type="solid", fgColor="FEF3C7")
FILL_DERIVED = PatternFill(fill_type="solid", fgColor="DBEAFE")
FILL_FAIL = PatternFill(fill_type="solid", fgColor="FEE2E2")

THIN_GRAY = Side(border_style="thin", color="E5E7EB")
TOP_SLATE = Side(border_style="thin", color="64748B")
BOTTOM_DOUBLE = Side(border_style="double", color="1E293B")

BORDER_GRID = Border(left=THIN_GRAY, right=THIN_GRAY, top=THIN_GRAY, bottom=THIN_GRAY)
BORDER_SUBTOTAL = Border(top=TOP_SLATE, bottom=BOTTOM_DOUBLE, left=THIN_GRAY, right=THIN_GRAY)

FMT_CURRENCY = '#,##0;(#,##0);"-"'
FMT_PERCENT = "0.0%"
FMT_EPS = '$#,##0.00;($#,##0.00);"-"'
FMT_SHARES = '#,##0;(#,##0);"-"'


def _to_excel_number(val: Decimal | None, *, scale_percent: bool = False) -> float | int | None:
    if val is None:
        return None
    if scale_percent:
        return float(val / Decimal("100"))
    if val == val.to_integral_value():
        return int(val)
    return float(val)


def _attach_citation_comment(cell: Any, source_pdf: str, cited: CitedNumber | CitedText | None) -> None:
    if cited is None or cited.value is None or cited.page is None:
        return
    conf = (
        f"{cited.numerical_confidence:.3f}"
        if cited.numerical_confidence is not None
        else str(cited.confidence or "n/a")
    )
    snippet = (cited.raw_text or str(cited.value)).replace("\n", " ")[:180]
    comment_text = f"Source: {source_pdf} p.{cited.page}\nSnippet: {snippet}\nConfidence: {conf}"
    comment = Comment(comment_text, "Reducto V3")
    comment.width = 320
    comment.height = 75
    cell.comment = comment


def _write_cited_number(
    ws: Worksheet,
    row: int,
    col: int,
    cited: CitedNumber | None,
    *,
    source_pdf: str,
    number_format: str = FMT_CURRENCY,
    scale_percent: bool = False,
    bold: bool = False,
) -> Any:
    cell = ws.cell(row=row, column=col)
    cell.border = BORDER_SUBTOTAL if bold else BORDER_GRID
    if bold:
        cell.fill = FILL_SUBTOTAL
    if cited is None or cited.value is None:
        cell.value = None
        cell.font = FONT_MUTED
        return cell

    cell.value = _to_excel_number(cited.value, scale_percent=scale_percent)
    cell.number_format = number_format
    cell.font = FONT_INPUT_BLUE_BOLD if bold else FONT_INPUT_BLUE
    cell.alignment = Alignment(horizontal="right", vertical="center")
    _attach_citation_comment(cell, source_pdf, cited)
    return cell


def _write_formula(
    ws: Worksheet,
    row: int,
    col: int,
    formula: str,
    *,
    number_format: str = FMT_CURRENCY,
    bold: bool = False,
) -> Any:
    cell = ws.cell(row=row, column=col, value=formula)
    cell.number_format = number_format
    cell.font = FONT_FORMULA_BLACK_BOLD if bold else FONT_FORMULA_BLACK
    cell.alignment = Alignment(horizontal="right", vertical="center")
    cell.border = BORDER_SUBTOTAL if bold else BORDER_GRID
    if bold:
        cell.fill = FILL_SUBTOTAL
    return cell


def _write_citation_link(
    ws: Worksheet,
    row: int,
    col: int,
    ticker: str,
    *cited_candidates: CitedNumber | CitedText | None,
) -> Any:
    cell = ws.cell(row=row, column=col)
    cell.border = BORDER_GRID
    chosen = next((c for c in cited_candidates if c is not None and c.page is not None), None)
    if chosen is None or chosen.page is None:
        cell.value = "Derived / Formula"
        cell.font = FONT_MUTED
        return cell
    pdf_file = f"{ticker.upper()}_Audited.pdf"
    cell.value = f"{pdf_file} (p. {chosen.page})"
    cell.hyperlink = f"./{pdf_file}#page={chosen.page}"
    cell.font = FONT_LINK
    cell.alignment = Alignment(horizontal="left", vertical="center")
    return cell


def _yoy_pct_formula(cur_cell: str, prior_cell: str) -> str:
    """Excel YoY % formula with explicit sign-flip guard (`Loss-to-Profit` / `Profit-to-Loss`)."""
    return (
        f'=IF(OR(ISBLANK({cur_cell}),ISBLANK({prior_cell}),{prior_cell}=0),"",'
        f'IF(AND({prior_cell}<0,{cur_cell}>0),"Loss-to-Profit",'
        f'IF(AND({prior_cell}>0,{cur_cell}<0),"Profit-to-Loss",'
        f"({cur_cell}-{prior_cell})/ABS({prior_cell}))))"
    )


def _yoy_diff_formula(cur_cell: str, prior_cell: str) -> str:
    return f'=IF(OR(ISBLANK({cur_cell}),ISBLANK({prior_cell})),"",{cur_cell}-{prior_cell})'


def _style_sheet_chrome(ws: Worksheet, title: str, subtitle: str, headers: list[str], header_row: int = 4) -> None:
    ws.views.sheetView[0].showGridLines = False
    ws.cell(row=1, column=1, value=title).font = FONT_TITLE
    ws.cell(row=2, column=1, value=subtitle).font = FONT_SUBTITLE

    for idx, text in enumerate(headers, start=1):
        c = ws.cell(row=header_row, column=idx, value=text)
        c.font = FONT_HEADER
        c.fill = FILL_HEADER
        c.alignment = Alignment(
            horizontal="left" if idx <= 3 or idx == len(headers) else "right",
            vertical="center",
            wrap_text=True,
        )
    ws.row_dimensions[header_row].height = 24
    ws.freeze_panes = f"A{header_row + 1}"


def _write_section_banner(ws: Worksheet, row: int, text: str, num_cols: int) -> None:
    for col in range(1, num_cols + 1):
        c = ws.cell(row=row, column=col)
        c.fill = FILL_SECTION
        c.border = BORDER_GRID
    first = ws.cell(row=row, column=1, value=text)
    first.font = FONT_SECTION
    ws.row_dimensions[row].height = 20


def _auto_fit_columns(ws: Worksheet, min_width: int = 12, max_width: int = 44) -> None:
    for col_cells in ws.columns:
        col_idx = col_cells[0].column
        col_letter = get_column_letter(col_idx)
        best = min_width
        for c in col_cells:
            if c.row in (1, 2):
                continue
            val = c.value
            if val is None:
                continue
            s = str(val)
            if s.startswith("="):
                best = max(best, 14)
            else:
                best = max(best, min(max_width, len(s) + 4))
        ws.column_dimensions[col_letter].width = best


def _write_meta_prefix(
    ws: Worksheet,
    row: int,
    bundle: DocumentExtractionBundle,
    metric: str,
    unit: str,
    *,
    bold: bool = False,
) -> None:
    vals = (
        bundle.classification.company_name,
        bundle.classification.ticker,
        metric,
        unit,
    )
    for col_idx, v in enumerate(vals, start=1):
        c = ws.cell(row=row, column=col_idx, value=v)
        c.font = FONT_LABEL_BOLD if (bold and col_idx == 3) else FONT_LABEL
        c.border = BORDER_SUBTOTAL if bold else BORDER_GRID
        if bold:
            c.fill = FILL_SUBTOTAL
        c.alignment = Alignment(horizontal="left", vertical="center")


def _populate_financials_sheet(
    ws: Worksheet,
    bundles: list[DocumentExtractionBundle],
    *,
    is_master: bool,
) -> None:
    headers = [
        "Company",
        "Ticker",
        "Line Item",
        "Unit",
        "Current Quarter",
        "Prior-Year Quarter",
        "YoY Change ($)",
        "YoY Change (%)",
        "Cumulative (FY / 9M)",
        "Prior Cumulative",
        "Cum YoY (%)",
        "Period Scope",
        "Source Citation",
    ]
    title = (
        "LP Portfolio Comparable — Consolidated Statements of Operations & Key Metrics"
        if is_master
        else f"{bundles[0].classification.company_name} ({bundles[0].classification.ticker}) — Consolidated Financials & Key Metrics"
    )
    subtitle = "Blue = Reducto V3 extracted source literal (hover cell for snippet & confidence) | Black = Live Excel formula | Units in $ millions except per-share & share counts"
    _style_sheet_chrome(ws, title, subtitle, headers, header_row=4)

    row = 5
    chart_anchors: list[tuple[str, int, int, int]] = []  # (ticker, header_label_row, rev_row, opinc_row)

    for bundle in bundles:
        cls = bundle.classification
        fin = bundle.financials
        cq = fin.current_quarter
        pq = fin.prior_year_quarter
        cum = fin.cumulative_period
        pcum = fin.prior_year_cumulative
        src = bundle.provenance.source_pdf
        tkr = cls.ticker
        scope_text = f"{cls.primary_quarter_label} | {cls.secondary_cumulative_label or 'N/A'}"

        _write_section_banner(
            ws,
            row,
            f"{cls.company_name} ({tkr}) — Statement of Operations ({cls.primary_quarter_label} vs. {cls.prior_year_quarter_label}; {cls.secondary_cumulative_label or ''})",
            len(headers),
        )
        # Put explicit period labels on the banner row columns E/F/I/J so charts and analysts see exact period names
        ws.cell(row=row, column=5, value=cls.primary_quarter_label).font = FONT_SECTION
        ws.cell(row=row, column=6, value=cls.prior_year_quarter_label).font = FONT_SECTION
        if cls.secondary_cumulative_label:
            ws.cell(row=row, column=9, value=cls.secondary_cumulative_label).font = FONT_SECTION
        if cls.prior_year_cumulative_label:
            ws.cell(row=row, column=10, value=cls.prior_year_cumulative_label).font = FONT_SECTION
        banner_row = row
        row += 1

        def add_pnl_cited_row(
            label: str,
            q_val: CitedNumber | None,
            pq_val: CitedNumber | None,
            c_val: CitedNumber | None,
            pc_val: CitedNumber | None,
            *,
            unit: str = "$M",
            fmt: str = FMT_CURRENCY,
            bold: bool = False,
            include_diff: bool = True,
            _bundle: DocumentExtractionBundle = bundle,
            _src: str = src,
            _scope_text: str = scope_text,
            _tkr: str = tkr,
        ) -> int:
            nonlocal row
            r = row
            _write_meta_prefix(ws, r, _bundle, label, unit, bold=bold)
            _write_cited_number(ws, r, 5, q_val, source_pdf=_src, number_format=fmt, bold=bold)
            _write_cited_number(ws, r, 6, pq_val, source_pdf=_src, number_format=fmt, bold=bold)
            if include_diff:
                _write_formula(ws, r, 7, _yoy_diff_formula(f"E{r}", f"F{r}"), number_format=fmt, bold=bold)
            else:
                ws.cell(row=r, column=7).border = BORDER_GRID
            _write_formula(ws, r, 8, _yoy_pct_formula(f"E{r}", f"F{r}"), number_format=FMT_PERCENT, bold=bold)
            _write_cited_number(ws, r, 9, c_val, source_pdf=_src, number_format=fmt, bold=bold)
            _write_cited_number(ws, r, 10, pc_val, source_pdf=_src, number_format=fmt, bold=bold)
            _write_formula(ws, r, 11, _yoy_pct_formula(f"I{r}", f"J{r}"), number_format=FMT_PERCENT, bold=bold)
            sc = ws.cell(row=r, column=12, value=_scope_text)
            sc.font = FONT_MUTED
            sc.border = BORDER_SUBTOTAL if bold else BORDER_GRID
            _write_citation_link(ws, r, 13, _tkr, q_val, c_val, pq_val)
            row += 1
            return r

        if cq.product_net_sales.value is not None or pq.product_net_sales.value is not None:
            add_pnl_cited_row(
                "Net Product Sales",
                cq.product_net_sales,
                pq.product_net_sales,
                cum.product_net_sales if cum else None,
                pcum.product_net_sales if pcum else None,
            )
        if cq.service_net_sales.value is not None or pq.service_net_sales.value is not None:
            add_pnl_cited_row(
                "Net Service Sales",
                cq.service_net_sales,
                pq.service_net_sales,
                cum.service_net_sales if cum else None,
                pcum.service_net_sales if pcum else None,
            )

        rev_row = add_pnl_cited_row(
            "Total Net Sales",
            cq.total_net_sales,
            pq.total_net_sales,
            cum.total_net_sales if cum else None,
            pcum.total_net_sales if pcum else None,
            bold=True,
        )

        if fin.disclosed_q_net_sales_ex_fx_yoy_pct.value is not None:
            r = row
            _write_meta_prefix(ws, r, bundle, "Disclosed Net Sales YoY Growth (Constant Currency / Ex-FX)", "%")
            _write_cited_number(
                ws, r, 8, fin.disclosed_q_net_sales_ex_fx_yoy_pct,
                source_pdf=src, number_format=FMT_PERCENT, scale_percent=True,
            )
            for empty_c in (5, 6, 7, 9, 10, 11):
                ws.cell(row=r, column=empty_c).border = BORDER_GRID
            ws.cell(row=r, column=12, value=cls.primary_quarter_label).font = FONT_MUTED
            ws.cell(row=r, column=12).border = BORDER_GRID
            _write_citation_link(ws, r, 13, tkr, fin.disclosed_q_net_sales_ex_fx_yoy_pct)
            row += 1

        cos_row = add_pnl_cited_row(
            "Cost of Sales",
            cq.cost_of_sales_total,
            pq.cost_of_sales_total,
            cum.cost_of_sales_total if cum else None,
            pcum.cost_of_sales_total if pcum else None,
        )

        if cq.gross_margin_dollars.value is not None:
            gm_row = add_pnl_cited_row(
                "Gross Margin",
                cq.gross_margin_dollars,
                pq.gross_margin_dollars,
                cum.gross_margin_dollars if cum else None,
                pcum.gross_margin_dollars if pcum else None,
                bold=True,
            )
        else:
            # Derived Gross Profit formula row when unlabeled on face of P&L
            gm_row = row
            _write_meta_prefix(ws, gm_row, bundle, "Implied Gross Profit (Derived: Net Sales - Cost of Sales)", "$M", bold=True)
            _write_formula(ws, gm_row, 5, f"=E{rev_row}-E{cos_row}", bold=True)
            _write_formula(ws, gm_row, 6, f"=F{rev_row}-F{cos_row}", bold=True)
            _write_formula(ws, gm_row, 7, _yoy_diff_formula(f"E{gm_row}", f"F{gm_row}"), bold=True)
            _write_formula(ws, gm_row, 8, _yoy_pct_formula(f"E{gm_row}", f"F{gm_row}"), number_format=FMT_PERCENT, bold=True)
            _write_formula(ws, gm_row, 9, f'=IF(ISBLANK(I{rev_row}),"",I{rev_row}-I{cos_row})', bold=True)
            _write_formula(ws, gm_row, 10, f'=IF(ISBLANK(J{rev_row}),"",J{rev_row}-J{cos_row})', bold=True)
            _write_formula(ws, gm_row, 11, _yoy_pct_formula(f"I{gm_row}", f"J{gm_row}"), number_format=FMT_PERCENT, bold=True)
            ws.cell(row=gm_row, column=12, value=f"{scope_text} (Derived)").font = FONT_MUTED
            ws.cell(row=gm_row, column=12).border = BORDER_SUBTOTAL
            _write_citation_link(ws, gm_row, 13, tkr)
            row += 1

        # Gross Margin % (live Excel formula)
        gm_pct_row = row
        _write_meta_prefix(ws, gm_pct_row, bundle, "Gross Margin (% of Net Sales)", "%")
        _write_formula(ws, gm_pct_row, 5, f'=IFERROR(E{gm_row}/E{rev_row},"")', number_format=FMT_PERCENT)
        _write_formula(ws, gm_pct_row, 6, f'=IFERROR(F{gm_row}/F{rev_row},"")', number_format=FMT_PERCENT)
        _write_formula(ws, gm_pct_row, 7, f'=IF(OR(ISBLANK(E{gm_pct_row}),ISBLANK(F{gm_pct_row})),"",E{gm_pct_row}-F{gm_pct_row})', number_format="0.0%")
        ws.cell(row=gm_pct_row, column=8).border = BORDER_GRID
        _write_formula(ws, gm_pct_row, 9, f'=IFERROR(I{gm_row}/I{rev_row},"")', number_format=FMT_PERCENT)
        _write_formula(ws, gm_pct_row, 10, f'=IFERROR(J{gm_row}/J{rev_row},"")', number_format=FMT_PERCENT)
        ws.cell(row=gm_pct_row, column=11).border = BORDER_GRID
        ws.cell(row=gm_pct_row, column=12, value="Derived (=Gross Margin / Net Sales)").font = FONT_MUTED
        ws.cell(row=gm_pct_row, column=12).border = BORDER_GRID
        _write_citation_link(ws, gm_pct_row, 13, tkr)
        row += 1

        # Individual Operating Expense Breakdown rows
        pq_map = {x.line_label.lower(): x.amount for x in pq.opex_breakdown}
        cum_map = {x.line_label.lower(): x.amount for x in (cum.opex_breakdown if cum else [])}
        pcum_map = {x.line_label.lower(): x.amount for x in (pcum.opex_breakdown if pcum else [])}
        for item in cq.opex_breakdown:
            key = item.line_label.lower()
            add_pnl_cited_row(
                f"OpEx: {item.line_label}",
                item.amount,
                pq_map.get(key),
                cum_map.get(key),
                pcum_map.get(key),
            )

        add_pnl_cited_row(
            "Total Operating Expenses (As Reported)",
            cq.total_operating_expenses,
            pq.total_operating_expenses,
            cum.total_operating_expenses if cum else None,
            pcum.total_operating_expenses if pcum else None,
            bold=True,
        )

        opinc_row = add_pnl_cited_row(
            "Operating Income",
            cq.operating_income,
            pq.operating_income,
            cum.operating_income if cum else None,
            pcum.operating_income if pcum else None,
            bold=True,
        )

        # Operating Margin % (live Excel formula)
        opm_row = row
        _write_meta_prefix(ws, opm_row, bundle, "Operating Margin (% of Net Sales)", "%")
        _write_formula(ws, opm_row, 5, f'=IFERROR(E{opinc_row}/E{rev_row},"")', number_format=FMT_PERCENT)
        _write_formula(ws, opm_row, 6, f'=IFERROR(F{opinc_row}/F{rev_row},"")', number_format=FMT_PERCENT)
        _write_formula(ws, opm_row, 7, f'=IF(OR(ISBLANK(E{opm_row}),ISBLANK(F{opm_row})),"",E{opm_row}-F{opm_row})', number_format="0.0%")
        ws.cell(row=opm_row, column=8).border = BORDER_GRID
        _write_formula(ws, opm_row, 9, f'=IFERROR(I{opinc_row}/I{rev_row},"")', number_format=FMT_PERCENT)
        _write_formula(ws, opm_row, 10, f'=IFERROR(J{opinc_row}/J{rev_row},"")', number_format=FMT_PERCENT)
        ws.cell(row=opm_row, column=11).border = BORDER_GRID
        ws.cell(row=opm_row, column=12, value="Derived (=Operating Income / Net Sales)").font = FONT_MUTED
        ws.cell(row=opm_row, column=12).border = BORDER_GRID
        _write_citation_link(ws, opm_row, 13, tkr)
        row += 1

        add_pnl_cited_row(
            "Non-Operating Income / (Expense), Net",
            cq.total_non_operating_income_expense,
            pq.total_non_operating_income_expense,
            cum.total_non_operating_income_expense if cum else None,
            pcum.total_non_operating_income_expense if pcum else None,
        )
        pretax_row = add_pnl_cited_row(
            "Income Before Income Taxes",
            cq.pretax_income,
            pq.pretax_income,
            cum.pretax_income if cum else None,
            pcum.pretax_income if pcum else None,
            bold=True,
        )
        tax_row = add_pnl_cited_row(
            "Provision for Income Taxes",
            cq.income_tax_provision,
            pq.income_tax_provision,
            cum.income_tax_provision if cum else None,
            pcum.income_tax_provision if pcum else None,
        )

        # Effective Tax Rate % (live Excel formula)
        etr_row = row
        _write_meta_prefix(ws, etr_row, bundle, "Effective Tax Rate (%)", "%")
        _write_formula(ws, etr_row, 5, f'=IFERROR(ABS(E{tax_row})/E{pretax_row},"")', number_format=FMT_PERCENT)
        _write_formula(ws, etr_row, 6, f'=IFERROR(ABS(F{tax_row})/F{pretax_row},"")', number_format=FMT_PERCENT)
        ws.cell(row=etr_row, column=7).border = BORDER_GRID
        ws.cell(row=etr_row, column=8).border = BORDER_GRID
        _write_formula(ws, etr_row, 9, f'=IFERROR(ABS(I{tax_row})/I{pretax_row},"")', number_format=FMT_PERCENT)
        _write_formula(ws, etr_row, 10, f'=IFERROR(ABS(J{tax_row})/J{pretax_row},"")', number_format=FMT_PERCENT)
        ws.cell(row=etr_row, column=11).border = BORDER_GRID
        ws.cell(row=etr_row, column=12, value="Derived (=|Tax Provision| / Pre-Tax Income)").font = FONT_MUTED
        ws.cell(row=etr_row, column=12).border = BORDER_GRID
        _write_citation_link(ws, etr_row, 13, tkr)
        row += 1

        add_pnl_cited_row(
            "Net Income",
            cq.net_income,
            pq.net_income,
            cum.net_income if cum else None,
            pcum.net_income if pcum else None,
            bold=True,
        )
        add_pnl_cited_row(
            "Basic EPS",
            cq.eps_basic,
            pq.eps_basic,
            cum.eps_basic if cum else None,
            pcum.eps_basic if pcum else None,
            unit="$/sh",
            fmt=FMT_EPS,
        )
        add_pnl_cited_row(
            "Diluted EPS",
            cq.eps_diluted,
            pq.eps_diluted,
            cum.eps_diluted if cum else None,
            pcum.eps_diluted if pcum else None,
            unit="$/sh",
            fmt=FMT_EPS,
            bold=True,
        )
        add_pnl_cited_row(
            f"Weighted-Average Basic Shares ({fin.shares_unit})",
            cq.weighted_avg_shares_basic,
            pq.weighted_avg_shares_basic,
            cum.weighted_avg_shares_basic if cum else None,
            pcum.weighted_avg_shares_basic if pcum else None,
            unit=fin.shares_unit,
            fmt=FMT_SHARES,
        )
        add_pnl_cited_row(
            f"Weighted-Average Diluted Shares ({fin.shares_unit})",
            cq.weighted_avg_shares_diluted,
            pq.weighted_avg_shares_diluted,
            cum.weighted_avg_shares_diluted if cum else None,
            pcum.weighted_avg_shares_diluted if pcum else None,
            unit=fin.shares_unit,
            fmt=FMT_SHARES,
        )

        # Bottom block: Key Business Metrics (per Brief & Plan rule 3)
        row += 1
        _write_section_banner(
            ws,
            row,
            f"{cls.company_name} ({tkr}) — Key Business Metrics & Factual Highlights",
            len(headers),
        )
        row += 1

        sbc_row = add_pnl_cited_row(
            "Stock-Based Compensation Expense (Expensed)",
            cq.stock_based_compensation_expense,
            pq.stock_based_compensation_expense,
            cum.stock_based_compensation_expense if cum else None,
            pcum.stock_based_compensation_expense if pcum else None,
        )
        # SBC % of Net Sales (live Excel formula)
        sbc_pct_row = row
        _write_meta_prefix(ws, sbc_pct_row, bundle, "Stock-Based Compensation (% of Net Sales)", "%")
        _write_formula(ws, sbc_pct_row, 5, f'=IFERROR(E{sbc_row}/E{rev_row},"")', number_format=FMT_PERCENT)
        _write_formula(ws, sbc_pct_row, 6, f'=IFERROR(F{sbc_row}/F{rev_row},"")', number_format=FMT_PERCENT)
        ws.cell(row=sbc_pct_row, column=7).border = BORDER_GRID
        ws.cell(row=sbc_pct_row, column=8).border = BORDER_GRID
        _write_formula(ws, sbc_pct_row, 9, f'=IFERROR(I{sbc_row}/I{rev_row},"")', number_format=FMT_PERCENT)
        _write_formula(ws, sbc_pct_row, 10, f'=IFERROR(J{sbc_row}/J{rev_row},"")', number_format=FMT_PERCENT)
        ws.cell(row=sbc_pct_row, column=11).border = BORDER_GRID
        ws.cell(row=sbc_pct_row, column=12, value="Derived (=SBC / Net Sales)").font = FONT_MUTED
        ws.cell(row=sbc_pct_row, column=12).border = BORDER_GRID
        _write_citation_link(ws, sbc_pct_row, 13, tkr)
        row += 1

        unit_fmt_map = {
            "usd_millions": ("$M", FMT_CURRENCY, False),
            "usd_billions": ("$B", '$#,##0.0;($#,##0.0);"-"', False),
            "usd_per_share": ("$/sh", FMT_EPS, False),
            "shares_thousands": ("thousands", FMT_SHARES, False),
            "percent": ("%", FMT_PERCENT, True),
            "count": ("count", FMT_SHARES, False),
        }
        for kpi in fin.operational_kpis:
            u_label, u_fmt, is_pct = unit_fmt_map.get(kpi.unit, (kpi.unit, FMT_CURRENCY, False))
            r = row
            _write_meta_prefix(ws, r, bundle, f"KPI: {kpi.metric_name}", u_label)
            _write_cited_number(ws, r, 5, kpi.value, source_pdf=src, number_format=u_fmt, scale_percent=is_pct)
            _write_cited_number(ws, r, 6, kpi.prior_value, source_pdf=src, number_format=u_fmt, scale_percent=is_pct)
            ws.cell(row=r, column=7).border = BORDER_GRID
            if kpi.yoy_pct_disclosed.value is not None:
                _write_cited_number(
                    ws, r, 8, kpi.yoy_pct_disclosed, source_pdf=src, number_format=FMT_PERCENT, scale_percent=True
                )
            else:
                _write_formula(ws, r, 8, _yoy_pct_formula(f"E{r}", f"F{r}"), number_format=FMT_PERCENT)
            for empty_c in (9, 10, 11):
                ws.cell(row=r, column=empty_c).border = BORDER_GRID
            ws.cell(row=r, column=12, value=kpi.period_label).font = FONT_MUTED
            ws.cell(row=r, column=12).border = BORDER_GRID
            _write_citation_link(ws, r, 13, tkr, kpi.value, kpi.yoy_pct_disclosed)
            row += 1

        for hl in fin.qualitative_highlights:
            r = row
            _write_meta_prefix(ws, r, bundle, f"Highlight ({hl.category})", "Fact")
            txt_cell = ws.cell(row=r, column=5, value=hl.summary.value)
            txt_cell.font = FONT_INPUT_BLUE
            txt_cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            _attach_citation_comment(txt_cell, src, hl.summary)
            ws.merge_cells(start_row=r, start_column=5, end_row=r, end_column=11)
            for mc in range(5, 12):
                ws.cell(row=r, column=mc).border = BORDER_GRID
            ws.cell(row=r, column=12, value=cls.primary_quarter_label).font = FONT_MUTED
            ws.cell(row=r, column=12).border = BORDER_GRID
            _write_citation_link(ws, r, 13, tkr, hl.summary)
            ws.row_dimensions[r].height = 24
            row += 1

        chart_anchors.append((tkr, banner_row, rev_row, opinc_row))
        row += 2

    if is_master:
        ws.auto_filter.ref = f"A4:M{max(5, row - 1)}"

    # Native BarChart(s): one per issuer so AMZN and AAPL are never cross-plotted
    chart_start_row = row + 1
    for idx, (tkr, _b_row, rev_r, opinc_r) in enumerate(chart_anchors):
        # Small dedicated 2-row chart data helper block on columns C..F using live cell references
        blk_top = chart_start_row + idx * 17
        b_obj = bundles[idx]
        ws.cell(row=blk_top, column=3, value=f"{tkr} Chart Series").font = FONT_MUTED
        ws.cell(row=blk_top, column=4, value=b_obj.classification.primary_quarter_label).font = FONT_SECTION
        ws.cell(row=blk_top, column=5, value=b_obj.classification.prior_year_quarter_label).font = FONT_SECTION
        ws.cell(row=blk_top + 1, column=3, value="Total Net Sales ($M)").font = FONT_LABEL
        _write_formula(ws, blk_top + 1, 4, f"=E{rev_r}")
        _write_formula(ws, blk_top + 1, 5, f"=F{rev_r}")
        ws.cell(row=blk_top + 2, column=3, value="Operating Income ($M)").font = FONT_LABEL
        _write_formula(ws, blk_top + 2, 4, f"=E{opinc_r}")
        _write_formula(ws, blk_top + 2, 5, f"=F{opinc_r}")

        chart = BarChart()
        chart.type = "col"
        chart.grouping = "clustered"
        chart.title = f"{tkr} — Quarterly Net Sales & Operating Income YoY ($M)"
        chart.y_axis.title = "$ Millions"
        chart.style = 10
        chart.width = 16
        chart.height = 8

        data_ref = Reference(ws, min_col=4, max_col=5, min_row=blk_top, max_row=blk_top + 2)
        cats_ref = Reference(ws, min_col=3, min_row=blk_top + 1, max_row=blk_top + 2)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats_ref)
        ws.add_chart(chart, f"G{blk_top}")

    _auto_fit_columns(ws)


def _populate_segments_sheet(
    ws: Worksheet,
    bundles: list[DocumentExtractionBundle],
    *,
    is_master: bool,
) -> None:
    headers = [
        "Company",
        "Ticker",
        "Segment / Category",
        "Unit",
        "Current Q Net Sales",
        "Prior Q Net Sales",
        "Sales YoY (%)",
        "Sales Mix (%)",
        "Current Q Op. Income",
        "Prior Q Op. Income",
        "Op. Income YoY (%)",
        "Op. Margin (%)",
        "Source Citation",
    ]
    title = (
        "LP Portfolio Comparable — Reportable Segments, Corporate Bridge & Product Categories"
        if is_master
        else f"{bundles[0].classification.company_name} ({bundles[0].classification.ticker}) — Segments & Disaggregated Revenue"
    )
    subtitle = "Dynamic reportable segment array + unallocated corporate reconciliation bridge + secondary product/service revenue cut ($ millions)"
    _style_sheet_chrome(ws, title, subtitle, headers, header_row=4)

    row = 5
    chart_blocks: list[tuple[str, int, int]] = []  # (ticker, first_seg_row, last_seg_row)

    for bundle in bundles:
        cls = bundle.classification
        seg = bundle.segments
        src = bundle.provenance.source_pdf
        tkr = cls.ticker

        _write_section_banner(
            ws,
            row,
            f"{cls.company_name} ({tkr}) — Reportable Segments ({cls.primary_quarter_label} vs. {cls.prior_year_quarter_label})",
            len(headers),
        )
        row += 1

        first_seg_row = row
        seg_count = len(seg.reportable_segments)
        subtotal_row = first_seg_row + seg_count

        for s in seg.reportable_segments:
            r = row
            _write_meta_prefix(ws, r, bundle, s.segment_name, "$M")
            _write_cited_number(ws, r, 5, s.q_net_sales, source_pdf=src)
            _write_cited_number(ws, r, 6, s.q_prior_net_sales, source_pdf=src)
            _write_formula(ws, r, 7, _yoy_pct_formula(f"E{r}", f"F{r}"), number_format=FMT_PERCENT)
            _write_formula(ws, r, 8, f'=IFERROR(E{r}/$E${subtotal_row},"")', number_format=FMT_PERCENT)
            _write_cited_number(ws, r, 9, s.q_operating_income, source_pdf=src)
            _write_cited_number(ws, r, 10, s.q_prior_operating_income, source_pdf=src)
            _write_formula(ws, r, 11, _yoy_pct_formula(f"I{r}", f"J{r}"), number_format=FMT_PERCENT)
            _write_formula(ws, r, 12, f'=IFERROR(I{r}/E{r},"")', number_format=FMT_PERCENT)
            _write_citation_link(ws, r, 13, tkr, s.q_net_sales, s.q_operating_income)
            row += 1

        last_seg_row = row - 1
        chart_blocks.append((tkr, first_seg_row, last_seg_row))

        # Reportable Segments Subtotal (live SUM formulas)
        r = row
        sub_label = (
            "Total Reportable Segments (Pre-Corporate Reconciliation)"
            if seg.segment_operating_income_reconciliation
            else "Total Consolidated (Sum of Reportable Segments)"
        )
        _write_meta_prefix(ws, r, bundle, sub_label, "$M", bold=True)
        _write_formula(ws, r, 5, f"=SUM(E{first_seg_row}:E{last_seg_row})", bold=True)
        _write_formula(ws, r, 6, f"=SUM(F{first_seg_row}:F{last_seg_row})", bold=True)
        _write_formula(ws, r, 7, _yoy_pct_formula(f"E{r}", f"F{r}"), number_format=FMT_PERCENT, bold=True)
        _write_formula(ws, r, 8, f"=SUM(H{first_seg_row}:H{last_seg_row})", number_format=FMT_PERCENT, bold=True)
        _write_formula(ws, r, 9, f"=SUM(I{first_seg_row}:I{last_seg_row})", bold=True)
        _write_formula(ws, r, 10, f"=SUM(J{first_seg_row}:J{last_seg_row})", bold=True)
        _write_formula(ws, r, 11, _yoy_pct_formula(f"I{r}", f"J{r}"), number_format=FMT_PERCENT, bold=True)
        _write_formula(ws, r, 12, f'=IFERROR(I{r}/E{r},"")', number_format=FMT_PERCENT, bold=True)
        _write_citation_link(ws, r, 13, tkr, seg.disclosed_total_segment_operating_income_q, seg.consolidated_net_sales_q)
        row += 1

        # Corporate Reconciliation Bridge (populated for issuers like Apple Note 11)
        if seg.segment_operating_income_reconciliation:
            first_rec_row = row
            for rec in seg.segment_operating_income_reconciliation:
                r = row
                _write_meta_prefix(ws, r, bundle, f"Reconciling Item: {rec.label}", "$M")
                for empty_c in (5, 6, 7, 8, 12):
                    ws.cell(row=r, column=empty_c).border = BORDER_GRID
                _write_cited_number(ws, r, 9, rec.q_amount, source_pdf=src)
                _write_cited_number(ws, r, 10, rec.q_prior_amount, source_pdf=src)
                _write_formula(ws, r, 11, _yoy_pct_formula(f"I{r}", f"J{r}"), number_format=FMT_PERCENT)
                _write_citation_link(ws, r, 13, tkr, rec.q_amount)
                row += 1
            last_rec_row = row - 1

            # Consolidated Total after Corporate Reconciliation Bridge (live formula!)
            r = row
            _write_meta_prefix(ws, r, bundle, "Consolidated Total (Reconciled Segment Bridge)", "$M", bold=True)
            _write_formula(ws, r, 5, f"=E{subtotal_row}", bold=True)
            _write_formula(ws, r, 6, f"=F{subtotal_row}", bold=True)
            _write_formula(ws, r, 7, _yoy_pct_formula(f"E{r}", f"F{r}"), number_format=FMT_PERCENT, bold=True)
            _write_formula(ws, r, 8, f"=H{subtotal_row}", number_format=FMT_PERCENT, bold=True)
            _write_formula(ws, r, 9, f"=I{subtotal_row}+SUM(I{first_rec_row}:I{last_rec_row})", bold=True)
            _write_formula(ws, r, 10, f"=J{subtotal_row}+SUM(J{first_rec_row}:J{last_rec_row})", bold=True)
            _write_formula(ws, r, 11, _yoy_pct_formula(f"I{r}", f"J{r}"), number_format=FMT_PERCENT, bold=True)
            _write_formula(ws, r, 12, f'=IFERROR(I{r}/E{r},"")', number_format=FMT_PERCENT, bold=True)
            _write_citation_link(ws, r, 13, tkr, seg.consolidated_operating_income_q)
            row += 1

        # Secondary Block: Disaggregated Product / Service Categories
        if seg.disaggregated_revenue_categories:
            row += 1
            _write_section_banner(
                ws,
                row,
                f"{cls.company_name} ({tkr}) — Disaggregated Revenue by Product / Service Category ({cls.primary_quarter_label})",
                len(headers),
            )
            row += 1
            first_cat_row = row
            cat_total_row = first_cat_row + len(seg.disaggregated_revenue_categories)
            for cat in seg.disaggregated_revenue_categories:
                r = row
                _write_meta_prefix(ws, r, bundle, cat.category_name, "$M")
                _write_cited_number(ws, r, 5, cat.q_net_sales, source_pdf=src)
                _write_cited_number(ws, r, 6, cat.q_prior_net_sales, source_pdf=src)
                _write_formula(ws, r, 7, _yoy_pct_formula(f"E{r}", f"F{r}"), number_format=FMT_PERCENT)
                _write_formula(ws, r, 8, f'=IFERROR(E{r}/$E${cat_total_row},"")', number_format=FMT_PERCENT)
                for empty_c in (9, 10, 11, 12):
                    ws.cell(row=r, column=empty_c).border = BORDER_GRID
                _write_citation_link(ws, r, 13, tkr, cat.q_net_sales)
                row += 1
            last_cat_row = row - 1

            r = row
            _write_meta_prefix(ws, r, bundle, "Total Disaggregated Net Sales", "$M", bold=True)
            _write_formula(ws, r, 5, f"=SUM(E{first_cat_row}:E{last_cat_row})", bold=True)
            _write_formula(ws, r, 6, f"=SUM(F{first_cat_row}:F{last_cat_row})", bold=True)
            _write_formula(ws, r, 7, _yoy_pct_formula(f"E{r}", f"F{r}"), number_format=FMT_PERCENT, bold=True)
            _write_formula(ws, r, 8, f"=SUM(H{first_cat_row}:H{last_cat_row})", number_format=FMT_PERCENT, bold=True)
            for empty_c in (9, 10, 11, 12):
                ws.cell(row=r, column=empty_c).border = BORDER_SUBTOTAL
                ws.cell(row=r, column=empty_c).fill = FILL_SUBTOTAL
            _write_citation_link(ws, r, 13, tkr)
            row += 1

        row += 2

    if is_master:
        ws.auto_filter.ref = f"A4:M{max(5, row - 1)}"

    # Native Segment Net Sales & Operating Income grouped BarChart per issuer
    chart_top = row + 1
    for idx, (tkr, s_first, s_last) in enumerate(chart_blocks):
        anchor_row = chart_top + idx * 17
        n_segs = s_last - s_first + 1
        ws.cell(row=anchor_row, column=3, value=f"{tkr} Segment").font = FONT_MUTED
        ws.cell(row=anchor_row, column=4, value="Net Sales ($M)").font = FONT_SECTION
        ws.cell(row=anchor_row, column=5, value="Operating Income ($M)").font = FONT_SECTION
        for offset in range(n_segs):
            src_r = s_first + offset
            dst_r = anchor_row + 1 + offset
            ws.cell(row=dst_r, column=3, value=f"=C{src_r}").font = FONT_FORMULA_BLACK
            _write_formula(ws, dst_r, 4, f"=E{src_r}")
            _write_formula(ws, dst_r, 5, f"=I{src_r}")

        chart = BarChart()
        chart.type = "col"
        chart.grouping = "clustered"
        chart.title = f"{tkr} — Reportable Segment Net Sales vs. Operating Income ($M)"
        chart.y_axis.title = "$ Millions"
        chart.style = 11
        chart.width = 17
        chart.height = 8.5

        data_ref = Reference(ws, min_col=4, max_col=5, min_row=anchor_row, max_row=anchor_row + n_segs)
        cats_ref = Reference(ws, min_col=3, min_row=anchor_row + 1, max_row=anchor_row + n_segs)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats_ref)
        ws.add_chart(chart, f"G{anchor_row}")

    _auto_fit_columns(ws)


def _populate_cash_flow_sheet(
    ws: Worksheet,
    bundles: list[DocumentExtractionBundle],
    *,
    is_master: bool,
) -> None:
    headers = [
        "Company",
        "Ticker",
        "Cash Flow / Liquidity Metric",
        "Unit",
        "Current Quarter (3M)",
        "Prior Quarter (3M)",
        "Cumulative (FY / 9M)",
        "Prior Cumulative",
        "Cum YoY (%)",
        "Period / GAAP Scope",
        "Source Citation",
    ]
    title = (
        "LP Portfolio Comparable — Cash Flows, Free Cash Flow, Liquidity & Obligations"
        if is_master
        else f"{bundles[0].classification.company_name} ({bundles[0].classification.ticker}) — Cash Flow & Liquidity"
    )
    subtitle = "Preserves 9M-only 10-Q cash flow scope (never fabricates 3M cash flows), reconciles ASC 230 restricted cash & restricted escrow marketable securities"
    _style_sheet_chrome(ws, title, subtitle, headers, header_row=4)

    row = 5
    chart_refs: list[tuple[str, str, int, int, int]] = []  # (ticker, period_label, ocf_row, capex_row, fcf_row)

    for bundle in bundles:
        cls = bundle.classification
        cf = bundle.cash_flow
        src = bundle.provenance.source_pdf
        tkr = cls.ticker
        cum_lbl = cls.secondary_cumulative_label or cf.cumulative_period_scope

        _write_section_banner(
            ws,
            row,
            f"{cls.company_name} ({tkr}) — Cash Flows & Free Cash Flow ({cls.primary_quarter_label if cf.has_quarterly_cash_flow_column else '3M Not Disclosed in 10-Q'} | {cum_lbl})",
            len(headers),
        )
        row += 1

        def add_cf_row(
            label: str,
            q_v: CitedNumber | None,
            pq_v: CitedNumber | None,
            c_v: CitedNumber | None,
            pc_v: CitedNumber | None,
            scope_note: str,
            *,
            unit: str = "$M",
            fmt: str = FMT_CURRENCY,
            bold: bool = False,
            _bundle: DocumentExtractionBundle = bundle,
            _src: str = src,
            _tkr: str = tkr,
        ) -> int:
            nonlocal row
            r = row
            _write_meta_prefix(ws, r, _bundle, label, unit, bold=bold)
            _write_cited_number(ws, r, 5, q_v, source_pdf=_src, number_format=fmt, bold=bold)
            _write_cited_number(ws, r, 6, pq_v, source_pdf=_src, number_format=fmt, bold=bold)
            _write_cited_number(ws, r, 7, c_v, source_pdf=_src, number_format=fmt, bold=bold)
            _write_cited_number(ws, r, 8, pc_v, source_pdf=_src, number_format=fmt, bold=bold)
            _write_formula(ws, r, 9, _yoy_pct_formula(f"G{r}", f"H{r}"), number_format=FMT_PERCENT, bold=bold)
            sc = ws.cell(row=r, column=10, value=scope_note)
            sc.font = FONT_MUTED
            sc.border = BORDER_SUBTOTAL if bold else BORDER_GRID
            _write_citation_link(ws, r, 11, _tkr, c_v, q_v)
            row += 1
            return r

        ocf_row = add_cf_row(
            "Operating Cash Flow (Cash Provided by Operating Activities)",
            cf.q_operating_cash_flow if cf.has_quarterly_cash_flow_column else None,
            cf.q_prior_operating_cash_flow if cf.has_quarterly_cash_flow_column else None,
            cf.cum_operating_cash_flow,
            cf.cum_prior_operating_cash_flow,
            f"{cls.primary_quarter_label} & {cum_lbl}" if cf.has_quarterly_cash_flow_column else f"{cum_lbl} Only (3M Omitted in 10-Q)",
            bold=True,
        )

        capex_row = add_cf_row(
            "Gross CapEx (Purchases / Payments for Property & Equipment)",
            cf.q_gross_capex_ppe_purchases if cf.has_quarterly_cash_flow_column else None,
            cf.q_prior_gross_capex_ppe_purchases if cf.has_quarterly_cash_flow_column else None,
            cf.cum_gross_capex_ppe_purchases,
            cf.cum_prior_gross_capex_ppe_purchases,
            f"{cls.primary_quarter_label} & {cum_lbl}" if cf.has_quarterly_cash_flow_column else f"{cum_lbl} Only (3M Omitted in 10-Q)",
        )

        proc_row: int | None = None
        if cf.cum_ppe_sales_and_incentives_proceeds.value is not None or cf.q_ppe_sales_and_incentives_proceeds.value is not None:
            proc_row = add_cf_row(
                "Proceeds from Property & Equipment Sales and Incentives",
                cf.q_ppe_sales_and_incentives_proceeds,
                None,
                cf.cum_ppe_sales_and_incentives_proceeds,
                None,
                f"{cls.primary_quarter_label} & {cum_lbl}",
            )

        # Derived Net CapEx row (live formula)
        net_capex_row = row
        _write_meta_prefix(ws, net_capex_row, bundle, "Net CapEx (Gross CapEx Less PPE Proceeds)", "$M")
        if cf.has_quarterly_cash_flow_column:
            q_net_f = f"=E{capex_row}-IF(ISNUMBER(E{proc_row}),E{proc_row},0)" if proc_row else f"=E{capex_row}"
            _write_formula(ws, net_capex_row, 5, q_net_f)
        else:
            ws.cell(row=net_capex_row, column=5).border = BORDER_GRID
        ws.cell(row=net_capex_row, column=6).border = BORDER_GRID
        cum_net_f = f"=G{capex_row}-IF(ISNUMBER(G{proc_row}),G{proc_row},0)" if proc_row else f"=G{capex_row}"
        _write_formula(ws, net_capex_row, 7, cum_net_f)
        _write_formula(ws, net_capex_row, 8, f'=IF(ISBLANK(H{capex_row}),"",H{capex_row})')
        _write_formula(ws, net_capex_row, 9, _yoy_pct_formula(f"G{net_capex_row}", f"H{net_capex_row}"), number_format=FMT_PERCENT)
        ws.cell(row=net_capex_row, column=10, value="Derived (=Gross CapEx - Proceeds)").font = FONT_MUTED
        ws.cell(row=net_capex_row, column=10).border = BORDER_GRID
        _write_citation_link(ws, net_capex_row, 11, tkr, cf.net_capex_disclosed_ttm)
        row += 1

        # Derived Free Cash Flow row (live Excel formula: =OCF - Net CapEx)
        derived_fcf_row = row
        _write_meta_prefix(
            ws,
            derived_fcf_row,
            bundle,
            "Free Cash Flow — Derived (=Operating Cash Flow - Net CapEx)",
            "$M",
            bold=True,
        )
        if cf.has_quarterly_cash_flow_column:
            _write_formula(ws, derived_fcf_row, 5, f'=IF(OR(ISBLANK(E{ocf_row}),ISBLANK(E{net_capex_row})),"",E{ocf_row}-E{net_capex_row})', bold=True)
        else:
            ws.cell(row=derived_fcf_row, column=5).border = BORDER_SUBTOTAL
            ws.cell(row=derived_fcf_row, column=5).fill = FILL_SUBTOTAL
        ws.cell(row=derived_fcf_row, column=6).border = BORDER_SUBTOTAL
        ws.cell(row=derived_fcf_row, column=6).fill = FILL_SUBTOTAL
        _write_formula(ws, derived_fcf_row, 7, f"=G{ocf_row}-G{net_capex_row}", bold=True)
        _write_formula(ws, derived_fcf_row, 8, f'=IF(OR(ISBLANK(H{ocf_row}),ISBLANK(H{net_capex_row})),"",H{ocf_row}-H{net_capex_row})', bold=True)
        _write_formula(ws, derived_fcf_row, 9, _yoy_pct_formula(f"G{derived_fcf_row}", f"H{derived_fcf_row}"), number_format=FMT_PERCENT, bold=True)
        ws.cell(
            row=derived_fcf_row,
            column=10,
            value=f"Derived ({cls.primary_quarter_label} & {cum_lbl})"
            if cf.has_quarterly_cash_flow_column
            else f"Derived ({cum_lbl} Only; Quarterly FCF Omitted)",
        ).font = FONT_MUTED
        ws.cell(row=derived_fcf_row, column=10).border = BORDER_SUBTOTAL
        _write_citation_link(ws, derived_fcf_row, 11, tkr)
        row += 1

        # Disclosed Management FCF Variants (e.g., Amazon's 3 TTM FCF lines)
        for v in cf.free_cash_flow_variants:
            add_cf_row(
                f"Disclosed {v.variant_name}",
                None,
                None,
                v.current_value,
                v.prior_value,
                f"Disclosed ({v.period_scope}) — see Notes for verbatim footnote",
            )

        chart_refs.append((tkr, cum_lbl, ocf_row, net_capex_row, derived_fcf_row))

        # Liquidity, Restricted Cash Bridge & Balance Sheet Debt/Leases
        row += 1
        _write_section_banner(
            ws,
            row,
            f"{cls.company_name} ({tkr}) — Liquidity, Restricted Assets Bridge & Debt / Lease Obligations (As of {cls.period_end_date})",
            len(headers),
        )
        row += 1

        cfs_cash_row = add_cf_row(
            "CFS Ending Cash, Cash Equivalents & Restricted Cash",
            None,
            None,
            cf.cfs_ending_cash_and_restricted_cash,
            None,
            f"As of {cls.period_end_date} (Includes Restricted Cash per ASC 230)",
        )
        bs_cash_row = add_cf_row(
            "Balance Sheet Cash & Cash Equivalents (Unrestricted)",
            None,
            None,
            cf.bs_cash_and_cash_equivalents,
            None,
            f"As of {cls.period_end_date} (Balance Sheet)",
        )

        # Restricted Cash Bridge formula (=CFS Ending Cash - BS Cash & Equivalents)
        rc_row = row
        _write_meta_prefix(ws, rc_row, bundle, "Implied Restricted Cash (ASC 230 Bridge: CFS - BS Cash)", "$M")
        for empty_c in (5, 6, 8, 9):
            ws.cell(row=rc_row, column=empty_c).border = BORDER_GRID
        _write_formula(ws, rc_row, 7, f"=G{cfs_cash_row}-G{bs_cash_row}")
        ws.cell(row=rc_row, column=10, value="Explained GAAP Variance (ASC 230)").font = FONT_MUTED
        ws.cell(row=rc_row, column=10).border = BORDER_GRID
        _write_citation_link(ws, rc_row, 11, tkr)
        row += 1

        cur_ms_row = add_cf_row(
            "Balance Sheet Current Marketable Securities",
            None,
            None,
            cf.bs_current_marketable_securities,
            None,
            f"As of {cls.period_end_date}",
        )
        nc_ms_row: int | None = None
        if cf.bs_non_current_marketable_securities.value is not None:
            nc_ms_row = add_cf_row(
                "Balance Sheet Non-Current Marketable Securities",
                None,
                None,
                cf.bs_non_current_marketable_securities,
                None,
                f"As of {cls.period_end_date}",
            )

        # Gross Cash + Marketable Securities formula
        gross_liq_row = row
        _write_meta_prefix(ws, gross_liq_row, bundle, "Gross Cash & Marketable Securities", "$M", bold=True)
        for empty_c in (5, 6, 8, 9):
            ws.cell(row=gross_liq_row, column=empty_c).border = BORDER_SUBTOTAL
            ws.cell(row=gross_liq_row, column=empty_c).fill = FILL_SUBTOTAL
        gross_f = (
            f"=G{bs_cash_row}+G{cur_ms_row}+G{nc_ms_row}"
            if nc_ms_row
            else f"=G{bs_cash_row}+G{cur_ms_row}"
        )
        _write_formula(ws, gross_liq_row, 7, gross_f, bold=True)
        ws.cell(row=gross_liq_row, column=10, value="Derived Sum").font = FONT_MUTED
        ws.cell(row=gross_liq_row, column=10).border = BORDER_SUBTOTAL
        _write_citation_link(ws, gross_liq_row, 11, tkr)
        row += 1

        if cf.restricted_marketable_securities_amount.value is not None:
            restr_row = add_cf_row(
                "Less: Restricted Marketable Securities Held in Escrow (Footnote)",
                None,
                None,
                cf.restricted_marketable_securities_amount,
                None,
                "Footnote Restriction (State Aid Escrow — Note 4 fn 2 / Note 6)",
            )
            unrestr_row = row
            _write_meta_prefix(
                ws, unrestr_row, bundle, "Unrestricted Cash & Marketable Securities Liquidity", "$M", bold=True
            )
            for empty_c in (5, 6, 8, 9):
                ws.cell(row=unrestr_row, column=empty_c).border = BORDER_SUBTOTAL
                ws.cell(row=unrestr_row, column=empty_c).fill = FILL_SUBTOTAL
            _write_formula(ws, unrestr_row, 7, f"=G{gross_liq_row}-G{restr_row}", bold=True)
            ws.cell(row=unrestr_row, column=10, value="Derived (=Gross Liquidity - Restricted Escrow)").font = FONT_MUTED
            ws.cell(row=unrestr_row, column=10).border = BORDER_SUBTOTAL
            _write_citation_link(ws, unrestr_row, 11, tkr, cf.restricted_marketable_securities_amount)
            row += 1

        # Debt, Lease & Capital Return Obligations
        if cf.bs_commercial_paper.value is not None:
            add_cf_row("Commercial Paper (Balance Sheet)", None, None, cf.bs_commercial_paper, None, f"As of {cls.period_end_date}")
        if cf.bs_current_term_debt.value is not None:
            add_cf_row("Current Term Debt (Balance Sheet)", None, None, cf.bs_current_term_debt, None, f"As of {cls.period_end_date}")
        add_cf_row("Long-Term / Non-Current Debt (Balance Sheet)", None, None, cf.bs_long_term_debt, None, f"As of {cls.period_end_date}")
        if cf.bs_long_term_lease_liabilities.value is not None:
            add_cf_row("Long-Term Lease Liabilities (Balance Sheet)", None, None, cf.bs_long_term_lease_liabilities, None, f"As of {cls.period_end_date}")
        if cf.cum_long_term_debt_repayments.value is not None or cf.q_long_term_debt_repayments.value is not None:
            add_cf_row(
                "Repayments of Long-Term / Term Debt",
                cf.q_long_term_debt_repayments if cf.has_quarterly_cash_flow_column else None,
                None,
                cf.cum_long_term_debt_repayments,
                None,
                f"Cash Flow Financing Outflow ({cum_lbl})",
            )
        if cf.cum_finance_lease_principal_repayments.value is not None:
            add_cf_row(
                "Principal Repayments of Finance Leases",
                cf.q_finance_lease_principal_repayments,
                None,
                cf.cum_finance_lease_principal_repayments,
                None,
                f"Cash Flow Financing Outflow ({cum_lbl})",
            )
        if cf.cum_common_stock_repurchased_cfs.value is not None:
            add_cf_row(
                "Repurchases of Common Stock (Cash Settled)",
                None,
                None,
                cf.cum_common_stock_repurchased_cfs,
                None,
                f"Cash Flow Financing Outflow ({cum_lbl})",
            )
        if cf.cum_dividends_paid_cfs.value is not None:
            add_cf_row(
                "Dividends & Dividend Equivalents Paid",
                None,
                None,
                cf.cum_dividends_paid_cfs,
                None,
                f"Cash Flow Financing Outflow ({cum_lbl})",
            )
        if cf.off_balance_sheet_purchase_obligations_billions.value is not None:
            add_cf_row(
                "Off-Balance-Sheet Manufacturing Purchase Obligations",
                None,
                None,
                cf.off_balance_sheet_purchase_obligations_billions,
                None,
                "MD&A Contractual Obligations ($B)",
                unit="$B",
                fmt='$#,##0.0;($#,##0.0);"-"',
            )

        row += 2

    if is_master:
        ws.auto_filter.ref = f"A4:K{max(5, row - 1)}"

    # Native Cash Flow vs. Net CapEx vs. Free Cash Flow BarChart per issuer
    chart_top = row + 1
    for idx, (tkr, cum_lbl, ocf_r, cap_r, fcf_r) in enumerate(chart_refs):
        blk = chart_top + idx * 17
        ws.cell(row=blk, column=3, value=f"{tkr} Cash Flow Component").font = FONT_MUTED
        ws.cell(row=blk, column=4, value=f"{cum_lbl} ($M)").font = FONT_SECTION
        ws.cell(row=blk + 1, column=3, value="Operating Cash Flow").font = FONT_LABEL
        _write_formula(ws, blk + 1, 4, f"=G{ocf_r}")
        ws.cell(row=blk + 2, column=3, value="Net CapEx").font = FONT_LABEL
        _write_formula(ws, blk + 2, 4, f"=G{cap_r}")
        ws.cell(row=blk + 3, column=3, value="Free Cash Flow").font = FONT_LABEL
        _write_formula(ws, blk + 3, 4, f"=G{fcf_r}")

        chart = BarChart()
        chart.type = "col"
        chart.grouping = "clustered"
        chart.title = f"{tkr} — {cum_lbl} Operating Cash Flow, Net CapEx & Free Cash Flow ($M)"
        chart.y_axis.title = "$ Millions"
        chart.style = 12
        chart.width = 16
        chart.height = 8

        data_ref = Reference(ws, min_col=4, max_col=4, min_row=blk, max_row=blk + 3)
        cats_ref = Reference(ws, min_col=3, min_row=blk + 1, max_row=blk + 3)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats_ref)
        ws.add_chart(chart, f"F{blk}")

    _auto_fit_columns(ws)


def _populate_guidance_sheet(
    ws: Worksheet,
    bundles: list[DocumentExtractionBundle],
    *,
    is_master: bool,
) -> None:
    headers = [
        "Company",
        "Ticker",
        "Guidance / Outlook Item",
        "Target Period",
        "Unit",
        "Low Bound",
        "High Bound",
        "Midpoint (Formula)",
        "Prior Benchmark / Context",
        "Source Citation",
    ]
    title = (
        "LP Portfolio Comparable — Forward Guidance, Assumptions & Qualitative Risks"
        if is_master
        else f"{bundles[0].classification.company_name} ({bundles[0].classification.ticker}) — Forward Guidance & Outlook"
    )
    subtitle = "Quantitative guidance populated ONLY when disclosed; omitted cleanly (never fabricated) for Form 10-Q filings without numerical guidance"
    _style_sheet_chrome(ws, title, subtitle, headers, header_row=4)

    row = 5
    for bundle in bundles:
        cls = bundle.classification
        g = bundle.guidance
        src = bundle.provenance.source_pdf
        tkr = cls.ticker

        _write_section_banner(
            ws,
            row,
            f"{cls.company_name} ({tkr}) — Quantitative Guidance ({g.guidance_period_label or 'None Disclosed in Filing'})",
            len(headers),
        )
        row += 1

        if g.has_quantitative_guidance:
            tgt = g.guidance_period_label or "Next Quarter"
            # Net Sales Guidance ($M)
            r = row
            _write_meta_prefix(ws, r, bundle, "Net Sales Guidance Range", tgt)
            ws.cell(row=r, column=5, value="$M").font = FONT_LABEL
            ws.cell(row=r, column=5).border = BORDER_GRID
            _write_cited_number(ws, r, 6, g.revenue_guidance_low, source_pdf=src)
            _write_cited_number(ws, r, 7, g.revenue_guidance_high, source_pdf=src)
            _write_formula(ws, r, 8, f"=AVERAGE(F{r},G{r})", bold=True)
            ctx = ws.cell(row=r, column=9, value=g.expected_fx_impact_bps_or_millions.value or "")
            ctx.font = FONT_INPUT_BLUE
            ctx.border = BORDER_GRID
            _write_citation_link(ws, r, 10, tkr, g.revenue_guidance_low, g.revenue_guidance_high)
            row += 1

            # Net Sales YoY % Guidance
            r = row
            _write_meta_prefix(ws, r, bundle, "Implied Net Sales YoY Growth Range", tgt)
            ws.cell(row=r, column=5, value="%").font = FONT_LABEL
            ws.cell(row=r, column=5).border = BORDER_GRID
            _write_cited_number(ws, r, 6, g.revenue_yoy_pct_low, source_pdf=src, number_format=FMT_PERCENT, scale_percent=True)
            _write_cited_number(ws, r, 7, g.revenue_yoy_pct_high, source_pdf=src, number_format=FMT_PERCENT, scale_percent=True)
            _write_formula(ws, r, 8, f"=AVERAGE(F{r},G{r})", number_format=FMT_PERCENT, bold=True)
            ws.cell(row=r, column=9).border = BORDER_GRID
            _write_citation_link(ws, r, 10, tkr, g.revenue_yoy_pct_low, g.revenue_yoy_pct_high)
            row += 1

            # Operating Income Guidance ($M)
            r = row
            _write_meta_prefix(ws, r, bundle, "Operating Income Guidance Range", tgt)
            ws.cell(row=r, column=5, value="$M").font = FONT_LABEL
            ws.cell(row=r, column=5).border = BORDER_GRID
            _write_cited_number(ws, r, 6, g.operating_income_guidance_low, source_pdf=src)
            _write_cited_number(ws, r, 7, g.operating_income_guidance_high, source_pdf=src)
            _write_formula(ws, r, 8, f"=AVERAGE(F{r},G{r})", bold=True)
            _write_cited_number(ws, r, 9, g.prior_period_operating_income_benchmark, source_pdf=src)
            _write_citation_link(ws, r, 10, tkr, g.operating_income_guidance_low, g.operating_income_guidance_high)
            row += 1
        else:
            r = row
            _write_meta_prefix(ws, r, bundle, "Quantitative Revenue / Operating Income Guidance", "Omitted")
            msg = ws.cell(
                row=r,
                column=5,
                value="Not disclosed in SEC Form 10-Q — quantitative guidance cells intentionally omitted (see Notes tab).",
            )
            msg.font = FONT_MUTED
            ws.merge_cells(start_row=r, start_column=5, end_row=r, end_column=9)
            for mc in range(5, 10):
                ws.cell(row=r, column=mc).border = BORDER_GRID
            _write_citation_link(ws, r, 10, tkr)
            row += 1

        if g.fx_and_calendar_assumptions:
            _write_section_banner(ws, row, f"{cls.company_name} ({tkr}) — Guidance FX, Calendar & Structural Assumptions", len(headers))
            row += 1
            for assumption in g.fx_and_calendar_assumptions:
                if not assumption.value:
                    continue
                r = row
                _write_meta_prefix(ws, r, bundle, "Guidance Assumption / Caveat", g.guidance_period_label or cls.primary_quarter_label)
                c = ws.cell(row=r, column=5, value=assumption.value)
                c.font = FONT_INPUT_BLUE
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                _attach_citation_comment(c, src, assumption)
                ws.merge_cells(start_row=r, start_column=5, end_row=r, end_column=9)
                for mc in range(5, 10):
                    ws.cell(row=r, column=mc).border = BORDER_GRID
                _write_citation_link(ws, r, 10, tkr, assumption)
                ws.row_dimensions[r].height = 24
                row += 1

        if g.qualitative_outlook_and_risks:
            _write_section_banner(ws, row, f"{cls.company_name} ({tkr}) — Factual Commentary, Capital Return Policy & Contingencies", len(headers))
            row += 1
            for item in g.qualitative_outlook_and_risks:
                if not item.summary.value:
                    continue
                r = row
                _write_meta_prefix(ws, r, bundle, f"Outlook / Risk ({item.category})", cls.primary_quarter_label)
                c = ws.cell(row=r, column=5, value=item.summary.value)
                c.font = FONT_INPUT_BLUE
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                _attach_citation_comment(c, src, item.summary)
                ws.merge_cells(start_row=r, start_column=5, end_row=r, end_column=9)
                for mc in range(5, 10):
                    ws.cell(row=r, column=mc).border = BORDER_GRID
                _write_citation_link(ws, r, 10, tkr, item.summary)
                ws.row_dimensions[r].height = 28
                row += 1

        row += 2

    if is_master:
        ws.auto_filter.ref = f"A4:J{max(5, row - 1)}"

    _auto_fit_columns(ws)


def _build_omitted_fields_log(bundle: DocumentExtractionBundle) -> list[tuple[str, str]]:
    """Inspect extracted bundle to generate an explicit audit log of undisclosed / omitted fields."""
    omissions: list[tuple[str, str]] = []
    cf = bundle.cash_flow
    g = bundle.guidance
    fin = bundle.financials
    cls = bundle.classification

    if not cf.has_quarterly_cash_flow_column:
        omissions.append((
            "Quarterly (3-Month) Operating Cash Flow, CapEx & Free Cash Flow",
            f"{cls.source_pdf if hasattr(cls, 'source_pdf') else bundle.provenance.source_pdf} (SEC Form 10-Q) presents a Nine-Month YTD Cash Flow Statement only; 3-month figures cannot be derived without the prior Q2 Form 10-Q.",
        ))
    if not cf.free_cash_flow_variants:
        omissions.append((
            "Management-Labeled Free Cash Flow Definition",
            "Non-GAAP Free Cash Flow is not presented or labeled in this filing; cumulative FCF is flagged as DERIVED (=Operating Cash Flow - PPE Payments).",
        ))
    if cf.bs_long_term_lease_liabilities.value is None:
        omissions.append((
            "Balance Sheet Lease Liabilities & Lease Principal Repayments",
            "Operating/finance lease liabilities are not separately broken out on the Condensed Consolidated Balance Sheet or footnotes in this Form 10-Q.",
        ))
    if not g.has_quantitative_guidance:
        omissions.append((
            "Quantitative Forward Revenue & Operating Income Guidance",
            "SEC Form 10-Q filings do not contain quantitative next-quarter revenue or operating income guidance ranges.",
        ))
    if cls.document_type == "form_10_q":
        omissions.append((
            "Full-Year (12-Month) Consolidated Totals",
            "Q3 Form 10-Q reports Three Months Ended and Nine Months Ended periods only, not a 12-month fiscal year.",
        ))
        kpi_names = " ".join(k.metric_name.lower() for k in fin.operational_kpis)
        if "unit" not in kpi_names and "employee" not in kpi_names:
            omissions.append((
                "Product Unit Volumes & Employee Headcount",
                "Issuer does not disclose hardware unit shipment volumes or quarterly employee headcount in Form 10-Q.",
            ))
    if fin.current_quarter.gross_margin_dollars.value is None:
        omissions.append((
            "Disclosed Statement-Face Gross Margin Line",
            "Issuer groups Cost of sales inside Operating expenses without printing a labeled Gross Margin subtotal; implied gross profit is computed via Excel formula and labeled Derived.",
        ))
    return omissions


def _populate_notes_sheet(
    ws: Worksheet,
    bundles: list[DocumentExtractionBundle],
    reports: dict[str, BundleValidationReport],
    *,
    is_master: bool,
) -> None:
    headers = [
        "Company",
        "Ticker",
        "Section / Check ID",
        "Status / Attribute",
        "Details / Formula / Verbatim Definition",
        "LHS / Disclosed",
        "RHS / Benchmark",
        "Variance / Reference",
    ]
    title = (
        "LP Portfolio Comparable — Provenance, Accounting Definitions, Reconciliations & Omissions"
        if is_master
        else f"{bundles[0].classification.company_name} ({bundles[0].classification.ticker}) — Audit Notes & Reconciliations"
    )
    subtitle = "1. Reducto Job Provenance | 2. Accounting & Calendar Definitions | 3. Deterministic Reconciliation Audit | 4. Intentionally Omitted Fields Log"
    _style_sheet_chrome(ws, title, subtitle, headers, header_row=4)

    row = 5

    # Section 1: Filing Metadata & Reducto Job Provenance
    _write_section_banner(ws, row, "1. Filing Metadata & Reducto V3 Job Provenance", len(headers))
    row += 1
    for b in bundles:
        cls = b.classification
        p = b.provenance
        meta_rows = [
            ("Source PDF & SHA-256", p.source_pdf, f"SHA-256: {p.pdf_sha256[:24]}... ({p.num_pages} pages)"),
            ("Issuer & Filing Classification", f"{cls.document_type} ({p.classify_category})", f"Period End: {cls.period_end_date} | Primary: {cls.primary_quarter_label} | Cumulative: {cls.secondary_cumulative_label or 'N/A'} | Columns: {cls.table_column_chronology}"),
            ("Reducto Parse Job (Parse-Once)", f"model={p.parse_model}", f"job_id={p.parse_job_id}"),
            ("Reducto Extract Jobs (via jobid://)", "citations=True, numerical_confidence=True", f"core={p.extract_job_ids.get('core_financials_guidance')} | seg_cf={p.extract_job_ids.get('segments_cashflow')}"),
            ("Extraction Timestamp & Credit Spend", f"{p.total_credits_used:.2f} credits", f"Extracted UTC: {p.extracted_at_utc}"),
        ]
        for attr, stat, detail in meta_rows:
            ws.cell(row=row, column=1, value=cls.company_name).font = FONT_LABEL
            ws.cell(row=row, column=2, value=cls.ticker).font = FONT_LABEL
            ws.cell(row=row, column=3, value=attr).font = FONT_LABEL_BOLD
            ws.cell(row=row, column=4, value=stat).font = FONT_LABEL
            ws.cell(row=row, column=5, value=detail).font = FONT_LABEL
            if attr == "Reducto Parse Job (Parse-Once)" and p.parse_studio_link:
                lnk = ws.cell(row=row, column=8, value="Open in Reducto Studio")
                lnk.hyperlink = p.parse_studio_link
                lnk.font = FONT_LINK
            for col_i in range(1, 9):
                ws.cell(row=row, column=col_i).border = BORDER_GRID
            row += 1

    row += 1
    # Section 2: Accounting Policies, Calendar Comparability & Verbatim FCF Definitions
    _write_section_banner(ws, row, "2. Accounting Policies, Calendar Comparability & FCF Definitions", len(headers))
    row += 1
    for b in bundles:
        cls = b.classification
        if cls.calendar_comparability_note:
            ws.cell(row=row, column=1, value=cls.company_name).font = FONT_LABEL
            ws.cell(row=row, column=2, value=cls.ticker).font = FONT_LABEL
            ws.cell(row=row, column=3, value="Fiscal Calendar Comparability").font = FONT_LABEL_BOLD
            ws.cell(row=row, column=4, value="Disclosed Note").font = FONT_LABEL
            c = ws.cell(row=row, column=5, value=cls.calendar_comparability_note)
            c.font = FONT_INPUT_BLUE
            c.alignment = Alignment(wrap_text=True)
            for col_i in range(1, 9):
                ws.cell(row=row, column=col_i).border = BORDER_GRID
            ws.row_dimensions[row].height = 26
            row += 1

        if b.cash_flow.free_cash_flow_variants:
            for v in b.cash_flow.free_cash_flow_variants:
                ws.cell(row=row, column=1, value=cls.company_name).font = FONT_LABEL
                ws.cell(row=row, column=2, value=cls.ticker).font = FONT_LABEL
                ws.cell(row=row, column=3, value=v.variant_name).font = FONT_LABEL_BOLD
                ws.cell(row=row, column=4, value=v.period_scope).font = FONT_LABEL
                defn = ws.cell(row=row, column=5, value=v.verbatim_definition.value or "Disclosed non-GAAP FCF measure")
                defn.font = FONT_INPUT_BLUE
                defn.alignment = Alignment(wrap_text=True)
                _write_cited_number(ws, row, 6, v.current_value, source_pdf=b.provenance.source_pdf)
                _write_cited_number(ws, row, 7, v.prior_value, source_pdf=b.provenance.source_pdf)
                _write_citation_link(ws, row, 8, cls.ticker, v.verbatim_definition, v.current_value)
                for col_i in range(1, 9):
                    ws.cell(row=row, column=col_i).border = BORDER_GRID
                ws.row_dimensions[row].height = 32
                row += 1
        else:
            ws.cell(row=row, column=1, value=cls.company_name).font = FONT_LABEL
            ws.cell(row=row, column=2, value=cls.ticker).font = FONT_LABEL
            ws.cell(row=row, column=3, value="Derived 9M Free Cash Flow Convention").font = FONT_LABEL_BOLD
            ws.cell(row=row, column=4, value="DERIVED").font = FONT_LABEL
            ws.cell(
                row=row,
                column=5,
                value="Filing does not label Free Cash Flow; 9M YTD FCF is computed via Excel formula (=Cash generated by operating activities - Payments for acquisition of property, plant and equipment).",
            ).font = FONT_LABEL
            for col_i in range(1, 9):
                ws.cell(row=row, column=col_i).border = BORDER_GRID
            row += 1

    row += 1
    # Section 3: Automated Reconciliation Audit Summary
    _write_section_banner(ws, row, "3. Automated Deterministic Accounting Reconciliation Audit Summary", len(headers))
    row += 1
    status_fills = {
        "PASS": FILL_PASS,
        "DERIVED": FILL_DERIVED,
        "EXPLAINED_VARIANCE": FILL_VARIANCE,
        "FAIL": FILL_FAIL,
    }
    for b in bundles:
        cls = b.classification
        rep = reports[cls.ticker.upper()]
        for chk in rep.checks:
            ws.cell(row=row, column=1, value=cls.company_name).font = FONT_LABEL
            ws.cell(row=row, column=2, value=cls.ticker).font = FONT_LABEL
            ws.cell(row=row, column=3, value=chk.check_id).font = FONT_LABEL_BOLD
            st_cell = ws.cell(row=row, column=4, value=chk.status)
            st_cell.font = FONT_LABEL_BOLD
            st_cell.fill = status_fills.get(chk.status, FILL_SUBTOTAL)
            det = ws.cell(row=row, column=5, value=f"[{chk.formula_description}] {chk.explanation}")
            det.font = FONT_LABEL
            det.alignment = Alignment(wrap_text=True)
            if chk.lhs_value is not None:
                c6 = ws.cell(row=row, column=6, value=float(chk.lhs_value))
                c6.number_format = FMT_CURRENCY
                c6.font = FONT_FORMULA_BLACK
            if chk.rhs_value is not None:
                c7 = ws.cell(row=row, column=7, value=float(chk.rhs_value))
                c7.number_format = FMT_CURRENCY
                c7.font = FONT_FORMULA_BLACK
            if chk.difference is not None:
                c8 = ws.cell(row=row, column=8, value=float(chk.difference))
                c8.number_format = FMT_CURRENCY
                c8.font = FONT_FORMULA_BLACK
            for col_i in range(1, 9):
                ws.cell(row=row, column=col_i).border = BORDER_GRID
            ws.row_dimensions[row].height = 28
            row += 1

    row += 1
    # Section 4: Intentionally Omitted Fields Log
    _write_section_banner(ws, row, "4. Intentionally Omitted Fields Log (Zero-Hallucination Policy)", len(headers))
    row += 1
    for b in bundles:
        cls = b.classification
        for field_label, reason in _build_omitted_fields_log(b):
            ws.cell(row=row, column=1, value=cls.company_name).font = FONT_LABEL
            ws.cell(row=row, column=2, value=cls.ticker).font = FONT_LABEL
            ws.cell(row=row, column=3, value=field_label).font = FONT_LABEL_BOLD
            ws.cell(row=row, column=4, value="OMITTED").font = FONT_MUTED
            rc = ws.cell(row=row, column=5, value=reason)
            rc.font = FONT_LABEL
            rc.alignment = Alignment(wrap_text=True)
            for col_i in range(1, 9):
                ws.cell(row=row, column=col_i).border = BORDER_GRID
            ws.row_dimensions[row].height = 24
            row += 1

    if is_master:
        ws.auto_filter.ref = f"A4:H{max(5, row - 1)}"

    _auto_fit_columns(ws, min_width=14, max_width=58)


def write_issuer_workbook(
    bundle: DocumentExtractionBundle,
    report: BundleValidationReport,
    output_path: Path,
) -> Path:
    """Write a single-issuer institutional 5-tab workbook."""
    wb = Workbook()
    default_ws = wb.active
    assert default_ws is not None
    default_ws.title = "Financials"
    ws_seg = wb.create_sheet("Segments")
    ws_cf = wb.create_sheet("Cash Flow")
    ws_guid = wb.create_sheet("Guidance")
    ws_notes = wb.create_sheet("Notes")

    bundles = [bundle]
    reports = {bundle.classification.ticker.upper(): report}

    _populate_financials_sheet(default_ws, bundles, is_master=False)
    _populate_segments_sheet(ws_seg, bundles, is_master=False)
    _populate_cash_flow_sheet(ws_cf, bundles, is_master=False)
    _populate_guidance_sheet(ws_guid, bundles, is_master=False)
    _populate_notes_sheet(ws_notes, bundles, reports, is_master=False)

    assert tuple(wb.sheetnames) == REQUIRED_SHEETS
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def write_master_comp_workbook(
    bundles: list[DocumentExtractionBundle],
    reports: dict[str, BundleValidationReport],
    output_path: Path,
) -> Path:
    """Write the multi-issuer LP Portfolio Comparable Master workbook with AutoFilter across all 5 tabs."""
    wb = Workbook()
    default_ws = wb.active
    assert default_ws is not None
    default_ws.title = "Financials"
    ws_seg = wb.create_sheet("Segments")
    ws_cf = wb.create_sheet("Cash Flow")
    ws_guid = wb.create_sheet("Guidance")
    ws_notes = wb.create_sheet("Notes")

    _populate_financials_sheet(default_ws, bundles, is_master=True)
    _populate_segments_sheet(ws_seg, bundles, is_master=True)
    _populate_cash_flow_sheet(ws_cf, bundles, is_master=True)
    _populate_guidance_sheet(ws_guid, bundles, is_master=True)
    _populate_notes_sheet(ws_notes, bundles, reports, is_master=True)

    assert tuple(wb.sheetnames) == REQUIRED_SHEETS
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path
