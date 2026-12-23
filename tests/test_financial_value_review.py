"""Source transcription review remains owned, reversible and visible in reports."""
import json
from copy import deepcopy

import aiosqlite
import pytest
from reportlab.pdfgen import canvas

import ingestion
import main
from financial_value_review import (
    calculation_value, load_value_review_rows, selected_value_review_fingerprint,
    value_review_candidates, value_review_disclosures, value_review_fingerprint,
)
from rule_extractor import rule_based_extract

PAGES = ["Statement of Financial Performance (NZD, whole dollars)\n"
         "For the year ended 31 March 2026\n2026 2025\n"
         "Revenue 150000 100000\nCost of sales 60000 40000\n"
         "Gross profit 90000 60000\nNet profit 30000 25000"]


async def source(client, tmp_path):
    registration = await client.post("/auth/register", data={"email": "review-owner@example.com", "password": "password123"})
    assert registration.status_code == 201
    user_id = registration.json()["id"]
    path = tmp_path / "accounts.pdf"
    pdf = canvas.Canvas(str(path))
    text = pdf.beginText(40, 780)
    for line in PAGES[0].splitlines():
        text.textLine(line)
    pdf.drawText(text)
    pdf.save()
    parsed = rule_based_extract(PAGES)
    # Simulate an OCR misread. The PDF itself still says 150000.
    for collection in ("line_items", "rows"):
        for row in parsed[collection]:
            if row.get("canonical_key") == "revenue":
                row["values"]["2026"] = 140000
    parsed.update(source_pages=PAGES, source_page_links_available=True)
    async with aiosqlite.connect(main.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("INSERT INTO companies (name, exchange, user_id) VALUES ('Fictional Workshop', 'Private', ?)", (user_id,)) as cur:
            company_id = cur.lastrowid
        async with db.execute(
            """INSERT INTO documents (company_id, user_id, filename, filepath, extraction_status,
               raw_provider_response, currency_source, source_currency, unit_source, source_unit)
               VALUES (?, ?, 'accounts.pdf', ?, 'done', ?, 'source_identified', 'NZD', 'source_identified', 'whole')""",
            (company_id, user_id, str(path), json.dumps(parsed)),
        ) as cur:
            document_id = cur.lastrowid
        await ingestion.persist_extraction(db, document_id, company_id, parsed, "Private", "Private")
    response = await client.get(f"/wizard/document/{document_id}/line-items")
    assert response.status_code == 200, response.text
    candidates = response.json()["value_review_candidates"]
    assert len(candidates) == 8, candidates
    return user_id, company_id, document_id, parsed, candidates


def payload(candidate, amount=150000):
    return {"row_id": candidate["row_id"], "expected_value": candidate["expected_value"],
            "source_value": amount, "reason": "transcription", "confirmed_source": True}


@pytest.mark.asyncio
async def test_correction_is_reversible_owned_and_reconciled(client, fresh_all_db, tmp_path):
    user_id, company_id, doc, parsed, candidates = await source(client, tmp_path)
    revenue = next(c for c in candidates if c["label"] == "Revenue" and c["period"] == "2026")
    url = f"/wizard/document/{doc}/value-review"
    assert (await client.post(url, json={**payload(revenue), "confirmed_source": False})).status_code == 422
    assert (await client.post(url, json={**payload(revenue), "expected_value": 1})).status_code == 409
    assert (await client.post(url, json=payload(revenue, 140000))).status_code == 422
    assert (await client.post(url, json={**payload(revenue), "source_value": 1e16})).status_code == 422
    assert (await client.post(url, json={**payload(revenue), "row_id": True})).status_code == 422
    assert (await client.post(url, json={**payload(revenue), "extra": 1})).status_code == 422
    async with aiosqlite.connect(main.DB_PATH) as db:
        before = await selected_value_review_fingerprint(db, [doc], user_id)
    saved = await client.post(url, json=payload(revenue))
    assert saved.status_code == 200, saved.text
    assert (await client.post(url, json=payload(revenue))).status_code == 409
    lines = (await client.get(f"/wizard/document/{doc}/line-items")).json()
    updated = next(c for c in lines["value_review_candidates"] if c["row_id"] == revenue["row_id"])
    assert (updated["review_original_value"], updated["expected_value"]) == (140000, 150000)
    async with aiosqlite.connect(main.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT raw_provider_response FROM documents WHERE id=?", (doc,)) as cur:
            assert json.loads((await cur.fetchone())[0]) == parsed
        rows = await load_value_review_rows(db, doc)
        after = await selected_value_review_fingerprint(db, [doc], user_id)
        assert after == value_review_fingerprint(rows) and after != before
    response = await client.post("/wizard/financial-review", json={"company_id": company_id, "source_document_ids": [doc]})
    assert response.status_code == 200, response.text
    row = next(r for r in response.json()["rows"] if r["row_key"] == "revenue" and r.get("value_review"))
    assert row["value"] == 150000 and row["value_review"]["original"] == 140000
    warning = value_review_disclosures([row])[0]
    assert "PDF page 1" in warning and "140,000.00" in warning and "150,000.00" in warning
    for report_type, section in (("valuation_advisory", "financial_performance"),
                                 ("bank_credit_paper", "financial_performance_forecast")):
        content = main._append_financial_period_caveat({section: {"narrative": "Analysis"}}, report_type, [warning])
        assert warning in content[section]["narrative"]
        assert "Financial period limitation: Source transcription" not in content[section]["narrative"]
    assert (await client.post(f"/wizard/document/{doc}/unit-confirmation", json={"unit": "whole"})).status_code == 409
    assert (await client.post(f"/wizard/document/{doc}/mappings", json={"mappings": [{"line_index": 0, "canonical_key": "revenue"}]})).status_code == 409
    restored = await client.delete(f"{url}/{revenue['row_id']}")
    assert restored.status_code == 200, restored.text
    async with aiosqlite.connect(main.DB_PATH) as db:
        assert await selected_value_review_fingerprint(db, [doc], user_id) == before
        async with db.execute(
            """INSERT INTO reports (company_id, user_id, report_type, status, demo_mode, generation_mode)
               VALUES (?, ?, 'valuation_advisory', 'queued', 0, 'evidence')""", (company_id, user_id)
        ) as cur:
            report_id = cur.lastrowid
        await db.commit()
    # A job queued before the source was restored must never compile the new figures.
    await main._generate_report(report_id, company_id, user_id, "valuation_advisory",
                                {"_financial_value_review_fingerprint": after}, doc)
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute("SELECT status, error_message FROM reports WHERE id=?", (report_id,)) as cur:
            status, error = await cur.fetchone()
        assert status == "failed" and error
    assert (await client.delete(f"{url}/{revenue['row_id']}")).status_code == 404


@pytest.mark.asyncio
async def test_review_requires_owned_source_and_normalizes_cost_sign(client, fresh_all_db, tmp_path):
    _, _, doc, _, candidates = await source(client, tmp_path)
    cost = next(c for c in candidates if c["label"] == "Cost of sales" and c["period"] == "2026")
    assert cost["expected_value"] == -60000
    url = f"/wizard/document/{doc}/value-review"
    assert (await client.post(url, json=payload(cost, 61000))).status_code == 200
    updated = (await client.get(f"/wizard/document/{doc}/line-items")).json()["value_review_candidates"]
    cost = next(c for c in updated if c["row_id"] == cost["row_id"])
    assert cost["expected_value"] == -61000 and cost["review_original_value"] == -60000
    assert calculation_value("pnl", "cogs", 61000) == -61000
    other = await client.post("/auth/register", data={"email": "other-review@example.com", "password": "password123"})
    assert other.status_code == 201
    assert (await client.get(f"/wizard/document/{doc}/line-items")).status_code == 404
    assert (await client.post(url, json=payload(cost))).status_code == 404
    assert (await client.delete(f"{url}/{cost['row_id']}")).status_code == 404


@pytest.mark.asyncio
async def test_ambiguous_or_unverified_sources_never_offer_transcription(client, fresh_all_db, tmp_path):
    _, _, doc, parsed, _ = await source(client, tmp_path)
    async with aiosqlite.connect(main.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM documents WHERE id=?", (doc,)) as cur:
            document = dict(await cur.fetchone())
        rows = await load_value_review_rows(db, doc)
    assert value_review_candidates(document, parsed, rows)
    for change in ({"filename": "accounts.xlsx"}, {"filepath": str(tmp_path / "missing.pdf")},
                   {"currency_source": "source_conflict"}, {"unit_source": "unidentified"},
                   {"source_currency": None}):
        assert not value_review_candidates({**document, **change}, parsed, rows)
    no_links = {**parsed, "source_page_links_available": False}
    assert not value_review_candidates(document, no_links, rows)
    duplicate = deepcopy(parsed)
    duplicate["line_items"].append(deepcopy(duplicate["line_items"][0]))
    assert not any(c["label"] == "Revenue" for c in value_review_candidates(document, duplicate, rows))
    duplicate_rows = [*rows, dict(rows[0])]
    assert not any(c["label"] == "Revenue" and c["period"] == rows[0]["period"]
                   for c in value_review_candidates(document, parsed, duplicate_rows))
    changed = deepcopy(parsed)
    changed["line_items"][0]["values"]["2026"] = 123
    assert not any(c["label"] == "Revenue" and c["period"] == "2026"
                   for c in value_review_candidates(document, changed, rows))
