"""End-to-end LP Quarterly Earnings Automation Pipeline orchestrator.

Executes:
  Classify -> Parse-Once (`r-1`) -> Cited `jobid://` Extract -> Decimal Accounting Validation
  -> Annotated Visual Audit PDFs -> Institutional Excel Workbooks.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from schemas import DocumentExtractionBundle
from src.annotate_pdf import generate_annotated_audit_pdf
from src.client import ReductoPipelineClient, extract_document_bundle
from src.config import PipelineConfig, load_config
from src.excel_writer import write_issuer_workbook, write_master_comp_workbook
from src.validate import BundleValidationReport, validate_bundle

console = Console()


def _workbook_filename_for_bundle(bundle: DocumentExtractionBundle) -> str:
    tkr = bundle.classification.ticker.upper()
    lbl = bundle.classification.primary_quarter_label.upper()
    if "FISCAL" in lbl:
        for q in ("Q1", "Q2", "Q3", "Q4"):
            if q in lbl:
                yr = next((tok for tok in lbl.split() if tok.isdigit() and len(tok) == 4), "2024")
                return f"{tkr}_F{q}_{yr}.xlsx"
    for q in ("Q1", "Q2", "Q3", "Q4"):
        if q in lbl:
            yr = next((tok for tok in lbl.split() if tok.isdigit() and len(tok) == 4), "2024")
            return f"{tkr}_{q}_{yr}.xlsx"
    return f"{tkr}_Earnings.xlsx"


def run_pipeline(
    config: PipelineConfig,
    *,
    use_cache: bool = True,
    offline_fixtures: bool = False,
    save_fixtures: bool = True,
) -> tuple[list[DocumentExtractionBundle], dict[str, BundleValidationReport], list[Path]]:
    """Run the full pipeline across configured portfolio filings and emit all deliverables."""
    pdf_specs = [
        ("amzn", config.amzn_pdf_path),
        ("aapl", config.aapl_pdf_path),
    ]

    bundles: list[DocumentExtractionBundle] = []
    reports: dict[str, BundleValidationReport] = {}
    generated_files: list[Path] = []

    client: ReductoPipelineClient | None = None
    if not offline_fixtures:
        client = ReductoPipelineClient(config)

    for slug, pdf_path in pdf_specs:
        fixture_path = config.fixtures_dir / f"{slug}_extracted.json"
        if offline_fixtures:
            raw_json = json.loads(fixture_path.read_text(encoding="utf-8"))
            bundle = DocumentExtractionBundle.model_validate(raw_json)
        else:
            assert client is not None
            bundle = extract_document_bundle(
                client,
                pdf_path,
                parse_model=config.parse_model,
                deep_extract=False,
                use_cache=use_cache,
            )
            if save_fixtures:
                config.fixtures_dir.mkdir(parents=True, exist_ok=True)
                fixture_path.write_text(
                    json.dumps(bundle.model_dump(mode="json"), indent=2),
                    encoding="utf-8",
                )

        tkr = bundle.classification.ticker.upper()
        report = validate_bundle(bundle)
        bundles.append(bundle)
        reports[tkr] = report

        # 1. Visual Audit PDF
        audited_pdf_path = config.out_dir / f"{tkr}_Audited.pdf"
        box_stats = generate_annotated_audit_pdf(pdf_path, bundle, audited_pdf_path)
        generated_files.append(audited_pdf_path)

        # 2. Single-Issuer Institutional Excel Workbook
        wb_path = config.out_dir / _workbook_filename_for_bundle(bundle)
        write_issuer_workbook(bundle, report, wb_path)
        generated_files.append(wb_path)

        counts = report.counts_by_status()
        console.print(
            f"[bold green]✓[/bold green] [bold]{tkr}[/bold] ({bundle.classification.primary_quarter_label}) | "
            f"Checks: PASS={counts['PASS']} DERIVED={counts['DERIVED']} "
            f"EXPLAINED={counts['EXPLAINED_VARIANCE']} FAIL={counts['FAIL']} | "
            f"PDF Highlights={box_stats['total']} -> [cyan]{wb_path.name}[/cyan]"
        )

    # 3. Master Multi-Issuer Comparable Workbook
    master_path = config.out_dir / "LP_Portfolio_Comp_Master.xlsx"
    write_master_comp_workbook(bundles, reports, master_path)
    generated_files.append(master_path)

    # 4. Structured Validation Report JSON
    val_json_path = config.out_dir / "validation_report.json"
    val_payload = {
        ticker: rep.model_dump(mode="json") for ticker, rep in reports.items()
    }
    val_json_path.write_text(json.dumps(val_payload, indent=2), encoding="utf-8")
    generated_files.append(val_json_path)

    _print_summary_table(bundles, reports, client.credits_used if client else None)
    return bundles, reports, generated_files


def _print_summary_table(
    bundles: list[DocumentExtractionBundle],
    reports: dict[str, BundleValidationReport],
    session_credits: object | None,
) -> None:
    tbl = Table(title="Reducto LP Quarterly Earnings Pipeline — Reconciliation Summary")
    tbl.add_column("Issuer", style="bold")
    tbl.add_column("Filing Type")
    tbl.add_column("Primary Period")
    tbl.add_column("PASS", justify="right", style="green")
    tbl.add_column("DERIVED", justify="right", style="cyan")
    tbl.add_column("EXPLAINED", justify="right", style="yellow")
    tbl.add_column("FAIL", justify="right", style="red")
    tbl.add_column("Parse Job ID")

    for b in bundles:
        tkr = b.classification.ticker.upper()
        c = reports[tkr].counts_by_status()
        tbl.add_row(
            f"{b.classification.company_name} ({tkr})",
            b.classification.document_type,
            b.classification.primary_quarter_label,
            str(c["PASS"]),
            str(c["DERIVED"]),
            str(c["EXPLAINED_VARIANCE"]),
            str(c["FAIL"]),
            b.provenance.parse_job_id,
        )

    console.print(tbl)
    if session_credits is not None:
        console.print(f"[dim]Live session credits consumed this run: {session_credits}[/dim]")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Reducto LP Quarterly Earnings Pipeline.")
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Force fresh Reducto API calls instead of reusing local SHA-256 job caches.",
    )
    parser.add_argument(
        "--offline-fixtures",
        action="store_true",
        help="Build audit PDFs and Excel workbooks offline from tests/fixtures/*.json without API calls.",
    )
    args = parser.parse_args()

    cfg = load_config(require_api_key=not args.offline_fixtures)
    _, reports, _ = run_pipeline(
        cfg,
        use_cache=not args.no_cache,
        offline_fixtures=args.offline_fixtures,
    )
    total_fails = sum(r.fail_count for r in reports.values())
    if total_fails > 0:
        raise SystemExit(f"Accounting validation failed with {total_fails} FAIL check(s).")


if __name__ == "__main__":
    main()
