"""Allocation corrections must learn only from explicit, owned source lines."""
import json

import aiosqlite
import pytest

import ingestion
import main
from db import _migrate_db, get_confirmed_mappings, get_sync_conn
from rule_extractor import rule_based_extract


async def _source(client, email, pages=None):
    registered = await client.post('/auth/register', data={'email': email, 'password': 'password123'})
    assert registered.status_code == 201
    user_id = registered.json()['id']
    pages = pages or ['Income Statement\n2026 2025\nSubscription takings 150000 100000\nNet profit 30000 25000']
    parsed = rule_based_extract(pages)
    parsed['source_pages'] = pages
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute("INSERT INTO companies (name, exchange, user_id) VALUES (?, 'Private', ?)", (email, user_id)) as cur:
            company_id = cur.lastrowid
        async with db.execute("INSERT INTO documents (company_id, user_id, filename, filepath, extraction_status, raw_provider_response) VALUES (?, ?, 'accounts.pdf', ?, 'done', ?)", (company_id, user_id, f'/tmp/{email}.pdf', json.dumps(parsed))) as cur:
            document_id = cur.lastrowid
        await db.commit()
    return user_id, document_id


@pytest.mark.asyncio
async def test_document_entity_mismatch_is_visible_and_blocks_intake_until_confirmed(client, fresh_all_db):
    cover = "GREAT BUSINESSES\nANNUAL REPORT\nFOR THE YEAR ENDED 31 MARCH 2026"
    auditor_report = (
        "INDEPENDENT AUDITOR'S REPORT\n"
        "To the Shareholders of Fictional Workshop Limited\n"
        "We audited the consolidated financial statements, including the consolidated statement of financial position."
    )
    statement = (
        "FICTIONAL WORKSHOP ANNUAL REPORT 2026\n"
        "CONSOLIDATED STATEMENT OF COMPREHENSIVE INCOME\n"
        "for the year ended 31 March 2026\n"
        "Fictional Workshop Limited\n"
        "Consolidated statement of comprehensive income\n"
        "2026 2025\nRevenue 1440000 1350000"
    )
    pages = [cover] + [f"Annual report section {i}" for i in range(38)]
    pages += [auditor_report] + [f"Annual report section {i}" for i in range(4)] + [statement]
    assert len(pages) == 45
    user_id, document_id = await _source(
        client,
        "entity-mismatch-owner@example.com",
        pages,
    )


    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute(
            "SELECT company_id FROM documents WHERE id=? AND user_id=?",
            (document_id, user_id),
        ) as cur:
            company_id = (await cur.fetchone())[0]
        await db.execute(
            "UPDATE companies SET name='Harbour Panel Repairs Limited' WHERE id=? AND user_id=?",
            (company_id, user_id),
        )
        await db.commit()

    financial_review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert financial_review.status_code == 200
    identity = financial_review.json()["document_identity_review"][0]
    assert identity["status"] == "needs_confirmation"
    assert identity["detected_entity_name"] == "Fictional Workshop Limited"
    assert identity["source_page"] == 45
    assert identity["business_name"] == "Harbour Panel Repairs Limited"

    intake = await client.post(
        "/wizard/intake-review",
        json={
            "company_id": company_id,
            "source_document_ids": [document_id],
            "report_type": "valuation_advisory",
            "intake_answers": {},
        },
    )
    assert intake.status_code == 409
    assert "Fictional Workshop Limited" in intake.json()["detail"]
    assert "Harbour Panel Repairs Limited" in intake.json()["detail"]
    assert "Open page 45" in intake.json()["detail"]

    group_confirmation = await client.post(
        f"/wizard/document/{document_id}/identity-confirmation",
        json={
            "company_id": company_id,
            "source_entity_name": "Fictional Workshop Limited",
            "relationship": "group_or_consolidated_accounts",
        },
    )
    assert group_confirmation.status_code == 422

    confirmation = await client.post(
        f"/wizard/document/{document_id}/identity-confirmation",
        json={
            "company_id": company_id,
            "source_entity_name": "Fictional Workshop Limited",
            "relationship": "same_business_other_name",
        },
    )
    assert confirmation.status_code == 200
    assert confirmation.json()["status"] == "confirmed"

    refreshed_review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert refreshed_review.status_code == 200
    assert refreshed_review.json()["document_identity_review"][0]["status"] == "confirmed"
    identity_warnings = main._document_identity_disclosure_warnings(
        refreshed_review.json()["document_identity_review"]
    )
    assert len(identity_warnings) == 1
    assert "Fictional Workshop Limited" in identity_warnings[0]
    assert "not independently verified" in identity_warnings[0]
    report_content = main._append_financial_period_caveat(
        {"financial_performance": {"narrative": "Financial analysis."}, "introduction": "Basis."},
        "valuation_advisory",
        identity_warnings,
    )
    assert "Source identity limitation" in report_content["financial_performance"]["narrative"]
    assert "Financial period limitation: Source identity" not in report_content["financial_performance"]["narrative"]
    assert "Source identity limitation" in report_content["introduction"]
    credit_content = main._append_financial_period_caveat(
        {"financial_performance_forecast": {"narrative": "Credit analysis."}},
        "bank_credit_paper",
        identity_warnings,
    )
    assert "Source identity limitation" in credit_content["financial_performance_forecast"]["narrative"]
    assert main._public_report_intake_answers({"_document_identity_warnings": identity_warnings, "public": "answer"}) == {
        "public": "answer"
    }
    intake_after_confirmation = await client.post(
        "/wizard/intake-review",
        json={
            "company_id": company_id,
            "source_document_ids": [document_id],
            "report_type": "valuation_advisory",
            "intake_answers": {},
        },
    )
    assert intake_after_confirmation.status_code != 409


def test_unidentified_entity_warning_describes_cover_and_statement_heading_checks():
    warnings = main._document_identity_disclosure_warnings([{
        "filename": "annual-report.pdf",
        "business_name": "Harbour Panel Repairs Limited",
        "detected_entity_name": None,
        "source_page": None,
        "status": "not_detected",
    }])

    assert len(warnings) == 1
    assert "near the cover or a financial-statement heading" in warnings[0]
    assert "page 1" not in warnings[0]


@pytest.mark.asyncio
async def test_owner_cannot_confirm_name_change_when_no_source_entity_was_detected(client, fresh_all_db):
    user_id, document_id = await _source(
        client,
        "unidentified-entity-owner@example.com",
        ["Statement of Profit and Loss\nYear ended 31 March 2026\nRevenue 100000"],
    )
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute(
            "SELECT company_id FROM documents WHERE id=? AND user_id=?",
            (document_id, user_id),
        ) as cur:
            company_id = (await cur.fetchone())[0]

    response = await client.post(
        f"/wizard/document/{document_id}/identity-confirmation",
        json={
            "company_id": company_id,
            "source_entity_name": "Fictional Workshop Limited",
            "relationship": "same_business_other_name",
        },
    )

    assert response.status_code == 409
    assert "near the cover or a financial-statement heading" in response.json()["detail"]


