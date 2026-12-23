"""Document-status responses stay consistent while ingestion finishes."""

import aiosqlite
import pytest


class _InterleavingConnection:
    """Commit ingestion completion between the status and log queries."""

    def __init__(self, connection, database_path):
        self.connection = connection
        self.database_path = database_path
        self.injected_completion = False

    def execute(self, sql, parameters=()):
        if "SELECT el.level, el.message, el.created_at" in sql and not self.injected_completion:
            self.injected_completion = True
            document_id = parameters[0]

            async def complete_ingestion():
                async with aiosqlite.connect(self.database_path) as writer:
                    await writer.execute(
                        "UPDATE documents SET extraction_status='done' WHERE id=?",
                        (document_id,),
                    )
                    await writer.execute(
                        "INSERT INTO extraction_log (document_id, level, message) VALUES (?, 'info', ?)",
                        (document_id, "Demo ingestion shortcut completed"),
                    )
                    await writer.commit()

            return _InterleavingCursor(self.connection, sql, parameters, complete_ingestion)
        return self.connection.execute(sql, parameters)

    def __getattr__(self, name):
        return getattr(self.connection, name)


class _InterleavingCursor:
    def __init__(self, connection, sql, parameters, before_execute):
        self.connection = connection
        self.sql = sql
        self.parameters = parameters
        self.before_execute = before_execute
        self.cursor = None

    async def _execute(self):
        await self.before_execute()
        self.cursor = await self.connection.execute(self.sql, self.parameters)
        return self.cursor

    def __await__(self):
        return self._execute().__await__()

    async def __aenter__(self):
        cursor = await self._execute()
        return await cursor.__aenter__()

    async def __aexit__(self, exc_type, exc, traceback):
        return await self.cursor.__aexit__(exc_type, exc, traceback)


@pytest.mark.asyncio
async def test_document_status_does_not_mix_stale_status_with_new_completion_log(
    client,
    fresh_all_db,
    monkeypatch,
):
    import auth
    import main

    owner_email = "status-owner@test.com"
    original_owner_email = auth.OWNER_EMAIL
    auth.OWNER_EMAIL = owner_email
    try:
        registration = await client.post(
            "/auth/register",
            data={"email": owner_email, "password": "correcthorse"},
        )
    finally:
        auth.OWNER_EMAIL = original_owner_email
    assert registration.status_code == 201, registration.text
    user_id = registration.json()["id"]

    company_response = await client.post(
        "/companies",
        data={"name": "Status Consistency Ltd", "exchange": "Private"},
    )
    assert company_response.status_code == 200, company_response.text
    company_id = company_response.json()["id"]

    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute(
            "INSERT INTO documents (company_id, filename, filepath, user_id, extraction_status) "
            "VALUES (?, ?, ?, ?, 'pending')",
            (company_id, "status-race.pdf", "/tmp/status-race.pdf", user_id),
        ) as cursor:
            document_id = cursor.lastrowid
        await db.execute(
            "INSERT INTO extraction_log (document_id, level, message) VALUES (?, 'info', ?)",
            (document_id, "Demo ingestion shortcut started"),
        )
        await db.commit()

    async def interleaving_get_db():
        async with aiosqlite.connect(main.DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            await db.execute("PRAGMA foreign_keys=ON")
            yield _InterleavingConnection(db, main.DB_PATH)

    main.app.dependency_overrides[main.get_db] = interleaving_get_db
    try:
        response = await client.get(f"/documents/{document_id}/status")
    finally:
        main.app.dependency_overrides.pop(main.get_db, None)

    assert response.status_code == 200, response.text
    result = response.json()
    messages = [entry["message"] for entry in result["logs"]]
    assert not (
        result["extraction_status"] == "pending"
        and "Demo ingestion shortcut completed" in messages
    ), "status response mixed an earlier pending row with a later completion log"

    completed = await client.get(f"/documents/{document_id}/status")
    assert completed.status_code == 200, completed.text
    assert completed.json()["extraction_status"] == "done"
    assert "Demo ingestion shortcut completed" in [entry["message"] for entry in completed.json()["logs"]]
