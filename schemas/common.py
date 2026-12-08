"""Common provenance types, citation unwrappers, and Reducto JSON-schema builders."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any, Literal, get_args, get_origin

from pydantic import BaseModel, ConfigDict, Field, model_validator

PeriodScope = Literal[
    "Q_3M",
    "YTD_6M",
    "YTD_9M",
    "FY_12M",
    "TTM_12M",
    "POINT_IN_TIME",
    "FORWARD_Q_3M",
    "OTHER",
]

UnitScale = Literal[
    "usd_millions",
    "usd_billions",
    "usd_per_share",
    "shares_thousands",
    "shares_millions",
    "percent",
    "basis_points",
    "count",
    "text",
]


class BoundingBox(BaseModel):
    """Normalized [0.0, 1.0] Reducto bounding box on a 1-indexed PDF page."""

    model_config = ConfigDict(extra="ignore")

    left: float
    top: float
    width: float
    height: float
    page: int

    def as_tuple(self) -> tuple[float, float, float, float]:
        return (self.left, self.top, self.width, self.height)


def parse_decimal_value(raw: Any) -> Decimal | None:
    """Safely parse integers, floats, or financial formatted strings (including `(419)`) into Decimal."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, Decimal):
        return raw
    if isinstance(raw, int):
        return Decimal(raw)
    if isinstance(raw, float):
        return Decimal(str(raw))
    if isinstance(raw, str):
        s = raw.strip()
        if not s or s.lower() in {"null", "none", "n/a", "na", "-", "—", "–"}:
            return None
        negative = False
        if s.startswith("(") and s.endswith(")"):
            negative = True
            s = s[1:-1].strip()
        s = re.sub(r"[$€£,%+\s,]", "", s)
        if not s:
            return None
        try:
            val = Decimal(s)
            return -val if negative and val > 0 else val
        except InvalidOperation:
            return None
    return None


def _extract_first_citation_meta(citations: Any) -> dict[str, Any]:
    """Pull `(raw_text, page, bbox, confidence, numerical_confidence)` from Reducto's citations list."""
    if not isinstance(citations, list) or not citations:
        return {}

    first = citations[0]
    if not isinstance(first, dict):
        return {}

    bbox_obj = first.get("bbox")
    if not isinstance(bbox_obj, dict):
        parent = first.get("parentBlock") or first.get("parent_block")
        if isinstance(parent, dict) and isinstance(parent.get("bbox"), dict):
            bbox_obj = parent["bbox"]

    page: int | None = None
    bbox_tuple: tuple[float, float, float, float] | None = None
    if isinstance(bbox_obj, dict):
        raw_page = bbox_obj.get("page") or first.get("page")
        if isinstance(raw_page, (int, float)):
            page = int(raw_page)
        if all(k in bbox_obj for k in ("left", "top", "width", "height")):
            try:
                bbox_tuple = (
                    float(bbox_obj["left"]),
                    float(bbox_obj["top"]),
                    float(bbox_obj["width"]),
                    float(bbox_obj["height"]),
                )
            except (TypeError, ValueError):
                bbox_tuple = None
    elif isinstance(first.get("page"), (int, float)):
        page = int(first["page"])

    raw_text = first.get("content") or first.get("text")
    confidence = first.get("confidence")

    # V3 Extract puts numerical confidence at granular_confidence.extract_confidence
    num_conf = first.get("numerical_confidence")
    if num_conf is None and isinstance(first.get("granular_confidence"), dict):
        gran = first["granular_confidence"]
        num_conf = gran.get("extract_confidence")
        if num_conf is None:
            num_conf = gran.get("parse_confidence")

    if num_conf is not None:
        try:
            num_conf = float(num_conf)
        except (TypeError, ValueError):
            num_conf = None

    return {
        "raw_text": str(raw_text).strip() if raw_text is not None else None,
        "page": page,
        "bbox": bbox_tuple,
        "confidence": confidence,
        "numerical_confidence": num_conf,
    }