@pytest.mark.asyncio
async def test_report_generation_gate_rejects_unconfirmed_document_identity(client, fresh_all_db):
    _, document_id = await _source(
        client,
        "entity-generation-gate-owner@example.com",
        ["Fictional Workshop Limited\nStatement of Profit and Loss\nRevenue 100000"],
    )
    async with aiosqlite.connect(main.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT d.company_id, d.user_id, c.name FROM documents d JOIN companies c ON c.id=d.company_id WHERE d.id=?",
            (document_id,),
        ) as cur:
            row = dict(await cur.fetchone())
        await db.execute(
            "UPDATE companies SET name='Harbour Panel Repairs Limited' WHERE id=?",
            (row["company_id"],),
        )
        await db.commit()
        with pytest.raises(main.HTTPException) as exc:
            await main._ensure_report_generation_ready(
                db,
                company_id=row["company_id"],
                user_id=row["user_id"],
                report_type="valuation_advisory",
                source_document_ids=[document_id],
                reconciliation_overrides={},
                current_user={"id": row["user_id"]},
            )

    assert exc.value.status_code == 409
    assert "Fictional Workshop Limited" in exc.value.detail


@pytest.mark.asyncio
async def test_line_item_review_includes_currency_and_source_unit(client, fresh_all_db):
    _, document_id = await _source(
        client,
        'unit-review-owner@example.com',
        ["Statement of comprehensive income (US$'000)\n2026 2025\nRevenue 150 100\nNet Profit (Loss) Before Depreciation 40 30\nNet profit 30 25"],
    )

    response = await client.get(f'/wizard/document/{document_id}/line-items')

    assert response.status_code == 200
    assert response.json()['currency'] == 'USD'
    assert response.json()['unit'] == 'thousands'
    assert any(line['values'].get('2026') == 150 for line in response.json()['line_items'])
    reported_subtotal = next(
        line for line in response.json()['line_items']
        if line['raw_label'] == 'Net Profit (Loss) Before Depreciation'
    )
    assert reported_subtotal['canonical_key'] == 'profit_before_depreciation'
    assert any(
        category['key'] == 'profit_before_depreciation'
        and category['label'] == 'Reported profit before depreciation (not EBITDA)'
        for category in response.json()['categories']['pnl']
    )


@pytest.mark.asyncio
async def test_line_item_review_preserves_page_for_identical_statement_pages(client, fresh_all_db):
    page = """Profit and Loss
    Year ended 31 March 2026
    2026 2025
    Revenue 100,000 90,000
    Gross profit 40,000 35,000
    Operating expenses (20,000) (18,000)
    EBITDA 20,000 17,000
    """
    _, document_id = await _source(
        client,
        "repeated-source-page-owner@example.com",
        [page, page],
    )

    response = await client.get(f"/wizard/document/{document_id}/line-items")

    assert response.status_code == 200
    revenue_pages = [
        line["source_page"]
        for line in response.json()["line_items"]
        if line["raw_label"] == "Revenue"
    ]
    assert revenue_pages == [1, 2]


@pytest.mark.asyncio
async def test_line_item_review_offers_combined_receivable_and_payable_categories(client, fresh_all_db):
    _, document_id = await _source(
        client,
        'combined-working-capital-owner@example.com',
        ["Statement of Financial Position (NZD)\n2026\nTrade and other receivables 250000\nTrade and other payables 100000"],
    )

    response = await client.get(f'/wizard/document/{document_id}/line-items')

    assert response.status_code == 200
    categories = {item['key']: item['label'] for item in response.json()['categories']['bs']}
    assert categories['trade_and_other_receivables'] == 'Trade and other receivables (combined)'
    assert categories['trade_and_other_payables'] == 'Trade and other payables (combined)'


@pytest.mark.asyncio
async def test_line_item_review_returns_unusable_extraction_amount_warnings(client, fresh_all_db):
    import math

    pages = [
        "Statement of Financial Performance (NZD, whole dollars)\n"
        "For the year ended 31 March 2025\n2025\nRevenue 1,000,000\nNet profit 150,000"
    ]
    user_id, document_id = await _source(
        client, 'invalid-amount-review-owner@example.com', pages
    )
    async with aiosqlite.connect(main.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """SELECT d.raw_provider_response, d.company_id, d.entity_type, c.exchange
               FROM documents d JOIN companies c ON c.id=d.company_id WHERE d.id=? AND d.user_id=?""",
            (document_id, user_id),
        ) as cur:
            document = dict(await cur.fetchone())
        parsed = json.loads(document["raw_provider_response"])
        revenue = next(row for row in parsed["rows"] if row["canonical_key"] == "revenue")
        revenue["values"]["FY2025"] = math.inf
        await ingestion.persist_extraction(
            db,
            document_id,
            document["company_id"],
            parsed,
            document["entity_type"],
            document["exchange"],
        )
        await db.execute(
            "UPDATE documents SET raw_provider_response=? WHERE id=?",
            (json.dumps(parsed), document_id),
        )
        async with db.execute(
            "SELECT value FROM financial_rows WHERE document_id=? AND row_key='revenue' AND period='FY2025'",
            (document_id,),
        ) as cur:
            stored_revenue = (await cur.fetchone())[0]
        await db.commit()

    assert stored_revenue is None
    response = await client.get(f'/wizard/document/{document_id}/line-items')

    assert response.status_code == 200
    warnings = response.json()['financial_value_warnings']
    assert len(warnings) == 1
    assert "Revenue" in warnings[0]
    assert "FY2025" in warnings[0]
    assert "withheld an unusable extracted amount" in warnings[0]


@pytest.mark.asyncio
async def test_owner_can_review_and_classify_unmapped_cash_flow_lines(client, fresh_all_db):
    _, document_id = await _source(
        client,
        'cash-flow-classification-owner@example.com',
        [
            "Statement of Cash Flows (NZD)\n2026\n"
            "Cash generated from operations 200000\n"
            "Interest paid (30000)\n"
            "Income tax paid (40000)\n"
            "Effect of exchange rate changes on cash and cash equivalents 5000\n"
            "Net cash after interest and tax 130000"
        ],
    )

    response = await client.get(f'/wizard/document/{document_id}/line-items')

    assert response.status_code == 200
    body = response.json()
    categories = {item['key']: item['label'] for item in body['categories']['cf']}
    assert categories['operating_cashflow'] == 'Cash flows from operating activities'
    assert categories['effect_of_exchange_rate_changes'] == 'Effect of exchange rate changes on cash'
    exchange_effect = next(
        item for item in body['line_items']
        if item['raw_label'] == 'Effect of exchange rate changes on cash and cash equivalents'
    )
    assert exchange_effect['canonical_key'] == 'effect_of_exchange_rate_changes'
    subtotal = next(
        item for item in body['line_items']
        if item['raw_label'] == 'Cash generated from operations'
    )
    assert subtotal['canonical_key'] is None
    assert 'intermediate subtotal before interest and tax paid' in subtotal['review_note']
    final_cash_flow = next(
        item for item in body['line_items']
        if item['raw_label'] == 'Net cash after interest and tax'
    )
    assert final_cash_flow['canonical_key'] is None
    mapping = await client.post(
        f'/wizard/document/{document_id}/mappings',
        json={'mappings': [{'line_index': final_cash_flow['line_index'], 'canonical_key': 'operating_cashflow'}]},
    )
    assert mapping.status_code == 200, mapping.text

    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute(
            "SELECT row_key, value FROM financial_rows WHERE document_id=? AND statement='cf'",
            (document_id,),
        ) as cur:
            rows = await cur.fetchall()
    assert {tuple(row) for row in rows} == {
        ('operating_cashflow', 130000),
        ('effect_of_exchange_rate_changes', 5000.0),
    }


