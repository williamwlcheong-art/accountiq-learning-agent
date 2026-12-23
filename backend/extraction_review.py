"""Customer-scoped, source-backed allocation corrections and reusable labels."""
from __future__ import annotations

import asyncio
import json
import math
import re
from pathlib import Path
from functools import partial
from typing import Literal

import aiosqlite
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from auth import get_current_user
from db import get_db, get_confirmed_mappings
from document_identity import (
    document_identity_review,
    normalise_entity_name,
    save_identity_confirmation,
)
from ingestion import ALL_ROWS, persist_extraction
from financial_value_review import (
    ValueReviewRequest, calculation_value, has_value_reviews, load_value_review_rows,
    value_review_candidates,
)
from rule_extractor import BS_SYNS, CF_SYNS, PNL_SYNS, rule_based_extract

router = APIRouter(prefix="/wizard")
_KEYS = {"pnl": PNL_SYNS, "bs": BS_SYNS, "cf": CF_SYNS}


def _line_review_note(item: dict) -> str | None:
    if item.get("statement") != "cf":
        return None
    compact_label = re.sub(r"[^a-z0-9]", "", str(item.get("raw_label") or "").lower())
    if compact_label in {
        "cashgeneratedfromoperations",
        "cashgeneratedfromoperatingactivities",
    }:
        return (
            "This is often an intermediate subtotal before interest and tax paid. "
            "Keep it as a supporting line unless the source confirms it is the final "
            "net cash from operating activities."
        )
    return None


