import asyncio
from uuid import uuid4

import aiosqlite
import pytest
import main


@pytest.mark.asyncio
async def test_lost_draft_acknowledgement_can_be_replayed_without_overwriting(client, fresh_all_db):
    await client.post("/auth/register", data={"email": "draft-retry@example.invalid", "password": "password123"})
    draft = {"step": "intake", "business_name": "Harbour Limited",
             "expected_revision": 0, "write_id": str(uuid4()), "intake_drafts": {"note": "first"}}
    first = await client.put("/wizard/draft", json=draft)
    assert first.status_code == 200
    revision = first.json()["draft_revision"]
    replay = await client.put("/wizard/draft", json=draft)
    assert replay.status_code == 200
    assert replay.json()["draft_revision"] == revision
    changed = await client.put("/wizard/draft", json={**draft, "intake_drafts": {"note": "different"}})
    assert changed.status_code == 409
    newer = await client.put("/wizard/draft", json={**draft, "write_id": str(uuid4()),
                            "expected_revision": revision, "intake_drafts": {"note": "newer"}})
    assert newer.status_code == 200
    assert (await client.put("/wizard/draft", json=draft)).status_code == 409
    saved = (await client.get("/wizard/draft?business_name=Harbour%20Limited")).json()
    assert saved["intake_drafts"]["note"] == "newer"
    assert "write_id" not in saved


@pytest.mark.asyncio
async def test_parallel_draft_saves_preserve_the_first_writer(client, fresh_all_db):
    await client.post("/auth/register", data={"email": "draft-race@example.invalid", "password": "password123"})
    draft = {"step": "intake", "business_name": "Harbour Limited", "expected_revision": 0}
    created = await client.put("/wizard/draft", json=draft)
    assert created.status_code == 200
    revision = created.json()["draft_revision"]
    assert revision > 0
    assert (await client.get("/wizard/draft?business_name=Harbour%20Limited")).json()["draft_revision"] == revision

    responses = await asyncio.gather(*(
        client.put("/wizard/draft", json={**draft, "expected_revision": revision, "intake_drafts": {"note": note}})
        for note in ("first", "second")
    ))
    assert sorted(response.status_code for response in responses) == [200, 409]
    saved = (await client.get("/wizard/draft?business_name=Harbour%20Limited")).json()
    winner = next(index for index, response in enumerate(responses) if response.status_code == 200)
    assert saved["intake_drafts"]["note"] == ("first", "second")[winner]
    assert saved["draft_revision"] > revision
    assert (await client.put("/wizard/draft", json=draft)).status_code == 409


@pytest.mark.asyncio
async def test_company_migration_does_not_delete_a_newer_named_draft(client, fresh_all_db):
    owner = (await client.post("/auth/register", data={"email": "draft-migrate@example.invalid", "password": "password123"})).json()["id"]
    draft = {"step": "upload", "business_name": "Harbour Limited", "expected_revision": 0}
    first = (await client.put("/wizard/draft", json=draft)).json()["draft_revision"]
    second = (await client.put("/wizard/draft", json={**draft, "expected_revision": first,
                                                      "intake_drafts": {"note": "newer"}})).json()["draft_revision"]
    async with aiosqlite.connect(main.DB_PATH) as db:
        company_id = (await db.execute("INSERT INTO companies (name, exchange, user_id) VALUES ('Harbour Limited', 'Private', ?)", (owner,))).lastrowid
        await db.commit()
    saved = await client.put("/wizard/draft", json={**draft, "company_id": company_id, "previous_name_revision": first})
    assert saved.status_code == 200
    # The stale migration must leave the newer name-keyed draft intact.
    async with aiosqlite.connect(main.DB_PATH) as db:
        row = await (await db.execute("SELECT save_sequence FROM wizard_draft_items WHERE draft_key='name:harbour limited'")).fetchone()
    assert row and row[0] + 1 == second