def unwrap_cited_payload(raw_json: Any, top_level_citations: Any = None) -> Any:
    """Recursively normalize Reducto `{value, citations}` leaves (or paired citation trees)
    into flat `{value, raw_text, page, bbox, confidence, numerical_confidence}` dicts.
    """
    if isinstance(raw_json, dict):
        # Case 1: Inline Reducto V3 citation leaf {"value": ..., "citations": [...]}
        if "citations" in raw_json and "value" in raw_json and isinstance(raw_json["citations"], list):
            inner_val = raw_json["value"]
            citations_list = raw_json["citations"]
            if isinstance(inner_val, (dict, list)):
                return unwrap_cited_payload(inner_val, None)
            meta = _extract_first_citation_meta(citations_list)
            return {
                "value": inner_val,
                "raw_text": meta.get("raw_text"),
                "page": meta.get("page"),
                "bbox": meta.get("bbox"),
                "confidence": meta.get("confidence"),
                "numerical_confidence": meta.get("numerical_confidence"),
            }

        # Case 2: Already unwrapped CitedNumber / CitedText dict
        if "value" in raw_json and any(
            k in raw_json for k in ("raw_text", "bbox", "numerical_confidence", "page")
        ):
            return raw_json

        # Case 3: Regular nested object
        out: dict[str, Any] = {}
        for k, v in raw_json.items():
            sub_cit = top_level_citations.get(k) if isinstance(top_level_citations, dict) else None
            out[k] = unwrap_cited_payload(v, sub_cit)
        return out

    if isinstance(raw_json, list):
        out_list = []
        for idx, item in enumerate(raw_json):
            sub_cit = (
                top_level_citations[idx]
                if isinstance(top_level_citations, list) and idx < len(top_level_citations)
                else None
            )
            out_list.append(unwrap_cited_payload(item, sub_cit))
        return out_list

    # Case 4: Scalar paired with top-level citations list (legacy ExtractResponse shape)
    if isinstance(top_level_citations, list) and top_level_citations:
        meta = _extract_first_citation_meta(top_level_citations)
        return {
            "value": raw_json,
            "raw_text": meta.get("raw_text"),
            "page": meta.get("page"),
            "bbox": meta.get("bbox"),
            "confidence": meta.get("confidence"),
            "numerical_confidence": meta.get("numerical_confidence"),
        }

    return raw_json


class CitedNumber(BaseModel):
    """Decimal numeric metric paired with Reducto page & bounding-box provenance."""

    model_config = ConfigDict(extra="ignore")

    value: Decimal | None = None
    raw_text: str | None = None
    page: int | None = None
    bbox: tuple[float, float, float, float] | None = None
    confidence: str | float | None = None
    numerical_confidence: float | None = None

    @model_validator(mode="before")
    @classmethod
    def _coerce_input(cls, data: Any) -> Any:
        if data is None:
            return {"value": None}
        if isinstance(data, cls):
            return data
        if isinstance(data, (int, float, Decimal, str)):
            return {"value": parse_decimal_value(data)}
        if isinstance(data, dict):
            if "citations" in data and "value" in data:
                data = unwrap_cited_payload(data)
            coerced = dict(data)
            coerced["value"] = parse_decimal_value(coerced.get("value"))
            raw_bbox = coerced.get("bbox")
            if isinstance(raw_bbox, dict) and all(
                k in raw_bbox for k in ("left", "top", "width", "height")
            ):
                if coerced.get("page") is None and raw_bbox.get("page") is not None:
                    coerced["page"] = int(raw_bbox["page"])
                coerced["bbox"] = (
                    float(raw_bbox["left"]),
                    float(raw_bbox["top"]),
                    float(raw_bbox["width"]),
                    float(raw_bbox["height"]),
                )
            return coerced
        return {"value": None}


class CitedText(BaseModel):
    """String field paired with Reducto page & bounding-box provenance."""

    model_config = ConfigDict(extra="ignore")

    value: str | None = None
    raw_text: str | None = None
    page: int | None = None
    bbox: tuple[float, float, float, float] | None = None
    confidence: str | float | None = None
    numerical_confidence: float | None = None

    @model_validator(mode="before")
    @classmethod
    def _coerce_input(cls, data: Any) -> Any:
        if data is None:
            return {"value": None}
        if isinstance(data, cls):
            return data
        if isinstance(data, (str, int, float, Decimal)):
            s = str(data).strip()
            return {"value": s if s else None}
        if isinstance(data, dict):
            if "citations" in data and "value" in data:
                data = unwrap_cited_payload(data)
            coerced = dict(data)
            val = coerced.get("value")
            if val is not None:
                s = str(val).strip()
                coerced["value"] = s if s and s.lower() not in {"null", "none"} else None
            raw_bbox = coerced.get("bbox")
            if isinstance(raw_bbox, dict) and all(
                k in raw_bbox for k in ("left", "top", "width", "height")
            ):
                if coerced.get("page") is None and raw_bbox.get("page") is not None:
                    coerced["page"] = int(raw_bbox["page"])
                coerced["bbox"] = (
                    float(raw_bbox["left"]),
                    float(raw_bbox["top"]),
                    float(raw_bbox["width"]),
                    float(raw_bbox["height"]),
                )
            return coerced
        return {"value": None}


def _annotation_contains_cited_type(ann: Any) -> bool:
    if ann in (CitedNumber, CitedText):
        return True
    for arg in get_args(ann):
        if _annotation_contains_cited_type(arg):
            return True
    return False


