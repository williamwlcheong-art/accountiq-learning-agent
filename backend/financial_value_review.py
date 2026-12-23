"""Explicit, reversible transcription reviews of unambiguous PDF source rows."""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictFloat, StrictInt

from financial_reconciliation import normalise_financial_period
from ingestion import _normalize_signs

ReviewReason = Literal["transcription", "decimal_separator", "sign"]


class ValueReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    row_id: StrictInt = Field(gt=0)
    expected_value: StrictFloat | StrictInt
    source_value: StrictFloat | StrictInt
    reason: ReviewReason
    confirmed_source: StrictBool


def calculation_value(statement: str, key: str, value: float) -> float:
    """Use the same sign convention as ingestion, in the original source unit."""
    row = {"canonical_key": key, "values": {"period": value}}
    return _normalize_signs([row])[0]["values"]["period"]


def value_review_candidates(document: dict, parsed: dict, rows: list[dict]) -> list[dict]:
    """Offer only one-to-one, page-linked PDF readings. Aggregates stay locked."""
    pages = parsed.get("source_pages")
    items = parsed.get("line_items")
    if (Path(str(document.get("filename") or "")).suffix.lower() != ".pdf"
            or not Path(str(document.get("filepath") or "")).is_file()
            or not parsed.get("source_page_links_available") or not isinstance(pages, list)
            or not isinstance(items, list)
            or document.get("currency_source") not in {"source_identified", "user_confirmed"}
            or document.get("unit_source") not in {"source_identified", "user_confirmed"}
            or not (document.get("confirmed_currency") if document.get("currency_source") == "user_confirmed"
                    else document.get("source_currency"))):
        return []
    counts = Counter(
        (row["statement"], row["row_key"], normalise_financial_period(row["period"]))
        for row in rows
    )
    source_items = defaultdict(list)
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("values"), dict):
            continue
        for period, value in item["values"].items():
            if value is not None:
                source_items[(item.get("statement"), item.get("canonical_key"), period)].append(item)
    result = []
    for row in rows:
        statement, key, period = row["statement"], row["row_key"], row["period"]
        if counts[(statement, key, normalise_financial_period(period))] != 1:
            continue
        page = row.get("source_page")
        label = str(row.get("source_text") or "").strip()
        if (not isinstance(page, int) or not 1 <= page <= len(pages) or not label or ";" in label
                or row.get("unit") not in {"whole", "thousands", "millions"}):
            continue
        matching = source_items[(statement, key, period)]
        if len(matching) != 1:
            continue
        item = matching[0]
        if item.get("source_page") != page or str(item.get("raw_label") or "").strip() != label:
            continue
        raw = item["values"][period]
        if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(raw):
            continue
        original = row.get("review_original_value")
        expected = original if original is not None else row.get("value")
        if expected is None or not math.isfinite(expected) or not math.isclose(
            calculation_value(statement, key, raw), expected, rel_tol=1e-12, abs_tol=1e-9
        ):
            continue
        result.append({
            "row_id": row["id"], "statement": statement, "label": label, "period": period,
            "source_page": page, "unit": row.get("unit"),
            "currency": (document.get("confirmed_currency") if document.get("currency_source") == "user_confirmed"
                         else document.get("source_currency")),
            "extracted_source_value": raw, "expected_value": row.get("value"),
            "review_original_value": original, "reason": row.get("value_review_reason"),
            "reviewed_at": row.get("value_reviewed_at"),
        })
    return result


def value_review_fingerprint(rows: list[dict]) -> str:
    """Bind report intake to the reviewed source values and their provenance."""
    fields = ("id", "document_id", "statement", "row_key", "period", "value",
              "review_original_value", "value_review_reason", "value_reviewed_by", "value_reviewed_at")
    reviews = [{field: row.get(field) for field in fields} for row in rows
               if row.get("review_original_value") is not None]
    reviews.sort(key=lambda row: (row["document_id"], row["id"]))
    return hashlib.sha256(json.dumps(reviews, sort_keys=True, allow_nan=False).encode()).hexdigest()


async def load_value_review_rows(db, document_id: int) -> list[dict]:
    async with db.execute(
        """SELECT id, document_id, statement, row_key, period, source_text, source_page, value,
                  unit, review_original_value, value_review_reason, value_reviewed_by, value_reviewed_at
           FROM financial_rows WHERE document_id=? ORDER BY id""", (document_id,)
    ) as cursor:
        return [dict(row) for row in await cursor.fetchall()]


async def has_value_reviews(db, document_id: int) -> bool:
    async with db.execute(
        "SELECT 1 FROM financial_rows WHERE document_id=? AND review_original_value IS NOT NULL LIMIT 1",
        (document_id,),
    ) as cursor:
        return await cursor.fetchone() is not None


async def selected_value_review_fingerprint(db, document_ids: list[int], user_id: int) -> str:
    if not document_ids:
        return value_review_fingerprint([])
    placeholders = ",".join("?" for _ in document_ids)
    async with db.execute(
        f"""SELECT fr.id, fr.document_id, fr.statement, fr.row_key, fr.period, fr.value,
                   fr.review_original_value, fr.value_review_reason, fr.value_reviewed_by, fr.value_reviewed_at
            FROM financial_rows fr JOIN documents d ON d.id=fr.document_id
            WHERE d.user_id=? AND fr.document_id IN ({placeholders})
              AND fr.review_original_value IS NOT NULL""", (user_id, *document_ids)
    ) as cursor:
        return value_review_fingerprint([dict(row) for row in await cursor.fetchall()])


def value_review_disclosures(rows: list[dict]) -> list[str]:
    reasons = {"transcription": "text or OCR transcription", "decimal_separator": "decimal separator",
               "sign": "sign transcription"}
    warnings = []
    for row in rows:
        review = row.get("value_review")
        if not isinstance(review, dict):
            continue
        warnings.append(
            f"Source transcription limitation: the owner confirmed a {reasons.get(review.get('reason'), 'transcription')} "
            f"correction for {row.get('row_label')} ({row.get('period')}) in "
            f"{row.get('source_filename')}, PDF page {row.get('source_page')}. "
            f"The extracted calculation amount was {review['original']:,.2f}; the reviewed amount is "
            f"{review['corrected']:,.2f}, in {row.get('currency') or 'unidentified currency'} "
            f"{review.get('unit') or 'unidentified units'} using calculation sign conventions. "
            "The original PDF remains the source and the transcription has not been independently verified."
        )
    return warnings