@router.get("/document/{document_id}/source")
async def document_source(document_id: int, db=Depends(get_db), user=Depends(get_current_user)):
    async with db.execute(
        "SELECT filepath, filename FROM documents WHERE id=? AND user_id=?",
        (document_id, user["id"]),
    ) as cur:
        row = await cur.fetchone()
    if not row or not Path(row["filepath"]).is_file():
        raise HTTPException(404, "Source document not found")
    is_pdf = Path(row["filename"]).suffix.lower() == ".pdf"
    return FileResponse(
        row["filepath"], filename=Path(row["filename"]).name,
        media_type="application/pdf" if is_pdf else "application/octet-stream",
        content_disposition_type="inline" if is_pdf else "attachment",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


class MappingChoice(BaseModel):
    line_index: int = Field(ge=0)
    canonical_key: str


class MappingReview(BaseModel):
    mappings: list[MappingChoice] = Field(min_length=1, max_length=100)


class CurrencyConfirmation(BaseModel):
    currency: Literal["NZD"]


class UnitConfirmation(BaseModel):
    unit: Literal["whole", "thousands", "millions"]


class DocumentIdentityConfirmation(BaseModel):
    company_id: int = Field(gt=0)
    source_entity_name: str = Field(min_length=2, max_length=160)
    relationship: Literal["same_business_other_name"]


async def _document(db, document_id, user_id, *, allow_failed=False):
    async with db.execute(
        "SELECT * FROM documents WHERE id=? AND user_id=?", (document_id, user_id)
    ) as cur:
        row = await cur.fetchone()
    if not row:
        raise HTTPException(404, "Document not found")
    if row["extraction_status"] != "done" and not (allow_failed and row["extraction_status"] == "failed"):
        raise HTTPException(409, "Wait for this financial statement to finish processing.")
    try:
        parsed = json.loads(row["raw_provider_response"] or "{}")
    except (TypeError, ValueError):
        parsed = {}
    return dict(row), parsed


@router.get("/document/{document_id}/line-items")
async def document_line_items(document_id: int, db=Depends(get_db), user=Depends(get_current_user)):
    document, parsed = await _document(db, document_id, user["id"], allow_failed=True)
    rows = await load_value_review_rows(db, document_id)
    value_reviews = value_review_candidates(document, parsed, rows)
    labels = {key: label for _, key, label in ALL_ROWS}
    currency_source = document.get("currency_source")
    if currency_source is None:
        currency_source = (
            "source_conflict" if parsed.get("currency_conflict")
            else "source_identified" if parsed.get("currency")
            else "unidentified"
        )
    source_currency = document.get("source_currency")
    if currency_source == "source_identified" and not source_currency:
        source_currency = parsed.get("currency")
    confirmed_currency = document.get("confirmed_currency")
    currency = (
        source_currency if currency_source == "source_identified"
        else confirmed_currency if currency_source == "user_confirmed"
        else None
    )
    unit_source = document.get("unit_source") or parsed.get("unit_source")
    if unit_source is None:
        unit_source = (
            "source_conflict" if parsed.get("unit_conflict")
            else "source_identified" if parsed.get("source_unit") or parsed.get("unit")
            else "unidentified"
        )
    source_unit = document.get("source_unit") or parsed.get("source_unit")
    if unit_source == "source_identified" and not source_unit:
        source_unit = parsed.get("unit")
    confirmed_unit = document.get("confirmed_unit") or parsed.get("confirmed_unit")
    unit = (
        source_unit if unit_source == "source_identified"
        else confirmed_unit if unit_source == "user_confirmed"
        else None
    )
    financial_value_warnings = parsed.get("financial_value_warnings")
    if not isinstance(financial_value_warnings, list):
        financial_value_warnings = []
    return {
        "document_id": document_id, "filename": document["filename"],
        "company_id": document["company_id"],
        "extraction_status": document["extraction_status"],
        "restorable_values": [
            {"row_id": row["id"], "label": row["source_text"] or row["row_key"], "period": row["period"],
             "value": row["value"], "original_value": row["review_original_value"],
             "unit": row.get("unit"), "currency": currency, "source_page": row.get("source_page")}
            for row in rows if row.get("review_original_value") is not None
        ] if document["extraction_status"] == "failed" else [],
        "currency": str(currency).upper() if currency else None,
        "currency_source": currency_source,
        "currency_confirmation_allowed": (
            currency is None
            and currency_source in {"unidentified", "legacy_unverified"}
            and bool(parsed.get("source_pages"))
        ),
        "unit": str(unit).lower() if unit else None,
        "unit_source": unit_source,
        "unit_conflict": unit_source == "source_conflict",
        "unit_confirmation_allowed": (
            unit is None
            and unit_source in {"unidentified", "legacy_unverified"}
            and bool(parsed.get("source_pages"))
        ),
        "review_available": bool(parsed.get("source_pages")),
        "value_review_candidates": value_reviews,
        "financial_value_warnings": [
            str(warning)
            for warning in financial_value_warnings
            if isinstance(warning, str) and warning.strip()
        ],
        "line_items": [
            {"line_index": i, **item, "review_note": _line_review_note(item)}
            for i, item in enumerate(parsed.get("line_items", []))
        ],
        "categories": {
            statement: [{"key": key, "label": labels.get(key, key.replace("_", " ").capitalize())} for key in keys]
            for statement, keys in _KEYS.items()
        },
    }


@router.post("/document/{document_id}/value-review")
async def review_document_value(
    document_id: int, review: ValueReviewRequest, db=Depends(get_db), user=Depends(get_current_user)
):
    """Record an owner's transcription while retaining the original extraction."""
    document, parsed = await _document(db, document_id, user["id"])
    if not review.confirmed_source:
        raise HTTPException(422, "Confirm that you checked the original PDF page and period.")
    if abs(review.source_value) > 1e15 or not math.isfinite(review.source_value):
        raise HTTPException(422, "Enter a finite source amount within 1 quadrillion source units.")
    rows = await load_value_review_rows(db, document_id)
    candidates = value_review_candidates(document, parsed, rows)
    candidate = next((item for item in candidates if item["row_id"] == review.row_id), None)
    if not candidate or candidate["review_original_value"] is not None:
        raise HTTPException(409, "This source row is unavailable or already reviewed. Refresh the source review.")
    if candidate["expected_value"] != review.expected_value:
        raise HTTPException(409, "The extracted amount has changed. Refresh the source review.")
    row = next(item for item in rows if item["id"] == review.row_id)
    value = calculation_value(row["statement"], row["row_key"], float(review.source_value))
    if value == row["value"]:
        raise HTTPException(422, "The amount is unchanged under the calculation sign convention.")
    async with db.execute(
        """UPDATE financial_rows SET review_original_value=value, value=?, value_review_reason=?,
                  value_reviewed_by=?, value_reviewed_at=datetime('now')
           WHERE id=? AND document_id=? AND value=? AND review_original_value IS NULL
             AND document_id IN (SELECT id FROM documents WHERE user_id=?)""",
        (value, review.reason, user["id"], review.row_id, document_id, review.expected_value, user["id"]),
    ) as cursor:
        if cursor.rowcount != 1:
            raise HTTPException(409, "The source row changed. Refresh the source review.")
    await db.commit()
    return {"row_id": review.row_id, "status": "reviewed"}


@router.delete("/document/{document_id}/value-review/{row_id}")
async def undo_document_value_review(
    document_id: int, row_id: int, db=Depends(get_db), user=Depends(get_current_user)
):
    await _document(db, document_id, user["id"], allow_failed=True)
    async with db.execute(
        """UPDATE financial_rows SET value=review_original_value, review_original_value=NULL,
                  value_review_reason=NULL, value_reviewed_by=NULL, value_reviewed_at=NULL
           WHERE id=? AND document_id=? AND review_original_value IS NOT NULL
             AND document_id IN (SELECT id FROM documents WHERE user_id=?)""",
        (row_id, document_id, user["id"]),
    ) as cursor:
        if cursor.rowcount != 1:
            raise HTTPException(404, "Reviewed source row not found.")
    await db.commit()
    return {"row_id": row_id, "status": "restored"}


@router.post("/document/{document_id}/currency-confirmation")
async def confirm_document_currency(
    document_id: int,
    confirmation: CurrencyConfirmation,
    db=Depends(get_db),
    user=Depends(get_current_user),
):
    document, parsed = await _document(db, document_id, user["id"])
    currency_source = document.get("currency_source")
    if currency_source is None:
        currency_source = (
            "source_conflict" if parsed.get("currency_conflict")
            else "source_identified" if parsed.get("currency")
            else "unidentified"
        )
    if currency_source == "source_conflict":
        raise HTTPException(
            409,
            "The source headings show more than one currency. Upload a complete statement pack in one currency instead of confirming it as NZD.",
        )
    if currency_source == "source_identified" or document.get("source_currency"):
        raise HTTPException(409, "The source already identifies this statement's currency and cannot be overridden here.")
    if not parsed.get("source_pages"):
        raise HTTPException(409, "Open the original statement before confirming its currency. Re-upload it if source review is unavailable.")
    await db.execute(
        """UPDATE documents SET confirmed_currency=?, currency_source='user_confirmed',
           updated_at=datetime('now') WHERE id=? AND user_id=?""",
        (confirmation.currency, document_id, user["id"]),
    )
    await db.commit()
    return {"document_id": document_id, "currency": confirmation.currency, "currency_source": "user_confirmed"}


@router.post("/document/{document_id}/unit-confirmation")
async def confirm_document_unit(
    document_id: int,
    confirmation: UnitConfirmation,
    db=Depends(get_db),
    user=Depends(get_current_user),
):
    document, parsed = await _document(db, document_id, user["id"])
    if await has_value_reviews(db, document_id):
        raise HTTPException(409, "Restore reviewed amounts before changing the statement scale.")
    unit_source = document.get("unit_source") or parsed.get("unit_source")
    if unit_source is None:
        unit_source = (
            "source_conflict" if parsed.get("unit_conflict")
            else "source_identified" if parsed.get("source_unit") or parsed.get("unit")
            else "unidentified"
        )
    if unit_source == "source_conflict":
        raise HTTPException(
            409,
            "The statement headings show different scales. Upload a complete statement pack with one consistent scale instead of confirming one scale for all figures.",
        )
    if unit_source == "source_identified" or document.get("source_unit"):
        raise HTTPException(409, "The source already identifies this statement's scale and cannot be overridden here.")
    if not parsed.get("source_pages"):
        raise HTTPException(409, "Open the original statement before confirming its scale. Re-upload it if source review is unavailable.")

    parsed["unit"] = confirmation.unit
    parsed["confirmed_unit"] = confirmation.unit
    parsed["unit_source"] = "user_confirmed"
    await db.execute(
        """UPDATE documents SET confirmed_unit=?, unit_source=?, raw_provider_response=?,
           updated_at=datetime('now') WHERE id=? AND user_id=?""",
        (confirmation.unit, "user_confirmed", json.dumps(parsed), document_id, user["id"]),
    )
    await db.execute(
        "UPDATE financial_rows SET unit=? WHERE document_id=? AND document_id IN (SELECT id FROM documents WHERE user_id=?)",
        (confirmation.unit, document_id, user["id"]),
    )
    await db.commit()
    return {"document_id": document_id, "unit": confirmation.unit, "unit_source": "user_confirmed"}


@router.post("/document/{document_id}/identity-confirmation")
async def confirm_document_identity(
    document_id: int,
    confirmation: DocumentIdentityConfirmation,
    db=Depends(get_db),
    user=Depends(get_current_user),
):
    """Record an owner-confirmed relationship between the statement and business."""
    document, parsed = await _document(db, document_id, user["id"])
    if int(document["company_id"]) != confirmation.company_id:
        raise HTTPException(404, "Statement not found for this business")
    async with db.execute(
        "SELECT name FROM companies WHERE id=? AND user_id=?",
        (confirmation.company_id, user["id"]),
    ) as cur:
        company = await cur.fetchone()
    if not company:
        raise HTTPException(404, "Business not found")

    review = document_identity_review(
        document_id=document_id,
        filename=document["filename"],
        company_id=confirmation.company_id,
        business_name=company["name"],
        parsed=parsed,
    )
    if review["status"] == "not_detected":
        raise HTTPException(
            409,
            "AccountIQ could not identify a legal entity near the cover or a financial-statement heading. Open the original statement and check that it belongs to the selected business.",
        )
    if normalise_entity_name(confirmation.source_entity_name) != normalise_entity_name(
        review["detected_entity_name"]
    ):
        raise HTTPException(
            409,
            "The detected statement name has changed. Refresh the source review and check the linked source location again.",
        )

    parsed = save_identity_confirmation(
        parsed,
        company_id=confirmation.company_id,
        business_name=company["name"],
        source_entity_name=review["detected_entity_name"],
        relationship=confirmation.relationship,
    )
    await db.execute(
        "UPDATE documents SET raw_provider_response=?, updated_at=datetime('now') WHERE id=? AND user_id=?",
        (json.dumps(parsed), document_id, user["id"]),
    )
    await db.commit()
    return document_identity_review(
        document_id=document_id,
        filename=document["filename"],
        company_id=confirmation.company_id,
        business_name=company["name"],
        parsed=parsed,
    )


@router.post("/document/{document_id}/mappings")
async def confirm_document_mappings(
    document_id: int, review: MappingReview, db=Depends(get_db), user=Depends(get_current_user)
):
    document, parsed = await _document(db, document_id, user["id"])
    if await has_value_reviews(db, document_id):
        raise HTTPException(409, "Restore reviewed amounts before reclassifying this statement, then review them again.")
    pages = parsed.get("source_pages")
    if not pages:
        raise HTTPException(409, "Re-upload this statement to enable source-line review.")
    items = parsed.get("line_items", [])
    validated = {}
    for choice in review.mappings:
        if choice.line_index >= len(items):
            raise HTTPException(422, "A selected source line is no longer available.")
        item = items[choice.line_index]
        statement = item["statement"]
        if choice.canonical_key != "ignore" and choice.canonical_key not in _KEYS.get(statement, {}):
            raise HTTPException(422, "Choose a category belonging to the same financial statement.")
        raw_label = item["raw_label"]
        norm = re.sub(r"[^a-z0-9]", "", raw_label.lower())
        key = (statement, item.get("section", ""), norm)
        if key in validated and validated[key][1] != choice.canonical_key:
            raise HTTPException(422, "The same label and accounting context cannot have conflicting categories.")
        validated[key] = (raw_label, choice.canonical_key)

    # Validate every choice before writing any learned mappings.
    for (statement, section, norm), (raw_label, canonical_key) in validated.items():
        await db.execute(
            """INSERT INTO confirmed_label_mappings
               (user_id, statement, section, normalised_label, raw_label, canonical_key, source_document_id)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(user_id, statement, section, normalised_label) DO UPDATE SET
               raw_label=excluded.raw_label, canonical_key=excluded.canonical_key,
               source_document_id=excluded.source_document_id, confirmed_at=datetime('now')""",
            (user["id"], statement, section, norm, raw_label, canonical_key, document_id),
        )
    mappings = await get_confirmed_mappings(db, user["id"])
    refreshed = await asyncio.get_running_loop().run_in_executor(
        None, partial(rule_based_extract, pages, confirmed_mappings=mappings)
    )
    if document.get("extraction_model") and not document["extraction_model"].startswith("rule_based"):
        # A local correction must not replace unrelated provider-extracted
        # figures, cash-flow statements, currency, units or narrative.
        compact = lambda label: re.sub(r"[^a-z0-9]", "", label.lower())
        selected_source_keys = set(validated)
        selected_label_names = {
            (statement, norm) for statement, _section, norm in validated
        }
        affected = {
            (statement, category) for (statement, _section, _norm), (_label, category) in validated.items()
            if category != "ignore"
        }
        for item in items:
            item_source_key = (
                item["statement"], item.get("section", ""), compact(item["raw_label"])
            )
            if item_source_key in selected_source_keys and item.get("canonical_key"):
                affected.add((item["statement"], item["canonical_key"]))
        original_rows = parsed.get("rows", [])
        for row in original_rows:
            if (row["statement"], compact(row.get("raw_label", ""))) in selected_label_names:
                affected.add((row["statement"], row["canonical_key"]))
        source_labels = {(item["statement"], compact(item["raw_label"])) for item in items}
        for row in original_rows:
            if (row["statement"], row["canonical_key"]) in affected and (row["statement"], compact(row.get("raw_label", ""))) not in source_labels:
                raise HTTPException(409, "This category combines AI-extracted source lines. Reconcile its source allocation before replacing the combined figure.")
        refreshed_items = {
            (
                item["statement"], item.get("section", ""), compact(item["raw_label"])
            ): item
            for item in refreshed.get("line_items", [])
        }
        for item in items:
            original_category = item.get("canonical_key")
            source_key = (
                item["statement"], item.get("section", ""), compact(item["raw_label"])
            )
            if (
                not original_category
                or (item["statement"], original_category) not in affected
                or source_key in selected_source_keys
            ):
                continue
            refreshed_item = refreshed_items.get(source_key)
            if not refreshed_item or refreshed_item.get("canonical_key") != original_category:
                raise HTTPException(
                    409,
                    "Another provider-extracted source line contributes to this category, but the source-text reader cannot reproduce it. Show and classify all source lines in this category before confirming, so a partial value does not replace the reported figure.",
                )
        source_unit = parsed.get("source_unit", parsed.get("unit"))
        if any(parsed.get(field, default) != refreshed.get(field, default) for field, default in (("currency", None),)) or source_unit != refreshed.get("unit"):
            raise HTTPException(409, "The source currency or units need reconciliation before applying this classification.")
        refreshed["rows"] = [row for row in original_rows if (row["statement"], row["canonical_key"]) not in affected] + [
            row for row in refreshed["rows"] if (row["statement"], row["canonical_key"]) in affected
        ]
        for field in ("narrative", "reporting_standard", "currency", "unit", "source_unit", "unit_conflict", "unit_source", "confirmed_unit"):
            if field in parsed:
                refreshed[field] = parsed[field]
    # Reclassification reruns the extractor. It redetects source-stated scale,
    # but cannot rediscover an owner's earlier confirmation from page text.
    # Preserve that confirmation for both rule-based and provider extraction.
    for field in ("unit", "source_unit", "unit_conflict", "unit_source", "confirmed_unit"):
        if field in parsed:
            refreshed[field] = parsed[field]
    refreshed["source_pages"] = pages
    refreshed["source_page_links_available"] = Path(document["filename"]).suffix.lower() == ".pdf"
    refreshed["review_basis"] = "Source text reclassified using customer-confirmed categories."
    await db.execute("DELETE FROM financial_rows WHERE document_id=?", (document_id,))
    await persist_extraction(db, document_id, document["company_id"], refreshed, document["entity_type"], None, commit=False)
    await db.execute(
        "UPDATE documents SET raw_provider_response=?, extraction_model=?, updated_at=datetime('now') WHERE id=? AND user_id=?",
        (json.dumps(refreshed), (document.get("extraction_model") or "rule_based").removesuffix("_reviewed") + "_reviewed", document_id, user["id"]),
    )
    await db.commit()
    return {"document_id": document_id, "confirmed_mappings": len(validated), "status": "done"}
