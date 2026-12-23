import json

import aiosqlite
import pytest

import main
from report_comparison import NZD_REPORTING_NOTE
from report_glance import published_report_glance
from test_pdf_delivery import _register_and_seed_report


VALUATION = {
    "executive_summary": {"table": {
        "headers": ["Indicative valuation", "High valuation", "Midpoint", "Low valuation"],
        "rows": [
            ["Enterprise value before marketability discount", "$120", "$100", "$80"],
            ["Less: net debt", "($10)", "($10)", "($10)"],
            ["Indicative equity value after marketability discount", "$110", "$90", "$70"],
            ["Unrelated row", "a", "b", "c"],
        ],
    }}
}


def test_glance_selects_published_rows_without_recalculating():
    glance = published_report_glance("valuation_advisory", VALUATION)
    assert len(glance["rows"]) == 3
    assert glance["rows"][-1][-1] == "$70"
    assert published_report_glance("other", VALUATION) is None
    assert published_report_glance("valuation_advisory", {}) is None


def test_glance_withholds_malformed_or_duplicate_rows():
    table = VALUATION["executive_summary"]["table"]
    row = table["rows"][0]
    content = {"executive_summary": {"table": {"headers": table["headers"], "rows": [row, row]}}}
    assert published_report_glance("valuation_advisory", content) is None
    content["executive_summary"]["table"]["rows"] = [[row[0], "$1"]]
    assert published_report_glance("valuation_advisory", content) is None


@pytest.mark.parametrize(("report_type", "section"), [
    ("valuation_advisory", "financial_performance"),
    ("bank_credit_paper", "financial_performance_forecast"),
])
def test_glance_labels_currency_only_with_report_disclosure(report_type, section):
    content = VALUATION if report_type == "valuation_advisory" else {
        "executive_summary": {"table": {
            "headers": ["Metric", "Base case", "Threshold / interpretation", "Comment"],
            "rows": [["Requested senior debt", "$100", "Facility amount", "Review terms."]],
        }},
    }
    assert published_report_glance(report_type, content)["currency"] is None
    disclosed = {**content, section: {"narrative": NZD_REPORTING_NOTE}}
    assert published_report_glance(report_type, disclosed)["currency"] == "NZD"


@pytest.mark.asyncio
async def test_status_glance_obeys_report_release_and_ownership(client, fresh_all_db):
    report_id = await _register_and_seed_report(client, "glance-owner@example.invalid")
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute("UPDATE reports SET content=? WHERE id=?", (json.dumps(VALUATION), report_id))
        await db.execute("INSERT INTO pilot_reviews (report_id) VALUES (?)", (report_id,))
        await db.commit()
    response = await client.get(f"/wizard/report/{report_id}/status")
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["report_glance"] is None
    assert (await client.get(f"/wizard/report/{report_id}/view")).status_code == 403
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute("DELETE FROM pilot_reviews WHERE report_id=?", (report_id,))
        await db.commit()
    response = await client.get(f"/wizard/report/{report_id}/status")
    assert response.json()["report_glance"] == published_report_glance("valuation_advisory", VALUATION)
    await client.post("/auth/register", data={"email": "glance-other@example.invalid", "password": "password123"})
    assert (await client.get(f"/wizard/report/{report_id}/status")).status_code == 404


def test_credit_glance_keeps_published_interpretation_and_comment():
    row = ["Gross screening debt ceiling", "$355,000", "Before existing debt", "Not approval."]
    content = {"executive_summary": {"table": {
        "headers": ["Metric", "Base case", "Threshold / interpretation", "Comment"], "rows": [row],
    }}}
    assert published_report_glance("bank_credit_paper", content)["rows"] == [row]


@pytest.mark.asyncio
async def test_released_glance_disappears_after_hold(client, fresh_all_db):
    from test_pilot import release_body, seed, waive

    report_id = await seed(client)
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute("UPDATE reports SET content=? WHERE id=?", (json.dumps(VALUATION), report_id))
        await db.commit()
    await waive(client, report_id)
    body = await release_body(client, report_id)
    released = await client.post(f"/admin/pilot/reports/{report_id}/release", json=body)
    assert released.status_code == 200, released.text
    status = (await client.get(f"/wizard/report/{report_id}/status")).json()
    assert status["delivery_status"] == "released" and status["report_glance"]
    held = await client.post(f"/admin/pilot/reports/{report_id}/hold",
                             json={"note": "Synthetic review hold for regression testing."})
    assert held.status_code == 200
    status = (await client.get(f"/wizard/report/{report_id}/status")).json()
    assert status["delivery_status"] == "awaiting_review" and status["report_glance"] is None
