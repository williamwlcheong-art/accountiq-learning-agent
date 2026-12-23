import json

import aiosqlite
import pytest

import main
from pilot_client_summary import suggested_evidence
from valuation import build_valuation_summary_table
from test_pdf_delivery import _register_and_seed_report


def report_content():
    table = build_valuation_summary_table(
        dcf_scenarios={key: {"enterprise_value": value} for key, value in
                       (("low", 100_000), ("mid", 150_000), ("high", 200_000))},
        enterprise_values={}, wacc_by_valuation_scenario_pct={"low": 15, "mid": 13, "high": 11},
        multiples_result={}, gross_debt=20_000, cash=5_000, surplus_assets=0,
        illiquidity_discount=0.1,
    )
    return {"valuation_summary": {"table": table}}


def test_suggestion_uses_displayed_equity_rows():
    content = report_content()
    expected = suggested_evidence(content)
    assert "$76,500 to $166,500" in expected
    assert "Confirm the reporting currency, valuation date and assumptions" in expected
    assert suggested_evidence(json.dumps(content)) == expected


@pytest.mark.parametrize("damage", ["missing", "duplicate", "invalid", "reversed", "header"])
def test_suggestion_withheld_for_ambiguous_tables(damage):
    content = report_content()
    table = content["valuation_summary"]["table"]
    if damage == "missing":
        table["rows"].pop(0)
    elif damage == "duplicate":
        table["rows"].append(table["rows"][0])
    elif damage == "invalid":
        table["rows"][0][5] = "Not available"
    elif damage == "reversed":
        table["rows"][0][5], table["rows"][2][5] = table["rows"][2][5], table["rows"][0][5]
    else:
        table["headers"][5] = "Enterprise value"
    assert suggested_evidence(content) is None
    assert suggested_evidence("invalid JSON") is None


async def test_operator_suggestion_only_for_completed_non_demo_valuations(client):
    report_id = await _register_and_seed_report(client, "suggestion-fixture@example.invalid")
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute("UPDATE users SET is_admin=1 WHERE email='suggestion-fixture@example.invalid'")
        await db.execute("INSERT INTO pilot_reviews (report_id) VALUES (?)", (report_id,))
        await db.execute("UPDATE reports SET content=?, generation_mode='evidence', demo_mode=0 WHERE id=?",
                         (json.dumps(report_content()), report_id))
        await db.commit()
    response = await client.get(f"/admin/pilot/reports/{report_id}")
    assert response.status_code == 200
    assert "$76,500 to $166,500" in response.json()["suggested_evidence"]
    for field, value in (("demo_mode", 1), ("report_type", "bank_credit_paper"), ("status", "generating")):
        async with aiosqlite.connect(main.DB_PATH) as db:
            await db.execute(f"UPDATE reports SET {field}=? WHERE id=?", (value, report_id))
            await db.commit()
        response = await client.get(f"/admin/pilot/reports/{report_id}")
        assert response.json()["suggested_evidence"] is None
        async with aiosqlite.connect(main.DB_PATH) as db:
            await db.execute("UPDATE reports SET demo_mode=0, report_type='valuation_advisory', status='done' WHERE id=?",
                             (report_id,))
            await db.commit()
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute("DELETE FROM pilot_reviews WHERE report_id=?", (report_id,))
        await db.execute("DELETE FROM report_intake WHERE report_id=?", (report_id,))
        await db.execute("DELETE FROM reports WHERE id=?", (report_id,))
        await db.execute("DELETE FROM companies WHERE user_id=(SELECT id FROM users WHERE email='suggestion-fixture@example.invalid')")
        await db.execute("DELETE FROM users WHERE email='suggestion-fixture@example.invalid'")
        await db.commit()
