"""Release/security regressions use labelled synthetic report fixtures."""
import json
import os
import stat

import aiosqlite
import pytest

import main
from pilot import CHECKS
from test_pdf_delivery import _register_and_seed_report


@pytest.mark.parametrize(("value", "expected"), [
    (3000, "NZD 3,000"), (4453.64, "NZD 4,453.64"),
    (-0.5, "NZD (0.50)"), (0, "NZD 0"),
])
def test_scenario_replay_preserves_balance_check_precision(value, expected):
    from scripts.verify_pilot import scenario_check_amount

    assert scenario_check_amount(value) == expected


def test_source_to_report_verifier_keeps_nested_artifacts_private(tmp_path, monkeypatch):
    from scripts import verify_pilot

    output = tmp_path / "synthetic-verification"

    def create_artifacts(
        path,
        *,
        include_scanned_fx_effect=False,
        scenario_opening_balance_difference_nzd=0.0,
        valuation_date="2026-11-28",
        valuation_industry=None,
        industry_rationale=None,
        scenario_funding_case=False,
        scenario_year_specific_funding=False,
        scenario_year_specific_operations=False,
        scenario_year_specific_repayments=False,
        scenario_year_specific_working_capital=False,
        scenario_year_specific_tax_interest=False,
        verify_source_transcription=False,
        verify_financed_valuation=False,
        verify_valuation_working_capital=False,
    ):
        assert valuation_date == "2026-12-08"
        assert valuation_industry == "Business & Consumer Services"
        assert industry_rationale == "Fictional workshop services."
        assert scenario_funding_case is True
        assert scenario_year_specific_funding is True
        assert scenario_year_specific_operations is True
        assert scenario_year_specific_repayments is True
        assert scenario_year_specific_working_capital is True
        assert scenario_year_specific_tax_interest is True
        assert verify_source_transcription is True
        assert verify_financed_valuation is True
        assert verify_valuation_working_capital is True
        path.mkdir(mode=0o700)
        data = path / "data"
        data.mkdir()
        (data / "accounts.pdf").write_bytes(b"synthetic only")
        return path

    monkeypatch.setattr(verify_pilot, "_run_with_private_output", create_artifacts)
    previous_umask = os.umask(0o022)
    try:
        result = verify_pilot.run(output, valuation_date="2026-12-08",
                                  valuation_industry="Business & Consumer Services",
                                  industry_rationale="Fictional workshop services.", scenario_funding_case=True,
                                  scenario_year_specific_funding=True, scenario_year_specific_operations=True,
                                  scenario_year_specific_repayments=True, scenario_year_specific_working_capital=True,
                                  scenario_year_specific_tax_interest=True,
                                  verify_source_transcription=True, verify_financed_valuation=True,
                                  verify_valuation_working_capital=True)
    finally:
        os.umask(previous_umask)

    assert result == output
    assert stat.S_IMODE(output.stat().st_mode) == 0o700
    assert stat.S_IMODE((output / "data").stat().st_mode) == 0o700
    assert stat.S_IMODE((output / "data" / "accounts.pdf").stat().st_mode) == 0o600


def test_synthetic_source_to_report_fixture_preserves_tax_expense_source_sign(tmp_path):
    import pdfplumber
    from scripts.verify_pilot import create_accounts

    source = tmp_path / "synthetic-accounts.pdf"
    expectations = create_accounts(source, 2026)

    with pdfplumber.open(source) as document:
        source_text = "\n".join(page.extract_text() or "" for page in document.pages)

    assert "Income tax expense" in source_text
    assert "44,240" in source_text
    assert expectations["pnl"]["FY2026"]["tax"] == 44_240


async def seed(client, *, admin=True, demo=False):
    report_id = await _register_and_seed_report(client, "pilot-fixture@example.invalid", demo_mode=demo)
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute("UPDATE users SET is_admin=? WHERE email='pilot-fixture@example.invalid'", (int(admin),))
        await db.execute("INSERT INTO pilot_reviews (report_id) VALUES (?)", (report_id,))
        await db.commit()
    return report_id


