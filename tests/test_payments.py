"""Checkout is closed by default; synthetic and signed payment paths are explicit."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import aiosqlite
import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import main
import payments
from db import DB_PATH
from test_wizard_endpoints import (
    _complete_valuation_intake,
    _register_and_create_company,
    _seed_minimal_valuation_financials,
    _seed_source_document,
)


def configure_checkout(monkeypatch, *, price="199500"):
    monkeypatch.setenv("ACCOUNTIQ_PAYMENTS_ENABLED", "true")
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_unit_test_only")
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_unit_test_only")
    monkeypatch.setenv("ACCOUNTIQ_VALUATION_PRICE_CENTS", price)
    monkeypatch.setenv("ACCOUNTIQ_PUBLIC_APP_URL", "https://accountiq.example")
    monkeypatch.setenv("ACCOUNTIQ_PAYMENT_TERMS_URL", "https://accountiq.example/terms")
    monkeypatch.setenv("ACCOUNTIQ_PAYMENT_TERMS_VERSION", "test-terms-1")


@pytest.mark.parametrize("price", ["", "0", "-10", "12.50", "100000001"])
def test_checkout_configuration_rejects_missing_or_invalid_approved_price(monkeypatch, price):
    configure_checkout(monkeypatch, price=price)
    with pytest.raises(payments.CheckoutNotEnabled):
        payments.checkout_config()


def test_checkout_is_closed_without_explicit_enablement_or_server_price(monkeypatch):
    monkeypatch.delenv("ACCOUNTIQ_PAYMENTS_ENABLED", raising=False)
    assert payments.checkout_is_enabled() is False
    monkeypatch.setenv("ACCOUNTIQ_PAYMENTS_ENABLED", "true")
    monkeypatch.delenv("ACCOUNTIQ_VALUATION_PRICE_CENTS", raising=False)
    assert payments.checkout_is_enabled() is False


@pytest.mark.asyncio
async def test_customer_cannot_generate_directly_while_checkout_is_closed(client, fresh_all_db, monkeypatch):
    await client.post("/auth/register", data={"email": "closed-report@example.invalid", "password": "password123"})
    monkeypatch.setattr(main, "REPORT_GENERATION_TEST_BYPASS", False)
    monkeypatch.setattr(main, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_PAYMENTS_ENABLED", "false")

    response = await client.post("/wizard/report/generate", json={})
    assert response.status_code == 403
    assert "available by arrangement" in response.json()["detail"]
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_customer_cannot_start_checkout_without_approved_configuration(client, fresh_all_db, monkeypatch):
    await client.post("/auth/register", data={"email": "no-checkout@example.invalid", "password": "password123"})
    monkeypatch.setattr(main, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_PAYMENTS_ENABLED", "false")
    response = await client.post("/wizard/report/checkout", json={})
    assert response.status_code == 503
    assert "not open" in response.json()["detail"]


@pytest.mark.asyncio
async def test_checkout_uses_server_price_and_returns_pending_session(client, fresh_all_db, monkeypatch):
    email = "checkout-owner@example.invalid"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email)
    await _seed_minimal_valuation_financials(company_id, document_id)
    configure_checkout(monkeypatch, price="246800")
    monkeypatch.setattr(main, "E2E_MODE", False)
    monkeypatch.setattr(main, "REPORT_GENERATION_TEST_BYPASS", False)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    captured = {}

    class FakeSessions:
        def create(self, params, options=None):
            captured["params"] = params
            captured["options"] = options
            return SimpleNamespace(id="cs_test_checkout_1", url="https://checkout.stripe.test/session/1")

    fake_client = SimpleNamespace(v1=SimpleNamespace(checkout=SimpleNamespace(sessions=FakeSessions())))
    monkeypatch.setattr(payments, "_stripe_client", lambda key: fake_client)
    response = await client.post("/wizard/report/checkout", json={
        "company_id": company_id,
        "source_document_ids": [document_id],
        "report_type": "valuation_advisory",
        "intake_answers": _complete_valuation_intake(),
    })

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "pending_payment"
    assert body["checkout_url"] == "https://checkout.stripe.test/session/1"
    params = captured["params"]
    assert params["line_items"][0]["price_data"]["unit_amount"] == 246800
    assert params["line_items"][0]["price_data"]["currency"] == "nzd"
    assert params["consent_collection"]["terms_of_service"] == "required"
    assert params["metadata"]["report_id"] == str(body["report_id"])
    assert captured["options"]["idempotency_key"].startswith("accountiq_valuation_purchase_")
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT status, amount_cents, provider FROM purchases WHERE report_id=?", (body["report_id"],)) as cur:
            assert tuple(await cur.fetchone()) == ("pending", 246800, "stripe")
        async with db.execute("SELECT status FROM reports WHERE id=?", (body["report_id"],)) as cur:
            assert (await cur.fetchone())[0] == "pending_payment"


@pytest.mark.asyncio
async def test_e2e_checkout_uses_fake_payment_and_never_calls_stripe(client, fresh_all_db, monkeypatch):
    email = "e2e-checkout-owner@example.invalid"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email)
    await _seed_minimal_valuation_financials(company_id, document_id)
    monkeypatch.setattr(main, "E2E_MODE", True)
    monkeypatch.setattr(payments, "_stripe_client", lambda _key: pytest.fail("E2E checkout must not call Stripe"))
    queued = []

    async def fake_generate(*args):
        queued.append(args)

    monkeypatch.setattr(main, "_generate_report", fake_generate)
    response = await client.post("/wizard/report/checkout", json={
        "company_id": company_id,
        "source_document_ids": [document_id],
        "report_type": "valuation_advisory",
        "intake_answers": _complete_valuation_intake(),
    })

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "queued" and body["checkout_url"] is None
    assert len(queued) == 1
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT status, provider, amount_cents FROM purchases WHERE report_id=?", (body["report_id"],)) as cur:
            assert tuple(await cur.fetchone()) == ("paid", "e2e", 0)


async def _make_pending_stripe_purchase(client, *, email: str):
    await client.post("/auth/register", data={"email": email, "password": "password123"})
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT id FROM users WHERE email=?", (email,)) as cur:
            user_id = (await cur.fetchone())[0]
        async with db.execute("INSERT INTO companies (name, exchange, user_id) VALUES (?, 'Private', ?)", ("Payment Fixture Ltd", user_id)) as cur:
            company_id = cur.lastrowid
        async with db.execute("""
            INSERT INTO reports (company_id, user_id, report_type, status, demo_mode, generation_mode)
            VALUES (?, ?, 'valuation_advisory', 'pending_payment', 1, 'demo')
        """, (company_id, user_id)) as cur:
            report_id = cur.lastrowid
        await db.execute("INSERT INTO report_intake (report_id, source_document_ids, answers) VALUES (?, '[1]', '{}')", (report_id,))
        async with db.execute("""
            INSERT INTO purchases (report_id, user_id, provider, stripe_checkout_session_id, amount_cents, currency, status)
            VALUES (?, ?, 'stripe', 'cs_test_webhook_1', 199500, 'nzd', 'pending')
        """, (report_id, user_id)) as cur:
            purchase_id = cur.lastrowid
        await db.commit()
    return report_id, purchase_id, user_id


def paid_event(event_id: str, purchase_id: int, report_id: int, user_id: int):
    return {
        "id": event_id,
        "type": "checkout.session.completed",
        "data": {"object": {
            "id": "cs_test_webhook_1",
            "client_reference_id": str(purchase_id),
            "metadata": {"purchase_id": str(purchase_id), "report_id": str(report_id), "user_id": str(user_id), "report_type": "valuation_advisory"},
            "amount_total": 199500,
            "currency": "nzd",
            "payment_status": "paid",
            "payment_intent": "pi_test_payment_1",
            "mode": "payment",
            "livemode": False,
        }},
    }


@pytest.mark.asyncio
async def test_webhook_signature_is_required_before_any_payment_update(client, fresh_all_db, monkeypatch):
    configure_checkout(monkeypatch)
    monkeypatch.setattr(payments, "construct_webhook_event", lambda *_args: (_ for _ in ()).throw(ValueError("bad signature")))
    response = await client.post("/payments/stripe/webhook", content=b"{}", headers={"stripe-signature": "bad"})
    assert response.status_code == 400
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM stripe_webhook_events") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_owned_report_history_includes_purchase_state(client, fresh_all_db):
    report_id, _purchase_id, _user_id = await _make_pending_stripe_purchase(
        client, email="purchase-history-owner@example.invalid"
    )

    response = await client.get("/wizard/reports")

    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 1
    assert rows[0]["id"] == report_id
    assert rows[0]["status"] == "pending_payment"
    assert rows[0]["purchase_status"] == "pending"
    assert rows[0]["business_name"] == "Payment Fixture Ltd"


@pytest.mark.asyncio
async def test_signed_paid_webhook_fulfils_once_and_duplicate_delivery_is_safe(client, fresh_all_db, monkeypatch):
    configure_checkout(monkeypatch)
    report_id, purchase_id, user_id = await _make_pending_stripe_purchase(client, email="webhook-owner@example.invalid")
    event = paid_event("evt_checkout_paid_once", purchase_id, report_id, user_id)
    monkeypatch.setattr(payments, "construct_webhook_event", lambda *_args: event)
    queued = []

    async def fake_generate(queued_report_id, *_args):
        queued.append(queued_report_id)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE reports SET status='done' WHERE id=? AND status='queued'", (queued_report_id,))
            await db.commit()

    monkeypatch.setattr(main, "_generate_report", fake_generate)

    first = await client.post("/payments/stripe/webhook", content=b"signed-body", headers={"stripe-signature": "test-valid-signature"})
    second = await client.post("/payments/stripe/webhook", content=b"signed-body", headers={"stripe-signature": "test-valid-signature"})

    assert first.status_code == second.status_code == 200, f"first={first.text}; second={second.text}"
    assert second.json()["received"] is True
    assert queued == [report_id]
    status = await client.get(f"/wizard/report/{report_id}/status")
    assert status.json()["delivery_status"] == "awaiting_review"
    assert (await client.get(f"/wizard/report/{report_id}/view")).status_code == 403
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT status, stripe_payment_intent_id FROM purchases WHERE id=?", (purchase_id,)) as cur:
            assert tuple(await cur.fetchone()) == ("paid", "pi_test_payment_1")
        async with db.execute("SELECT status FROM reports WHERE id=?", (report_id,)) as cur:
            assert (await cur.fetchone())[0] == "done"
        async with db.execute("SELECT state, payment_status, amount_minor FROM pilot_reviews WHERE report_id=?", (report_id,)) as cur:
            assert tuple(await cur.fetchone()) == ("awaiting_review", "confirmed", 199500)
        async with db.execute("SELECT COUNT(*) FROM stripe_webhook_events WHERE event_id=?", (event["id"],)) as cur:
            assert (await cur.fetchone())[0] == 1


@pytest.mark.asyncio
async def test_unpaid_checkout_completion_does_not_start_report_generation(client, fresh_all_db, monkeypatch):
    configure_checkout(monkeypatch)
    report_id, purchase_id, user_id = await _make_pending_stripe_purchase(client, email="unpaid-owner@example.invalid")
    event = paid_event("evt_checkout_still_unpaid", purchase_id, report_id, user_id)
    event["data"]["object"]["payment_status"] = "unpaid"
    monkeypatch.setattr(payments, "construct_webhook_event", lambda *_args: event)

    response = await client.post("/payments/stripe/webhook", content=b"signed-body", headers={"stripe-signature": "test-valid-signature"})

    assert response.status_code == 200
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT status FROM purchases WHERE id=?", (purchase_id,)) as cur:
            assert (await cur.fetchone())[0] == "pending"
        async with db.execute("SELECT status FROM reports WHERE id=?", (report_id,)) as cur:
            assert (await cur.fetchone())[0] == "pending_payment"
