"""PyMuPDF visual audit PDF generator (`out/{TICKER}_Audited.pdf`).

Draws color-coded bounding-box highlights and interactive hover popup annotations for
every Reducto-extracted CitedNumber and CitedText using 1-indexed normalized coordinates.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import pymupdf as fitz

from schemas import CitedNumber, CitedText, DocumentExtractionBundle

HighlightRole = Literal["verified", "variance", "guidance_kpi"]

ROLE_COLORS_RGB: dict[HighlightRole, tuple[float, float, float]] = {
    "verified": (0x16 / 255.0, 0xA3 / 255.0, 0x4A / 255.0),      # Green #16A34A
    "variance": (0xD9 / 255.0, 0x77 / 255.0, 0x06 / 255.0),      # Amber #D97706
    "guidance_kpi": (0x25 / 255.0, 0x63 / 255.0, 0xEB / 255.0),  # Blue  #2563EB
}

ROLE_TITLES: dict[HighlightRole, str] = {
    "verified": "Reducto Verified (Primary Tie-Out)",
    "variance": "Reducto Reconciled Variance / Footnote",
    "guidance_kpi": "Reducto Guidance & Operational KPI",
}

VARIANCE_PATH_KEYWORDS = (
    "segment_operating_income_reconciliation",
    "disclosed_total_segment_operating_income",
    "cfs_ending_cash_and_restricted_cash",
    "restricted_marketable_securities",
    "restricted_securities_footnote",
    "headline_",
    "footnote_total_term_debt",
)

GUIDANCE_KPI_PATH_KEYWORDS = (
    "guidance.",
    "operational_kpis",
    "qualitative_highlights",
    "off_balance_sheet_purchase_obligations",
)


def _classify_role(field_path: str) -> HighlightRole:
    if any(k in field_path for k in VARIANCE_PATH_KEYWORDS):
        return "variance"
    if any(k in field_path for k in GUIDANCE_KPI_PATH_KEYWORDS):
        return "guidance_kpi"
    return "verified"


def _collect_cited_leaves(
    node: Any,
    prefix: str = "",
) -> list[tuple[str, CitedNumber | CitedText, HighlightRole]]:
    found: list[tuple[str, CitedNumber | CitedText, HighlightRole]] = []
    if isinstance(node, (CitedNumber, CitedText)):
        if node.value is not None and node.page is not None and node.bbox is not None:
            found.append((prefix, node, _classify_role(prefix)))
        return found

    if hasattr(node, "model_fields"):
        for fname in node.model_fields:
            child = getattr(node, fname)
            sub_prefix = f"{prefix}.{fname}" if prefix else fname
            found.extend(_collect_cited_leaves(child, sub_prefix))
    elif isinstance(node, list):
        for idx, item in enumerate(node):
            label = (
                getattr(item, "segment_name", None)
                or getattr(item, "category_name", None)
                or getattr(item, "line_label", None)
                or getattr(item, "metric_name", None)
                or getattr(item, "label", None)
                or getattr(item, "variant_name", None)
                or str(idx)
            )
            sub_prefix = f"{prefix}[{label}]"
            found.extend(_collect_cited_leaves(item, sub_prefix))
    elif isinstance(node, dict):
        for k, v in node.items():
            sub_prefix = f"{prefix}.{k}" if prefix else str(k)
            found.extend(_collect_cited_leaves(v, sub_prefix))
    return found


def generate_annotated_audit_pdf(
    source_pdf_path: Path,
    bundle: DocumentExtractionBundle,
    output_pdf_path: Path,
) -> dict[str, int]:
    """Render an annotated audit PDF with color-coded bounding boxes and hover metadata."""
    leaves = _collect_cited_leaves(bundle)
    output_pdf_path.parent.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(source_pdf_path)
    counts: dict[str, int] = {"verified": 0, "variance": 0, "guidance_kpi": 0, "total": 0}
    seen_boxes: set[tuple[int, int, int, int, int, str]] = set()

    try:
        for field_path, cited, role in leaves:
            assert cited.page is not None and cited.bbox is not None
            page_idx = cited.page - 1  # Reducto bbox.page is 1-indexed; PyMuPDF is 0-indexed
            if page_idx < 0 or page_idx >= len(doc):
                continue

            left, top, width, height = cited.bbox
            if width <= 0 or height <= 0:
                continue

            page = doc[page_idx]
            pw, ph = page.rect.width, page.rect.height
            x0 = max(0.0, left * pw - 1.5)
            y0 = max(0.0, top * ph - 1.5)
            x1 = min(pw, (left + width) * pw + 1.5)
            y1 = min(ph, (top + height) * ph + 1.5)
            rect = fitz.Rect(x0, y0, x1, y1)

            dedup_key = (page_idx, round(x0), round(y0), round(x1), round(y1), field_path)
            if dedup_key in seen_boxes:
                continue
            seen_boxes.add(dedup_key)

            rgb = ROLE_COLORS_RGB[role]
            annot = page.add_rect_annot(rect)
            annot.set_colors(stroke=rgb, fill=rgb)
            annot.set_border(width=1.2)
            annot.set_opacity(0.28)

            conf_str = (
                f"{cited.numerical_confidence:.3f}"
                if cited.numerical_confidence is not None
                else str(cited.confidence or "n/a")
            )
            snippet = (cited.raw_text or str(cited.value))[:180]
            annot.set_info(
                title=ROLE_TITLES[role],
                content=(
                    f"Field: {field_path}\n"
                    f"Extracted Value: {cited.value}\n"
                    f"Confidence: {conf_str}\n"
                    f"Page: {cited.page}\n"
                    f"Source Snippet: {snippet}"
                ),
            )
            annot.update()

            counts[role] += 1
            counts["total"] += 1

        doc.save(output_pdf_path, garbage=3, deflate=True)
    finally:
        doc.close()

    return counts