async def release_body(client, report_id):
    detail = (await client.get(f"/admin/pilot/reports/{report_id}")).json()
    if not detail["summary_fingerprint"]:
        summary = {
            "purpose": "Fictional internal valuation review.",
            "reviewer": "Synthetic reviewer",
            "evidence": "The fictional accounts support an indicative range with stated limitations.",
            "issues": ["Customer concentration needs verification.", "Owner remuneration needs review.", "Forecast assumptions remain uncertain."],
            "actions": [{"action": f"Obtain schedule {n}", "reason": "Confirm the source assumptions.", "owner_timing": "Owner next month"} for n in range(3)],
            "conversation": "Arrange a review discussion after checking the source.",
        }
        saved = await client.post(f"/admin/pilot/reports/{report_id}/client-summary",
                                  json={"fingerprint": detail["report"]["fingerprint"], "summary": summary})
        assert saved.status_code == 200, saved.text
        digest = saved.json()["summary_fingerprint"]
    else:
        digest = detail["summary_fingerprint"]
    return {"fingerprint": detail["report"]["fingerprint"], "checks": dict.fromkeys(CHECKS, True),
            "summary_fingerprint": digest,
            "note": "Synthetic security test approval only; not a professional client review."}


async def test_pilot_queue_pages_all_reports_without_duplicates(client):
    first = await seed(client)
    async with aiosqlite.connect(main.DB_PATH) as db:
        for _ in range(4):
            cursor = await db.execute(
                """INSERT INTO reports (company_id, user_id, report_type, status, generation_mode)
                   SELECT company_id, user_id, report_type, status, generation_mode FROM reports WHERE id=?""",
                (first,),
            )
            await db.execute("INSERT INTO pilot_reviews (report_id) VALUES (?)", (cursor.lastrowid,))
        await db.commit()
    ids = []
    cursor = None
    while True:
        params = {"limit": 2}
        if cursor is not None:
            params["before_report_id"] = cursor
        response = await client.get("/admin/pilot/reports", params=params)
        assert response.status_code == 200
        page = response.json()
        ids.extend(report["id"] for report in page["reports"])
        cursor = page["next_before_report_id"]
        if cursor is None:
            break
    assert ids == list(range(first + 4, first - 1, -1))
    assert (await client.get("/admin/pilot/reports", params={"limit": 101})).status_code == 422
    assert (await client.get("/admin/pilot/reports", params={"before_report_id": 0})).status_code == 422


@pytest.mark.asyncio
async def test_pilot_queue_filters_before_paginating(client, fresh_all_db):
    first = await seed(client)
    async with aiosqlite.connect(main.DB_PATH) as db:
        for status in ("confirmed", "waived", "confirmed"):
            cursor = await db.execute(
                """INSERT INTO reports (company_id, user_id, report_type, status, generation_mode)
                   SELECT company_id, user_id, report_type, status, generation_mode FROM reports WHERE id=?""", (first,))
            await db.execute("INSERT INTO pilot_reviews (report_id, payment_status) VALUES (?, ?)",
                             (cursor.lastrowid, status))
        await db.commit()
    response = await client.get("/admin/pilot/reports", params={"search": f"#{first + 2}", "payment": "waived"})
    assert response.status_code == 200
    assert [item["id"] for item in response.json()["reports"]] == [first + 2]
    page = (await client.get("/admin/pilot/reports", params={"payment": "confirmed", "limit": 1})).json()
    assert [item["id"] for item in page["reports"]] == [first + 3]
    older = (await client.get("/admin/pilot/reports", params={"payment": "confirmed", "limit": 1,
                                                           "before_report_id": page["next_before_report_id"]})).json()
    assert [item["id"] for item in older["reports"]] == [first + 1]
    assert older["next_before_report_id"] is None
    by_name = (await client.get("/admin/pilot/reports", params={"search": "pdf delivery", "payment": "confirmed"})).json()
    assert {item["id"] for item in by_name["reports"]} == {first + 1, first + 3}
    assert (await client.get("/admin/pilot/reports", params={"payment": "invalid"})).status_code == 422


