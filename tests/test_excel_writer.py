"""Offline Gate 5 programmatic verification of all 3 institutional Excel workbooks."""

from __future__ import annotations

import json
from pathlib import Path

from openpyxl import load_workbook

from schemas import DocumentExtractionBundle
from src.excel_writer import REQUIRED_SHEETS, write_issuer_workbook, write_master_comp_workbook
from src.validate import validate_bundle

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def _load_bundles_and_reports():
    amzn = DocumentExtractionBundle.model_validate(
        json.loads((FIXTURES_DIR / "amzn_extracted.json").read_text(encoding="utf-8"))
    )
    aapl = DocumentExtractionBundle.model_validate(
        json.loads((FIXTURES_DIR / "aapl_extracted.json").read_text(encoding="utf-8"))
    )
    rep_amzn = validate_bundle(amzn)
    rep_aapl = validate_bundle(aapl)
    return amzn, aapl, rep_amzn, rep_aapl


def test_all_three_workbooks_meet_wall_street_standards(tmp_path: Path) -> None:
    amzn, aapl, rep_amzn, rep_aapl = _load_bundles_and_reports()

    amzn_xlsx = write_issuer_workbook(amzn, rep_amzn, tmp_path / "AMZN_Q4_2024.xlsx")
    aapl_xlsx = write_issuer_workbook(aapl, rep_aapl, tmp_path / "AAPL_FQ3_2024.xlsx")
    master_xlsx = write_master_comp_workbook(
        [amzn, aapl],
        {"AMZN": rep_amzn, "AAPL": rep_aapl},
        tmp_path / "LP_Portfolio_Comp_Master.xlsx",
    )

    for wb_path, is_master in [
        (amzn_xlsx, False),
        (aapl_xlsx, False),
        (master_xlsx, True),
    ]:
        wb = load_workbook(wb_path, data_only=False)
        # 1. Exact 5 required sheet names
        assert tuple(wb.sheetnames) == REQUIRED_SHEETS

        blue_input_cells = 0
        black_formula_cells = 0
        comment_count = 0
        hyperlink_count = 0
        loss_to_profit_guards = 0

        for sheet_name in REQUIRED_SHEETS:
            ws = wb[sheet_name]
            assert ws.freeze_panes == "A5"
            if is_master:
                assert ws.auto_filter.ref is not None

            for row in ws.iter_rows(min_row=5):
                for cell in row:
                    val = cell.value
                    color = (cell.font.color.rgb if cell.font and cell.font.color else "") or ""
                    if isinstance(val, str) and val.startswith("="):
                        # Every derived formula cell MUST be black font (#000000), never blue
                        assert color.endswith("000000"), (
                            f"Formula cell {sheet_name}!{cell.coordinate} has non-black color {color}"
                        )
                        black_formula_cells += 1
                        if "Loss-to-Profit" in val:
                            loss_to_profit_guards += 1
                    elif isinstance(val, (int, float)) and sheet_name != "Notes":
                        # Every literal extracted numeric cell on data sheets MUST be blue font (#0000FF)
                        assert color.endswith("0000FF"), (
                            f"Literal numeric cell {sheet_name}!{cell.coordinate} ({val}) is not blue: {color}"
                        )
                        blue_input_cells += 1

                    if cell.comment is not None:
                        comment_count += 1
                        assert "Source:" in cell.comment.text
                        assert "Confidence:" in cell.comment.text
                    if cell.hyperlink is not None:
                        hyperlink_count += 1

        assert blue_input_cells >= 40
        assert black_formula_cells >= 40
        assert comment_count >= 35
        assert hyperlink_count >= 25
        assert loss_to_profit_guards >= 10

        # 2. Verify native charts exist on Financials, Segments, and Cash Flow
        expected_charts = 2 if is_master else 1
        assert len(wb["Financials"]._charts) == expected_charts
        assert len(wb["Segments"]._charts) == expected_charts
        assert len(wb["Cash Flow"]._charts) == expected_charts

        # 3. Verify Key Business Metrics block lives at the bottom of Financials
        fin_labels = [
            str(wb["Financials"].cell(row=r, column=3).value or "")
            for r in range(1, wb["Financials"].max_row + 1)
        ]
        assert any("Stock-Based Compensation Expense" in lbl for lbl in fin_labels)


def test_apple_workbook_omits_undisclosed_fields_and_bridges_segments(tmp_path: Path) -> None:
    _, aapl, _, rep_aapl = _load_bundles_and_reports()
    aapl_xlsx = write_issuer_workbook(aapl, rep_aapl, tmp_path / "AAPL_FQ3_2024.xlsx")
    wb = load_workbook(aapl_xlsx, data_only=False)

    # Check Segments tab contains explicit Note 11 corporate reconciliation formula
    ws_seg = wb["Segments"]
    bridge_row = None
    for r in range(5, ws_seg.max_row + 1):
        lbl = str(ws_seg.cell(row=r, column=3).value or "")
        if "Consolidated Total (Reconciled Segment Bridge)" in lbl:
            bridge_row = r
            break
    assert bridge_row is not None
    bridge_formula = str(ws_seg.cell(row=bridge_row, column=9).value)
    assert bridge_formula.startswith("=") and "+SUM(" in bridge_formula

    # Check Cash Flow tab leaves 3M Current Quarter OCF & CapEx blank (None) for Apple
    ws_cf = wb["Cash Flow"]
    for r in range(5, ws_cf.max_row + 1):
        lbl = str(ws_cf.cell(row=r, column=3).value or "")
        if "Operating Cash Flow (" in lbl or "Gross CapEx (" in lbl:
            assert ws_cf.cell(row=r, column=5).value is None
            assert isinstance(ws_cf.cell(row=r, column=7).value, (int, float))

    # Check Notes tab logs intentionally omitted fields
    ws_notes = wb["Notes"]
    notes_col_d = [str(ws_notes.cell(row=r, column=4).value or "") for r in range(5, ws_notes.max_row + 1)]
    assert notes_col_d.count("OMITTED") >= 4
