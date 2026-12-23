import asyncio

import aiosqlite
import pytest

import main


async def create_business(client, email):
    response = await client.post("/auth/register", data={"email": email, "password": "password123"})
    assert response.status_code == 201
    async with aiosqlite.connect(main.DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO companies (name, exchange, user_id) VALUES (?, 'Private', ?)",
            (email.split("@")[0], response.json()["id"]),
        )
        await db.commit()
        return cursor.lastrowid


@pytest.mark.asyncio
async def test_profile_round_trip_and_unapproved_notes(client, fresh_all_db):
    company = await create_business(client, "profile-owner@example.invalid")
    path = f"/wizard/company/{company}/business-profile"
    initial = (await client.get(path)).json()
    assert initial["version"] == 0 and initial["adjustment_notes"] == []
    payload = {
        "expected_version": 0, "sector": "Manufacturing", "description": "Makes parts",
        "products_services": "Components", "market_position": "Regional",
        "management_overview": "Owner and operations manager",
        "adjustment_notes": [{"label": "One-off cost", "amount": 1200, "currency": "NZD",
                              "period": "FY2025", "rationale": "Invoice to verify"}],
    }
    saved = await client.put(path, json=payload)
    assert saved.status_code == 200
    assert saved.json()["version"] == 1
    assert (await client.get(path)).json() == saved.json()
    assert (await client.put(path, json=payload)).status_code == 409
    async with aiosqlite.connect(main.DB_PATH) as db:
        row = await (await db.execute("SELECT COUNT(*) FROM ebitda_adjustments WHERE company_id=?", (company,))).fetchone()
        assert row[0] == 0


@pytest.mark.asyncio
async def test_profile_is_scoped_and_pilot_closed(client, fresh_all_db, monkeypatch):
    company = await create_business(client, "profile-first@example.invalid")
    await create_business(client, "profile-second@example.invalid")
    path = f"/wizard/company/{company}/business-profile"
    assert (await client.get(path)).status_code == 404
    assert (await client.put(path, json={"expected_version": 0})).status_code == 404
    own = await create_business(client, "profile-third@example.invalid")
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "true")
    assert (await client.get(f"/wizard/company/{own}/business-profile")).status_code == 403
    assert (await client.put(f"/wizard/company/{own}/business-profile", json={"expected_version": 0})).status_code == 403


@pytest.mark.asyncio
async def test_profile_concurrent_saves_and_validation(client, fresh_all_db):
    company = await create_business(client, "profile-race@example.invalid")
    path = f"/wizard/company/{company}/business-profile"
    results = await asyncio.gather(*(client.put(path, json={"expected_version": 0, "description": text})
                                     for text in ("first", "second")))
    assert sorted(r.status_code for r in results) == [200, 409]
    for amount in (True, "NaN", "Infinity", 1e20):
        response = await client.put(path, json={"expected_version": 1, "adjustment_notes": [{
            "label": "Cost", "amount": amount, "currency": "NZD", "period": "FY2025", "rationale": "Check",
        }]})
        assert response.status_code == 422
    assert (await client.get(path)).json()["version"] == 1


@pytest.mark.asyncio
async def test_create_business_without_statements_and_reuse_name(client, fresh_all_db):
    registration = await client.post("/auth/register", data={"email": "new-profile@example.invalid", "password": "password123"})
    assert registration.status_code == 201
    created = await client.post("/wizard/company", json={"name": "  Straße   Workshop  "})
    assert created.status_code == 200
    business = created.json()
    assert business["created"] is True
    duplicate = await client.post("/wizard/company", json={"name": "STRASSE Workshop"})
    assert duplicate.json() == {**business, "created": False}
    company_id = business["company_id"]
    assert (await client.get(f"/wizard/company/{company_id}/business-profile")).status_code == 200
    for query in ("", "?page_size=12", "?page_size=12&search=STRASSE"):
        response = await client.get("/wizard/workspace" + query)
        assert response.status_code == 200
        rows = response.json()["businesses"]
        assert len(rows) == 1
        assert rows[0]["company_id"] == company_id
        assert rows[0]["document_count"] == rows[0]["ready_document_count"] == 0
        assert rows[0]["processing_document_count"] == rows[0]["failed_document_count"] == 0
    documents = await client.get(f"/wizard/company/{company_id}/documents")
    assert documents.status_code == 200 and documents.json()["documents"] == []
    assert (await client.post("/wizard/company", json={"name": "   "})).status_code == 422
    assert (await client.post("/wizard/company", json={"name": "Bad\nName"})).status_code == 422