async def waive(client, report_id):
    response = await client.post(f"/admin/pilot/reports/{report_id}/payment", json={
        "status": "waived", "reference": "SYNTHETIC-TEST-ONLY", "amount_minor": 0,
        "note": "Fictional regression fixture: no invoice issued and no money received."})
    assert response.status_code == 200, response.text


@pytest.mark.asyncio
async def test_client_summary_is_review_bound_and_excludes_internal_notes(client, fresh_all_db, tmp_path):
    import io
    import pdfplumber

    report_id = await seed(client)
    await waive(client, report_id)
    detail = (await client.get(f"/admin/pilot/reports/{report_id}")).json()
    base = {"fingerprint": detail["report"]["fingerprint"], "summary_fingerprint": "a" * 64,
            "checks": dict.fromkeys(CHECKS, True), "note": "Private reviewer note for synthetic testing only."}
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json=base)).status_code == 409
    assert (await client.get(f"/admin/pilot/reports/{report_id}/released-client-summary")).status_code == 403
    assert (await client.get(f"/admin/pilot/reports/{report_id}/released-handoff")).status_code == 403
    body = await release_body(client, report_id)
    preview = await client.get(f"/admin/pilot/reports/{report_id}/client-summary-preview")
    assert preview.status_code == 200
    with pdfplumber.open(io.BytesIO(preview.content)) as pdf:
        assert len(pdf.pages) == 1
        assert min(char["size"] for char in pdf.pages[0].chars) >= 8.49
        text = pdf.pages[0].extract_text()
        assert "OPERATOR DRAFT" in text
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json=body)).status_code == 200
    released = await client.get(f"/admin/pilot/reports/{report_id}/released-client-summary")
    assert released.status_code == 200
    with pdfplumber.open(io.BytesIO(released.content)) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        assert "What the evidence supports" in text
        assert "Synthetic security test approval" not in text
        assert "OPERATOR DRAFT" not in text
    from zipfile import ZipFile
    handoff = await client.get(f"/admin/pilot/reports/{report_id}/released-handoff")
    assert handoff.status_code == 200
    assert handoff.headers["cache-control"] == "no-store"
    assert handoff.headers["content-type"] == "application/zip"
    from scripts.verify_pilot_handoff import verify_handoff
    bundle_path = tmp_path / "handoff.zip"
    bundle_path.write_bytes(handoff.content)
    assert verify_handoff(bundle_path) == report_id
    assert verify_handoff(bundle_path, expected_report_id=report_id) == report_id
    with pytest.raises(ValueError, match="expected report ID"):
        verify_handoff(bundle_path, expected_report_id=report_id + 1)
    with ZipFile(bundle_path) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    files[f"valuation-report-{report_id}.pdf"] += b"changed"
    with ZipFile(bundle_path, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    with pytest.raises(ValueError, match="Checksum mismatch"):
        verify_handoff(bundle_path)
    with ZipFile(io.BytesIO(handoff.content)) as archive:
        import hashlib
        pdf_names = [f"valuation-report-{report_id}.pdf", f"client-summary-{report_id}.pdf"]
        assert archive.namelist() == [*pdf_names, "handoff-manifest.txt"]
        manifest = archive.read("handoff-manifest.txt").decode()
        assert f"Report ID: {report_id}" in manifest
        for name in pdf_names:
            assert f"{name}  {hashlib.sha256(archive.read(name)).hexdigest()}" in manifest
        assert all(not (entry.flag_bits & 1) for entry in archive.infolist())
        for name in pdf_names:
            with pdfplumber.open(io.BytesIO(archive.read(name))) as pdf:
                text = " ".join(page.extract_text() or "" for page in pdf.pages)
                assert "Private reviewer note" not in text
                if name.startswith("client-summary"):
                    assert "What the evidence supports" in text and "OPERATOR DRAFT" not in text
    detail = (await client.get(f"/admin/pilot/reports/{report_id}")).json()
    summary = detail["client_summary"]
    summary["evidence"] = "Māori Harbour accounts <review> support a limited indicative range."
    updated = await client.post(f"/admin/pilot/reports/{report_id}/client-summary",
                                json={"fingerprint": body["fingerprint"],
                                      "previous_summary_fingerprint": body["summary_fingerprint"], "summary": summary})
    assert updated.status_code == 200
    assert updated.json()["summary_fingerprint"] != body["summary_fingerprint"]
    assert (await client.get(f"/admin/pilot/reports/{report_id}/released-client-summary")).status_code == 403
    assert (await client.get(f"/admin/pilot/reports/{report_id}/released-handoff")).status_code == 403
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json=body)).status_code == 409
    preview = await client.get(f"/admin/pilot/reports/{report_id}/client-summary-preview")
    with pdfplumber.open(io.BytesIO(preview.content)) as pdf:
        assert "Māori Harbour accounts <review>" in pdf.pages[0].extract_text()


