"""Private, manually operated pilot: payment evidence and review-bound delivery.

No payments are taken and no messages are sent here. A release is bound to the
report, its research and stored intake; regenerating any of them invalidates it.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from datetime import datetime, timezone
from typing import Literal

import aiosqlite
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field, StrictBool

from auth import require_admin
from db import get_db
import payments as payment_service
from pilot_client_summary import (
    ClientSummary, render_client_summary, suggested_evidence, summary_fingerprint, validate_summary_glyphs,
)

router = APIRouter(tags=["private pilot"])
CHECKS = {
    "financials": "Source years, reconciliation and financial classifications checked",
    "adjustments": "Owner inputs and earnings adjustments confirmed or clearly limited",
    "assumptions": "Valuation assumptions, sensitivity and source claims reviewed",
    "document": "Entire final PDF, practical summary and limitations reviewed",
    "engagement": "Client identity, engagement scope and reviewer authority confirmed",
}


def pilot_mode_enabled() -> bool:
    return os.getenv("ACCOUNTIQ_PILOT_MODE", "false").strip().lower() in {"true", "1", "yes"}


def registration_available() -> bool:
    """Public account creation is opt-in; E2E mode is isolated test-only access."""
    if pilot_mode_enabled():
        return False
    configured = os.getenv("ACCOUNTIQ_SELF_REGISTRATION_ENABLED", "false").strip().lower() in {
        "true", "1", "yes", "on"
    }
    test_mode = os.getenv("ACCOUNTIQ_E2E_MODE", "false").strip().lower() in {
        "true", "1", "yes", "on"
    }
    return configured or test_mode


def require_pilot_operator(user: dict) -> None:
    if pilot_mode_enabled() and not user.get("is_admin"):
        raise HTTPException(403, "The private pilot is operated by AccountIQ. Self-service intake is not open.")


async def enrol_report(db: aiosqlite.Connection, report_id: int) -> None:
    if pilot_mode_enabled():
        await db.execute("INSERT OR IGNORE INTO pilot_reviews (report_id) VALUES (?)", (report_id,))


async def _snapshot(db, report_id: int) -> dict:
    async with db.execute("""SELECT r.*, c.name FROM reports r
        JOIN companies c ON c.id=r.company_id WHERE r.id=?""", (report_id,)) as cur:
        row = await cur.fetchone()
    if not row:
        raise HTTPException(404, "Report not found")
    result = dict(row)
    async with db.execute("SELECT answers, source_document_ids FROM report_intake WHERE report_id=? ORDER BY id DESC LIMIT 1", (report_id,)) as cur:
        intake = await cur.fetchone()
    result["intake"] = dict(intake) if intake else {}
    version = {key: result.get(key) for key in ("content", "research_evidence", "intake", "name", "generation_mode", "demo_mode", "report_type", "completed_at")}
    result["fingerprint"] = hashlib.sha256(json.dumps(version, sort_keys=True).encode()).hexdigest()
    return result


async def delivery_state(db, report_id: int) -> str:
    async with db.execute("SELECT * FROM pilot_reviews WHERE report_id=?", (report_id,)) as cur:
        review = await cur.fetchone()
    if not review:
        return "standard"
    report = await _snapshot(db, report_id)
    if (report["status"] == "done" and review["state"] == "released"
            and review["approved_fingerprint"] == report["fingerprint"]
            and _approved_summary(review, report["fingerprint"]) is not None
            and review["payment_status"] in {"confirmed", "waived"}):
        return "released"
    return "awaiting_review"


def _stored_summary(review, report_fingerprint: str):
    if not review["client_summary"] or review["summary_report_fingerprint"] != report_fingerprint:
        return None
    try:
        summary = ClientSummary.model_validate_json(review["client_summary"])
    except ValueError:
        return None
    digest = summary_fingerprint(summary.model_dump(), report_fingerprint)
    return summary, digest


def _approved_summary(review, report_fingerprint: str):
    stored = _stored_summary(review, report_fingerprint)
    return stored[0] if stored and stored[1] == review["approved_summary_fingerprint"] else None


async def enforce_release(db, report_id: int) -> None:
    if await delivery_state(db, report_id) == "awaiting_review":
        raise HTTPException(403, "This report is awaiting operator review and release.")


async def delivery_snapshot(db, report_id: int, *, owner_id: int | None = None) -> dict:
    """Freeze the inputs and approval in one read transaction before rendering.

    The renderer must consume this returned snapshot, never reread newer content
    after checking approval. A later hold blocks subsequent requests; it cannot
    recall an already authorised response in flight.
    """
    await db.execute("SAVEPOINT report_delivery")
    try:
        report = await _snapshot(db, report_id)
        if owner_id is not None and report["user_id"] != owner_id:
            raise HTTPException(404, "Report not found")
        if report["status"] != "done":
            raise HTTPException(400, f"Report is not ready yet (status: {report['status']})")
        async with db.execute("SELECT * FROM pilot_reviews WHERE report_id=?", (report_id,)) as cur:
            review = await cur.fetchone()
        if review:
            if not (review["state"] == "released" and review["approved_fingerprint"] == report["fingerprint"]
                    and review["payment_status"] in {"confirmed", "waived"}
                    and _approved_summary(review, report["fingerprint"]) is not None):
                raise HTTPException(403, "This report is awaiting operator review and release.")
            report["pilot_release_checked"] = True
            report["approved_client_summary"] = _approved_summary(review, report["fingerprint"]).model_dump()
            report["summary_reviewed_at"] = review["reviewed_at"]
    except BaseException:
        await db.execute("ROLLBACK TO report_delivery")
        await db.execute("RELEASE report_delivery")
        raise
    await db.execute("RELEASE report_delivery")
    return report


async def is_pilot_report(db, report_id: int) -> bool:
    async with db.execute("SELECT report_id FROM pilot_reviews WHERE report_id=?", (report_id,)) as cur:
        return await cur.fetchone() is not None


async def _review(db, report_id: int):
    async with db.execute("SELECT * FROM pilot_reviews WHERE report_id=?", (report_id,)) as cur:
        row = await cur.fetchone()
    if not row:
        raise HTTPException(404, "Pilot report not found")
    return dict(row)


async def _audit(db, report_id, user_id, action, detail):
    await db.execute("INSERT INTO pilot_events (report_id, operator_id, action, detail) VALUES (?, ?, ?, ?)",
                     (report_id, user_id, action, json.dumps(detail)))


@router.get("/pilot/config")
async def config():
    checkout_enabled = payment_service.checkout_is_enabled()
    test_checkout = os.getenv("ACCOUNTIQ_E2E_MODE", "").lower() in {"true", "1", "yes", "on"}
    stripe_key = os.getenv("STRIPE_SECRET_KEY", "").strip()
    return {
        "operator_only": pilot_mode_enabled(),
        "registration_available": registration_available(),
        "offer_status": "active" if checkout_enabled else "draft",
        "payments_live": checkout_enabled and stripe_key.startswith(("sk_live_", "rk_live_")),
        "payments_enabled": checkout_enabled,
        "checkout_available": checkout_enabled or test_checkout,
        "test_checkout": test_checkout,
    }


@router.get("/admin/pilot/reports")
async def queue(before_report_id: int | None = Query(default=None, ge=1),
                limit: int = Query(default=100, ge=1, le=100),
                search: str = Query(default="", max_length=120),
                payment: Literal["all", "unconfirmed", "confirmed", "waived"] = "all",
                db=Depends(get_db), user=Depends(require_admin)):
    term = search.strip()
    report_id_text = term.removeprefix("#")
    async with db.execute("""SELECT r.id, r.report_type, r.status, r.generation_mode, r.created_at,
        c.name, p.payment_status, p.state, p.reviewed_at, p.delivered_at
        FROM pilot_reviews p JOIN reports r ON r.id=p.report_id JOIN companies c ON c.id=r.company_id
        WHERE (? IS NULL OR r.id < ?)
          AND (? = '' OR instr(lower(c.name), lower(?)) > 0 OR CAST(r.id AS TEXT) = ?)
          AND (? = 'all' OR p.payment_status = ?)
        ORDER BY r.id DESC LIMIT ?""", (before_report_id, before_report_id, term, term,
                                        report_id_text, payment, payment, limit + 1)) as cur:
        reports = [dict(row) for row in await cur.fetchall()]
    has_more = len(reports) > limit
    reports = reports[:limit]
    for report in reports:
        report["delivery_status"] = await delivery_state(db, report["id"])
    return {"reports": reports, "checks": CHECKS, "operator_only": pilot_mode_enabled(),
            "next_before_report_id": reports[-1]["id"] if has_more else None}


@router.get("/admin/pilot/reports/{report_id}")
async def detail(report_id: int, db=Depends(get_db), user=Depends(require_admin)):
    review = await _review(db, report_id)
    report = await _snapshot(db, report_id)
    async with db.execute("SELECT operator_id, action, detail, created_at FROM pilot_events WHERE report_id=? ORDER BY id", (report_id,)) as cur:
        events = [dict(row) for row in await cur.fetchall()]
    stored = _stored_summary(review, report["fingerprint"])
    return {"report": {key: value for key, value in report.items() if key not in {"content", "research_evidence"}},
            "suggested_evidence": suggested_evidence(report["content"]) if (
                report["report_type"] == "valuation_advisory" and report["status"] == "done"
                and not report["demo_mode"] and report["generation_mode"] in {"evidence", "provider"}
            ) else None,
            "client_summary": stored[0].model_dump() if stored else None,
            "summary_fingerprint": stored[1] if stored else None,
            "review": review, "events": events, "checks": CHECKS, "delivery_status": await delivery_state(db, report_id)}


class SummaryRecord(BaseModel):
    fingerprint: str = Field(min_length=64, max_length=64)
    previous_summary_fingerprint: str | None = Field(default=None, min_length=64, max_length=64)
    summary: ClientSummary


async def _render_checked_summary(summary, report, report_id, reviewed_at):
    try:
        return await asyncio.to_thread(
            render_client_summary, summary, business=report["name"], report_id=report_id,
            report_fingerprint=report["fingerprint"], reviewed_at=reviewed_at,
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/admin/pilot/reports/{report_id}/client-summary")
async def save_client_summary(report_id: int, body: SummaryRecord, db=Depends(get_db), user=Depends(require_admin)):
    await db.execute("BEGIN IMMEDIATE")
    review = await _review(db, report_id)
    report = await _snapshot(db, report_id)
    if report["status"] != "done" or report["fingerprint"] != body.fingerprint:
        raise HTTPException(409, "Refresh the completed report before saving its client summary.")
    stored = _stored_summary(review, report["fingerprint"])
    if (stored[1] if stored else None) != body.previous_summary_fingerprint:
        raise HTTPException(409, "The client summary changed. Refresh and review the saved version before editing.")
    try:
        validate_summary_glyphs(body.summary, report["name"])
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    await _render_checked_summary(body.summary, report, report_id, "2000-01-01T00:00:00.000000+00:00")
    summary = body.summary.model_dump()
    digest = summary_fingerprint(summary, body.fingerprint)
    await db.execute("""UPDATE pilot_reviews SET client_summary=?, summary_report_fingerprint=?,
        approved_summary_fingerprint=NULL, state='awaiting_review', approved_fingerprint=NULL, delivered_at=NULL
        WHERE report_id=?""", (json.dumps(summary, ensure_ascii=False), body.fingerprint, report_id))
    await _audit(db, report_id, user["id"], "client_summary_saved", {"summary_fingerprint": digest})
    await db.commit()
    return {"summary_fingerprint": digest, "delivery_status": "awaiting_review"}


class PaymentRecord(BaseModel):
    status: str = Field(pattern="^(confirmed|waived)$")
    reference: str = Field(min_length=3, max_length=180)
    amount_minor: int = Field(ge=0, le=100_000_000, strict=True)
    note: str = Field(min_length=20, max_length=2000)


@router.post("/admin/pilot/reports/{report_id}/payment")
async def record_payment(report_id: int, body: PaymentRecord, db=Depends(get_db), user=Depends(require_admin)):
    await db.execute("BEGIN IMMEDIATE")
    await _review(db, report_id)
    if (body.status == "confirmed" and body.amount_minor <= 0) or (body.status == "waived" and body.amount_minor != 0):
        raise HTTPException(422, "Record a positive settled NZD total, or zero for an explicitly authorised waiver.")
    if not body.reference.strip() or len(body.note.strip()) < 20:
        raise HTTPException(422, "A payment reference and meaningful verification note are required.")
    await db.execute("""UPDATE pilot_reviews SET payment_status=?, payment_reference=?, amount_minor=?, payment_note=?,
        state='awaiting_review', approved_fingerprint=NULL, delivered_at=NULL WHERE report_id=?""",
        (body.status, body.reference.strip(), body.amount_minor, body.note.strip(), report_id))
    await _audit(db, report_id, user["id"], "payment_recorded", body.model_dump())
    await db.commit()
    return {"payment_status": body.status, "currency": "NZD", "delivery_status": "awaiting_review"}


class ReleaseRecord(BaseModel):
    fingerprint: str = Field(min_length=64, max_length=64)
    summary_fingerprint: str = Field(min_length=64, max_length=64)
    checks: dict[str, StrictBool]
    note: str = Field(min_length=30, max_length=4000)


@router.post("/admin/pilot/reports/{report_id}/release")
async def release(report_id: int, body: ReleaseRecord, db=Depends(get_db), user=Depends(require_admin)):
    await db.execute("BEGIN IMMEDIATE")
    review = await _review(db, report_id)
    report = await _snapshot(db, report_id)
    if report["status"] != "done" or report["demo_mode"] or report["generation_mode"] not in {"evidence", "provider"}:
        raise HTTPException(409, "Only a completed evidence or provider report can be released. Demo reports cannot be released.")
    if report["fingerprint"] != body.fingerprint:
        raise HTTPException(409, "The report changed. Reopen and review the current version before releasing it.")
    if review["payment_status"] not in {"confirmed", "waived"}:
        raise HTTPException(409, "Record verified payment or an explicitly authorised waiver first.")
    stored = _stored_summary(review, report["fingerprint"])
    if stored is None or stored[1] != body.summary_fingerprint:
        raise HTTPException(409, "Save and review the client summary for this report version before release.")
    if (review["state"] == "released" and review["approved_fingerprint"] == body.fingerprint
            and review["approved_summary_fingerprint"] == body.summary_fingerprint):
        raise HTTPException(409, "This version is already released. Check the operator history.")
    if set(body.checks) != set(CHECKS) or not all(body.checks.values()) or len(body.note.strip()) < 30:
        raise HTTPException(422, "Complete every review check and record a substantive reviewer note.")
    now = datetime.now(timezone.utc).isoformat()
    await _render_checked_summary(stored[0], report, report_id, now)
    await db.execute("""UPDATE pilot_reviews SET state='released', approved_fingerprint=?, reviewed_by=?, reviewed_at=?,
        review_note=?, approved_summary_fingerprint=?, delivered_at=NULL WHERE report_id=?""",
        (body.fingerprint, user["id"], now, body.note.strip(), body.summary_fingerprint, report_id))
    await _audit(db, report_id, user["id"], "released", body.model_dump())
    await db.commit()
    return {"delivery_status": "released", "notification_sent": False, "delivery_method": "manual"}


class OperatorNote(BaseModel):
    note: str = Field(min_length=20, max_length=2000)


class DeliveryRecord(OperatorNote):
    fingerprint: str = Field(min_length=64, max_length=64)
    summary_fingerprint: str = Field(min_length=64, max_length=64)


@router.post("/admin/pilot/reports/{report_id}/hold")
async def hold(report_id: int, body: OperatorNote, db=Depends(get_db), user=Depends(require_admin)):
    await db.execute("BEGIN IMMEDIATE")
    await _review(db, report_id)
    await db.execute("UPDATE pilot_reviews SET state='awaiting_review', approved_fingerprint=NULL, delivered_at=NULL WHERE report_id=?", (report_id,))
    await _audit(db, report_id, user["id"], "held", body.model_dump())
    await db.commit()
    return {"delivery_status": "awaiting_review"}


@router.post("/admin/pilot/reports/{report_id}/delivered")
async def delivered(report_id: int, body: DeliveryRecord, db=Depends(get_db), user=Depends(require_admin)):
    await db.execute("BEGIN IMMEDIATE")
    review = await _review(db, report_id)
    report = await _snapshot(db, report_id)
    if await delivery_state(db, report_id) != "released":
        raise HTTPException(403, "This report is awaiting operator review and release.")
    if (body.fingerprint != report["fingerprint"]
            or body.summary_fingerprint != review["approved_summary_fingerprint"]):
        raise HTTPException(409, "The released version changed. Refresh and verify the delivered files before recording delivery.")
    if review["delivered_at"]:
        raise HTTPException(409, "Delivery is already recorded for this release. Check the operator history.")
    if len(body.note.strip()) < 20:
        raise HTTPException(422, "Record the recipient, channel, date and follow-up in a meaningful delivery note.")
    now = datetime.now(timezone.utc).isoformat()
    await db.execute("UPDATE pilot_reviews SET delivered_at=? WHERE report_id=?", (now, report_id))
    await _audit(db, report_id, user["id"], "manual_delivery_recorded", body.model_dump())
    await db.commit()
    return {"delivered_at": now, "notification_sent": False}


@router.get("/admin/pilot/reports/{report_id}/view")
async def preview(report_id: int, db=Depends(get_db), user=Depends(require_admin)):
    import main
    await _review(db, report_id)
    row = await _snapshot(db, report_id)
    if row["status"] != "done":
        raise HTTPException(409, "Wait for report generation to finish.")
    html = await asyncio.to_thread(main._build_report_view, row, json.loads(row["intake"].get("answers", "{}")))
    banner = '<div style="padding:18px;background:#fff1e8;color:#802d00;font-weight:bold">OPERATOR PREVIEW — review and release are required before client delivery.</div>'
    return HTMLResponse(html.body.decode().replace("<body>", "<body>" + banner), headers={"Cache-Control": "no-store"})


@router.get("/admin/pilot/reports/{report_id}/pdf")
async def preview_pdf(report_id: int, db=Depends(get_db), user=Depends(require_admin)):
    import main
    await _review(db, report_id)
    row = await _snapshot(db, report_id)
    if row["status"] != "done":
        raise HTTPException(409, "Wait for report generation to finish.")
    response = await main._build_report_pdf(row, json.loads(row["intake"].get("answers", "{}")), operator_preview=True)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Disposition"] = f'inline; filename="unreleased-report-{report_id}.pdf"'
    return response


@router.get("/admin/pilot/reports/{report_id}/released-pdf")
async def released_pdf(report_id: int, db=Depends(get_db), user=Depends(require_admin)):
    import main
    await _review(db, report_id)
    row = await delivery_snapshot(db, report_id)
    response = await main._build_report_pdf(row, json.loads(row["intake"].get("answers", "{}")))
    response.headers["Cache-Control"] = "no-store"
    return response


@router.get("/admin/pilot/reports/{report_id}/client-summary-preview")
async def preview_client_summary(report_id: int, db=Depends(get_db), user=Depends(require_admin)):
    review = await _review(db, report_id)
    report = await _snapshot(db, report_id)
    stored = _stored_summary(review, report["fingerprint"])
    if stored is None:
        raise HTTPException(409, "Save a client summary for the current report version first.")
    pdf = await _render_checked_summary(stored[0], report, report_id, None)
    return Response(pdf, media_type="application/pdf", headers={"Cache-Control": "no-store"})


@router.get("/admin/pilot/reports/{report_id}/released-client-summary")
async def released_client_summary(report_id: int, db=Depends(get_db), user=Depends(require_admin)):
    await _review(db, report_id)
    report = await delivery_snapshot(db, report_id)
    summary = ClientSummary.model_validate(report["approved_client_summary"])
    pdf = await _render_checked_summary(summary, report, report_id, report["summary_reviewed_at"])
    return Response(pdf, media_type="application/pdf", headers={
        "Cache-Control": "no-store",
        "Content-Disposition": f'attachment; filename="client-summary-{report_id}.pdf"',
    })


@router.get("/admin/pilot/reports/{report_id}/released-handoff")
async def released_handoff(report_id: int, db=Depends(get_db), user=Depends(require_admin)):
    """Package the report and client summary from one approved snapshot."""
    import main

    await _review(db, report_id)
    report = await delivery_snapshot(db, report_id)
    summary = ClientSummary.model_validate(report["approved_client_summary"])
    summary_pdf = await _render_checked_summary(summary, report, report_id, report["summary_reviewed_at"])
    response = await main._build_report_pdf(report, json.loads(report["intake"].get("answers", "{}")))
    try:
        def package():
            output = BytesIO()
            files = {
                f"valuation-report-{report_id}.pdf": Path(response.path).read_bytes(),
                f"client-summary-{report_id}.pdf": summary_pdf,
            }
            manifest = [
                "AccountIQ reviewed valuation handoff",
                f"Report ID: {report_id}",
                f"Summary reviewed at: {report['summary_reviewed_at']}",
                "",
                "Files and SHA-256 checksums",
                *[f"{name}  {hashlib.sha256(content).hexdigest()}" for name, content in files.items()],
                "",
                "Read the summary with the full report and its scope and limitations.",
                "Use the agreed secure delivery channel for this bundle.",
            ]
            with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
                for name, content in files.items():
                    archive.writestr(name, content)
                archive.writestr("handoff-manifest.txt", "\n".join(manifest) + "\n")
            return output.getvalue()

        bundle = await asyncio.to_thread(package)
    finally:
        if response.background is not None:
            await response.background()
    return Response(bundle, media_type="application/zip", headers={
        "Cache-Control": "no-store",
        "Content-Disposition": f'attachment; filename="accountiq-handoff-{report_id}.zip"',
    })