@pytest.mark.asyncio
async def test_fx_cash_effect_survives_source_review_and_credit_report_generation(
    client, fresh_all_db, monkeypatch, tmp_path
):
    pages = [
        """Statement of comprehensive income for the year ended 31 March 2025
        NZD whole dollars
        Revenue 1,000,000
        Cost of sales (600,000)
        Gross profit 400,000
        Operating expenses (200,000)
        EBITDA 200,000
        Depreciation (20,000)
        Operating profit 180,000
        Interest expense (10,000)
        Profit before tax 170,000
        Income tax expense (51,000)
        Net profit after tax 119,000
        """,
        """Statement of financial position as at 31 March 2025
        NZD whole dollars
        Cash and bank 100,000
        Trade debtors 80,000
        Inventory 50,000
        Fixed assets 200,000
        Total assets 430,000
        Trade creditors 40,000
        Short-term debt 20,000
        Long-term debt 100,000
        Total liabilities 160,000
        Shareholders equity 270,000
        """,
        """Statement of cash flows for the year ended 31 March 2025
        NZD whole dollars
        Net cash from operating activities 170,000
        Net cash from investing activities (50,000)
        Net cash from financing activities (40,000)
        Effect of exchange rate changes on cash and cash equivalents 5,000
        Net movement in cash and cash equivalents 85,000
        """,
    ]
    email = "fx-credit-report@example.com"
    _, document_id = await _source(client, email, pages)
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute("SELECT company_id FROM documents WHERE id=?", (document_id,)) as cur:
            company_id = (await cur.fetchone())[0]

    source_review = await client.get(f"/wizard/document/{document_id}/line-items")
    assert source_review.status_code == 200, source_review.text
    fx_line = next(
        item for item in source_review.json()["line_items"]
        if item["raw_label"] == "Effect of exchange rate changes on cash and cash equivalents"
    )
    assert fx_line["canonical_key"] == "effect_of_exchange_rate_changes"
    mapping = await client.post(
        f"/wizard/document/{document_id}/mappings",
        json={"mappings": [{
            "line_index": fx_line["line_index"],
            "canonical_key": "effect_of_exchange_rate_changes",
        }]},
    )
    assert mapping.status_code == 200, mapping.text

    financial_review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert financial_review.status_code == 200, financial_review.text
    cash_review = financial_review.json()["cash_flow"]["periods"][0]
    assert cash_review["checks"][0]["status"] == "reconciled"
    assert cash_review["checks"][0]["name"] == (
        "Operating + investing + financing + exchange-rate effect = net cash movement"
    )

    monkeypatch.setenv("ACCOUNTIQ_REPORT_GENERATION_MODE", "evidence")
    monkeypatch.setattr(main, "E2E_MODE", False)
    monkeypatch.setattr(main, "EXPORT_DIR", tmp_path / "report-exports")

    async def no_email(*_args, **_kwargs):
        return None

    monkeypatch.setattr(main, "send_report_ready_email", no_email)
    report = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_ids": [document_id],
            "report_type": "bank_credit_paper",
            "intake_answers": {
                "loan_purpose": "Refinance existing debt",
                "amount_requested": 250_000,
                "proposed_term_years": 5,
                "conservative_funding_cost_pct": 8.5,
                "lvr_percent": 60,
                "security_package": "general_security",
                "repayment_profile": "principal_and_interest",
                "public_source_unavailable": True,
            },
        },
    )
    assert report.status_code == 201, report.text
    report_id = report.json()["report_id"]
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute("SELECT status, content FROM reports WHERE id=?", (report_id,)) as cur:
            stored_report = await cur.fetchone()
    assert stored_report[0] == "done"
    content = json.loads(stored_report[1])
    cash_flow_table = content["financial_performance_forecast"]["historical_cash_flow_table"]
    assert "Exchange-rate effect on cash" in cash_flow_table["headers"]
    assert cash_flow_table["rows"][0][4:6] == ["$5,000", "$85,000"]
    assert cash_flow_table["rows"][0][-1] == "Reconciled"
    html = main._render_report_sections_html(
        content,
        ["financial_performance_forecast"],
        "bank_credit_paper",
    )
    assert "Cash-conversion and reconciliation checks" in html
    assert "Operating CF / net profit" in html
    assert "$5,000" in html and "$85,000" in html

    import pdfplumber

    pdf_path = tmp_path / "report-exports" / f"report-{report_id}.pdf"
    assert pdf_path.is_file()
    with pdfplumber.open(pdf_path) as pdf:
        pdf_text = " ".join(" ".join((page.extract_text() or "").split()) for page in pdf.pages)
    assert "$5,000" in pdf_text
    assert "$85,000" in pdf_text
    assert "Cash-conversion and reconciliation checks" in pdf_text
    assert "Operating CF / net profit" in pdf_text


@pytest.mark.asyncio
async def test_line_item_review_does_not_invent_missing_currency_or_unit(client, fresh_all_db):
    _, document_id = await _source(client, 'unknown-unit-review-owner@example.com')
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute('SELECT raw_provider_response FROM documents WHERE id=?', (document_id,)) as cur:
            parsed = json.loads((await cur.fetchone())[0])
        parsed.pop('currency', None)
        parsed.pop('unit', None)
        await db.execute(
            'UPDATE documents SET raw_provider_response=? WHERE id=?',
            (json.dumps(parsed), document_id),
        )
        await db.commit()

    response = await client.get(f'/wizard/document/{document_id}/line-items')

    assert response.status_code == 200
    assert response.json()['currency'] is None
    assert response.json()['currency_confirmation_allowed'] is True
    assert response.json()['currency_source'] == 'unidentified'
    assert response.json()['unit'] is None


@pytest.mark.asyncio
async def test_owner_can_confirm_nzd_only_after_currency_is_unidentified_and_source_is_available(client, fresh_all_db):
    _, document_id = await _source(
        client,
        'currency-confirm-owner@example.com',
        ['Income Statement\n2026 2025\nRevenue 150000 100000\nNet profit 30000 25000'],
    )

    confirmation = await client.post(
        f'/wizard/document/{document_id}/currency-confirmation',
        json={'currency': 'NZD'},
    )

    assert confirmation.status_code == 200, confirmation.text
    assert confirmation.json()['currency_source'] == 'user_confirmed'
    review = await client.get(f'/wizard/document/{document_id}/line-items')
    assert review.json()['currency'] == 'NZD'
    assert review.json()['currency_source'] == 'user_confirmed'
    assert review.json()['currency_confirmation_allowed'] is False
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute('SELECT source_currency, confirmed_currency, currency_source FROM documents WHERE id=?', (document_id,)) as cur:
            assert tuple(await cur.fetchone()) == (None, 'NZD', 'user_confirmed')