@pytest.mark.asyncio
async def test_encrypted_recovery_restores_login_review_and_released_pdf(client, fresh_all_db, tmp_path, monkeypatch):
    import io
    import sqlite3
    from contextlib import closing

    import db as database_module
    import pdfplumber
    from scripts.pilot_backup import create_encrypted_backup, restore_backup, verify_encrypted_backup

    report_id = await seed(client)
    await waive(client, report_id)
    release = await client.post(f"/admin/pilot/reports/{report_id}/release", json=await release_body(client, report_id))
    assert release.status_code == 200, release.text

    original = tmp_path / "original"
    original.mkdir(mode=0o700)
    with closing(sqlite3.connect(main.DB_PATH)) as source, closing(sqlite3.connect(original / "accountiq.db")) as target:
        source.backup(target)
    phrase = "synthetic application recovery passphrase 2026"
    archive = tmp_path / "readback.aqb"
    create_encrypted_backup(original, archive, phrase)
    scratch = tmp_path / "scratch"
    scratch.mkdir(mode=0o700)
    verify_encrypted_backup(archive, scratch, phrase)
    recovered = tmp_path / "recovered"
    restore_backup(archive, recovered, phrase)
    monkeypatch.setattr(database_module, "DB_PATH", recovered / "accountiq.db")
    monkeypatch.setattr(main, "DB_PATH", recovered / "accountiq.db")
    monkeypatch.setattr(main, "EXPORT_DIR", recovered / "exports")

    client.cookies.clear()
    login = await client.post("/auth/login", data={"email": "pilot-fixture@example.invalid", "password": "password123"})
    assert login.status_code == 200, login.text
    detail = await client.get(f"/admin/pilot/reports/{report_id}")
    assert detail.status_code == 200, detail.text
    pdf = await client.get(f"/admin/pilot/reports/{report_id}/released-pdf")
    assert pdf.status_code == 200, pdf.text[:100]
    with pdfplumber.open(io.BytesIO(pdf.content)) as document:
        assert "PDF Delivery Limited" in " ".join(page.extract_text() or "" for page in document.pages)
    assert not list(scratch.iterdir())
    assert not list((recovered / "exports").glob("approved-report-*.pdf"))


@pytest.mark.asyncio
async def test_pending_report_blocks_owner_and_operator_regular_download_routes(client, fresh_all_db, monkeypatch):
    report_id = await seed(client)
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")
    # The per-report obligation survives a server configuration change.
    for suffix in ("view", "pdf"):
        response = await client.get(f"/wizard/report/{report_id}/{suffix}")
        assert response.status_code == 403
    status = (await client.get(f"/wizard/report/{report_id}/status")).json()
    assert status["status"] == "done" and status["delivery_status"] == "awaiting_review"
    assert status["manual_delivery"] is True and "content" not in status


