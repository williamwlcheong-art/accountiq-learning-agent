"""Retrying extraction must preserve completed and reviewed source rows."""
import asyncio

import aiosqlite
import pytest

import auth
import main


def test_pdf_name_detection_skips_provider_imports_without_key(monkeypatch):
    import builtins

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    original_import = builtins.__import__
    def guarded_import(name, *args, **kwargs):
        if name in {"openai", "pdfplumber"}:
            pytest.fail("No-key name detection should not load document or provider libraries.")
        return original_import(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", guarded_import)
    assert main._extract_company_name_from_pdf_sync("/synthetic/missing.pdf") == ""


async def seed_document(client, monkeypatch, status, reviewed=False):
    monkeypatch.setattr(auth, "OWNER_EMAIL", "retry-admin@example.invalid")
    response = await client.post("/auth/register", data={
        "email": "retry-admin@example.invalid", "password": "password123",
    })
    assert response.status_code == 201
    owner = response.json()["id"]
    async with aiosqlite.connect(main.DB_PATH) as db:
        company = (await db.execute(
            "INSERT INTO companies (name, exchange, user_id) VALUES ('Retry Workshop', 'Private', ?)", (owner,)
        )).lastrowid
        document = (await db.execute(
            """INSERT INTO documents (company_id, user_id, filename, filepath, extraction_status)
               VALUES (?, ?, 'accounts.pdf', '/synthetic/retry.pdf', ?)""", (company, owner, status)
        )).lastrowid
        await db.execute(
            """INSERT INTO financial_rows (document_id, company_id, statement, row_key, row_label, period,
               value, review_original_value) VALUES (?, ?, 'pnl', 'revenue', 'Revenue', '2025', 100, ?)""",
            (document, company, 90 if reviewed else None),
        )
        await db.execute("INSERT INTO extraction_log (document_id, message) VALUES (?, 'original')", (document,))
        await db.commit()
    return document


async def stored_state(document):
    async with aiosqlite.connect(main.DB_PATH) as db:
        status = (await (await db.execute("SELECT extraction_status FROM documents WHERE id=?", (document,))).fetchone())[0]
        rows = await (await db.execute("SELECT value, review_original_value FROM financial_rows WHERE document_id=?", (document,))).fetchall()
        logs = await (await db.execute("SELECT message FROM extraction_log WHERE document_id=?", (document,))).fetchall()
        return status, rows, logs


@pytest.mark.asyncio
@pytest.mark.parametrize("status,reviewed", [("done", False), ("processing", False), ("failed", True)])
async def test_retry_rejects_without_erasing_source(client, fresh_all_db, monkeypatch, status, reviewed):
    document = await seed_document(client, monkeypatch, status, reviewed)
    response = await client.post(f"/documents/{document}/retry")
    assert response.status_code == 409
    assert await stored_state(document) == (status, [(100, 90 if reviewed else None)], [("original",)])


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["failed", "pending"])
async def test_retry_claim_is_atomic(client, fresh_all_db, monkeypatch, status):
    document = await seed_document(client, monkeypatch, status)
    calls = []
    async def no_ingestion(*args):
        calls.append(args[0])
    monkeypatch.setattr(main, "_run_ingestion", no_ingestion)
    responses = await asyncio.gather(*(client.post(f"/documents/{document}/retry") for _ in range(2)))
    assert sorted(response.status_code for response in responses) == [200, 409]
    assert calls == [document]
    assert await stored_state(document) == ("processing", [], [])


@pytest.mark.asyncio
async def test_admin_upload_is_claimed_before_background_ingestion(client, fresh_all_db, monkeypatch, tmp_path):
    monkeypatch.setattr(auth, "OWNER_EMAIL", "upload-admin@example.invalid")
    await client.post("/auth/register", data={"email": "upload-admin@example.invalid", "password": "password123"})
    monkeypatch.setattr(main, "PDF_DIR", tmp_path)
    seen = []
    async def inspect_ingestion(document_id, *args):
        async with aiosqlite.connect(main.DB_PATH) as db:
            row = await (await db.execute("SELECT extraction_status FROM documents WHERE id=?", (document_id,))).fetchone()
            seen.append(row[0])
    monkeypatch.setattr(main, "_run_ingestion", inspect_ingestion)
    response = await client.post("/documents/upload", data={"company_name": "Fictional Upload"},
                                 files={"file": ("accounts.pdf", b"%PDF-1.4 synthetic", "application/pdf")})
    assert response.status_code == 200, response.text
    assert seen == ["processing"]