@pytest.mark.asyncio
async def test_create_business_concurrent_and_account_scoped(client, fresh_all_db, monkeypatch):
    await client.post("/auth/register", data={"email": "create-first@example.invalid", "password": "password123"})
    responses = await asyncio.gather(*(client.post("/wizard/company", json={"name": "Harbour Ltd"}) for _ in range(2)))
    assert all(response.status_code == 200 for response in responses)
    assert sorted(response.json()["created"] for response in responses) == [False, True]
    first = responses[0].json()["company_id"]
    assert responses[1].json()["company_id"] == first
    await client.post("/auth/register", data={"email": "create-second@example.invalid", "password": "password123"})
    second = (await client.post("/wizard/company", json={"name": "Harbour Ltd"})).json()
    assert second["created"] and second["company_id"] != first
    assert (await client.get(f"/wizard/company/{first}/business-profile")).status_code == 404
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "true")
    assert (await client.post("/wizard/company", json={"name": "Closed"})).status_code == 403


@pytest.mark.asyncio
async def test_profile_creation_and_upload_resolve_the_same_business(client, fresh_all_db):
    from pathlib import Path

    await client.post("/auth/register", data={"email": "create-upload@example.invalid", "password": "password123"})
    sample = Path(__file__).resolve().parents[1] / "web/e2e/fixtures/sample.pdf"
    created, uploaded = await asyncio.gather(
        client.post("/wizard/company", json={"name": "Straße Workshop"}),
        client.post("/wizard/upload", data={"business_name": "STRASSE  Workshop"},
                    files=[("files", ("accounts.pdf", sample.read_bytes(), "application/pdf"))]),
    )
    assert created.status_code == 200
    assert uploaded.status_code == 201
    assert created.json()["company_id"] == uploaded.json()["company_id"]
    workspace = (await client.get("/wizard/workspace?page_size=12")).json()
    assert workspace["total"] == 1
    assert workspace["businesses"][0]["document_count"] == 1


@pytest.mark.parametrize("report_type,key", [
    ("valuation_advisory", "business_overview"),
    ("bank_credit_paper", "borrower_and_sponsor_profile"),
])
def test_reviewed_profile_is_attributed_and_attached_once(report_type, key):
    from fastapi import HTTPException

    content = {key: {"narrative": "Existing narrative", "table": {"headers": [], "rows": []}}}
    answers = {"reviewed_business_profile": "  Products: machined parts\n Management: two managers  "}
    main._attach_reviewed_business_profile(content, report_type, answers)
    main._attach_reviewed_business_profile(content, report_type, answers)
    narrative = content[key]["narrative"]
    assert narrative.count("User-reviewed business context") == 1
    assert "Context supplied by the account user. Independent verification is required." in narrative
    assert "Products: machined parts\nManagement: two managers" in narrative
    assert content[key]["table"] == {"headers": [], "rows": []}
    for invalid in ({"text": "bad"}, "x" * 1201, "bad\x00text"):
        with pytest.raises(HTTPException) as error:
            main._attach_reviewed_business_profile({}, report_type, {"reviewed_business_profile": invalid})
        assert error.value.status_code == 422


@pytest.mark.parametrize("report_type", ["valuation_advisory", "bank_credit_paper"])
def test_reviewed_profile_survives_intake_validation(report_type):
    if report_type == "valuation_advisory":
        answers = {"valuation_purpose": "understand_value", "owner_dependency": "shared",
                   "customer_concentration": "10_to_25", "revenue_quality": "mixed",
                   "revenue_outlook": "not_sure"}
        validate = main._validate_valuation_intake_answers
    else:
        answers = {"loan_purpose": "Equipment", "amount_requested": 300000, "proposed_term_years": 5,
                   "conservative_funding_cost_pct": 8, "lvr_percent": 60,
                   "security_package": "fleet", "repayment_profile": "principal_and_interest"}
        validate = main._validate_bank_credit_intake_answers
    answers["reviewed_business_profile"] = "Products: parts\nManagement: two managers"
    validate(answers)
    assert answers["reviewed_business_profile"] == "Products: parts\nManagement: two managers"