@pytest.mark.asyncio
async def test_operator_endpoints_reject_regular_user_and_anonymous(client, fresh_all_db):
    report_id = await seed(client, admin=False)
    for suffix in ("", "/view", "/pdf", "/released-pdf", "/client-summary-preview", "/released-client-summary", "/released-handoff"):
        assert (await client.get(f"/admin/pilot/reports/{report_id}{suffix}")).status_code == 403
    assert (await client.get("/admin/pilot/reports")).status_code == 403
    for action, body in [("payment", {"status": "waived", "reference": "TEST", "amount_minor": 0, "note": "Explicit synthetic testing only."}),
                         ("release", {"fingerprint": "a"*64, "checks": dict.fromkeys(CHECKS, True), "note": "Synthetic test release must be denied to this ordinary user."}),
                         ("hold", {"note": "Synthetic hold attempted by ordinary user."}),
                         ("delivered", {"note": "Synthetic delivery attempted by ordinary user."})]:
        assert (await client.post(f"/admin/pilot/reports/{report_id}/{action}", json=body)).status_code == 403
    await client.post("/auth/logout")
    assert (await client.get("/admin/pilot/reports")).status_code == 401


@pytest.mark.asyncio
async def test_pilot_closes_registration_upload_and_generation_to_customers(client, fresh_all_db, monkeypatch):
    await seed(client, admin=False)
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "true")
    assert (await client.post("/auth/register", data={"email": "new@example.invalid", "password": "secure-test-password"})).status_code == 403
    assert (await client.post("/wizard/upload", data={"business_name": "Fictional"}, files={"file": ("test.pdf", b"%PDF synthetic", "application/pdf")})).status_code == 403
    assert (await client.post("/wizard/report/generate", json={})).status_code == 403


@pytest.mark.asyncio
async def test_public_config_and_registration_require_explicit_access_opening(client, fresh_all_db, monkeypatch):
    monkeypatch.delenv("ACCOUNTIQ_SELF_REGISTRATION_ENABLED", raising=False)
    monkeypatch.setenv("ACCOUNTIQ_E2E_MODE", "false")
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")

    config = await client.get("/pilot/config")
    assert config.status_code == 200
    assert config.json()["registration_available"] is False
    assert config.json()["checkout_available"] is False

    monkeypatch.setenv("ACCOUNTIQ_SELF_REGISTRATION_ENABLED", "true")
    enabled_config = await client.get("/pilot/config")
    assert enabled_config.json()["registration_available"] is True


@pytest.mark.asyncio
async def test_release_requires_payment_checklist_current_version_and_blocks_demo(client, fresh_all_db):
    report_id = await seed(client)
    body = await release_body(client, report_id)
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json=body)).status_code == 409
    await waive(client, report_id)
    incomplete = {**body, "checks": {"financials": True}}
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json=incomplete)).status_code == 422
    loose_bool = {**body, "checks": dict.fromkeys(CHECKS, "true")}
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json=loose_bool)).status_code == 422
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json={**body, "fingerprint": "b"*64})).status_code == 409
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute("UPDATE reports SET demo_mode=1 WHERE id=?", (report_id,)); await db.commit()
    body = await release_body(client, report_id)
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json=body)).status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize("changed", ["content", "research", "intake", "name", "report_type", "completed_at"])
async def test_changing_reviewed_inputs_invalidates_release(client, fresh_all_db, changed):
    report_id = await seed(client)
    await waive(client, report_id)
    body = await release_body(client, report_id)
    response = await client.post(f"/admin/pilot/reports/{report_id}/release", json=body)
    assert response.status_code == 200 and response.json()["notification_sent"] is False
    assert (await client.get(f"/wizard/report/{report_id}/view")).status_code == 200
    async with aiosqlite.connect(main.DB_PATH) as db:
        if changed == "content": await db.execute("UPDATE reports SET content=? WHERE id=?", (json.dumps({"changed": True}), report_id))
        elif changed == "research": await db.execute("UPDATE reports SET research_evidence=? WHERE id=?", ('{"changed": true}', report_id))
        elif changed == "intake": await db.execute("UPDATE report_intake SET answers=? WHERE report_id=?", ('{"changed": true}', report_id))
        elif changed == "report_type": await db.execute("UPDATE reports SET report_type='bank_credit_paper' WHERE id=?", (report_id,))
        elif changed == "completed_at": await db.execute("UPDATE reports SET completed_at='2031-01-01' WHERE id=?", (report_id,))
        else: await db.execute("UPDATE companies SET name='Changed client' WHERE id=(SELECT company_id FROM reports WHERE id=?)", (report_id,))
        await db.commit()
    for url in (f"/wizard/report/{report_id}/view", f"/wizard/report/{report_id}/pdf", f"/admin/pilot/reports/{report_id}/released-pdf"):
        assert (await client.get(url)).status_code == 403
    delivery = {"note": "A stale report must not be recorded as delivered.",
                "fingerprint": "a" * 64, "summary_fingerprint": "b" * 64}
    assert (await client.post(f"/admin/pilot/reports/{report_id}/delivered", json=delivery)).status_code == 403


