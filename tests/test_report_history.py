import aiosqlite
import pytest

import main


@pytest.mark.asyncio
async def test_report_history_pages_filters_and_isolates_accounts(client, fresh_all_db):
    owner = await client.post("/auth/register", data={"email": "history-owner@example.com", "password": "password123"})
    owner_id = owner.json()["id"]
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute("INSERT INTO companies (name, exchange, user_id) VALUES ('Māori Harbour Tools', 'Private', ?)", (owner_id,)) as cur:
            company_id = cur.lastrowid
        for index in range(28):
            await db.execute("INSERT INTO reports (company_id, user_id, report_type, status) VALUES (?, ?, ?, 'done')",
                             (company_id, owner_id, "valuation_advisory" if index % 2 else "bank_credit_paper"))
        await db.commit()

    first = (await client.get("/wizard/report-history")).json()
    assert len(first["reports"]) == 25
    assert all(row["company_id"] == company_id for row in first["reports"])
    cursor = first["next_before_report_id"]
    assert cursor == first["reports"][-1]["id"]
    second = (await client.get("/wizard/report-history", params={"before_report_id": cursor})).json()
    assert len(second["reports"]) == 3 and second["next_before_report_id"] is None
    ids = [row["id"] for row in first["reports"] + second["reports"]]
    assert ids == sorted(set(ids), reverse=True)
    filtered = (await client.get("/wizard/report-history", params={"search": "harbour", "report_type": "bank_credit_paper"})).json()
    assert len(filtered["reports"]) == 14
    assert all(row["report_type"] == "bank_credit_paper" for row in filtered["reports"])
    unicode_search = (await client.get("/wizard/report-history", params={"search": "MA\u0304ORI"})).json()
    assert len(unicode_search["reports"]) == 25
    exact = (await client.get("/wizard/report-history", params={"search": f"#{ids[-1]}"})).json()
    assert [row["id"] for row in exact["reports"]] == [ids[-1]]
    assert (await client.get("/wizard/report-history", params={"before_report_id": 0})).status_code == 400
    assert (await client.get("/wizard/report-history", params={"report_type": "unknown"})).status_code == 400
    assert (await client.get("/wizard/report-history", params={"search": "x" * 121})).status_code == 400

    await client.post("/auth/register", data={"email": "history-other@example.com", "password": "password123"})
    assert (await client.get("/wizard/report-history", params={"search": f"#{ids[-1]}"})).json() == {
        "reports": [], "next_before_report_id": None,
    }