@pytest.mark.asyncio
async def test_owner_can_confirm_statement_scale_after_source_review(client, fresh_all_db):
    _, document_id = await _source(
        client,
        'scale-confirm-owner@example.com',
        ['Statement of Financial Performance (NZD)\n2026 2025\nRevenue 150000 100000\nNet profit 30000 25000'],
    )
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute('SELECT company_id FROM documents WHERE id=?', (document_id,)) as cur:
            company_id = (await cur.fetchone())[0]
        await db.execute(
            """INSERT INTO financial_rows
               (document_id, company_id, statement, row_key, row_label, period, value, unit)
               VALUES (?, ?, 'pnl', 'revenue', 'Revenue', 'FY2026', 150000, NULL)""",
            (document_id, company_id),
        )
        await db.commit()

    before = await client.get(f'/wizard/document/{document_id}/line-items')
    assert before.json()['unit'] is None
    assert before.json()['unit_source'] == 'unidentified'
    assert before.json()['unit_confirmation_allowed'] is True

    confirmed = await client.post(
        f'/wizard/document/{document_id}/unit-confirmation',
        json={'unit': 'whole'},
    )
    assert confirmed.status_code == 200, confirmed.text
    after = await client.get(f'/wizard/document/{document_id}/line-items')
    assert after.json()['unit'] == 'whole'
    assert after.json()['unit_source'] == 'user_confirmed'
    assert after.json()['unit_confirmation_allowed'] is False
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute(
            'SELECT confirmed_unit, unit_source FROM documents WHERE id=?', (document_id,)
        ) as cur:
            assert tuple(await cur.fetchone()) == ('whole', 'user_confirmed')
        async with db.execute(
            'SELECT value, unit FROM financial_rows WHERE document_id=?', (document_id,)
        ) as cur:
            assert tuple(await cur.fetchone()) == (150000, 'whole')


@pytest.mark.asyncio
async def test_confirmed_scale_survives_mapping_review_and_reconciliation(client, fresh_all_db):
    _, document_id = await _source(
        client,
        'confirmed-scale-mapping-owner@example.com',
        ["Income Statement (NZD)\n2026 2025\nSubscription takings 150000 100000\nNet profit 30000 25000"],
    )
    lines = await client.get(f'/wizard/document/{document_id}/line-items')
    assert lines.status_code == 200
    line = next(item for item in lines.json()['line_items'] if item['raw_label'] == 'Subscription takings')

    confirmed = await client.post(
        f'/wizard/document/{document_id}/unit-confirmation',
        json={'unit': 'whole'},
    )
    assert confirmed.status_code == 200, confirmed.text
    mapped = await client.post(
        f'/wizard/document/{document_id}/mappings',
        json={'mappings': [{'line_index': line['line_index'], 'canonical_key': 'revenue'}]},
    )
    assert mapped.status_code == 200, mapped.text

    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute(
            'SELECT DISTINCT unit FROM financial_rows WHERE document_id=?', (document_id,)
        ) as cur:
            assert {row[0] for row in await cur.fetchall()} == {'whole'}
        async with db.execute(
            'SELECT company_id FROM documents WHERE id=?', (document_id,)
        ) as cur:
            company_id = (await cur.fetchone())[0]
        # Also cover older rows where reclassification had already lost the
        # copied line-level unit but the document still holds the confirmation.
        await db.execute('UPDATE financial_rows SET unit=NULL WHERE document_id=?', (document_id,))
        await db.commit()

    review = await client.post(
        '/wizard/financial-review',
        json={'company_id': company_id, 'source_document_ids': [document_id]},
    )
    assert review.status_code == 200, review.text
    assert review.json()['unit_review']['ready'] is True
    assert any(row['row_key'] == 'revenue' and row['value'] == 150000 for row in review.json()['rows'])


@pytest.mark.asyncio
async def test_owner_cannot_override_conflicting_statement_scales(client, fresh_all_db):
    _, document_id = await _source(
        client,
        'scale-conflict-owner@example.com',
        [
            "Statement of Financial Performance ($'000)\n2026 2025\nRevenue 150 100",
            "Statement of Financial Position ($m)\n2026 2025\nTotal assets 5 4",
        ],
    )

    review = await client.get(f'/wizard/document/{document_id}/line-items')
    assert review.json()['unit_conflict'] is True
    assert review.json()['unit_confirmation_allowed'] is False
    rejected = await client.post(
        f'/wizard/document/{document_id}/unit-confirmation',
        json={'unit': 'thousands'},
    )
    assert rejected.status_code == 409
    assert 'different scales' in rejected.json()['detail']


@pytest.mark.asyncio
async def test_owner_review_blocks_same_page_conflicting_currency_and_scale(client, fresh_all_db):
    _, document_id = await _source(
        client,
        'same-page-currency-scale-conflict@example.com',
        [
            "Statement of Financial Position\n"
            "NZD $'000\n"
            "As at 31 March 2025\n"
            "Cash 100\n"
            "Total current assets 150\n"
            "Total assets 200\n"
            "Statement of Cash Flows\n"
            "USD $m\n"
            "Year ended 31 March 2025\n"
            "Net cash from operating activities 2"
        ],
    )

    review = await client.get(f'/wizard/document/{document_id}/line-items')
    assert review.status_code == 200
    assert review.json()['currency_source'] == 'source_conflict'
    assert review.json()['currency_confirmation_allowed'] is False
    assert review.json()['unit_conflict'] is True
    assert review.json()['unit_confirmation_allowed'] is False

    currency_confirmation = await client.post(
        f'/wizard/document/{document_id}/currency-confirmation',
        json={'currency': 'NZD'},
    )
    unit_confirmation = await client.post(
        f'/wizard/document/{document_id}/unit-confirmation',
        json={'unit': 'thousands'},
    )
    assert currency_confirmation.status_code == 409
    assert unit_confirmation.status_code == 409


@pytest.mark.asyncio
async def test_owner_cannot_override_explicit_foreign_or_conflicting_currency(client, fresh_all_db):
    _, foreign_document_id = await _source(
        client,
        'currency-foreign-owner@example.com',
        ["Statement of comprehensive income (AUD)\n2026 2025\nRevenue 150 100"],
    )
    foreign = await client.post(
        f'/wizard/document/{foreign_document_id}/currency-confirmation',
        json={'currency': 'NZD'},
    )
    assert foreign.status_code == 409

    _, conflict_document_id = await _source(
        client,
        'currency-conflict-owner@example.com',
        [
            'Statement of comprehensive income (NZD)\n2026 2025\nRevenue 150 100',
            'Statement of financial position (AUD)\n2026 2025\nTotal assets 500 400',
        ],
    )
    conflict = await client.post(
        f'/wizard/document/{conflict_document_id}/currency-confirmation',
        json={'currency': 'NZD'},
    )
    assert conflict.status_code == 409


@pytest.mark.asyncio
async def test_migration_downgrades_historical_assumed_nzd_without_source_evidence(client, fresh_all_db):
    _, unknown_document_id = await _source(
        client,
        'legacy-currency-unknown@example.com',
        ['Income Statement\n2026 2025\nRevenue 150000 100000\nNet profit 30000 25000'],
    )
    _, stated_document_id = await _source(
        client,
        'legacy-currency-stated@example.com',
        ['Income Statement (NZD)\n2026 2025\nRevenue 150000 100000\nNet profit 30000 25000'],
    )
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute('SELECT raw_provider_response FROM documents WHERE id=?', (unknown_document_id,)) as cur:
            unknown_parsed = json.loads((await cur.fetchone())[0])
        unknown_parsed['currency'] = 'NZD'  # historical extractor default
        await db.execute(
            "UPDATE documents SET raw_provider_response=?, currency_source=NULL, source_currency=NULL WHERE id=?",
            (json.dumps(unknown_parsed), unknown_document_id),
        )
        await db.execute(
            "UPDATE documents SET currency_source=NULL, source_currency=NULL WHERE id=?",
            (stated_document_id,),
        )
        await db.commit()

    conn = get_sync_conn()
    try:
        _migrate_db(conn)
    finally:
        conn.close()

    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute(
            "SELECT source_currency, currency_source FROM documents WHERE id=?",
            (unknown_document_id,),
        ) as cur:
            assert tuple(await cur.fetchone()) == (None, 'legacy_unverified')
        async with db.execute(
            "SELECT source_currency, currency_source FROM documents WHERE id=?",
            (stated_document_id,),
        ) as cur:
            assert tuple(await cur.fetchone()) == ('NZD', 'source_identified')