@pytest.mark.asyncio
async def test_manual_delivery_requires_current_released_versions(client, fresh_all_db):
    report_id = await seed(client)
    await waive(client, report_id)
    release = await release_body(client, report_id)
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json=release)).status_code == 200
    delivery = {"note": "Synthetic recipient, channel, date and follow-up recorded.",
                "fingerprint": release["fingerprint"], "summary_fingerprint": release["summary_fingerprint"]}
    for field in ("fingerprint", "summary_fingerprint"):
        stale = {**delivery, field: "0" * 64}
        assert (await client.post(f"/admin/pilot/reports/{report_id}/delivered", json=stale)).status_code == 409
    assert (await client.post(f"/admin/pilot/reports/{report_id}/delivered",
                              json={**delivery, "note": " " * 20})).status_code == 422
    detail = (await client.get(f"/admin/pilot/reports/{report_id}")).json()
    assert not detail["review"]["delivered_at"]
    assert "manual_delivery_recorded" not in [event["action"] for event in detail["events"]]


@pytest.mark.asyncio
async def test_release_hold_and_manual_delivery_have_an_audit_trail(client, fresh_all_db):
    report_id = await seed(client)
    await waive(client, report_id)
    body = await release_body(client, report_id)
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json=body)).status_code == 200
    delivery = {"note": "Synthetic delivery record only; nothing was sent externally.",
                "fingerprint": body["fingerprint"], "summary_fingerprint": body["summary_fingerprint"]}
    assert (await client.post(f"/admin/pilot/reports/{report_id}/delivered", json=delivery)).status_code == 200
    assert (await client.post(f"/admin/pilot/reports/{report_id}/delivered", json=delivery)).status_code == 409
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json=body)).status_code == 409
    assert (await client.post(f"/admin/pilot/reports/{report_id}/hold", json={"note": "Synthetic recall to exercise blocking future downloads."})).status_code == 200
    detail = (await client.get(f"/admin/pilot/reports/{report_id}")).json()
    assert detail["delivery_status"] == "awaiting_review"
    assert [event["action"] for event in detail["events"]] == ["payment_recorded", "client_summary_saved", "released", "manual_delivery_recorded", "held"]
    assert (await client.get(f"/wizard/report/{report_id}/pdf")).status_code == 403


@pytest.mark.asyncio
async def test_payment_record_validates_amount_and_resets_approval(client, fresh_all_db):
    report_id = await seed(client)
    body = {"status": "confirmed", "reference": "TEST-INVOICE", "amount_minor": 0, "note": "Synthetic receipt check only; no live payment was received."}
    assert (await client.post(f"/admin/pilot/reports/{report_id}/payment", json=body)).status_code == 422
    await waive(client, report_id)
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json=await release_body(client, report_id))).status_code == 200
    body["amount_minor"] = 12300
    response = await client.post(f"/admin/pilot/reports/{report_id}/payment", json=body)
    assert response.status_code == 200 and response.json()["delivery_status"] == "awaiting_review"


