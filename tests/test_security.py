"""Tests for AUTH-01 (CORS) and AUTH-02 (filename sanitisation)."""
import pytest


# ------------------------------------------------------------------
# AUTH-01: CORS hardening
# ------------------------------------------------------------------

async def test_cors_restricted_unknown_origin(client):
    """A preflight from an unknown origin must NOT receive ACAO header echo."""
    r = await client.options(
        "/companies",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    # After fix: ACAO must be absent OR not equal to the evil origin
    acao = r.headers.get("access-control-allow-origin", "")
    assert acao != "https://evil.example", (
        f"Unknown origin was echoed in ACAO: {acao!r}"
    )
    assert acao != "*", "Wildcard ACAO must be removed"


async def test_cors_allowed_origin_localhost(client):
    """Preflight from http://localhost:8765 must succeed with credentials."""
    r = await client.options(
        "/companies",
        headers={
            "Origin": "http://localhost:8765",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert r.headers.get("access-control-allow-origin") == "http://localhost:8765"
    assert r.headers.get("access-control-allow-credentials") == "true"


# ------------------------------------------------------------------
# AUTH-02: Filename path traversal
# ------------------------------------------------------------------

async def test_filename_traversal_basename_only(client, fresh_all_db, monkeypatch):
    """Uploading with filename '../../evil.pdf' must save to basename 'evil.pdf' only."""
    import aiosqlite
    import main
    from pathlib import Path

    async def finish_ingestion(document_id, *_args, **_kwargs):
        async with aiosqlite.connect(main.DB_PATH) as db:
            await db.execute("UPDATE documents SET extraction_status='done' WHERE id=?", (document_id,))
            await db.commit()

    monkeypatch.setattr(main, "_run_ingestion", finish_ingestion)
    registration = await client.post("/auth/register", data={
        "email": "traversal-test@example.invalid", "password": "password123",
    })
    assert registration.status_code == 201
    r = await client.post(
        "/wizard/upload",
        data={"business_name": "TraversalTest Co"},
        files=[("files", ("../../evil.pdf", b"%PDF-1.4\n% fictional", "application/pdf"))],
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["filenames"] == ["evil.pdf"]
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute("SELECT filename, filepath FROM documents WHERE id=?", (body["document_id"],)) as cursor:
            filename, filepath = await cursor.fetchone()
    assert filename == "evil.pdf"
    assert Path(filepath).name != ".."
    assert Path(filepath).resolve().is_relative_to(Path(main.DATA_DIR).resolve())