@pytest.mark.asyncio
async def test_confirmed_mapping_updates_source_values_and_learns_only_for_its_owner(client, fresh_all_db):
    user_id, document_id = await _source(client, 'learning-owner@example.com')
    response = await client.get(f'/wizard/document/{document_id}/line-items')
    assert response.status_code == 200
    line = next(r for r in response.json()['line_items'] if r['raw_label'] == 'Subscription takings')
    response = await client.post(f'/wizard/document/{document_id}/mappings', json={'mappings': [{'line_index': line['line_index'], 'canonical_key': 'revenue'}]})
    assert response.status_code == 200, response.text
    async with aiosqlite.connect(main.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        mappings = await get_confirmed_mappings(db, user_id)
        assert len(mappings) == 1
        assert await get_confirmed_mappings(db, user_id + 100) == []
        async with db.execute("SELECT value FROM financial_rows WHERE document_id=? AND row_key='revenue' AND period='2026'", (document_id,)) as cur:
            assert (await cur.fetchone())['value'] == 150000
    later = rule_based_extract(['Income Statement\n2028 2027\nSubscription takings 220000 180000'], confirmed_mappings=mappings)
    assert later['rows'][0]['values']['2028'] == 220000


@pytest.mark.asyncio
async def test_owner_can_reclassify_duplicate_source_line_and_clear_reconciliation_conflict(
    client,
    fresh_all_db,
):
    _, document_id = await _source(
        client,
        'duplicate-source-line-owner@example.com',
        [
            "Income Statement (NZD, whole dollars)\n"
            "FY2026\nRevenue 1000000\nTotal income 850000\nEBITDA 200000"
        ],
    )
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute("SELECT company_id FROM documents WHERE id=?", (document_id,)) as cur:
            company_id = (await cur.fetchone())[0]
        for raw_label, value in (("Revenue", 1_000_000), ("Total income", 850_000), ("EBITDA", 200_000)):
            await db.execute(
                """INSERT INTO financial_rows
                   (document_id, company_id, statement, row_key, row_label, period,
                    source_period, source_page, value, currency, unit, source_text)
                   VALUES (?, ?, 'pnl', ?, ?, 'FY2026', 'FY2026', 1, ?, 'NZD', 'whole', ?)""",
                (
                    document_id,
                    company_id,
                    "ebitda" if raw_label == "EBITDA" else "revenue",
                    raw_label,
                    value,
                    raw_label,
                ),
            )
        await db.commit()

    before = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert before.status_code == 200, before.text
    assert len(before.json()["unresolved_source_line_conflicts"]) == 1
    assert not any(row["row_key"] == "revenue" for row in before.json()["rows"])

    lines = (await client.get(f"/wizard/document/{document_id}/line-items")).json()["line_items"]
    duplicate_line = next(line for line in lines if line["raw_label"] == "Total income")
    classified = await client.post(
        f"/wizard/document/{document_id}/mappings",
        json={"mappings": [{"line_index": duplicate_line["line_index"], "canonical_key": "ignore"}]},
    )
    assert classified.status_code == 200, classified.text

    after = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert after.status_code == 200, after.text
    body = after.json()
    assert body["unresolved_source_line_conflicts"] == []
    revenue = next(row for row in body["rows"] if row["row_key"] == "revenue")
    assert revenue["value"] == 1_000_000
    reviewed_lines = (await client.get(f"/wizard/document/{document_id}/line-items")).json()["line_items"]
    assert next(line for line in reviewed_lines if line["raw_label"] == "Total income")["canonical_key"] == "ignore"


@pytest.mark.asyncio
async def test_owner_can_resolve_conflicting_parser_alias_after_real_extraction(client, fresh_all_db):
    pages = [
        "Statement of Financial Performance (NZD, whole dollars)\n"
        "For the year ended 31 March 2025\n2025\n"
        "Revenue 1,000,000\n"
        "Profit before tax 150,000\n"
        "Net profit before tax 50,000"
    ]
    user_id, document_id = await _source(
        client,
        "parser-pbt-review-owner@example.com",
        pages,
    )
    parsed = rule_based_extract(pages)
    parsed["source_pages"] = pages
    async with aiosqlite.connect(main.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT company_id, entity_type FROM documents WHERE id=? AND user_id=?",
            (document_id, user_id),
        ) as cur:
            document = dict(await cur.fetchone())
        async with db.execute(
            "SELECT exchange FROM companies WHERE id=? AND user_id=?",
            (document["company_id"], user_id),
        ) as cur:
            company = dict(await cur.fetchone())
        await ingestion.persist_extraction(
            db,
            document_id,
            document["company_id"],
            parsed,
            document["entity_type"],
            company["exchange"],
        )
        await db.commit()

    before = await client.post(
        "/wizard/financial-review",
        json={"company_id": document["company_id"], "source_document_ids": [document_id]},
    )
    assert before.status_code == 200, before.text
    assert before.json()["unresolved_source_line_conflicts"][0]["row_key"] == "pbt"
    assert not any(row["row_key"] == "pbt" for row in before.json()["rows"])

    lines = (await client.get(f"/wizard/document/{document_id}/line-items")).json()["line_items"]
    alternate_line = next(line for line in lines if line["raw_label"] == "Net profit before tax")
    classified = await client.post(
        f"/wizard/document/{document_id}/mappings",
        json={"mappings": [{"line_index": alternate_line["line_index"], "canonical_key": "ignore"}]},
    )
    assert classified.status_code == 200, classified.text

    after = await client.post(
        "/wizard/financial-review",
        json={"company_id": document["company_id"], "source_document_ids": [document_id]},
    )
    assert after.status_code == 200, after.text
    body = after.json()
    assert body["unresolved_source_line_conflicts"] == []
    pbt = next(row for row in body["rows"] if row["row_key"] == "pbt")
    assert pbt["value"] == 150_000
    reviewed_lines = (await client.get(f"/wizard/document/{document_id}/line-items")).json()["line_items"]
    assert next(line for line in reviewed_lines if line["raw_label"] == "Net profit before tax")["canonical_key"] == "ignore"


@pytest.mark.asyncio
async def test_other_customer_cannot_read_or_teach_from_someone_elses_statement(client, fresh_all_db):
    _, document_id = await _source(client, 'source-owner@example.com')
    await client.post('/auth/register', data={'email': 'other-customer@example.com', 'password': 'password123'})
    assert (await client.get(f'/wizard/document/{document_id}/line-items')).status_code == 404
    response = await client.post(f'/wizard/document/{document_id}/mappings', json={'mappings': [{'line_index': 0, 'canonical_key': 'revenue'}]})
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_original_statement_is_private_and_can_be_opened_by_its_owner(client, fresh_all_db, tmp_path):
    _, document_id = await _source(client, 'source-pdf-owner@example.com')
    source = tmp_path / 'source.pdf'
    source.write_bytes(b'%PDF-1.4 private fixture')
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute('UPDATE documents SET filepath=? WHERE id=?', (str(source), document_id))
        await db.commit()
    result = await client.get(f'/wizard/document/{document_id}/source')
    assert result.status_code == 200
    assert result.content == source.read_bytes()
    assert result.headers['content-disposition'].startswith('inline')
    assert result.headers['cache-control'] == 'private, no-store'
    await client.post('/auth/register', data={'email': 'source-pdf-other@example.com', 'password': 'password123'})
    assert (await client.get(f'/wizard/document/{document_id}/source')).status_code == 404


@pytest.mark.asyncio
async def test_draft_and_report_history_are_owner_scoped(client, fresh_all_db):
    user_id, document_id = await _source(client, 'draft-owner@example.com')
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute('SELECT company_id FROM documents WHERE id=?', (document_id,)) as cur:
            company_id = (await cur.fetchone())[0]
        async with db.execute("INSERT INTO reports (company_id, user_id, report_type, status) VALUES (?, ?, 'valuation_advisory', 'queued')", (company_id, user_id)) as cur:
            report_id = cur.lastrowid
        await db.execute("INSERT INTO purchases (report_id, user_id, provider, amount_cents, status) VALUES (?, ?, 'e2e', 0, 'pending')", (report_id, user_id))
        await db.commit()
    draft = {'step': 'intake', 'company_id': company_id, 'document_ids': [document_id],
             'business_name': 'Private business', 'report_type': 'valuation_advisory',
             'confirmed_annual_pnl_periods': [{'period': 'FY2025', 'label': '31 March 2025'}],
             'intake_drafts': {'valuation_advisory': {'valuationAnswers': {'owner_dependency': 'shared'}}}}
    assert (await client.put('/wizard/draft', json=draft)).status_code == 200
    saved = (await client.get('/wizard/draft')).json()
    assert saved['intake_drafts'] == draft['intake_drafts']
    assert saved['confirmed_annual_pnl_periods'] == draft['confirmed_annual_pnl_periods']
    owned_reports = (await client.get('/wizard/reports')).json()
    assert [r['id'] for r in owned_reports] == [report_id]
    assert owned_reports[0]["purchase_status"] == "pending"
    await client.post('/auth/register', data={'email': 'draft-other@example.com', 'password': 'password123'})
    assert (await client.get('/wizard/draft')).json() is None
    assert (await client.get('/wizard/reports')).json() == []
    assert (await client.put('/wizard/draft', json=draft)).status_code == 404
    assert (await client.put('/wizard/draft', json={'step': 'status', 'report_id': report_id})).status_code == 404


@pytest.mark.asyncio
async def test_latest_draft_uses_save_order_even_when_timestamps_tie(client, fresh_all_db):
    await client.post('/auth/register', data={'email': 'draft-order@example.com', 'password': 'password123'})
    for name in ['Zebra Limited', 'Alpha Limited', 'Zebra Limited']:
        result = await client.put('/wizard/draft', json={
            'step': 'upload', 'business_name': name,
        })
        assert result.status_code == 200
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute("UPDATE wizard_draft_items SET updated_at='2026-12-17 10:00:00'")
        await db.commit()
    assert (await client.get('/wizard/draft')).json()['business_name'] == 'Zebra Limited'
    assert (await client.get('/wizard/draft?business_name=Alpha%20Limited')).json()['business_name'] == 'Alpha Limited'


@pytest.mark.asyncio
async def test_draft_sequence_migration_preserves_existing_content(client, fresh_all_db):
    await client.post('/auth/register', data={'email': 'draft-migration@example.com', 'password': 'password123'})
    draft = {'step': 'upload', 'business_name': 'Existing Limited'}
    assert (await client.put('/wizard/draft', json=draft)).status_code == 200
    conn = get_sync_conn()
    try:
        conn.execute('ALTER TABLE wizard_draft_items DROP COLUMN save_sequence')
        conn.commit()
        _migrate_db(conn)
    finally:
        conn.close()
    assert (await client.get('/wizard/draft')).json()['business_name'] == 'Existing Limited'
    assert (await client.put('/wizard/draft', json={**draft, 'business_name': 'New Limited'})).status_code == 200
    assert (await client.get('/wizard/draft')).json()['business_name'] == 'New Limited'


@pytest.mark.asyncio
async def test_saved_applications_are_scoped_per_business(client, fresh_all_db):
    user_id, first_document_id = await _source(client, 'multi-draft-owner@example.com')
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute('SELECT company_id FROM documents WHERE id=?', (first_document_id,)) as cur:
            first_company_id = (await cur.fetchone())[0]
        async with db.execute(
            "INSERT INTO companies (name, exchange, user_id) VALUES (?, 'Private', ?)",
            ('Second Client Limited', user_id),
        ) as cur:
            second_company_id = cur.lastrowid
        async with db.execute(
            """INSERT INTO documents (company_id, filename, filepath, extraction_status, user_id)
               VALUES (?, 'second-client.pdf', '/tmp/second-client.pdf', 'done', ?)""",
            (second_company_id, user_id),
        ) as cur:
            second_document_id = cur.lastrowid
        await db.commit()

    first_draft = {
        'step': 'intake', 'business_name': 'multi-draft-owner@example.com',
        'company_id': first_company_id, 'document_ids': [first_document_id],
        'report_type': 'valuation_advisory',
        'intake_drafts': {'valuation_advisory': {'valuationAnswers': {'owner_dependency': 'shared'}}},
    }
    second_draft = {
        'step': 'report-type', 'business_name': 'Second Client Limited',
        'company_id': second_company_id, 'document_ids': [second_document_id],
        'report_type': None,
    }
    assert (await client.put('/wizard/draft', json=first_draft)).status_code == 200
    assert (await client.put('/wizard/draft', json=second_draft)).status_code == 200

    first_loaded = await client.get(f'/wizard/draft?company_id={first_company_id}')
    second_loaded = await client.get(f'/wizard/draft?company_id={second_company_id}')
    second_by_name = await client.get('/wizard/draft?business_name=Second%20Client%20Limited')
    new_application = await client.get('/wizard/draft?new_application=true')
    assert first_loaded.status_code == second_loaded.status_code == 200
    assert first_loaded.json()['intake_drafts'] == first_draft['intake_drafts']
    assert second_loaded.json()['step'] == 'report-type'
    assert second_by_name.json()['company_id'] == second_company_id
    assert new_application.json() is None

    await client.post('/auth/register', data={'email': 'multi-draft-other@example.com', 'password': 'password123'})
    forbidden = await client.get(f'/wizard/draft?company_id={first_company_id}')
    assert forbidden.status_code == 404


@pytest.mark.asyncio
async def test_legacy_wizard_draft_is_migrated_without_deleting_legacy_row(client, fresh_all_db):
    user_id, document_id = await _source(client, 'legacy-draft-owner@example.com')
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute('SELECT company_id FROM documents WHERE id=?', (document_id,)) as cur:
            company_id = (await cur.fetchone())[0]
        legacy_content = json.dumps({
            'step': 'intake', 'business_name': 'legacy-draft-owner@example.com',
            'company_id': company_id, 'document_ids': [document_id],
        })
        await db.execute(
            "INSERT INTO wizard_drafts (user_id, content, updated_at) VALUES (?, ?, '2026-11-06 12:00:00')",
            (user_id, legacy_content),
        )
        await db.commit()

    conn = get_sync_conn()
    try:
        _migrate_db(conn)
    finally:
        conn.close()

    migrated = await client.get(f'/wizard/draft?company_id={company_id}')
    assert migrated.status_code == 200
    assert migrated.json()['business_name'] == 'legacy-draft-owner@example.com'
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute('SELECT content FROM wizard_drafts WHERE user_id=?', (user_id,)) as cur:
            legacy_row = await cur.fetchone()
    assert json.loads(legacy_row[0]) == json.loads(legacy_content)


@pytest.mark.asyncio
async def test_invalid_batch_does_not_partially_save_learning(client, fresh_all_db):
    user_id, document_id = await _source(client, 'invalid-review@example.com')
    response = await client.post(f'/wizard/document/{document_id}/mappings', json={'mappings': [
        {'line_index': 0, 'canonical_key': 'revenue'}, {'line_index': 1, 'canonical_key': 'total_assets'},
    ]})
    assert response.status_code == 422
    async with aiosqlite.connect(main.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        assert await get_confirmed_mappings(db, user_id) == []


@pytest.mark.asyncio
async def test_new_pdf_upload_reuses_confirmed_label_for_new_years(client, fresh_all_db, tmp_path, monkeypatch):
    """Exercise real PDF bytes and ingestion, with unfamiliar labels and years."""
    import io
    import ingestion
    from reportlab.pdfgen import canvas

    monkeypatch.setattr(main, 'PDF_DIR', tmp_path)
    monkeypatch.setattr(main, 'E2E_MODE', False)
    monkeypatch.setattr(ingestion, 'OPENAI_API_KEY', '')
    monkeypatch.setenv('OPENAI_API_KEY', '')
    monkeypatch.setenv('ACCOUNTIQ_DEMO_MODE', 'false')
    await client.post('/auth/register', data={'email': 'real-pdf-learning@example.com', 'password': 'password123'})

    async def upload(year, amount):
        data = io.BytesIO()
        pdf = canvas.Canvas(data)
        for n, text in enumerate(['Income Statement', f'{year} {year-1}',
                                  f'Fleet service receipts {amount} {amount-10000}',
                                  'EBITDA 30000 22000', 'Net profit 20000 16000']):
            pdf.drawString(55, 750-n*22, text)
        pdf.save()
        response = await client.post('/wizard/upload', data={'business_name': 'Unfamiliar labels test'},
            files=[('files', (f'financials-{year}.pdf', data.getvalue(), 'application/pdf'))])
        assert response.status_code == 201, response.text
        assert response.json()['demo_mode'] is False
        doc_id = response.json()['document_ids'][0]
        status = await client.get(f'/wizard/document/{doc_id}/status')
        assert status.json()['extraction_status'] == 'done'
        return doc_id

    first = await upload(2028, 140000)
    lines = (await client.get(f'/wizard/document/{first}/line-items')).json()['line_items']
    receipt = next(line for line in lines if line['raw_label'] == 'Fleet service receipts')
    assert receipt['canonical_key'] is None
    response = await client.post(f'/wizard/document/{first}/mappings', json={'mappings': [
        {'line_index': receipt['line_index'], 'canonical_key': 'revenue'}]})
    assert response.status_code == 200, response.text
    second = await upload(2031, 225000)
    later = (await client.get(f'/wizard/document/{second}/line-items')).json()['line_items']
    learned = next(line for line in later if line['raw_label'] == 'Fleet service receipts')
    assert learned['canonical_key'] == 'revenue'
    assert learned['mapping_status'] == 'confirmed'
    assert learned['values']['2031'] == 225000
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute("SELECT value FROM financial_rows WHERE document_id=? AND row_key='revenue' AND period='2031'", (second,)) as cur:
            assert (await cur.fetchone())[0] == 225000


@pytest.mark.asyncio
async def test_confirmed_ignore_mapping_is_enforced_on_a_later_provider_extraction(
    client,
    fresh_all_db,
    tmp_path,
    monkeypatch,
):
    import ingestion

    pages = [
        "Income Statement (NZD, whole dollars)\n2028 2027\n"
        "Fleet service receipts 1000000 900000\nTotal income 1000000 900000\n"
        "EBITDA 200000 180000"
    ]
    user_id, first_document = await _source(
        client,
        "provider-ignore-learning-owner@example.com",
        pages,
    )
    lines = (await client.get(f"/wizard/document/{first_document}/line-items")).json()["line_items"]
    service_receipts = next(line for line in lines if line["raw_label"] == "Fleet service receipts")
    duplicate = next(line for line in lines if line["raw_label"] == "Total income")
    confirmed = await client.post(
        f"/wizard/document/{first_document}/mappings",
        json={"mappings": [
            {"line_index": service_receipts["line_index"], "canonical_key": "revenue"},
            {"line_index": duplicate["line_index"], "canonical_key": "ignore"},
        ]},
    )
    assert confirmed.status_code == 200, confirmed.text

    provider_pages = [
        "Income Statement (NZD, whole dollars)\n2029 2028\n"
        "Fleet service receipts 1100000 1000000\nTotal income 1100000 1000000\n"
        "EBITDA 220000 200000"
    ]

    async def fake_provider(_text, _patterns, _entity_type, _year_end, _model=None):
        return {
            "periods": ["2029", "2028"],
            "currency": "NZD",
            "unit": "whole",
            "reporting_standard": "UNKNOWN",
            "rows": [
                {"statement": "pnl", "canonical_key": "other_income", "raw_label": "Fleet service receipts",
                 "values": {"2029": 1100000, "2028": 1000000}, "confidence": 0.99},
                {"statement": "pnl", "canonical_key": "revenue", "raw_label": "Total income",
                 "values": {"2029": 1100000, "2028": 1000000}, "confidence": 0.95},
                {"statement": "pnl", "canonical_key": "ebitda", "raw_label": "EBITDA",
                 "values": {"2029": 220000, "2028": 200000}, "confidence": 0.99},
            ],
            "narrative": "Synthetic provider extraction.",
        }

    monkeypatch.setattr(ingestion, "extract_pdf_text", lambda _path: ("\n".join(provider_pages), provider_pages, 1, False))
    monkeypatch.setattr(ingestion, "openai_extraction_enabled", lambda: True)
    monkeypatch.setattr(ingestion, "call_openai", fake_provider)

    async with aiosqlite.connect(main.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT company_id FROM documents WHERE id=? AND user_id=?",
            (first_document, user_id),
        ) as cur:
            company_id = (await cur.fetchone())["company_id"]
        async with db.execute(
            """INSERT INTO documents
               (company_id, user_id, filename, filepath, extraction_status)
               VALUES (?, ?, 'later-provider-accounts.pdf', ?, 'pending')""",
            (company_id, user_id, str(tmp_path / "later-provider-accounts.pdf")),
        ) as cur:
            later_document = cur.lastrowid
        await db.commit()
        await ingestion.ingest_document(
            db,
            later_document,
            company_id,
            str(tmp_path / "later-provider-accounts.pdf"),
            "sme",
            "Private",
            "31 March",
        )
        async with db.execute(
            "SELECT row_key, value FROM financial_rows WHERE document_id=? AND period='2029'",
            (later_document,),
        ) as cur:
            extracted = sorted(tuple(row) for row in await cur.fetchall())

    assert extracted == [("ebitda", 220000), ("revenue", 1100000)]
    reviewed = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [later_document]},
    )
    assert reviewed.status_code == 200, reviewed.text
    assert reviewed.json()["unresolved_source_line_conflicts"] == []
    assert next(
        row for row in reviewed.json()["rows"]
        if row["row_key"] == "revenue" and row["period"] == "FY2029"
    )["value"] == 1100000


