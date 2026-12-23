import sqlite3
from contextlib import closing

import pytest

from scripts.recover_interrupted_statements import recover_statements


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "accountiq.db"
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE documents (id INTEGER PRIMARY KEY, extraction_status TEXT, updated_at TEXT);
            CREATE TABLE financial_rows (document_id INTEGER, value REAL);
            INSERT INTO documents VALUES (1, 'processing', NULL), (2, 'pending', NULL), (3, 'done', NULL);
            INSERT INTO financial_rows VALUES (1, 120);
        """)
    return path


def test_inspection_and_confirmation(database):
    assert len(recover_statements(database, [])["documents"]) == 2
    with pytest.raises(ValueError, match="confirmation"):
        recover_statements(database, [1], apply=True)
    assert recover_statements(database, [1])["documents"][0]["extraction_status"] == "processing"


def test_recovery_preserves_rows_and_rejects_mixed_selection(database):
    with pytest.raises(ValueError, match="Every selected"):
        recover_statements(database, [1, 3], apply=True, workers_stopped=True)
    recover_statements(database, [1], apply=True, workers_stopped=True)
    with closing(sqlite3.connect(database)) as db:
        assert db.execute("SELECT extraction_status FROM documents ORDER BY id").fetchall() == [
            ("failed",), ("pending",), ("done",)]
        assert db.execute("SELECT * FROM financial_rows").fetchall() == [(1, 120.0)]


def test_recovery_uses_application_schema(tmp_path, monkeypatch):
    import db as application_db

    path = tmp_path / "application.db"
    monkeypatch.setattr(application_db, "DB_PATH", path)
    application_db.init_db()
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute(
            "INSERT INTO documents (filename, filepath, extraction_status) VALUES (?, ?, ?)",
            ("fictional.pdf", "/fictional.pdf", "processing"),
        )
        document_id = connection.execute("SELECT last_insert_rowid()").fetchone()[0]
    result = recover_statements(path, [document_id], apply=True, workers_stopped=True)
    assert result["documents"][0]["extraction_status"] == "processing"
    with closing(sqlite3.connect(path)) as connection:
        assert connection.execute(
            "SELECT extraction_status FROM documents WHERE id=?", (document_id,)
        ).fetchone() == ("failed",)


@pytest.mark.asyncio
async def test_reupload_preserves_reviewed_amounts(client, fresh_all_db, monkeypatch):
    import aiosqlite
    import main

    async def interrupted_ingestion(document_id, *_args):
        async with aiosqlite.connect(main.DB_PATH) as db:
            await db.execute(
                "UPDATE documents SET extraction_status='failed' WHERE id=?", (document_id,)
            )
            await db.execute(
                """INSERT INTO financial_rows
                   (document_id, company_id, statement, row_key, row_label, period, value, review_original_value)
                   SELECT id, company_id, 'pnl', 'revenue', 'Revenue', 'FY2025', 120, 100
                   FROM documents WHERE id=?""", (document_id,),
            )
            await db.commit()

    monkeypatch.setattr(main, "_run_ingestion", interrupted_ingestion)
    await client.post("/auth/register", data={"email": "recovery@example.invalid", "password": "password123"})
    files = {"files": ("fictional.pdf", b"%PDF-1.4\n% fictional recovery", "application/pdf")}
    first = await client.post("/wizard/upload", data={"business_name": "Fictional Recovery"}, files=files)
    assert first.status_code == 201
    document_id = first.json()["document_id"]
    retry = await client.post("/wizard/upload", data={"business_name": "Fictional Recovery"}, files=files)
    assert retry.status_code == 409
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute("SELECT value, review_original_value FROM financial_rows WHERE document_id=?",
                              (document_id,)) as cursor:
            assert tuple(await cursor.fetchone()) == (120, 100)
        async with db.execute("SELECT extraction_status FROM documents WHERE id=?", (document_id,)) as cursor:
            assert (await cursor.fetchone())[0] == "failed"
    review = await client.get(f"/wizard/document/{document_id}/line-items")
    assert review.status_code == 200
    values = review.json()["restorable_values"]
    assert len(values) == 1
    restored = await client.delete(f"/wizard/document/{document_id}/value-review/{values[0]['row_id']}")
    assert restored.status_code == 200
    assert (await client.get(f"/wizard/document/{document_id}/line-items")).json()["restorable_values"] == []
