"""Owner-scoped business context and unapproved adjustment notes."""
import json
import sqlite3

import aiosqlite
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from auth import get_current_user
from db import get_db
from pilot import require_pilot_operator

router = APIRouter(prefix="/wizard/company")


class AdjustmentNote(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)

    label: str = Field(min_length=1, max_length=160)
    amount: float = Field(ge=-1e15, le=1e15)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    period: str = Field(min_length=1, max_length=80)
    rationale: str = Field(min_length=1, max_length=2000)

    @field_validator("amount", mode="before")
    @classmethod
    def reject_boolean_amount(cls, value):
        if isinstance(value, bool):
            raise ValueError("Enter a signed numeric amount.")
        return value


class BusinessProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    expected_version: int = Field(ge=0)
    sector: str = Field(default="", max_length=180)
    description: str = Field(default="", max_length=4000)
    products_services: str = Field(default="", max_length=4000)
    market_position: str = Field(default="", max_length=4000)
    management_overview: str = Field(default="", max_length=4000)
    adjustment_notes: list[AdjustmentNote] = Field(default_factory=list, max_length=20)


class BusinessCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=180)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        if not value.strip() or any(ord(char) < 32 for char in value):
            raise ValueError("Enter a business name without control characters.")
        return value


def _name_key(name: str) -> str:
    return " ".join(name.casefold().split())


async def resolve_workspace_business(db: aiosqlite.Connection, name: str, user_id: int) -> dict:
    """Resolve or create a business under the same lock for profiles and uploads."""
    await db.execute("BEGIN IMMEDIATE")
    try:
        async with db.execute("SELECT id, name FROM companies WHERE user_id=?", (user_id,)) as cursor:
            matches = [row for row in await cursor.fetchall() if _name_key(row["name"]) == _name_key(name)]
        if len(matches) > 1:
            raise HTTPException(409, "Several businesses have this name. Select the intended business in the workspace.")
        if matches:
            result = {"company_id": matches[0]["id"], "business_name": matches[0]["name"], "created": False}
        else:
            async with db.execute(
                "INSERT INTO companies (name, exchange, user_id) VALUES (?, 'Private', ?)", (name, user_id)
            ) as cursor:
                result = {"company_id": cursor.lastrowid, "business_name": name, "created": True}
        await db.commit()
        return result
    except sqlite3.IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, "A business with this name already exists. Check your workspace.") from exc
    except Exception:
        await db.rollback()
        raise


@router.post("")
async def create_workspace_business(
    body: BusinessCreate,
    db: aiosqlite.Connection = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    require_pilot_operator(current_user)
    return await resolve_workspace_business(db, body.name, current_user["id"])


async def _profile(db: aiosqlite.Connection, company_id: int, user_id: int) -> dict:
    async with db.execute(
        """SELECT id, name, sector, description, products_services, market_position,
                  management_overview, profile_adjustments_json, profile_version, profile_updated_at
           FROM companies WHERE id=? AND user_id=?""",
        (company_id, user_id),
    ) as cursor:
        row = await cursor.fetchone()
    if not row:
        raise HTTPException(404, "Business not found")
    try:
        notes = json.loads(row["profile_adjustments_json"] or "[]")
    except (TypeError, ValueError) as exc:
        raise HTTPException(500, "The saved business profile could not be read.") from exc
    return {
        "company_id": row["id"], "business_name": row["name"],
        "sector": row["sector"] or "", "description": row["description"] or "",
        "products_services": row["products_services"] or "",
        "market_position": row["market_position"] or "",
        "management_overview": row["management_overview"] or "",
        "adjustment_notes": notes, "version": row["profile_version"],
        "updated_at": row["profile_updated_at"],
    }


@router.get("/{company_id}/business-profile")
async def get_business_profile(
    company_id: int,
    db: aiosqlite.Connection = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    require_pilot_operator(current_user)
    return await _profile(db, company_id, current_user["id"])


@router.put("/{company_id}/business-profile")
async def save_business_profile(
    company_id: int,
    body: BusinessProfileUpdate,
    db: aiosqlite.Connection = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    require_pilot_operator(current_user)
    cursor = await db.execute(
        """UPDATE companies SET sector=?, description=?, products_services=?, market_position=?,
                  management_overview=?, profile_adjustments_json=?, profile_version=profile_version+1,
                  profile_updated_at=datetime('now')
           WHERE id=? AND user_id=? AND profile_version=?""",
        (body.sector, body.description, body.products_services, body.market_position,
         body.management_overview, json.dumps([note.model_dump() for note in body.adjustment_notes],
                                             allow_nan=False),
         company_id, current_user["id"], body.expected_version),
    )
    if cursor.rowcount != 1:
        await db.rollback()
        await _profile(db, company_id, current_user["id"])
        raise HTTPException(409, "This profile changed in another session. Reload the saved version before editing again.")
    result = await _profile(db, company_id, current_user["id"])
    await db.commit()
    return result