def test_provider_confirmed_mapping_is_not_applied_when_source_evidence_is_ambiguous_or_differs():
    import ingestion

    provider_row = {
        "statement": "pnl",
        "canonical_key": "other_income",
        "raw_label": "Income total",
        "values": {"2025": 100000},
        "period_labels": {"2025": "Year ended 31 March 2025"},
    }
    confirmed_line = {
        "statement": "pnl",
        "section": "trading_income",
        "raw_label": "Income total",
        "canonical_key": "revenue",
        "mapping_status": "confirmed",
        "values": {"2025": 100000},
        "period_labels": {"2025": "Year ended 31 March 2025"},
    }

    mismatched_amount = {**provider_row, "values": {"2025": 101000}}
    parsed = {"rows": [mismatched_amount]}
    ingestion._apply_confirmed_mappings_to_provider_rows(parsed, [confirmed_line])
    assert parsed["rows"][0]["canonical_key"] == "other_income"

    same_caption_other_section = {
        **confirmed_line,
        "section": "other_income",
        "canonical_key": "other_income",
    }
    parsed = {"rows": [provider_row.copy()]}
    ingestion._apply_confirmed_mappings_to_provider_rows(
        parsed,
        [confirmed_line, same_caption_other_section],
    )
    assert parsed["rows"][0]["canonical_key"] == "other_income"