def _annotation_is_list_of_scalars(ann: Any) -> bool:
    origin = get_origin(ann)
    if origin is list:
        args = get_args(ann)
        if args and not _annotation_contains_cited_type(args[0]):
            inner = args[0]
            if isinstance(inner, type) and issubclass(inner, BaseModel):
                return False
            return True
    return False


class ReductoBaseModel(BaseModel):
    """Base model that unwraps Reducto `{value, citations}` wrappers on plain scalar metadata fields
    while preserving full provenance on `CitedNumber` and `CitedText` fields.
    """

    model_config = ConfigDict(extra="ignore")

    @model_validator(mode="before")
    @classmethod
    def _unwrap_plain_scalar_fields(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        if "citations" in data and "value" in data and isinstance(data["value"], dict):
            data = data["value"]

        cleaned = dict(data)
        for field_name, field_info in cls.model_fields.items():
            if field_name not in cleaned:
                continue
            val = cleaned[field_name]
            ann = field_info.annotation
            if _annotation_contains_cited_type(ann):
                continue
            if isinstance(val, dict) and "value" in val and (
                "citations" in val or "raw_text" in val or "bbox" in val or "page" in val
            ):
                # Only unwrap if the target field itself is not a nested ReductoBaseModel
                inner = val["value"]
                if not isinstance(inner, dict):
                    cleaned[field_name] = False if (inner is None and ann is bool) else inner
            elif val is None and ann is bool:
                cleaned[field_name] = False
            elif isinstance(val, list) and _annotation_is_list_of_scalars(ann):
                cleaned[field_name] = [
                    item["value"]
                    if isinstance(item, dict)
                    and "value" in item
                    and ("citations" in item or "raw_text" in item)
                    else item
                    for item in val
                ]
        return cleaned


class CitedHighlight(ReductoBaseModel):
    """Factual qualitative highlight or contingency item with citation provenance."""

    category: str = Field(
        description="Short factual category tag (e.g., 'AWS Customer Agreements', 'Cloud Regions', 'Product Launch', 'Media Viewership', 'Dividend Policy', 'Tax Contingency', 'Regulatory Contingency')."
    )
    summary: CitedText = Field(
        description="Concise, atomic factual statement with exact names, dates, or numbers from the filing. NEVER copy promotional superlatives ('fastest ever', 'record-breaking', 'biggest in over a decade', 'world's largest'), SEC safe-harbor disclaimers, seasonality boilerplate, or 'the Company believes' opinion sentences."
    )


def to_reducto_extract_schema(model_cls: type[BaseModel]) -> dict[str, Any]:
    """Compile a Pydantic v2 schema into a clean JSON Schema for Reducto `extract.run`.

    Replaces `CitedNumber` references with scalar `number | null` and `CitedText` references
    with scalar `string | null` so Reducto's native citation engine wraps every leaf with
    `{value, citations: [{bbox, page, content, granular_confidence}]}` automatically.
    """
    raw_schema = model_cls.model_json_schema()
    defs = raw_schema.pop("$defs", {})

    def _resolve(node: Any) -> Any:
        if not isinstance(node, dict):
            return node

        if "$ref" in node:
            ref_name = node["$ref"].split("/")[-1]
            desc = node.get("description")
            if ref_name == "CitedNumber":
                out: dict[str, Any] = {"type": ["number", "null"]}
                if desc:
                    out["description"] = desc
                return out
            if ref_name == "CitedText":
                out = {"type": ["string", "null"]}
                if desc:
                    out["description"] = desc
                return out
            target = defs.get(ref_name, {})
            merged = _resolve(dict(target))
            if desc:
                merged["description"] = desc
            return merged

        if "anyOf" in node and isinstance(node["anyOf"], list):
            non_null = [b for b in node["anyOf"] if b != {"type": "null"}]
            has_null = len(non_null) < len(node["anyOf"])
            if len(non_null) == 1:
                resolved_inner = _resolve(non_null[0])
                if isinstance(resolved_inner, dict):
                    if has_null and "type" in resolved_inner:
                        t = resolved_inner["type"]
                        if isinstance(t, str) and t != "null":
                            resolved_inner = dict(resolved_inner)
                            resolved_inner["type"] = [t, "null"]
                    if "description" in node and "description" not in resolved_inner:
                        resolved_inner = dict(resolved_inner)
                        resolved_inner["description"] = node["description"]
                    return resolved_inner

        cleaned: dict[str, Any] = {}
        for k, v in node.items():
            if k in {"title", "default"}:
                continue
            if k == "properties" and isinstance(v, dict):
                cleaned[k] = {pk: _resolve(pv) for pk, pv in v.items()}
            elif k == "items":
                cleaned[k] = _resolve(v)
            elif isinstance(v, list) and k in {"anyOf", "oneOf", "allOf"}:
                cleaned[k] = [_resolve(x) for x in v]
            else:
                cleaned[k] = v
        return cleaned

    return _resolve(raw_schema)