@pytest.mark.asyncio
@pytest.mark.parametrize("download", ["released-pdf", "released-handoff"])
async def test_concurrent_change_cannot_replace_approved_download(client, fresh_all_db, monkeypatch, tmp_path, download):
    import io
    import pdfplumber
    import pilot
    from zipfile import ZipFile

    report_id = await seed(client)
    await waive(client, report_id)
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json=await release_body(client, report_id))).status_code == 200
    monkeypatch.setattr(main, "EXPORT_DIR", tmp_path)
    original_snapshot = pilot._snapshot
    changed = False
    approved_name = None

    async def change_after_snapshot(db, requested_id):
        nonlocal changed, approved_name
        snapshot = await original_snapshot(db, requested_id)
        if not changed:
            changed = True
            approved_name = snapshot["name"]
            async with aiosqlite.connect(main.DB_PATH) as writer:
                await writer.execute("UPDATE companies SET name='UNREVIEWED NEW CONTENT' WHERE id=?", (snapshot["company_id"],))
                await writer.commit()
        return snapshot

    monkeypatch.setattr(pilot, "_snapshot", change_after_snapshot)
    response = await client.get(f"/admin/pilot/reports/{report_id}/{download}")
    assert response.status_code == 200
    documents = [response.content]
    if download == "released-handoff":
        with ZipFile(io.BytesIO(response.content)) as archive:
            documents = [archive.read(name) for name in archive.namelist() if name.endswith(".pdf")]
            assert "handoff-manifest.txt" in archive.namelist()
        assert len(documents) == 2
    for document in documents:
        with pdfplumber.open(io.BytesIO(document)) as pdf:
            text = " ".join(page.extract_text() or "" for page in pdf.pages)
            assert approved_name in text and "UNREVIEWED NEW CONTENT" not in text
    assert not list(tmp_path.glob("approved-report-*.pdf")), "Request-specific downloads must be removed after transmission"
    assert (await client.get(f"/admin/pilot/reports/{report_id}/{download}")).status_code == 403


@pytest.mark.asyncio
async def test_oversized_summary_is_rejected_without_replacing_saved_version(client, fresh_all_db):
    import io
    import pdfplumber

    report_id = await seed(client)
    release = await release_body(client, report_id)
    detail = (await client.get(f"/admin/pilot/reports/{report_id}")).json()
    summary = detail["client_summary"]
    summary["evidence"] = ("W\n" * 210).strip()
    response = await client.post(f"/admin/pilot/reports/{report_id}/client-summary", json={
        "fingerprint": release["fingerprint"], "previous_summary_fingerprint": release["summary_fingerprint"],
        "summary": summary,
    })
    assert response.status_code == 422
    assert "Shorten the evidence" in response.json()["detail"]
    current = (await client.get(f"/admin/pilot/reports/{report_id}")).json()
    assert current["summary_fingerprint"] == release["summary_fingerprint"]
    preview = await client.get(f"/admin/pilot/reports/{report_id}/client-summary-preview")
    with pdfplumber.open(io.BytesIO(preview.content)) as pdf:
        assert len(pdf.pages) == 1


@pytest.mark.asyncio
async def test_stale_operator_summary_cannot_overwrite_newer_version(client, fresh_all_db):
    report_id = await seed(client)
    release = await release_body(client, report_id)
    detail = (await client.get(f"/admin/pilot/reports/{report_id}")).json()
    first = dict(detail["client_summary"])
    first["evidence"] = "The first operator updated the source evidence explanation."
    saved = await client.post(f"/admin/pilot/reports/{report_id}/client-summary", json={
        "fingerprint": release["fingerprint"], "previous_summary_fingerprint": release["summary_fingerprint"],
        "summary": first,
    })
    assert saved.status_code == 200
    stale = dict(detail["client_summary"])
    stale["evidence"] = "The second operator edited an older copy of this summary."
    rejected = await client.post(f"/admin/pilot/reports/{report_id}/client-summary", json={
        "fingerprint": release["fingerprint"], "previous_summary_fingerprint": release["summary_fingerprint"],
        "summary": stale,
    })
    assert rejected.status_code == 409
    current = (await client.get(f"/admin/pilot/reports/{report_id}")).json()
    assert current["client_summary"] == first
    assert current["summary_fingerprint"] == saved.json()["summary_fingerprint"]
    assert (await client.post(f"/admin/pilot/reports/{report_id}/release", json=release)).status_code == 409