@pytest.mark.asyncio
async def test_review_preserves_unrelated_provider_extraction(client, fresh_all_db):
    _, doc_id = await _source(client, 'provider-review@example.com')
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute('SELECT raw_provider_response FROM documents WHERE id=?', (doc_id,)) as cur:
            parsed = json.loads((await cur.fetchone())[0])
        parsed['rows'] = [
            {'statement': 'pnl', 'canonical_key': 'net_profit', 'raw_label': 'Provider profit', 'values': {'2026': 31000}},
            {'statement': 'cf', 'canonical_key': 'operating_cashflow', 'raw_label': 'Operating cash', 'values': {'2026': 33000}},
        ]
        parsed['narrative'] = 'Retained provider context'
        await db.execute("UPDATE documents SET raw_provider_response=?, extraction_model='provider-model' WHERE id=?", (json.dumps(parsed), doc_id))
        await db.commit()
    lines = (await client.get(f'/wizard/document/{doc_id}/line-items')).json()['line_items']
    line = next(x for x in lines if x['raw_label'] == 'Subscription takings')
    result = await client.post(f'/wizard/document/{doc_id}/mappings', json={'mappings': [{'line_index': line['line_index'], 'canonical_key': 'revenue'}]})
    assert result.status_code == 200, result.text
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute("SELECT row_key, value FROM financial_rows WHERE document_id=? AND period='2026'", (doc_id,)) as cur:
            assert dict(await cur.fetchall()) == {'net_profit': 31000, 'operating_cashflow': 33000, 'revenue': 150000}
        async with db.execute('SELECT narrative, extraction_model FROM documents WHERE id=?', (doc_id,)) as cur:
            assert tuple(await cur.fetchone()) == ('Retained provider context', 'provider-model_reviewed')


