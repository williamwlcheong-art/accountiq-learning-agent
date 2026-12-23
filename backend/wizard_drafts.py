"""Private, resumable report preparation; no financial facts are stored in the browser."""
import json
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from auth import get_current_user
from db import get_db
from financial_scenario_report import normalise_financial_scenario_payload

router = APIRouter(prefix="/wizard")


def _business_name_key(name: str) -> str:
    normalized = " ".join(name.casefold().split())
    return f"name:{normalized}"


def _load_content(row):
    if not row:
        return None
    try:
        content = json.loads(row["content"])
        content.pop("write_id", None)
        content["draft_revision"] = row["save_sequence"] + 1
        return content
    except (TypeError, ValueError):
        raise HTTPException(500, "The saved application could not be read. Contact support.")


class AnnualPnlConfirmation(BaseModel):
    period: str = Field(min_length=1, max_length=80)
    label: str = Field(min_length=1, max_length=160)


class WizardDraft(BaseModel):
    version: Literal[1] = 1
    step: Literal["upload", "processing", "financial-review", "report-type", "intake", "interview", "status"]
    business_name: str = Field(default="", max_length=250)
    company_id: int | None = Field(default=None, gt=0)
    document_ids: list[int] = Field(default_factory=list, max_length=50)
    report_type: Literal["valuation_advisory", "bank_credit_paper"] | None = None
    report_id: int | None = Field(default=None, gt=0)
    intake_drafts: dict = Field(default_factory=dict)
    overrides: dict[str, int] = Field(default_factory=dict)
    confirmed_annual_pnl_periods: list[AnnualPnlConfirmation] = Field(default_factory=list, max_length=100)
    financial_scenario: dict | None = None
    expected_revision: int | None = Field(default=None, ge=0, exclude=True)
    previous_name_revision: int | None = Field(default=None, ge=0, exclude=True)
    write_id: UUID | None = None

    @field_validator("financial_scenario")
    @classmethod
    def validate_monthly_timing_edits(cls, value):
        checkpoints = (value or {}).get("checkpoints", [])
        if not isinstance(checkpoints, list) or len(checkpoints) > 3:
            raise ValueError("Save up to three scenario checkpoints.")
        names = set()
        for checkpoint in checkpoints:
            if not isinstance(checkpoint, dict) or set(checkpoint) != {
                "name", "basis_signature", "values", "calculation_payload"
            }:
                raise ValueError("Invalid scenario checkpoint.")
            name = checkpoint["name"]
            signature = checkpoint["basis_signature"]
            values = checkpoint["values"]
            if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60 or name.strip().casefold() in names:
                raise ValueError("Checkpoint names must be unique and contain 1 to 60 characters.")
            names.add(name.strip().casefold())
            if not isinstance(signature, str) or not 1 <= len(signature) <= 12000:
                raise ValueError("Invalid checkpoint statement basis.")
            if (not isinstance(values, dict) or len(values) > 160
                    or any(not isinstance(key, str) or len(key) > 100
                           or not isinstance(text, str) or len(text) > 100
                           for key, text in values.items())):
                raise ValueError("Invalid checkpoint inputs.")
            try:
                normalise_financial_scenario_payload(checkpoint["calculation_payload"])
            except (ValueError, TypeError) as exc:
                raise ValueError("Invalid checkpoint calculation inputs.") from exc
            if len(json.dumps(checkpoint).encode()) > 40_000:
                raise ValueError("Scenario checkpoint is too large.")
        edits = (value or {}).get("monthly_timing_edits")
        if edits is None:
            return value
        keys = {"cash_flow_from_operations", "cash_flow_from_investing", "cash_flow_from_financing"}
        if not isinstance(edits, list) or len(edits) != 3:
            raise ValueError("Monthly timing edits must contain three years.")
        for year in edits:
            if not isinstance(year, list) or len(year) != 12:
                raise ValueError("Monthly timing edits must contain twelve months per year.")
            for month in year:
                if (not isinstance(month, dict) or set(month) != keys
                        or any(not isinstance(text, str) or len(text) > 32 for text in month.values())):
                    raise ValueError("Monthly timing edits must contain bounded text entries for each activity.")
        return value