@pytest.mark.asyncio
async def test_provider_cash_flow_remap_cannot_drop_an_unreproducible_categorized_line(
    client,
    fresh_all_db,
):
    user_id, document_id = await _source(
        client,
        'provider-cash-flow-review@example.com',
        [
            "Statement of Cash Flows (NZD)\n2026\n"
            "Cash generated from operations 200000\n"
            "Net cash after interest and tax 130000"
        ],
    )
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute(
            'SELECT company_id, raw_provider_response FROM documents WHERE id=?',
            (document_id,),
        ) as cur:
            company_id, raw_response = await cur.fetchone()
        parsed = json.loads(raw_response)
        subtotal = next(
            item for item in parsed['line_items']
            if item['raw_label'] == 'Cash generated from operations'
        )
        subtotal['canonical_key'] = 'operating_cashflow'
        subtotal['mapping_status'] = 'suggested'
        parsed['rows'] = [{
            'statement': 'cf',
            'canonical_key': 'operating_cashflow',
            'raw_label': 'Cash generated from operations',
            'values': {'2026': 200000},
            'period_labels': {'2026': 'Year ended 31 March 2026'},
        }]
        await db.execute(
            "UPDATE documents SET raw_provider_response=?, extraction_model='provider-model' WHERE id=?",
            (json.dumps(parsed), document_id),
        )
        await db.execute(
            """INSERT INTO financial_rows
               (document_id, company_id, statement, row_key, row_label, period,
                source_period, source_page, value, currency, unit, source_text)
               VALUES (?, ?, 'cf', 'operating_cashflow', 'Cash generated from operations',
                       'FY2026', 'Year ended 31 March 2026', 1, 200000, 'NZD', 'whole',
                       'Cash generated from operations 200000')""",
            (document_id, company_id),
        )
        await db.commit()

    lines = (await client.get(f'/wizard/document/{document_id}/line-items')).json()['line_items']
    subtotal = next(item for item in lines if item['raw_label'] == 'Cash generated from operations')
    final_total = next(item for item in lines if item['raw_label'] == 'Net cash after interest and tax')
    partial = await client.post(
        f'/wizard/document/{document_id}/mappings',
        json={'mappings': [{
            'line_index': final_total['line_index'],
            'canonical_key': 'operating_cashflow',
        }]},
    )
    assert partial.status_code == 409
    assert 'Show and classify all source lines in this category' in partial.json()['detail']

    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute(
            "SELECT value FROM financial_rows WHERE document_id=? AND row_key='operating_cashflow'",
            (document_id,),
        ) as cur:
            assert [row[0] for row in await cur.fetchall()] == [200000]
        async with db.execute(
            "SELECT COUNT(*) FROM confirmed_label_mappings WHERE user_id=? AND statement='cf'",
            (user_id,),
        ) as cur:
            assert (await cur.fetchone())[0] == 0

    resolved = await client.post(
        f'/wizard/document/{document_id}/mappings',
        json={'mappings': [
            {'line_index': subtotal['line_index'], 'canonical_key': 'ignore'},
            {'line_index': final_total['line_index'], 'canonical_key': 'operating_cashflow'},
        ]},
    )
    assert resolved.status_code == 200, resolved.text
    async with aiosqlite.connect(main.DB_PATH) as db:
        async with db.execute(
            "SELECT value FROM financial_rows WHERE document_id=? AND row_key='operating_cashflow'",
            (document_id,),
        ) as cur:
            assert [row[0] for row in await cur.fetchall()] == [130000]


def test_identical_net_profit_on_income_and_comprehensive_pages_keeps_primary_source_page():
    from ingestion import _source_page_for_financial_row

    source_period = "For the year ended 30 June 2026"
    parsed = {
        "source_page_links_available": True,
        "source_pages": [
            "Consolidated income statement\nProfit/(Loss) after tax 7,743",
            "Consolidated statement of comprehensive income\nProfit/(Loss) after tax 7,743",
        ],
        "line_items": [
            {
                "statement": "pnl",
                "raw_label": "Profit/(Loss) after tax",
                "source_page": page,
                "values": {"2026": 7743.0},
                "period_labels": {"2026": source_period},
            }
            for page in (1, 2)
        ],
    }

    assert _source_page_for_financial_row(
        parsed,
        statement="pnl",
        raw_label="Profit/(Loss) after tax",
        period="2026",
        source_period=source_period,
        value=7743.0,
    ) == 1