@router.get("/draft")
async def load_draft(
    company_id: int | None = Query(None, gt=0),
    business_name: str | None = Query(None, max_length=250),
    new_application: bool = Query(False),
    db=Depends(get_db),
    user=Depends(get_current_user),
):
    """Load the requested business application, or the latest one by default."""
    if company_id:
        async with db.execute(
            "SELECT id FROM companies WHERE id=? AND user_id=?",
            (company_id, user["id"]),
        ) as cur:
            if not await cur.fetchone():
                raise HTTPException(404, "Business not found")
        draft_key = f"company:{company_id}"
    elif business_name is not None and business_name.strip():
        clean_name = business_name.strip()
        async with db.execute(
            """SELECT id FROM companies WHERE user_id=? AND lower(name)=lower(?)
               ORDER BY CASE WHEN exchange='Private' THEN 0 ELSE 1 END, id DESC LIMIT 1""",
            (user["id"], clean_name),
        ) as cur:
            company = await cur.fetchone()
        draft_key = (
            f"company:{company['id']}" if company
            else _business_name_key(clean_name)
        )
    elif new_application:
        draft_key = "default"
    else:
        async with db.execute(
            """SELECT content, save_sequence FROM wizard_draft_items WHERE user_id=?
               ORDER BY save_sequence DESC, updated_at DESC, rowid DESC LIMIT 1""",
            (user["id"],),
        ) as cur:
            row = await cur.fetchone()
        return _load_content(row)

    async with db.execute(
        "SELECT content, save_sequence FROM wizard_draft_items WHERE user_id=? AND draft_key=?",
        (user["id"], draft_key),
    ) as cur:
        row = await cur.fetchone()
    return _load_content(row)


@router.put("/draft")
async def save_draft(draft: WizardDraft, db=Depends(get_db), user=Depends(get_current_user)):
    content = draft.model_dump_json()
    if len(content.encode()) > 200_000:
        raise HTTPException(422, "The saved answers are too long. Shorten any large pasted text.")
    if draft.company_id:
        async with db.execute("SELECT id FROM companies WHERE id=? AND user_id=?", (draft.company_id, user["id"])) as cur:
            if not await cur.fetchone():
                raise HTTPException(404, "Business not found")
    for document_id in set(draft.document_ids):
        async with db.execute("SELECT id FROM documents WHERE id=? AND company_id=? AND user_id=?", (document_id, draft.company_id, user["id"])) as cur:
            if not await cur.fetchone():
                raise HTTPException(404, "Statement not found")
    if draft.report_id:
        async with db.execute("SELECT id FROM reports WHERE id=? AND company_id=? AND user_id=?", (draft.report_id, draft.company_id, user["id"])) as cur:
            if not await cur.fetchone():
                raise HTTPException(404, "Report not found")
    if draft.company_id:
        draft_key = f"company:{draft.company_id}"
    elif draft.business_name.strip():
        draft_key = _business_name_key(draft.business_name)
    else:
        draft_key = "default"
    # Serialize the revision check and write across concurrent browser sessions.
    await db.execute("BEGIN IMMEDIATE")
    async with db.execute("SELECT save_sequence, content FROM wizard_draft_items WHERE user_id=? AND draft_key=?",
                          (user["id"], draft_key)) as cur:
        existing = await cur.fetchone()
    current_revision = existing["save_sequence"] + 1 if existing else 0
    if draft.expected_revision is not None and draft.expected_revision != current_revision:
        # A response can be lost after commit. Repeating the identical write
        # returns its revision without changing a later session's data.
        if draft.write_id and existing and json.loads(existing["content"]) == json.loads(content):
            await db.rollback()
            return {"saved": True, "draft_revision": current_revision}
        await db.rollback()
        raise HTTPException(409, "This application was saved in another session. Reload the saved version before editing further.")
    await db.execute(
        """INSERT INTO wizard_draft_items (user_id, draft_key, content, save_sequence)
           VALUES (?, ?, ?, (SELECT COALESCE(MAX(save_sequence), 0) + 1
                              FROM wizard_draft_items WHERE user_id=?))
           ON CONFLICT(user_id, draft_key) DO UPDATE SET
             content=excluded.content, updated_at=datetime('now'), save_sequence=excluded.save_sequence""",
        (user["id"], draft_key, content, user["id"]),
    )
    if draft.company_id and draft.business_name.strip():
        name_key = _business_name_key(draft.business_name)
        if draft.expected_revision is None:
            await db.execute("DELETE FROM wizard_draft_items WHERE user_id=? AND draft_key=?", (user["id"], name_key))
        elif draft.previous_name_revision is not None:
            await db.execute("DELETE FROM wizard_draft_items WHERE user_id=? AND draft_key=? AND save_sequence=?",
                             (user["id"], name_key, draft.previous_name_revision - 1))
    async with db.execute("SELECT save_sequence FROM wizard_draft_items WHERE user_id=? AND draft_key=?",
                          (user["id"], draft_key)) as cur:
        revision = (await cur.fetchone())["save_sequence"]
    await db.commit()
    return {"saved": True, "draft_revision": revision + 1}
