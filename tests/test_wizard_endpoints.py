"""Unit tests for wizard-scoped endpoints (Phase 05.1)."""
import json
import asyncio
import os
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import aiosqlite
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import main as main_module
from main import app
from ingestion import HAS_TESSERACT


DEGRADED_SCAN_FIXTURE = (
    Path(__file__).parent / "fixtures" / "synthetic-nz-financial-statements-degraded-scan.pdf"
)


def test_pytest_file_storage_uses_a_private_temporary_directory():
    test_data_dir = Path(os.environ["ACCOUNTIQ_DATA_DIR"]).resolve()
    project_data_dir = Path(__file__).resolve().parent.parent / "data"

    assert main_module.DATA_DIR == test_data_dir
    assert test_data_dir != project_data_dir


@pytest.mark.parametrize("report_type,sections", [
    ("valuation_advisory", ("financial_performance", "dcf_analysis")),
    ("bank_credit_paper", ("financial_performance_forecast", "coverage_and_sensitivity")),
])
def test_report_currency_basis_uses_only_verified_nzd(report_type, sections):
    content = {key: {"narrative": "Existing analysis"} for key in sections}
    for review in ({"ready": False, "currency": "NZD"}, {"ready": True, "currency": None},
                   {"ready": True, "currency": "USD"}):
        main_module._append_report_currency_basis(content, report_type, review)
        assert all(item["narrative"] == "Existing analysis" for item in content.values())
    review = {"ready": True, "currency": "NZD"}
    main_module._append_report_currency_basis(content, report_type, review)
    main_module._append_report_currency_basis(content, report_type, review)
    for section in content.values():
        assert section["narrative"].count("Reporting currency: NZD.") == 1
        assert section["narrative"].endswith("Existing analysis")


def test_calculated_ebitda_source_id_zero_is_accepted_only_for_ebitda_conflicts():
    assert main_module._normalise_financial_reconciliation_overrides(
        {"pnl:ebitda:FY2025": 0}
    ) == {"pnl:ebitda:FY2025": 0}
    for overrides in (
        {"pnl:revenue:FY2025": 0},
        {"pnl:ebitda:FY2025": -1},
        {"pnl:ebitda:FY2025": True},
    ):
        with pytest.raises(HTTPException):
            main_module._normalise_financial_reconciliation_overrides(overrides)


def _staged_credit_answers(*, term=5, interest_only_period_years=2):
    return {
        "loan_purpose": "Equipment purchase",
        "amount_requested": 300_000,
        "proposed_term_years": term,
        "conservative_funding_cost_pct": 8,
        "lvr_percent": 60,
        "security_package": "fleet",
        "repayment_profile": "interest_only_then_amortising",
        "interest_only_period_years": interest_only_period_years,
    }


def test_staged_credit_repayment_requires_a_whole_interest_only_period_shorter_than_term():
    answers = _staged_credit_answers()
    main_module._validate_bank_credit_intake_answers(answers)
    assert answers["interest_only_period_years"] == 2

    for invalid in (
        _staged_credit_answers(interest_only_period_years=5),
        _staged_credit_answers(interest_only_period_years=1.5),
        _staged_credit_answers(term=5.5),
    ):
        with pytest.raises(HTTPException):
            main_module._validate_bank_credit_intake_answers(invalid)


@pytest.mark.parametrize("field,value", [
    ("proposed_term_years", 0.01),
    ("proposed_term_years", True),
    ("amount_requested", True),
    ("amount_requested", 10 ** 1000),
])
def test_credit_intake_rejects_invalid_numeric_values(field, value):
    answers = _staged_credit_answers()
    answers[field] = value
    with pytest.raises(HTTPException) as error:
        main_module._validate_bank_credit_intake_answers(answers)
    assert error.value.status_code == 422


def test_non_staged_credit_profiles_discard_a_stale_interest_only_period():
    answers = _staged_credit_answers()
    answers["repayment_profile"] = "principal_and_interest"
    main_module._validate_bank_credit_intake_answers(answers)
    assert "interest_only_period_years" not in answers


def test_deterministic_report_draft_discloses_excluded_interim_pnl_periods():
    warning = (
        "Explicit interim P&L periods (Quarter ended 31 March 2025) are not annualized and are excluded."
    )
    content = {
        "introduction": "Valuation draft.",
        "financial_performance": {"narrative": "Annual figures are shown.", "table": {"rows": []}},
    }

    result = main_module._append_financial_period_caveat(
        content,
        "valuation_advisory",
        [warning],
    )
    result = main_module._append_financial_period_caveat(
        result,
        "valuation_advisory",
        [warning],
    )

    assert warning in result["introduction"]
    assert warning in result["financial_performance"]["narrative"]
    assert result["introduction"].count(warning) == 1
    assert result["financial_performance"]["narrative"].count(warning) == 1


def test_currency_confirmation_caveat_does_not_add_unknown_credit_section():
    warning = "Currency was confirmed by the user from the source statements."
    content = {
        "executive_summary": "Credit paper draft.",
        "financial_performance_forecast": {
            "narrative": "Historical results are shown.",
            "table": {"rows": []},
        },
    }

    result = main_module._append_financial_period_caveat(
        content,
        "bank_credit_paper",
        [warning],
    )

    assert "introduction" not in result
    assert warning in result["financial_performance_forecast"]["narrative"]


def test_reporting_currency_caveat_keeps_its_heading_in_both_report_types():
    warning = (
        "Reporting currency limitation: The business owner confirmed NZD for "
        "the uploaded cash-flow statement after the currency was not identified in the source."
    )
    content = {
        "introduction": "Valuation basis.",
        "financial_performance": {"narrative": "Annual results are shown."},
        "financial_performance_forecast": {"narrative": "Historical results are shown."},
    }

    for report_type, section_key in (
        ("valuation_advisory", "financial_performance"),
        ("bank_credit_paper", "financial_performance_forecast"),
    ):
        result = main_module._append_financial_period_caveat(
            {key: dict(value) if isinstance(value, dict) else value for key, value in content.items()},
            report_type,
            [warning],
        )
        narrative = result[section_key]["narrative"]
        assert warning in narrative
        assert "Financial period limitation: Reporting currency limitation" not in narrative


def test_supporting_cash_flow_reconciliation_ebitda_source_note_is_visible_in_credit_report():
    warning = (
        "EBITDA for FY2025 was derived from operating profit plus depreciation and amortisation "
        "from a supporting cash-flow reconciliation (source caption: Depreciation; Amortisation; "
        "source period: 2025; file: annual-report.pdf; PDF page 74). This is not a P&L-reported "
        "EBITDA subtotal, and the supporting D&A is excluded from cash-flow activity totals."
    )
    content = {"financial_performance_forecast": {"narrative": "Uploaded results are shown."}}

    result = main_module._append_financial_period_caveat(
        content,
        "bank_credit_paper",
        [warning],
    )
    narrative = result["financial_performance_forecast"]["narrative"]

    assert "EBITDA source note:" in narrative
    assert "source caption: Depreciation; Amortisation" in narrative
    assert "annual-report.pdf; PDF page 74" in narrative
    assert "not a P&L-reported EBITDA subtotal" in narrative
    assert "excluded from cash-flow activity totals" in narrative


def test_wizard_ebitda_endpoint_exists():
    """Route is registered (no 404 on the path itself)."""
    routes = {
        (r.path, tuple(sorted(r.methods or [])))
        for r in app.routes
        if hasattr(r, "path") and hasattr(r, "methods")
    }
    assert ("/wizard/company/{company_id}/ebitda-adjustments", ("GET",)) in routes, \
        f"Wizard ebitda-adjustments route missing. Found wizard routes: " \
        f"{[(path, methods) for path, methods in routes if '/wizard/' in path]}"


def test_wizard_ebitda_endpoint_requires_auth():
    """Unauthenticated request → 401."""
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/wizard/company/1/ebitda-adjustments")
    assert resp.status_code in (401, 403), f"Expected 401/403, got {resp.status_code}"


def test_wizard_ebitda_endpoint_does_not_require_admin():
    """The route must NOT use Depends(require_admin). Static check."""
    import inspect
    from main import wizard_get_ebitda_adjustments
    sig = inspect.signature(wizard_get_ebitda_adjustments)
    deps = []
    for p in sig.parameters.values():
        if p.default and hasattr(p.default, "dependency"):
            deps.append(getattr(p.default.dependency, "__name__", str(p.default.dependency)))
    assert "require_admin" not in deps, \
        f"wizard_get_ebitda_adjustments must NOT depend on require_admin. Found: {deps}"
    assert any("get_current_user" in d for d in deps), \
        f"wizard_get_ebitda_adjustments must depend on get_current_user. Found: {deps}"


@pytest.mark.asyncio
async def test_wizard_ebitda_endpoint_returns_regular_user_candidate_adjustments(client, fresh_all_db):
    """Regular wizard users receive their candidate earnings adjustments for review."""
    company_id = await _register_and_create_company(client, email="candidate-owner@example.com")
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.executemany(
            """
            INSERT INTO ebitda_adjustments (company_id, label, amount, rationale)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    company_id,
                    "One-off relocation costs",
                    12_000,
                    "Non-recurring relocation setup cost.",
                ),
                (
                    company_id,
                    "Owner salary normalisation",
                    50_000,
                    "Above-market salary adjustment.",
                ),
            ],
        )
        await db.commit()

    response = await client.get(f"/wizard/company/{company_id}/ebitda-adjustments")

    assert response.status_code == 200, response.text
    rows = response.json()
    assert [row["label"] for row in rows] == [
        "One-off relocation costs",
        "Owner salary normalisation",
    ]
    assert rows[0]["amount"] == 12_000
    assert rows[0]["rationale"] == "Non-recurring relocation setup cost."
    assert rows[1]["amount"] == 50_000
    assert rows[1]["rationale"] == "Above-market salary adjustment."


@pytest.mark.asyncio
async def test_wizard_ebitda_endpoint_blocks_other_regular_users_candidate_adjustments(client, fresh_all_db):
    """Candidate adjustment pre-fill must not leak between regular customers."""
    company_id = await _register_and_create_company(client, email="candidate-owner-private@example.com")
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO ebitda_adjustments (company_id, label, amount, rationale)
            VALUES (?, 'Owner-only adjustment', 999999, 'Private adjustment rationale')
            """,
            (company_id,),
        )
        await db.commit()

    await client.post(
        "/auth/register",
        data={"email": "candidate-other-user@example.com", "password": "password123"},
    )
    response = await client.get(f"/wizard/company/{company_id}/ebitda-adjustments")

    assert response.status_code == 403
    assert "Owner-only adjustment" not in response.text
    assert "Private adjustment rationale" not in response.text


async def _register_and_create_company(client, email: str = "valuation-intake@example.com") -> int:
    response = await client.post(
        "/auth/register",
        data={"email": email, "password": "password123"},
    )
    assert response.status_code == 201, response.text
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT id FROM users WHERE email=?", (email,)) as cur:
            user_id = (await cur.fetchone())[0]
        async with db.execute(
            "INSERT INTO companies (name, exchange, user_id) VALUES (?, 'Private', ?)",
            ("Short Intake Limited", user_id),
        ) as cur:
            company_id = cur.lastrowid
        await db.commit()
    return company_id


@pytest.mark.asyncio
async def test_upload_to_selected_business_uses_owned_id_even_with_duplicate_names(client, fresh_all_db, monkeypatch):
    monkeypatch.setattr(main_module, "_run_ingestion", lambda *args: None)
    first_id = await _register_and_create_company(client, "selected-business@example.com")
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT user_id FROM companies WHERE id=?", (first_id,)) as cur:
            user_id = (await cur.fetchone())[0]
        async with db.execute(
            "INSERT INTO companies (name, exchange, user_id) VALUES (?, 'NZX', ?)",
            ("Short Intake Limited", user_id),
        ) as cur:
            selected_id = cur.lastrowid
        await db.commit()

    file = {"files": ("accounts.pdf", b"%PDF-1.4\n% selected business", "application/pdf")}
    ambiguous = await client.post("/wizard/upload", data={"business_name": "Short Intake Limited"}, files=file)
    assert ambiguous.status_code == 409
    assert "Select the intended business" in ambiguous.json()["detail"]
    mismatch = await client.post("/wizard/upload", data={
        "business_name": "Another business", "company_id": str(selected_id),
    }, files=file)
    assert mismatch.status_code == 409
    response = await client.post("/wizard/upload", data={
        "business_name": "Short Intake Limited", "company_id": str(selected_id),
    }, files=file)
    assert response.status_code == 201, response.text
    assert response.json()["company_id"] == selected_id
    assert selected_id != first_id

    other_id = await _register_and_create_company(client, "other-selected-business@example.com")
    denied = await client.post("/wizard/upload", data={
        "business_name": "Short Intake Limited", "company_id": str(selected_id),
    }, files=file)
    assert denied.status_code == 404
    assert other_id != selected_id


@pytest.mark.asyncio
async def test_valuation_industry_preflight_is_scoped_and_reports_conflicts(client):
    company_id = await _register_and_create_company(client, "industry-check-owner@example.com")
    path = f"/wizard/company/{company_id}/valuation-industry-check"
    payload = {"industry": "Engineering/Construction", "operations": "We install rural fencing.",
               "valuation_date": "2026-10-02"}
    result = await client.post(path, json=payload)
    assert result.status_code == 200
    assert result.json()["status"] == "provisional"
    assert result.json()["industry"] == "Engineering/Construction"
    from private_company_beta import resolve_private_beta
    from datetime import date
    source = resolve_private_beta(
        industry_sector=payload["industry"], business_description=payload["operations"],
        valuation_date=date.fromisoformat(payload["valuation_date"]), require_exact_industry=True,
    )
    assert result.json()["total_unlevered_beta"] == source["total_unlevered_beta"]
    assert result.json()["geography"] == source["geography"]
    assert result.json()["source_firm_count"] == source["source_firm_count"]
    assert result.json()["source_cell"] == source["source_provenance"]["beta"]["cells"]["total_unlevered_beta"]
    conflict = await client.post(path, json={**payload, "industry": "Business & Consumer Services"})
    assert conflict.json()["status"] == "needs_review"
    invalid = await client.post(path, json={**payload, "valuation_date": "not-a-date"})
    assert invalid.status_code == 422
    await _register_and_create_company(client, "industry-check-other@example.com")
    assert (await client.post(path, json=payload)).status_code == 404


@pytest.mark.asyncio
async def test_company_website_evidence_cache_is_scoped_to_same_company_and_user(client, fresh_all_db):
    company_id = await _register_and_create_company(client, email="website-cache-owner@example.com")
    other_company_id = await _register_and_create_company(client, email="website-cache-other@example.com")
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT user_id FROM companies WHERE id=?", (company_id,)) as cur:
            owner_user_id = (await cur.fetchone())[0]
        async with db.execute("SELECT user_id FROM companies WHERE id=?", (other_company_id,)) as cur:
            other_user_id = (await cur.fetchone())[0]

        source_evidence = {
            "evidence_sources": [{
                "url": "https://example.co.nz",
                "title": "Company website",
                "source_type": "company website",
                "retrieved_at": "2026-10-09T06:00:00+00:00",
                "excerpt": "We install fencing across New Zealand.",
                "status": "retrieved",
            }],
            "client_background": [{
                "topic": "Products and services",
                "text": "The company installs fencing.",
                "source_url": "https://example.co.nz",
                "source_text": "We install fencing across New Zealand.",
                "retrieved_at": "2026-10-09T06:00:00+00:00",
            }],
        }
        await db.execute(
            """INSERT INTO reports
               (company_id, user_id, report_type, status, generation_mode, demo_mode, research_evidence)
               VALUES (?, ?, 'valuation_advisory', 'done', 'evidence', 0, ?)""",
            (other_company_id, other_user_id, json.dumps(source_evidence)),
        )
        await db.commit()
        result = await main_module._reuse_prior_company_website_evidence(
            db,
            company_id=company_id,
            user_id=owner_user_id,
            report_id=99,
            website="https://example.co.nz",
            brief={"evidence_sources": [], "client_background": [], "limitations": []},
        )

    assert not result.get("client_background_reuse")


@pytest.mark.asyncio
async def test_adaptive_intake_uses_owned_sources_and_preserves_unknowns(client, fresh_all_db):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    await _seed_financial_rows(company_id, document_id, [("pnl", "revenue", "Revenue", "FY2025", 900000)])
    body = {"company_id": company_id, "report_type": "valuation_advisory", "source_document_ids": [document_id],
            "intake_answers": {"owner_dependency": "critical", "customer_concentration": "over_25", "interview": {"version": 1, "answers": {"trading_direction": {"state": "unknown"}}}}}
    response = await client.post("/wizard/intake-review", json=body)
    assert response.status_code == 200, response.text
    review = response.json()
    assert review["facts"][0]["value"] == 900000
    assert review["status"] == "needs_information"
    assert "owner_continuity" in {q["key"] for q in review["questions"]}
    assert "trading_direction" not in review["unanswered"]
    assert "trading_direction" in {q["key"] for q in review["gaps"]}
    await client.post("/auth/register", data={"email": "other-interview@example.com", "password": "password123"})
    response = await client.post("/wizard/intake-review", json=body)
    assert response.status_code == 404
    assert "900000" not in response.text


@pytest.mark.asyncio
async def test_adaptive_intake_rejects_other_business_document(client, fresh_all_db):
    company_id = await _register_and_create_company(client)
    other_company_id = await _register_and_create_company(client, email="different-business@example.com")
    other_document = await _seed_source_document(other_company_id, email="different-business@example.com")
    await client.post("/auth/login", data={"email": "valuation-intake@example.com", "password": "password123"})
    response = await client.post("/wizard/intake-review", json={"company_id": company_id, "report_type": "bank_credit_paper", "source_document_ids": [other_document], "intake_answers": {}})
    assert response.status_code in {404, 422}


@pytest.mark.asyncio
async def test_adaptive_intake_website_timeout_does_not_block_questions(client, fresh_all_db, monkeypatch):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    async def timed_out(**_kwargs):
        raise TimeoutError("Website preview exceeded its budget")
    monkeypatch.setattr(main_module, "collect_evidence_research", timed_out)
    response = await client.post("/wizard/intake-review", json={"company_id": company_id,
        "report_type": "bank_credit_paper", "source_document_ids": [document_id],
        "include_public_context": True, "intake_answers": {"company_website": "https://example.com"}})
    assert response.status_code == 200, response.text
    assert response.json()["questions"]
    assert response.json()["public_context"] == []


async def _seed_source_document(
    company_id: int,
    *,
    email: str = "valuation-intake@example.com",
    status: str = "done",
    label: str | None = None,
) -> int:
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT id FROM users WHERE email=?", (email,)) as cur:
            user_id = (await cur.fetchone())[0]
        async with db.execute(
            """
            INSERT INTO documents
                (company_id, filename, filepath, extraction_status, user_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                company_id,
                f"{label or status}-financials.pdf",
                f"/tmp/{email}-{label or status}-financials.pdf",
                status,
                user_id,
            ),
        ) as cur:
            document_id = cur.lastrowid
        await db.commit()
    return document_id


async def _seed_financial_rows(
    company_id: int,
    document_id: int,
    rows: list[tuple[str, str, str, str, float]],
    *,
    unit: str = "whole",
) -> None:
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        for statement, row_key, row_label, period, value in rows:
            await db.execute(
                """
                INSERT INTO financial_rows
                    (document_id, company_id, statement, row_key, row_label, period, value, unit)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (document_id, company_id, statement, row_key, row_label, period, value, unit),
            )
        await db.commit()


async def _seed_minimal_valuation_financials(company_id: int, document_id: int, period: str = "FY2025") -> None:
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", period, 1_000_000),
            ("pnl", "ebitda", "EBITDA", period, 200_000),
            ("pnl", "depreciation", "Depreciation", period, -25_000),
            ("bs", "short_term_debt", "Short-term debt", period, 0),
            ("bs", "long_term_debt", "Long-term debt", period, 0),
            ("bs", "cash_and_bank", "Cash", period, 0),
        ],
    )


@pytest.mark.asyncio
async def test_wizard_upload_accepts_multiple_financial_files(client, fresh_all_db, monkeypatch):
    async def fake_run_ingestion(document_id, *_args, **_kwargs):
        async with aiosqlite.connect(main_module.DB_PATH) as db:
            await db.execute(
                "UPDATE documents SET extraction_status='done' WHERE id=?",
                (document_id,),
            )
            await db.commit()

    monkeypatch.setattr(main_module, "_run_ingestion", fake_run_ingestion)
    await client.post(
        "/auth/register",
        data={"email": "multi-upload@example.com", "password": "password123"},
    )

    response = await client.post(
        "/wizard/upload",
        data={"business_name": "Multi Upload Ltd"},
        files=[
            ("files", ("p-and-l-2026.pdf", b"%PDF-1.4\n% pnl", "application/pdf")),
            ("files", ("balance-sheet-2026.pdf", b"%PDF-1.4\n% balance sheet", "application/pdf")),
        ],
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert len(body["document_ids"]) == 2
    assert body["reused_document_ids"] == []
    assert body["document_id"] == body["document_ids"][-1]
    assert body["filenames"] == ["p-and-l-2026.pdf", "balance-sheet-2026.pdf"]

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT filename FROM documents ORDER BY id"
        ) as cur:
            filenames = [row[0] for row in await cur.fetchall()]
    assert filenames == ["p-and-l-2026.pdf", "balance-sheet-2026.pdf"]


@pytest.mark.asyncio
async def test_wizard_upload_rejects_oversized_file_before_creating_records(client, fresh_all_db, monkeypatch):
    monkeypatch.setattr(main_module, "MAX_FINANCIAL_FILE_BYTES", 10)
    await client.post("/auth/register", data={
        "email": "oversized-upload@example.com", "password": "password123",
    })

    response = await client.post(
        "/wizard/upload",
        data={"business_name": "Oversized Upload Ltd"},
        files={"files": ("large.pdf", b"%PDF-1.4 too large", "application/pdf")},
    )

    assert response.status_code == 413, response.text
    assert "25 MB or smaller" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM companies") as cur:
            assert (await cur.fetchone())[0] == 0
        async with db.execute("SELECT COUNT(*) FROM documents") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid", [
    ("notes.txt", b"unsupported", "text/plain"),
    ("empty.pdf", b"", "application/pdf"),
])
@pytest.mark.parametrize("invalid_first", [False, True])
async def test_wizard_upload_rejects_invalid_batch_before_writing(client, fresh_all_db, invalid, invalid_first, tmp_path, monkeypatch):
    monkeypatch.setattr(main_module, "PDF_DIR", tmp_path)
    await client.post("/auth/register", data={
        "email": "invalid-batch@example.com", "password": "password123",
    })
    valid = ("accounts.pdf", b"%PDF-1.4\n% fictional", "application/pdf")
    files = [("files", item) for item in ([invalid, valid] if invalid_first else [valid, invalid])]
    response = await client.post("/wizard/upload", data={"business_name": "Invalid Batch Ltd"}, files=files)
    assert response.status_code == 400, response.text
    assert invalid[0] in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        for table in ("companies", "documents"):
            async with db.execute(f"SELECT COUNT(*) FROM {table}") as cur:
                assert (await cur.fetchone())[0] == 0
    assert not list(tmp_path.iterdir())


@pytest.mark.asyncio
async def test_wizard_upload_rejects_aggregate_limit_before_creating_records(client, fresh_all_db, monkeypatch):
    monkeypatch.setattr(main_module, "MAX_FINANCIAL_FILE_BYTES", 15)
    monkeypatch.setattr(main_module, "MAX_FINANCIAL_UPLOAD_BYTES", 20)
    await client.post("/auth/register", data={
        "email": "aggregate-upload@example.com", "password": "password123",
    })

    response = await client.post(
        "/wizard/upload",
        data={"business_name": "Aggregate Upload Ltd"},
        files=[
            ("files", ("first.pdf", b"%PDF-first", "application/pdf")),
            ("files", ("second.pdf", b"%PDF-second", "application/pdf")),
        ],
    )

    assert response.status_code == 413, response.text
    assert "100 MB total upload limit" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM companies") as cur:
            assert (await cur.fetchone())[0] == 0
        async with db.execute("SELECT COUNT(*) FROM documents") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("upload_path", ["/wizard/upload", "/documents/upload"])
async def test_upload_request_body_limit_rejects_declared_oversize_before_form_parsing(
    client, fresh_all_db, monkeypatch, upload_path
):
    monkeypatch.setattr(main_module, "MAX_UPLOAD_REQUEST_BODY_BYTES", 64)

    response = await client.post(
        upload_path,
        content=b"x" * 65,
        headers={"content-type": "multipart/form-data; boundary=test-boundary"},
    )

    assert response.status_code == 413, response.text
    assert "full upload must total no more than 100 MB" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM companies") as cur:
            assert (await cur.fetchone())[0] == 0
        async with db.execute("SELECT COUNT(*) FROM documents") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("upload_path", ["/wizard/upload", "/documents/upload"])
async def test_upload_request_body_limit_rejects_chunked_oversize_stream(
    client, fresh_all_db, monkeypatch, upload_path
):
    monkeypatch.setattr(main_module, "MAX_UPLOAD_REQUEST_BODY_BYTES", 64)
    boundary = "test-boundary"
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"business_name\"\r\n\r\n"
        "Large Upload Ltd\r\n"
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"files\"; filename=\"large.pdf\"\r\n"
        "Content-Type: application/pdf\r\n\r\n"
        + ("x" * 100)
        + f"\r\n--{boundary}--\r\n"
    ).encode()

    async def request_chunks():
        yield body[:32]
        yield body[32:72]
        yield body[72:]

    response = await client.post(
        upload_path,
        content=request_chunks(),
        headers={"content-type": f"multipart/form-data; boundary={boundary}"},
    )

    assert response.status_code == 413, response.text
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM companies") as cur:
            assert (await cur.fetchone())[0] == 0
        async with db.execute("SELECT COUNT(*) FROM documents") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_wizard_batch_keeps_same_name_same_size_different_contents(client, fresh_all_db, monkeypatch):
    async def skip_ingestion(*_args, **_kwargs):
        return None

    monkeypatch.setattr(main_module, "_run_ingestion", skip_ingestion)
    await client.post("/auth/register", data={"email": "same-metadata@example.com", "password": "password123"})
    response = await client.post("/wizard/upload", data={"business_name": "Same Metadata Ltd"}, files=[
        ("files", ("accounts.pdf", b"%PDF-1.4 A", "application/pdf")),
        ("files", ("accounts.pdf", b"%PDF-1.4 B", "application/pdf")),
    ])
    assert response.status_code == 201, response.text
    assert len(set(response.json()["document_ids"])) == 2
    assert response.json()["reused_document_ids"] == []
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT content_sha256 FROM documents ORDER BY id") as cur:
            hashes = [row[0] for row in await cur.fetchall()]
    assert len(hashes) == len(set(hashes)) == 2


@pytest.mark.asyncio
async def test_wizard_identical_reupload_reuses_ready_extraction(client, fresh_all_db, monkeypatch):
    calls: list[int] = []
    async def fake_run_ingestion(document_id, *_args, **_kwargs):
        calls.append(document_id)
        async with aiosqlite.connect(main_module.DB_PATH) as db:
            async with db.execute("SELECT company_id FROM documents WHERE id=?", (document_id,)) as cur:
                company_id = (await cur.fetchone())[0]
            await db.execute(
                """UPDATE documents SET extraction_status='done', confidence_score=0.95,
                   raw_provider_response='{"marker":"kept"}' WHERE id=?""",
                (document_id,),
            )
            await db.execute(
                """INSERT INTO financial_rows
                   (document_id, company_id, statement, row_key, row_label, period, value)
                   VALUES (?, ?, 'pnl', 'revenue', 'Revenue', 'FY2025', 425000)""",
                (document_id, company_id),
            )
            await db.commit()

    monkeypatch.setattr(main_module, "_run_ingestion", fake_run_ingestion)
    await client.post("/auth/register", data={
        "email": "identical-upload@example.com", "password": "password123",
    })
    source_bytes = b"%PDF-1.4\n% same statement bytes"
    first = await client.post("/wizard/upload", data={"business_name": "Identical Upload Ltd"}, files={
        "files": ("accounts.pdf", source_bytes, "application/pdf"),
    })
    assert first.status_code == 201, first.text
    original_id = first.json()["document_id"]
    assert first.json()["reused_document_ids"] == []

    repeated = await client.post("/wizard/upload", data={"business_name": "Identical Upload Ltd"}, files={
        "files": ("accounts.pdf", source_bytes, "application/pdf"),
    })
    renamed_copy = await client.post("/wizard/upload", data={"business_name": "Identical Upload Ltd"}, files={
        "files": ("renamed-copy.pdf", source_bytes, "application/pdf"),
    })

    assert repeated.status_code == renamed_copy.status_code == 201
    assert repeated.json()["document_ids"] == [original_id]
    assert repeated.json()["status"] == "done"
    assert repeated.json()["reused_document_ids"] == [original_id]
    assert renamed_copy.json()["document_ids"] == [original_id]
    assert renamed_copy.json()["reused_document_ids"] == [original_id]
    assert calls == [original_id]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT extraction_status, raw_provider_response, content_sha256, filepath FROM documents WHERE id=?",
            (original_id,),
        ) as cur:
            document = await cur.fetchone()
        async with db.execute(
            "SELECT value FROM financial_rows WHERE document_id=? AND row_key='revenue'",
            (original_id,),
        ) as cur:
            revenue = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM documents") as cur:
            document_count = (await cur.fetchone())[0]
    assert document[0] == "done"
    assert document[1] == '{"marker":"kept"}'
    assert len(document[2]) == 64
    assert Path(document[3]).read_bytes() == source_bytes
    assert revenue == 425000
    assert document_count == 1


@pytest.mark.asyncio
async def test_wizard_changed_same_name_upload_keeps_both_statement_versions(client, fresh_all_db, monkeypatch):
    calls: list[int] = []
    async def fake_run_ingestion(document_id, *_args, **_kwargs):
        calls.append(document_id)
        async with aiosqlite.connect(main_module.DB_PATH) as db:
            async with db.execute("SELECT company_id FROM documents WHERE id=?", (document_id,)) as cur:
                company_id = (await cur.fetchone())[0]
            await db.execute("UPDATE documents SET extraction_status='done' WHERE id=?", (document_id,))
            await db.execute(
                """INSERT INTO financial_rows
                   (document_id, company_id, statement, row_key, row_label, period, value)
                   VALUES (?, ?, 'pnl', 'revenue', 'Revenue', 'FY2025', ?)""",
                (document_id, company_id, 100000 + document_id),
            )
            await db.commit()

    monkeypatch.setattr(main_module, "_run_ingestion", fake_run_ingestion)
    await client.post("/auth/register", data={
        "email": "changed-upload@example.com", "password": "password123",
    })
    first_bytes = b"%PDF-1.4\n% original signed statement"
    revised_bytes = b"%PDF-1.4\n% revised signed statement"
    first = await client.post("/wizard/upload", data={"business_name": "Versioned Upload Ltd"}, files={
        "files": ("FY2025.pdf", first_bytes, "application/pdf"),
    })
    revised = await client.post("/wizard/upload", data={"business_name": "Versioned Upload Ltd"}, files={
        "files": ("FY2025.pdf", revised_bytes, "application/pdf"),
    })
    repeated_revision = await client.post("/wizard/upload", data={"business_name": "Versioned Upload Ltd"}, files={
        "files": ("FY2025.pdf", revised_bytes, "application/pdf"),
    })

    first_id = first.json()["document_id"]
    revised_id = revised.json()["document_id"]
    assert first.status_code == revised.status_code == repeated_revision.status_code == 201
    assert first_id != revised_id
    assert first.json()["reused_document_ids"] == []
    assert revised.json()["reused_document_ids"] == []
    assert revised.json()["filenames"] == ["FY2025-2.pdf"]
    assert repeated_revision.json()["document_ids"] == [revised_id]
    assert repeated_revision.json()["reused_document_ids"] == [revised_id]
    assert repeated_revision.json()["filenames"] == ["FY2025-2.pdf"]
    assert calls == [first_id, revised_id]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT id, filename, filepath, content_sha256, extraction_status FROM documents ORDER BY id"
        ) as cur:
            documents = await cur.fetchall()
        async with db.execute(
            "SELECT document_id, value FROM financial_rows WHERE row_key='revenue' ORDER BY document_id"
        ) as cur:
            revenues = await cur.fetchall()
    assert len(documents) == 2
    assert [row[1] for row in documents] == ["FY2025.pdf", "FY2025-2.pdf"]
    assert Path(documents[0][2]).read_bytes() == first_bytes
    assert Path(documents[1][2]).read_bytes() == revised_bytes
    assert documents[0][3] != documents[1][3]
    assert all(row[4] == "done" for row in documents)
    assert [tuple(row) for row in revenues] == [(first_id, 100000 + first_id), (revised_id, 100000 + revised_id)]


@pytest.mark.asyncio
async def test_wizard_identical_failed_upload_can_retry_without_partial_rows(client, fresh_all_db, monkeypatch):
    calls: list[int] = []
    async def fake_run_ingestion(document_id, *_args, **_kwargs):
        calls.append(document_id)
        async with aiosqlite.connect(main_module.DB_PATH) as db:
            async with db.execute("SELECT company_id FROM documents WHERE id=?", (document_id,)) as cur:
                company_id = (await cur.fetchone())[0]
            attempt = len(calls)
            await db.execute(
                "UPDATE documents SET extraction_status=? WHERE id=?",
                ("failed" if attempt == 1 else "done", document_id),
            )
            await db.execute(
                """INSERT INTO financial_rows
                   (document_id, company_id, statement, row_key, row_label, period, value)
                   VALUES (?, ?, 'pnl', 'revenue', 'Revenue', 'FY2025', ?)""",
                (document_id, company_id, attempt),
            )
            await db.commit()

    monkeypatch.setattr(main_module, "_run_ingestion", fake_run_ingestion)
    await client.post("/auth/register", data={
        "email": "retry-upload@example.com", "password": "password123",
    })
    upload = {"files": ("failed.pdf", b"%PDF-1.4\n% retry exact bytes", "application/pdf")}
    first = await client.post("/wizard/upload", data={"business_name": "Retry Upload Ltd"}, files=upload)
    document_id = first.json()["document_id"]
    assert first.status_code == 201
    assert first.json()["reused_document_ids"] == []

    retry = await client.post("/wizard/upload", data={"business_name": "Retry Upload Ltd"}, files=upload)

    assert retry.status_code == 201, retry.text
    assert retry.json()["document_ids"] == [document_id]
    assert retry.json()["reused_document_ids"] == [document_id]
    assert calls == [document_id, document_id]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT extraction_status FROM documents WHERE id=?", (document_id,)) as cur:
            status = (await cur.fetchone())[0]
        async with db.execute(
            "SELECT value FROM financial_rows WHERE document_id=? AND row_key='revenue'",
            (document_id,),
        ) as cur:
            rows = [row[0] for row in await cur.fetchall()]
    assert status == "done"
    assert rows == [2]


@pytest.mark.asyncio
async def test_report_generation_accepts_multiple_source_document_ids(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client, email="multi-report@example.com")
    first_document_id = await _seed_source_document(
        company_id,
        email="multi-report@example.com",
        label="pnl-2026",
    )
    second_document_id = await _seed_source_document(
        company_id,
        email="multi-report@example.com",
        label="bs-2026",
    )
    await _seed_financial_rows(
        company_id,
        first_document_id,
        [
            ("pnl", "revenue", "Revenue", "FY2026", 1_000_000),
            ("pnl", "ebitda", "EBITDA", "FY2026", 200_000),
            ("pnl", "depreciation", "Depreciation", "FY2026", -25_000),
        ],
    )
    await _seed_financial_rows(
        company_id,
        second_document_id,
        [
            ("bs", "short_term_debt", "Short-term debt", "FY2026", 0),
            ("bs", "long_term_debt", "Long-term debt", "FY2026", 0),
            ("bs", "cash_and_bank", "Cash", "FY2026", 0),
        ],
    )
    captured: dict[str, object] = {}

    async def fake_generate_report(
        queued_report_id,
        queued_company_id,
        queued_user_id,
        queued_report_type,
        queued_intake_answers,
        queued_source_document_id=None,
    ):
        captured.update(
            {
                "report_id": queued_report_id,
                "company_id": queued_company_id,
                "user_id": queued_user_id,
                "report_type": queued_report_type,
                "source_document_id": queued_source_document_id,
                "intake_answers": queued_intake_answers,
            }
        )

    monkeypatch.setattr(main_module, "_generate_report", fake_generate_report)
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    scenario_payload = {
        "base": {
            "revenue": 1_000_000,
            "ebitda": 200_000,
            "cash": 0,
            "debt": 0,
            "operating_working_capital": 0,
            "currency": "NZD",
            "pnl_period": "Year ended 31 March 2026",
            "balance_sheet_period": "As at 31 March 2026",
        },
        "assumptions": {
            "revenue_growth_pct": 10,
            "ebitda_margin_pct": 20,
            "depreciation_pct": 5,
            "cash_tax_rate_pct": 28,
            "capex_pct": 3,
            "operating_working_capital_pct": 0,
            "interest_rate_pct": 0,
            "annual_principal_repayment": 0,
        },
    }
    scenario_payload.update(minimum_cash_reserve=150_000, include_reverse_stress=True)
    normalized_scenario_payload = main_module.normalise_financial_scenario_payload(scenario_payload)

    rejected = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_ids": [first_document_id, second_document_id],
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
            "financial_scenario": {"include_in_report": True, "calculation_payload": {
                **scenario_payload, "credit_scope": {"requested_facility": "included"},
            }},
        },
    )
    assert rejected.status_code == 422
    assert "only for credit papers" in rejected.json()["detail"]

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_ids": [first_document_id, second_document_id],
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
            "financial_scenario": {
                "include_in_report": True,
                "calculation_payload": scenario_payload,
            },
        },
    )

    assert response.status_code == 201, response.text
    assert captured["source_document_id"] == [first_document_id, second_document_id]
    assert captured["intake_answers"]["_financial_scenario_appendix_input"] == normalized_scenario_payload
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT source_document_id, source_document_ids, answers FROM report_intake WHERE report_id=?",
            (captured["report_id"],),
        ) as cur:
            source_document_id, source_document_ids_json, answers_json = await cur.fetchone()
    assert source_document_id == second_document_id
    assert json.loads(source_document_ids_json) == [first_document_id, second_document_id]
    assert json.loads(answers_json)["_financial_scenario_appendix_input"] == normalized_scenario_payload


@pytest.mark.asyncio
async def test_confirmed_statement_name_difference_is_carried_into_report_intake(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "identity-disclosure-owner@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="identity-disclosure")
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE companies SET name=? WHERE id=?",
            ("Harbour Panel Repairs Limited", company_id),
        )
        await db.execute(
            "UPDATE documents SET raw_provider_response=? WHERE id=?",
            (json.dumps({"source_pages": ["""Fictional Workshop Limited
Statement of Profit and Loss"""]}), document_id),
        )
        await db.commit()

    async def identity_only_readiness(db, **kwargs):
        document_ids = kwargs["source_document_ids"]
        await main_module._require_document_identity_confirmed(
            db,
            company_id=kwargs["company_id"],
            user_id=kwargs["user_id"],
            document_ids=document_ids,
        )
        return document_ids

    captured = {}

    def capture_queued_report(_background_tasks, submission):
        captured["submission"] = submission

    monkeypatch.setattr(main_module, "_ensure_report_generation_ready", identity_only_readiness)
    monkeypatch.setattr(main_module, "_queue_report_generation", capture_queued_report)
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    body = {
        "company_id": company_id,
        "source_document_ids": [document_id],
        "report_type": "valuation_advisory",
        "intake_answers": _complete_valuation_intake(),
    }
    blocked = await client.post("/wizard/report/generate", json=body)
    assert blocked.status_code == 409
    assert "Fictional Workshop Limited" in blocked.json()["detail"]

    confirmation = await client.post(
        f"/wizard/document/{document_id}/identity-confirmation",
        json={
            "company_id": company_id,
            "source_entity_name": "Fictional Workshop Limited",
            "relationship": "same_business_other_name",
        },
    )
    assert confirmation.status_code == 200, confirmation.text

    queued = await client.post("/wizard/report/generate", json=body)
    assert queued.status_code == 201, queued.text
    submission = captured["submission"]
    disclosure = submission["intake_answers"]["_document_identity_warnings"]
    assert len(disclosure) == 1
    assert "Fictional Workshop Limited" in disclosure[0]
    assert "not independently verified" in disclosure[0]
    assert "_document_identity_warnings" not in main_module._public_report_intake_answers(
        submission["intake_answers"]
    )

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT answers FROM report_intake WHERE report_id=?",
            (queued.json()["report_id"],),
        ) as cur:
            stored_answers = json.loads((await cur.fetchone())[0])
    assert stored_answers["_document_identity_warnings"] == disclosure


@pytest.mark.asyncio
async def test_wizard_financial_review_flags_conflicting_duplicate_years_and_accepts_a_selection(
    client,
    fresh_all_db,
):
    email = "financial-review@example.com"
    company_id = await _register_and_create_company(client, email=email)
    draft_document_id = await _seed_source_document(
        company_id,
        email=email,
        label="draft-fy25",
    )
    final_document_id = await _seed_source_document(
        company_id,
        email=email,
        label="final-fy25",
    )
    await _seed_financial_rows(
        company_id,
        draft_document_id,
        [("pnl", "revenue", "Revenue", "FY25", 1_250_000)],
    )
    await _seed_financial_rows(
        company_id,
        final_document_id,
        [("pnl", "revenue", "Revenue", "31 March 2025", 1_100_000)],
    )

    review = await client.post(
        "/wizard/financial-review",
        json={
            "company_id": company_id,
            "source_document_ids": [draft_document_id, final_document_id],
        },
    )

    assert review.status_code == 200, review.text
    body = review.json()
    assert body["status"] == "needs_review"
    assert body["unresolved_conflict_ids"] == ["pnl:revenue:FY2025"]
    assert body["conflicts"][0]["sources"] == [
        {
            "document_id": draft_document_id,
            "filename": "draft-fy25-financials.pdf",
            "value": 1_250_000,
            "currency": "NZD",
            "confidence": None,
        },
        {
            "document_id": final_document_id,
            "filename": "final-fy25-financials.pdf",
            "value": 1_100_000,
            "currency": "NZD",
            "confidence": None,
        },
    ]

    resolved_review = await client.post(
        "/wizard/financial-review",
        json={
            "company_id": company_id,
            "source_document_ids": [draft_document_id, final_document_id],
            "financial_reconciliation_overrides": {
                "pnl:revenue:FY2025": final_document_id,
            },
        },
    )

    assert resolved_review.status_code == 200, resolved_review.text
    resolved = resolved_review.json()
    assert resolved["status"] == "ready"
    assert resolved["unresolved_conflict_ids"] == []
    assert resolved["rows"] == [
        {
            "document_id": final_document_id,
            "source_filename": "final-fy25-financials.pdf",
            "statement": "pnl",
            "row_key": "revenue",
            "row_label": "Revenue",
            "raw_label": "Revenue",
            "period": "FY2025",
            "period_label": "31 March 2025",
            "value": 1_100_000,
            "currency": "NZD",
            "confidence": None,
        }
    ]


@pytest.mark.asyncio
async def test_wizard_financial_review_withholds_calculated_ebitda_from_mismatched_annual_dates(
    client,
    fresh_all_db,
):
    email = "ebitda-date-mismatch@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(
        company_id, email=email, label="ebitda-date-mismatch"
    )
    await _seed_financial_rows(company_id, document_id, [
        ("pnl", "revenue", "Revenue", "FY2025", 1_000_000),
        ("pnl", "ebitda", "EBITDA", "FY2025", 90_000),
        ("pnl", "pbt", "Profit before tax", "FY2025", 100_000),
        ("pnl", "interest_expense", "Interest expense", "FY2025", 10_000),
        ("pnl", "depreciation", "Depreciation", "FY2025", -20_000),
    ])
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE financial_rows SET source_period=? WHERE document_id=? AND row_key!='depreciation'",
            ("Year ended 31 March 2025", document_id),
        )
        await db.execute(
            "UPDATE financial_rows SET source_period=? WHERE document_id=? AND row_key='depreciation'",
            ("Year ended 30 June 2025", document_id),
        )
        await db.commit()

    response = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert "pnl:ebitda:FY2025" not in body["unresolved_conflict_ids"]
    assert not any(conflict["row_key"] == "ebitda" for conflict in body["conflicts"])
    assert any(
        "reported EBITDA was retained, but its calculated PBT bridge was withheld"
        in warning
        for warning in body["financial_analysis_model"]["warnings"]
    )


@pytest.mark.asyncio
async def test_split_source_earnings_bridge_is_withheld_from_review_and_valuation(
    client, fresh_all_db, monkeypatch,
):
    email = "split-earnings-source@example.com"
    company_id = await _register_and_create_company(client, email=email)
    annual = await _seed_source_document(company_id, email=email, label="annual")
    management = await _seed_source_document(company_id, email=email, label="management")
    await _seed_financial_rows(company_id, annual, [
        ("pnl", "revenue", "Revenue", "FY2025", 1_000_000),
        ("pnl", "profit_before_tax", "Profit before tax", "FY2025", 150_000),
        ("bs", "total_debt", "Total debt", "FY2025", 100_000),
        ("bs", "cash_and_bank", "Cash", "FY2025", 20_000),
    ])
    await _seed_financial_rows(company_id, management, [
        ("pnl", "interest_expense", "Interest expense", "FY2025", -12_000),
        ("pnl", "depreciation", "Depreciation", "FY2025", -30_000),
    ])
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE financial_rows SET source_period=?, currency=? WHERE company_id=?",
            ("Year ended 31 March 2025", "NZD", company_id),
        )
        await db.execute(
            "UPDATE financial_rows SET source_period=? WHERE company_id=? AND statement='bs'",
            ("As at 31 March 2025", company_id),
        )
        await db.commit()

    response = await client.post("/wizard/financial-review", json={
        "company_id": company_id, "source_document_ids": [annual, management],
    })
    assert response.status_code == 200, response.text
    review = response.json()
    assert review["readiness"]["valuation_advisory"]["ready"] is False
    assert any("source statements differ" in warning
               for warning in review["financial_analysis_model"]["warnings"])
    leverage = next(metric for metric in review["financial_analysis_model"]["metrics"]
                    if metric["key"] == "gross_debt_to_ebitda")
    assert leverage["values"].get("FY2025") is None

    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    report = await client.post("/wizard/report/generate", json={
        "company_id": company_id, "source_document_ids": [annual, management],
        "report_type": "valuation_advisory", "intake_answers": _complete_valuation_intake(),
    })
    assert report.status_code == 422, report.text
    assert "reliable EBITDA basis" in report.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_valuation_blocks_revenue_and_reported_ebitda_from_different_files(
    client, fresh_all_db, monkeypatch,
):
    email = "split-valuation-source@example.com"
    company_id = await _register_and_create_company(client, email=email)
    annual = await _seed_source_document(company_id, email=email, label="annual")
    management = await _seed_source_document(company_id, email=email, label="management")
    await _seed_financial_rows(company_id, annual, [
        ("pnl", "revenue", "Revenue", "FY2025", 1_000_000),
    ])
    await _seed_financial_rows(company_id, management, [
        ("pnl", "ebitda", "EBITDA", "FY2025", 200_000),
    ])
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE financial_rows SET source_period=?, currency=? WHERE company_id=?",
            ("Year ended 31 March 2025", "NZD", company_id),
        )
        await db.commit()
    response = await client.post("/wizard/financial-review", json={
        "company_id": company_id, "source_document_ids": [annual, management],
    })
    assert response.status_code == 200, response.text
    assert "same-source revenue and EBITDA" in response.json()["readiness"]["valuation_advisory"]["issues"]
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    report = await client.post("/wizard/report/generate", json={
        "company_id": company_id, "source_document_ids": [annual, management],
        "report_type": "valuation_advisory", "intake_answers": _complete_valuation_intake(),
    })
    assert report.status_code == 422, report.text
    assert "same annual statement source" in report.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_wizard_financial_review_withholds_conflicting_same_file_line_from_model(
    client,
    fresh_all_db,
):
    email = "same-file-financial-conflict@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(
        company_id,
        email=email,
        label="same-file-conflict",
    )
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "ebitda", "EBITDA", "FY2025", 200_000),
            ("pnl", "ebitda", "Adjusted EBITDA", "FY2025", 170_000),
            ("bs", "short_term_debt", "Short-term loans", "FY2025", 100_000),
            ("bs", "cash_and_bank", "Cash", "FY2025", 10_000),
        ],
    )

    response = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "needs_review"
    assert body["unresolved_conflict_ids"] == []
    assert len(body["unresolved_source_line_conflicts"]) == 1
    conflict = body["unresolved_source_line_conflicts"][0]
    assert conflict["document_id"] == document_id
    assert conflict["period"] == "FY2025"
    assert {line["raw_label"] for line in conflict["source_lines"]} == {
        "EBITDA",
        "Adjusted EBITDA",
    }
    assert not any(row["row_key"] == "ebitda" for row in body["rows"])
    model = {item["key"]: item for item in body["financial_analysis_model"]["metrics"]}
    assert model["gross_debt_to_ebitda"]["values"]["FY2025"] is None

    intake_review = await client.post(
        "/wizard/intake-review",
        json={
            "company_id": company_id,
            "report_type": "valuation_advisory",
            "source_document_ids": [document_id],
            "intake_answers": {},
        },
    )
    assert intake_review.status_code == 409
    assert "conflicting extracted values" in intake_review.json()["detail"]


@pytest.mark.asyncio
async def test_report_generation_blocks_conflicting_extractions_within_one_file(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "same-file-conflict-gate@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="same-file")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "FY2025", 1_000_000),
            ("pnl", "revenue", "Total income", "FY2025", 850_000),
            ("pnl", "ebitda", "EBITDA", "FY2025", 100_000),
        ],
    )
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.setattr(main_module, "E2E_MODE", False)

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_ids": [document_id],
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )

    assert response.status_code == 409
    assert "conflicting extracted values" in response.json()["detail"]
    assert "Review the source lines" in response.json()["detail"]


@pytest.mark.asyncio
async def test_wizard_financial_review_returns_calculated_balance_sheet_and_cash_flow_model(
    client,
    fresh_all_db,
):
    email = "financial-model@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="financial-model")
    rows = [
        ("pnl", "revenue", "Revenue", "FY25", 1_000_000),
        ("pnl", "gross_profit", "Gross profit", "FY25", 400_000),
        ("pnl", "ebitda", "EBITDA", "FY25", 200_000),
        ("pnl", "net_profit", "Net profit", "FY25", 100_000),
        ("bs", "cash_and_bank", "Cash", "FY25", 50_000),
        ("bs", "trade_debtors", "Receivables", "FY25", 75_000),
        ("bs", "inventory", "Inventory", "FY25", 100_000),
        ("bs", "total_current_assets", "Current assets", "FY25", 225_000),
        ("bs", "total_current_liab", "Current liabilities", "FY25", 150_000),
        ("bs", "fixed_assets_net", "Fixed assets", "FY25", 200_000),
        ("bs", "total_assets", "Total assets", "FY25", 425_000),
        ("bs", "total_liabilities", "Total liabilities", "FY25", 200_000),
        ("bs", "shareholders_equity", "Equity", "FY25", 225_000),
        ("cf", "operating_cashflow", "Operating cash flow", "FY25", 120_000),
        ("cf", "investing_cashflow", "Investing cash flow", "FY25", -40_000),
        ("cf", "financing_cashflow", "Financing cash flow", "FY25", -20_000),
        ("cf", "net_change_in_cash", "Net cash movement", "FY25", 60_000),
    ]
    await _seed_financial_rows(company_id, document_id, rows)

    response = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["financial_ratio_table"]["headers"] == ["Ratio", "FY2025"]
    ratios = {row[0]: row[1] for row in body["financial_ratio_table"]["rows"]}
    assert ratios["Gross margin"] == "40.0%"
    assert ratios["EBITDA margin"] == "20.0%"
    assert ratios["Current ratio"] == "1.50x"
    assert ratios["Quick ratio"] == "0.83x"
    assert ratios["Total liabilities / equity"] == "0.89x"
    cash_flow = body["cash_flow"]["periods"][0]
    assert cash_flow["period"] == "FY2025"
    assert cash_flow["operating_cash_conversion"] == 1.2
    assert cash_flow["checks"][0]["status"] == "reconciled"
    model = {item["key"]: item for item in body["financial_analysis_model"]["metrics"]}
    assert model["working_capital"]["values"]["FY2025"] == 75_000
    assert model["operating_plus_investing_cash_flow"]["values"]["FY2025"] == 80_000
    assert model["operating_cash_flow_to_ebitda"]["values"]["FY2025"] == 0.6


@pytest.mark.asyncio
async def test_wizard_financial_review_withholds_ratios_when_balance_sheet_aliases_conflict(
    client,
    fresh_all_db,
):
    email = "financial-ratio-alias-conflict@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(
        company_id, email=email, label="financial-ratio-alias-conflict"
    )
    await _seed_financial_rows(company_id, document_id, [
        ("bs", "total_current_assets", "Total current assets", "FY25", 200_000),
        ("bs", "current_assets", "Current assets", "FY25", 100_000),
        ("bs", "total_current_liab", "Current liabilities", "FY25", -100_000),
    ])

    response = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    ratios = {row[0]: row[1] for row in body["financial_ratio_table"]["rows"]}
    assert ratios["Current ratio"] == "Review source lines"
    model = {
        item["key"]: item
        for item in body["financial_analysis_model"]["metrics"]
    }
    assert model["working_capital"]["values"]["FY2025"] is None
    assert model["working_capital"]["statuses"]["FY2025"] == "source_conflict"


@pytest.mark.asyncio
async def test_wizard_financial_review_returns_signed_liability_balance_check_note(
    client,
    fresh_all_db,
):
    email = "signed-liability-review@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="signed-liabilities")
    await _seed_financial_rows(company_id, document_id, [
        ("bs", "cash_and_bank", "Cash", "FY25", 10),
        ("bs", "trade_debtors", "Receivables", "FY25", 20),
        ("bs", "inventory", "Inventory", "FY25", 20),
        ("bs", "fixed_assets_net", "Fixed assets", "FY25", 70),
        ("bs", "trade_creditors", "Creditors", "FY25", -20),
        ("bs", "short_term_debt", "Short-term debt", "FY25", -30),
        ("bs", "long_term_debt", "Long-term debt", "FY25", -10),
        ("bs", "total_current_assets", "Current assets", "FY25", 50),
        ("bs", "total_current_liab", "Current liabilities", "FY25", -50),
        ("bs", "total_assets", "Total assets", "FY25", 120),
        ("bs", "total_liabilities", "Total liabilities", "FY25", -60),
        ("bs", "shareholders_equity", "Equity", "FY25", 60),
    ])

    response = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )

    assert response.status_code == 200, response.text
    balance_sheet = response.json()["balance_sheet"]
    identity = next(
        check for check in balance_sheet["periods"][0]["checks"]
        if check["name"] == "Assets = liabilities + equity"
    )
    assert identity["status"] == "balanced"
    assert identity["difference"] == 0
    assert identity["liability_presentation"] == "negative_credit_balances"
    assert balance_sheet["ready"] is True


@pytest.mark.asyncio
async def test_wizard_financial_review_preserves_tax_benefit_label_in_derived_leverage(
    client,
    fresh_all_db,
):
    email = "tax-benefit-review@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="tax-benefit")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "FY2026", 300_000),
            ("pnl", "net_profit", "Net profit", "FY2026", 110_000),
            ("pnl", "tax", "Tax", "FY2026", 10_000),
            ("pnl", "interest_expense", "Interest expense", "FY2026", 0),
            ("pnl", "depreciation", "Depreciation", "FY2026", 10_000),
            ("bs", "total_debt", "Total debt", "FY2026", 220_000),
            ("bs", "cash_and_bank", "Cash", "FY2026", 0),
        ],
    )
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE financial_rows SET source_text=? WHERE document_id=? AND row_key='tax'",
            ("Income tax benefit", document_id),
        )
        await db.commit()

    response = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    tax_row = next(row for row in body["rows"] if row["row_key"] == "tax")
    assert tax_row["raw_label"] == "Income tax benefit"
    metrics = {item["key"]: item for item in body["financial_analysis_model"]["metrics"]}
    # Correct EBITDA is $110k, so $220k debt / EBITDA is 2.00x.
    assert metrics["gross_debt_to_ebitda"]["values"]["FY2026"] == 2.0


@pytest.mark.asyncio
async def test_wizard_financial_review_normalises_thousands_before_modelling(
    client,
    fresh_all_db,
):
    email = "financial-model-thousands@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(
        company_id, email=email, label="financial-model-thousands"
    )
    rows = [
        ("pnl", "revenue", "Revenue", "FY25", 1_000),
        ("pnl", "gross_profit", "Gross profit", "FY25", 400),
        ("pnl", "ebitda", "EBITDA", "FY25", 200),
        ("pnl", "net_profit", "Net profit", "FY25", 100),
        ("bs", "cash_and_bank", "Cash", "FY24", 20),
        ("bs", "cash_and_bank", "Cash", "FY25", 50),
        ("bs", "trade_debtors", "Receivables", "FY25", 75),
        ("bs", "inventory", "Inventory", "FY25", 100),
        ("bs", "total_current_assets", "Current assets", "FY25", 225),
        ("bs", "short_term_debt", "Short-term debt", "FY25", 50),
        ("bs", "other_current_liab", "Other current liabilities", "FY25", 100),
        ("bs", "total_current_liab", "Current liabilities", "FY25", 150),
        ("bs", "fixed_assets_net", "Fixed assets", "FY25", 200),
        ("bs", "total_assets", "Total assets", "FY25", 425),
        ("bs", "total_liabilities", "Total liabilities", "FY25", 200),
        ("bs", "shareholders_equity", "Equity", "FY25", 225),
        ("cf", "operating_cashflow", "Operating cash flow", "FY25", 120),
        ("cf", "investing_cashflow", "Investing cash flow", "FY25", -40),
        ("cf", "financing_cashflow", "Financing cash flow", "FY25", -50),
        ("cf", "net_change_in_cash", "Net cash movement", "FY25", 30),
    ]
    await _seed_financial_rows(company_id, document_id, rows, unit="thousands")

    response = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    reconciled = {
        (row["statement"], row["row_key"], row["period"]): row["value"]
        for row in body["rows"]
    }
    assert reconciled[("pnl", "revenue", "FY2025")] == 1_000_000
    assert reconciled[("bs", "cash_and_bank", "FY2025")] == 50_000
    assert reconciled[("cf", "operating_cashflow", "FY2025")] == 120_000

    ratio_table = body["financial_ratio_table"]
    period_index = ratio_table["headers"].index("FY2025")
    ratios = {row[0]: row[period_index] for row in ratio_table["rows"]}
    assert ratios["Current ratio"] == "1.50x"
    assert ratios["Quick ratio"] == "0.83x"
    cash_flow = next(period for period in body["cash_flow"]["periods"] if period["period"] == "FY2025")
    assert cash_flow["operating_cash_conversion"] == 1.2
    assert [check["status"] for check in cash_flow["checks"]] == ["reconciled", "reconciled"]

    metrics = {item["key"]: item for item in body["financial_analysis_model"]["metrics"]}
    assert metrics["working_capital"]["values"]["FY2025"] == 75_000
    assert metrics["operating_plus_investing_cash_flow"]["values"]["FY2025"] == 80_000
    assert metrics["operating_cash_flow_to_ebitda"]["values"]["FY2025"] == 0.6


@pytest.mark.asyncio
async def test_wizard_financial_scenario_is_authenticated_and_returns_three_year_model(
    client,
    fresh_all_db,
):
    await _register_and_create_company(client, email="financial-scenario@example.com")
    payload = {
        "base": {
            "revenue": 1_000_000,
            "ebitda": 200_000,
            "cash": 100_000,
            "debt": 300_000,
            "operating_working_capital": 100_000,
            "currency": "NZD",
        },
        "assumptions": {
            "revenue_growth_pct": 10,
            "ebitda_margin_pct": 20,
            "depreciation_pct": 5,
            "cash_tax_rate_pct": 28,
            "capex_pct": 3,
            "operating_working_capital_pct": 10,
            "interest_rate_pct": 10,
            "annual_principal_repayment": 30_000,
        },
        "downside_sensitivity": {
            "revenue_growth_reduction_pp": 5,
            "ebitda_margin_reduction_pp": 2,
            "interest_rate_increase_pp": 2,
        },
    }

    response = await client.post("/wizard/financial-scenario", json=payload)

    assert response.status_code == 200, response.text
    result = response.json()
    assert len(result["projections"]) == 3
    assert result["projections"][0]["closing_cash"] == 180_280
    assert result["projections"][0]["closing_interest_bearing_debt"] == 270_000
    assert result["projections"][0]["cash_available_to_debt_service_coverage"] == 2.3723
    assert any("not a complete set of prospective financial statements" in warning
               for warning in result["warnings"])
    assert result["balance_sheet_projection"]["available"] is False
    assert result["balance_sheet_projection"]["status"] == "incomplete_opening_balance_sheet"
    assert result["downside_sensitivity"]["result"]["projections"][0]["revenue"] == 1_050_000


@pytest.mark.asyncio
async def test_wizard_financial_scenario_returns_json_when_projected_balance_sheet_overflows(
    client,
    fresh_all_db,
):
    await _register_and_create_company(client, email="finite-balance-guard@example.com")
    payload = {
        "base": {
            "revenue": 1e308,
            "ebitda": 1e307,
            "cash": 1,
            "debt": 0,
            "operating_working_capital": 0,
            "total_assets": 1e308,
            "total_liabilities": 1,
            "equity": 1e308,
            "fixed_assets": 1,
            "operating_current_assets": 1,
            "operating_current_liabilities": 1,
            "currency": "NZD",
        },
        "assumptions": {
            "revenue_growth_pct": 0,
            "ebitda_margin_pct": 10,
            "depreciation_pct": 0,
            "cash_tax_rate_pct": 0,
            "capex_pct": 0,
            "operating_working_capital_pct": 0,
            "operating_current_assets_pct": 200,
            "operating_current_liabilities_pct": 200,
            "interest_rate_pct": 0,
            "annual_principal_repayment": 0,
        },
    }

    response = await client.post("/wizard/financial-scenario", json=payload)

    assert response.status_code == 200, response.text
    result = response.json()
    assert len(result["projections"]) == 3
    assert result["balance_sheet_projection"]["available"] is False
    assert result["balance_sheet_projection"]["status"] == "projected_balance_sheet_outside_numeric_range"
    assert result["balance_sheet_projection"]["projections"] == []
    assert "Infinity" not in response.text
    assert "NaN" not in response.text


def test_wizard_financial_scenario_rejects_unauthenticated_requests():
    client = TestClient(app, raise_server_exceptions=False)

    response = client.post("/wizard/financial-scenario", json={})

    assert response.status_code in (401, 403)


@pytest.mark.asyncio
async def test_wizard_financial_review_uses_persisted_source_periods_for_leverage(
    client,
    fresh_all_db,
):
    email = "persisted-source-periods@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="persisted-source-periods")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "ebitda", "EBITDA", "FY2025", 200_000),
            ("bs", "total_debt", "Interest-bearing debt", "FY2025", 100_000),
            ("bs", "cash_and_bank", "Cash", "FY2025", 20_000),
        ],
    )
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE financial_rows SET source_period=? WHERE document_id=? AND statement='pnl'",
            ("Year ended 31 March 2025", document_id),
        )
        await db.execute(
            "UPDATE financial_rows SET source_period=? WHERE document_id=? AND statement='bs'",
            ("As at 31 December 2025", document_id),
        )
        await db.commit()

    response = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert {row["period_label"] for row in body["rows"]} == {
        "Year ended 31 March 2025",
        "As at 31 December 2025",
    }
    model = {item["key"]: item for item in body["financial_analysis_model"]["metrics"]}
    assert model["gross_debt"]["values"]["FY2025"] == 100_000
    assert model["net_debt"]["values"]["FY2025"] == 80_000
    assert model["gross_debt_to_ebitda"]["values"]["FY2025"] is None
    assert model["gross_debt_to_ebitda"]["statuses"]["FY2025"] == "period_mismatch"
    assert any("Gross debt / EBITDA was not calculated" in warning for warning in body["financial_analysis_model"]["warnings"])


@pytest.mark.asyncio
async def test_wizard_financial_review_does_not_compare_quarterly_cash_flow_to_annual_balance_cash(
    client,
    fresh_all_db,
):
    email = "quarterly-cash-flow@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="quarterly-cash-flow")
    quarter = "Quarter ended 31 March 2025"
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "ebitda", "EBITDA", "Year ended 31 March 2025", 200_000),
            ("bs", "cash_and_bank", "Cash", "Year ended 31 March 2024", 80_000),
            ("bs", "cash_and_bank", "Cash", quarter, 125_000),
            ("cf", "operating_cashflow", "Operating cash flow", quarter, 100_000),
            ("cf", "investing_cashflow", "Investing cash flow", quarter, -35_000),
            ("cf", "financing_cashflow", "Financing cash flow", quarter, -20_000),
            ("cf", "effect_of_exchange_rate_changes", "Effect of exchange rate changes on cash", quarter, 1_000),
            ("cf", "net_change_in_cash", "Net cash movement", quarter, 46_000),
        ],
    )

    response = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )

    assert response.status_code == 200, response.text
    period_review = response.json()["cash_flow"]["periods"][0]
    assert period_review["period"] == "FY2025"
    assert period_review["period_label"] == quarter
    assert [check["name"] for check in period_review["checks"]] == [
        "Operating + investing + financing + exchange-rate effect = net cash movement"
    ]
    exchange_effect = next(
        item for item in period_review["classifications"]
        if item["key"] == "effect_of_exchange_rate_changes"
    )
    assert exchange_effect["value"] == 1_000
    assert response.json()["cash_flow"]["warnings"] == [
        "FY2025: source cash-flow period 'Quarter ended 31 March 2025' was not compared with annual balance-sheet cash because it is not explicitly annual."
    ]
    model = {item["key"]: item for item in response.json()["financial_analysis_model"]["metrics"]}
    assert model["operating_cash_flow"]["values"]["FY2025"] == 100_000
    assert model["operating_cash_flow_to_ebitda"]["values"]["FY2025"] is None
    assert model["operating_cash_flow_to_ebitda"]["statuses"]["FY2025"] == "period_mismatch"
    assert any(
        "Operating cash flow / EBITDA was not calculated" in warning
        for warning in response.json()["financial_analysis_model"]["warnings"]
    )


@pytest.mark.asyncio
async def test_wizard_financial_review_blocks_quarterly_only_pnl_from_annual_readiness(
    client,
    fresh_all_db,
):
    email = "quarterly-pnl-readiness@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="quarterly-pnl-readiness")
    quarter = "Quarter ended 31 March 2025"
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", quarter, 250_000),
            ("pnl", "ebitda", "EBITDA", quarter, 50_000),
            ("bs", "cash_and_bank", "Cash", "Year ended 31 March 2025", 80_000),
            ("bs", "total_assets", "Total assets", "Year ended 31 March 2025", 500_000),
        ],
    )

    response = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )

    assert response.status_code == 200, response.text
    readiness = response.json()["readiness"]
    assert readiness["valuation_advisory"]["ready"] is False
    assert "annual P&L basis" in readiness["valuation_advisory"]["issues"]
    assert readiness["bank_credit_paper"]["ready"] is False
    assert "annual P&L basis" in readiness["bank_credit_paper"]["issues"]


@pytest.mark.asyncio
async def test_date_only_pnl_needs_exact_confirmation_before_report_generation(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "date-only-confirmation@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="date-only-confirmation")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "31 March 2025", 1_000_000),
            ("pnl", "ebitda", "EBITDA", "31 March 2025", 200_000),
            ("pnl", "depreciation", "Depreciation", "31 March 2025", -10_000),
            ("bs", "cash_and_bank", "Cash", "Year ended 31 March 2025", 100_000),
            ("bs", "short_term_debt", "Short-term debt", "Year ended 31 March 2025", 0),
            ("bs", "long_term_debt", "Long-term debt", "Year ended 31 March 2025", 50_000),
        ],
    )
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")

    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert review.status_code == 200, review.text
    readiness = review.json()["readiness"]
    expected_period = {"period": "FY2025", "label": "31 March 2025"}
    assert readiness["valuation_advisory"]["ready"] is False
    assert readiness["valuation_advisory"]["annual_pnl_confirmation_periods"] == [expected_period]
    assert readiness["bank_credit_paper"]["ready"] is False

    async def fake_generate_report(*_args, **_kwargs):
        return None

    monkeypatch.setattr(main_module, "_generate_report", fake_generate_report)
    body = {
        "company_id": company_id,
        "source_document_ids": [document_id],
        "report_type": "valuation_advisory",
        "intake_answers": _complete_valuation_intake(),
    }
    missing_confirmation = await client.post("/wizard/report/generate", json=body)
    assert missing_confirmation.status_code == 422
    assert "source labels show dates" in missing_confirmation.json()["detail"]

    stale_confirmation = await client.post(
        "/wizard/report/generate",
        json={
            **body,
            "confirmed_annual_pnl_periods": [
                {"period": "FY2025", "label": "Quarter ended 31 March 2025"}
            ],
        },
    )
    assert stale_confirmation.status_code == 422

    body["confirmed_annual_pnl_periods"] = [
        {"period": "FY2025", "label": "31 March 2025"}
    ]
    confirmed_review = await client.post(
        "/wizard/financial-review",
        json={
            "company_id": company_id,
            "source_document_ids": [document_id],
            "confirmed_annual_pnl_periods": body["confirmed_annual_pnl_periods"],
        },
    )
    assert confirmed_review.status_code == 200, confirmed_review.text
    confirmed_readiness = confirmed_review.json()["readiness"]["valuation_advisory"]
    assert confirmed_readiness["ready"] is True
    assert confirmed_readiness["valuation_base_period"] == "FY2025"

    report = await client.post("/wizard/report/generate", json=body)
    assert report.status_code == 201, report.text
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT answers FROM report_intake WHERE report_id=? ORDER BY id DESC LIMIT 1",
            (report.json()["report_id"],),
        ) as cur:
            stored_answers = json.loads((await cur.fetchone())[0])
    assert stored_answers["_confirmed_annual_pnl_periods"] == body["confirmed_annual_pnl_periods"]

    credit_body = {
        **body,
        "report_type": "bank_credit_paper",
        "intake_answers": {
            "loan_purpose": "Refinance existing debt and fund fleet expansion",
            "amount_requested": 250_000,
            "proposed_term_years": 5,
            "conservative_funding_cost_pct": 8.5,
            "lvr_percent": 60,
            "security_package": "fleet_and_property",
            "security_value": 450_000,
            "repayment_profile": "principal_and_interest",
            "company_website": "https://example.co.nz",
            "company_location": "Auckland",
            "covenant_package_level": "more_control",
            "selected_covenants": [
                "min_dscr",
                "max_senior_leverage",
                "information_reporting",
                "collateral_reporting",
            ],
            "covenant_package_notes": "Use a tighter package until collateral values are confirmed.",
        },
    }
    credit_missing_confirmation = await client.post(
        "/wizard/report/generate",
        json={key: value for key, value in credit_body.items() if key != "confirmed_annual_pnl_periods"},
    )
    assert credit_missing_confirmation.status_code == 422
    assert "source labels show dates" in credit_missing_confirmation.json()["detail"]

    credit_report = await client.post("/wizard/report/generate", json=credit_body)
    assert credit_report.status_code == 201, credit_report.text


@pytest.mark.asyncio
async def test_wizard_financial_review_and_generation_block_mixed_currency_statements(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "mixed-currency-review@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="mixed-currency")
    await _seed_minimal_valuation_financials(company_id, document_id)
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE financial_rows SET currency='USD' WHERE document_id=? AND row_key='ebitda'",
            (document_id,),
        )
        await db.commit()

    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert review.status_code == 200, review.text
    body = review.json()
    assert body["currency_review"]["ready"] is False
    assert body["currency_review"]["currencies"] == ["NZD", "USD"]
    assert body["readiness"]["valuation_advisory"]["ready"] is False
    assert body["readiness"]["bank_credit_paper"]["ready"] is False

    monkeypatch.setattr(main_module, "E2E_MODE", True)
    report = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )
    assert report.status_code == 422, report.text
    assert "does not convert currencies" in report.json()["detail"]


@pytest.mark.asyncio
@pytest.mark.parametrize("statement", ["balance_sheet", "cash_flow"])
async def test_statement_arithmetic_failure_blocks_both_reports(
    client, fresh_all_db, monkeypatch, statement,
):
    email = f"{statement}-arithmetic@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label=statement)
    await _seed_minimal_valuation_financials(company_id, document_id)
    rows = (
        [("bs", "total_assets", "Total assets", "FY2025", 900_000),
         ("bs", "total_liabilities", "Total liabilities", "FY2025", 400_000),
         ("bs", "shareholders_equity", "Equity", "FY2025", 400_000)]
        if statement == "balance_sheet" else
        [("cf", "operating_cashflow", "Operating cash flow", "FY2025", 100_000),
         ("cf", "investing_cashflow", "Investing cash flow", "FY2025", -20_000),
         ("cf", "financing_cashflow", "Financing cash flow", "FY2025", -10_000),
         ("cf", "net_change_in_cash", "Net change in cash", "FY2025", 95_000)]
    )
    await _seed_financial_rows(company_id, document_id, rows)
    review = await client.post("/wizard/financial-review", json={
        "company_id": company_id, "source_document_ids": [document_id],
    })
    assert review.status_code == 200, review.text
    body = review.json()
    assert body["status"] == "needs_review"
    assert body[statement]["issues"]
    assert not body["readiness"]["valuation_advisory"]["ready"]
    assert not body["readiness"]["bank_credit_paper"]["ready"]
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    credit_intake = {
        "loan_purpose": "Refinance existing debt", "amount_requested": 250_000,
        "proposed_term_years": 5, "conservative_funding_cost_pct": 8.5,
        "lvr_percent": 60, "security_package": "general_security",
        "repayment_profile": "principal_and_interest", "company_website": "https://example.co.nz",
    }
    for report_type, intake in (("valuation_advisory", _complete_valuation_intake()),
                                ("bank_credit_paper", credit_intake)):
        response = await client.post("/wizard/report/generate", json={
            "company_id": company_id, "source_document_id": document_id,
            "report_type": report_type, "intake_answers": intake,
        })
        assert response.status_code == 422, response.text
        assert "do not reconcile" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_gross_profit_arithmetic_mismatch_blocks_valuation_and_credit_generation(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "gross-profit-review@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="gross-profit-review")
    await _seed_minimal_valuation_financials(company_id, document_id)
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "cogs", "Cost of sales", "FY2025", -600_000),
            ("pnl", "gross_profit", "Gross profit", "FY2025", 300_000),
        ],
    )

    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert review.status_code == 200, review.text
    review_body = review.json()
    assert review_body["income_statement"]["ready"] is False
    assert "FY2025" in review_body["income_statement"]["issues"][0]
    assert review_body["readiness"]["valuation_advisory"]["ready"] is False
    assert review_body["readiness"]["bank_credit_paper"]["ready"] is False

    monkeypatch.setattr(main_module, "E2E_MODE", True)
    credit_intake = {
        "loan_purpose": "Refinance existing debt",
        "amount_requested": 250_000,
        "proposed_term_years": 5,
        "conservative_funding_cost_pct": 8.5,
        "lvr_percent": 60,
        "security_package": "general_security",
        "repayment_profile": "principal_and_interest",
        "company_website": "https://example.co.nz",
    }
    for report_type, intake in (
        ("valuation_advisory", _complete_valuation_intake()),
        ("bank_credit_paper", credit_intake),
    ):
        response = await client.post(
            "/wizard/report/generate",
            json={
                "company_id": company_id,
                "source_document_id": document_id,
                "report_type": report_type,
                "intake_answers": intake,
            },
        )
        assert response.status_code == 422, response.text
        assert "revenue, cost of sales and gross profit do not reconcile" in response.json()["detail"]
        assert "upload a clearer or corrected statement" in response.json()["detail"]

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_conflicting_profit_before_tax_captions_block_report_generation(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "pbt-caption-review@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="pbt-caption-review")
    await _seed_minimal_valuation_financials(company_id, document_id)
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "pbt", "PBT", "FY2025", 150_000),
            ("pnl", "profit_before_tax", "Profit before tax", "FY2025", 50_000),
        ],
    )

    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert review.status_code == 200, review.text
    review_body = review.json()
    assert review_body["income_statement"]["ready"] is False
    assert review_body["income_statement"]["alias_conflicts"][0]["label"] == "Profit before tax"
    assert review_body["readiness"]["valuation_advisory"]["ready"] is False
    assert review_body["readiness"]["bank_credit_paper"]["ready"] is False

    monkeypatch.setattr(main_module, "E2E_MODE", True)
    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )
    assert response.status_code == 422, response.text
    assert "profit before tax captions conflict" in response.json()["detail"].lower()

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
@pytest.mark.skipif(
    not HAS_TESSERACT or shutil.which("tesseract") is None,
    reason="Tesseract is optional; scanned-document OCR is unavailable in this environment",
)
async def test_degraded_ocr_upload_blocks_both_reports_through_the_owner_review_flow(
    client,
    fresh_all_db,
    monkeypatch,
    tmp_path,
):
    import ingestion as ingestion_module

    # Keep this as a real rule-based upload, while ensuring generation stays
    # deterministic and cannot contact an external provider.
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setattr(ingestion_module, "OPENAI_API_KEY", "")
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(main_module, "PDF_DIR", tmp_path / "pdfs")
    main_module.PDF_DIR.mkdir(parents=True, exist_ok=True)

    email = "degraded-ocr-owner@example.com"
    registered = await client.post(
        "/auth/register",
        data={"email": email, "password": "password123"},
    )
    assert registered.status_code == 201, registered.text

    uploaded = await client.post(
        "/wizard/upload",
        data={"business_name": "Fictional Workshop Limited"},
        files={
            "files": (
                DEGRADED_SCAN_FIXTURE.name,
                DEGRADED_SCAN_FIXTURE.read_bytes(),
                "application/pdf",
            )
        },
    )
    assert uploaded.status_code == 201, uploaded.text
    upload_body = uploaded.json()
    document_id = upload_body["document_id"]
    company_id = upload_body["company_id"]

    status = await client.get(f"/wizard/document/{document_id}/status")
    assert status.status_code == 200, status.text
    assert status.json()["extraction_status"] == "done"
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT has_ocr, page_count FROM documents WHERE id=?", (document_id,)
        ) as cur:
            has_ocr, page_count = await cur.fetchone()
    assert has_ocr == 1
    assert page_count == 3

    source_review = await client.get(f"/wizard/document/{document_id}/line-items")
    assert source_review.status_code == 200, source_review.text
    assert source_review.json()["currency"] == "NZD"
    assert source_review.json()["unit_confirmation_allowed"] is True

    scale_confirmation = await client.post(
        f"/wizard/document/{document_id}/unit-confirmation",
        json={"unit": "whole"},
    )
    assert scale_confirmation.status_code == 200, scale_confirmation.text

    financial_review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert financial_review.status_code == 200, financial_review.text
    reviewed = financial_review.json()
    extracted_rows = {
        row["row_key"]: row
        for row in reviewed["rows"]
        if row["period"] == "FY2026" and row.get("statement") == "pnl"
    }
    assert extracted_rows["revenue"]["value"] == 440
    assert extracted_rows["cogs"]["value"] == -720_000
    assert extracted_rows["gross_profit"]["value"] == 720_000
    assert reviewed["income_statement"]["ready"] is False
    assert reviewed["readiness"]["valuation_advisory"]["ready"] is False
    assert reviewed["readiness"]["bank_credit_paper"]["ready"] is False

    credit_intake = {
        "loan_purpose": "Refinance existing debt",
        "amount_requested": 250_000,
        "proposed_term_years": 5,
        "conservative_funding_cost_pct": 8.5,
        "lvr_percent": 60,
        "security_package": "general_security",
        "repayment_profile": "principal_and_interest",
        "company_website": "https://example.co.nz",
    }
    for report_type, intake in (
        ("valuation_advisory", _complete_valuation_intake()),
        ("bank_credit_paper", credit_intake),
    ):
        response = await client.post(
            "/wizard/report/generate",
            json={
                "company_id": company_id,
                "source_document_id": document_id,
                "report_type": report_type,
                "intake_answers": intake,
            },
        )
        assert response.status_code == 422, response.text
        assert "31 March 2026" in response.json()["detail"]
        assert "upload a clearer or corrected statement" in response.json()["detail"]

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_wizard_review_ignores_legacy_row_nzd_default_until_owner_confirms_currency(
    client,
    fresh_all_db,
):
    email = "unidentified-currency-review@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="currency-unknown")
    await _seed_minimal_valuation_financials(company_id, document_id)
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE documents SET currency_source='unidentified', source_currency=NULL WHERE id=?",
            (document_id,),
        )
        await db.commit()

    blocked = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert blocked.status_code == 200, blocked.text
    assert blocked.json()["currency_review"]["ready"] is False
    assert blocked.json()["currency_review"]["unidentified_sources"] == [
        {"document_id": document_id, "filename": "currency-unknown-financials.pdf"}
    ]

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE documents SET currency_source='user_confirmed', confirmed_currency='NZD' WHERE id=?",
            (document_id,),
        )
        await db.commit()
    confirmed = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["currency_review"]["ready"] is True
    assert confirmed.json()["currency_review"]["user_confirmed_sources"] == [
        {"document_id": document_id, "filename": "currency-unknown-financials.pdf"}
    ]


@pytest.mark.asyncio
async def test_wizard_review_and_report_generation_require_statement_scale_confirmation(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "unidentified-scale-review@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="scale-unknown")
    await _seed_minimal_valuation_financials(company_id, document_id)
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE financial_rows SET unit=NULL WHERE document_id=?",
            (document_id,),
        )
        await db.execute(
            "UPDATE documents SET raw_provider_response=? WHERE id=?",
            (json.dumps({"source_pages": ["Statement of Financial Performance (NZD)"]}), document_id),
        )
        await db.commit()

    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert review.status_code == 200, review.text
    assert review.json()["unit_review"]["ready"] is False
    assert review.json()["unit_review"]["unidentified_sources"] == [
        {"document_id": document_id, "filename": "scale-unknown-financials.pdf"}
    ]
    assert review.json()["rows"] == []

    monkeypatch.setattr(main_module, "E2E_MODE", True)
    report = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_ids": [document_id],
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )
    assert report.status_code == 422, report.text
    assert "confirm whether each statement is reported" in report.json()["detail"].lower()

    confirmation = await client.post(
        f"/wizard/document/{document_id}/unit-confirmation",
        json={"unit": "whole"},
    )
    assert confirmation.status_code == 200, confirmation.text
    confirmed_review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert confirmed_review.status_code == 200, confirmed_review.text
    assert confirmed_review.json()["unit_review"]["ready"] is True
    assert confirmed_review.json()["rows"]


@pytest.mark.asyncio
async def test_same_page_currency_and_scale_conflicts_block_both_report_types(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "same-page-report-conflict@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="same-page-conflict")
    await _seed_minimal_valuation_financials(company_id, document_id)
    source_page = (
        "Statement of Financial Position\nNZD $'000\nAs at 31 March 2025\n"
        "Cash 100\nTotal current assets 150\nTotal assets 200\n"
        "Statement of Cash Flows\nUSD $m\nYear ended 31 March 2025\n"
        "Net cash from operating activities 2"
    )
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            """UPDATE documents
               SET source_currency=NULL, currency_source='source_conflict',
                   source_unit=NULL, unit_source='source_conflict', raw_provider_response=?
               WHERE id=?""",
            (json.dumps({
                "source_pages": [source_page],
                "currency": None,
                "currency_conflict": True,
                "source_unit": None,
                "unit_conflict": True,
            }), document_id),
        )
        await db.execute(
            "UPDATE financial_rows SET currency=NULL, unit=NULL WHERE document_id=?",
            (document_id,),
        )
        await db.commit()

    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert review.status_code == 200, review.text
    review_body = review.json()
    assert review_body["currency_review"]["ready"] is False
    assert review_body["unit_review"]["ready"] is False
    assert review_body["rows"] == []
    assert review_body["readiness"]["valuation_advisory"]["ready"] is False
    assert review_body["readiness"]["bank_credit_paper"]["ready"] is False

    monkeypatch.setattr(main_module, "E2E_MODE", True)
    credit_intake = {
        "loan_purpose": "Refinance existing debt",
        "amount_requested": 250_000,
        "proposed_term_years": 5,
        "conservative_funding_cost_pct": 8.5,
        "lvr_percent": 60,
        "security_package": "general_security",
        "repayment_profile": "principal_and_interest",
        "company_website": "https://example.co.nz",
    }
    for report_type, intake in (
        ("valuation_advisory", _complete_valuation_intake()),
        ("bank_credit_paper", credit_intake),
    ):
        response = await client.post(
            "/wizard/report/generate",
            json={
                "company_id": company_id,
                "source_document_ids": [document_id],
                "report_type": report_type,
                "intake_answers": intake,
            },
        )
        assert response.status_code == 422, response.text
        assert "different reporting currencies" in response.json()["detail"]

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_valuation_readiness_rejects_profit_without_a_complete_ebitda_bridge(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "incomplete-earnings-bridge@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="missing-tax-line")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "FY25", 1_000_000),
            ("pnl", "net_profit", "Net profit", "FY25", 100_000),
            ("pnl", "depreciation", "Depreciation", "FY25", -10_000),
            ("pnl", "interest_expense", "Interest expense", "FY25", -5_000),
            ("bs", "short_term_debt", "Short-term debt", "FY25", 0),
            ("bs", "cash_and_bank", "Cash", "FY25", 0),
        ],
    )

    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert review.status_code == 200, review.text
    readiness = review.json()["readiness"]["valuation_advisory"]
    assert readiness["ready"] is False
    assert "EBITDA basis" in readiness["issues"]

    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-live-looking-test-key")
    report = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )
    assert report.status_code == 422, report.text
    assert "reliable EBITDA basis" in report.json()["detail"]
    assert "profit before depreciation is not automatically EBITDA" in report.json()["detail"]
    assert "interest income" in report.json()["detail"]
    assert "do not infer its direction from a positive generic tax amount" in report.json()["detail"]


@pytest.mark.asyncio
async def test_valuation_blocks_revenue_and_ebitda_from_different_periods(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "period-mismatch-valuation@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="period-mismatch")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "FY2025", 1_200_000),
            ("pnl", "ebitda", "EBITDA", "FY2024", 200_000),
            ("bs", "short_term_debt", "Short-term debt", "FY2025", 0),
            ("bs", "long_term_debt", "Long-term debt", "FY2025", 0),
            ("bs", "cash_and_bank", "Cash", "FY2025", 0),
        ],
    )
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")

    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert review.status_code == 200, review.text
    readiness = review.json()["readiness"]["valuation_advisory"]
    assert readiness["ready"] is False
    assert readiness["valuation_base_period"] is None
    assert "same-period revenue and EBITDA" in readiness["issues"]

    report = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )
    assert report.status_code == 422, report.text
    assert "same financial period" in report.json()["detail"]


@pytest.mark.asyncio
async def test_valuation_requires_supported_capex_when_base_period_has_no_depreciation(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "missing-depreciation-capex@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="missing-depreciation-capex")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "FY2025", 1_000_000),
            ("pnl", "ebitda", "EBITDA", "FY2025", 200_000),
            ("bs", "short_term_debt", "Short-term debt", "FY2025", 0),
            ("bs", "long_term_debt", "Long-term debt", "FY2025", 0),
            ("bs", "cash_and_bank", "Cash", "FY2025", 0),
        ],
    )
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")

    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert review.status_code == 200, review.text
    readiness = review.json()["readiness"]["valuation_advisory"]
    assert readiness["ready"] is True
    assert readiness["requires_maintenance_capex_confirmation"] is True

    interview_review = await client.post(
        "/wizard/intake-review",
        json={
            "company_id": company_id,
            "report_type": "valuation_advisory",
            "source_document_ids": [document_id],
            "intake_answers": _complete_valuation_intake(),
        },
    )
    assert interview_review.status_code == 200, interview_review.text
    assert interview_review.json()["blocking_gaps"]
    assert any(
        "supported annual replacement spending" in question["label"]
        for question in interview_review.json()["questions"]
    )

    report = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )
    assert report.status_code == 422, report.text
    assert "No depreciation or amortisation" in report.json()["detail"]
    assert "maintenance-capex estimate and its supporting reference" in report.json()["detail"]

    from adaptive_intake import questions_for

    async def fake_generate_report(*_args, **_kwargs):
        return None

    monkeypatch.setattr(main_module, "_generate_report", fake_generate_report)
    intake = _complete_valuation_intake()
    interview_answers = {
        question["key"]: {"state": "unknown"}
        for question in questions_for("valuation_advisory", intake, {"version": 1, "answers": {}})
    }
    interview_answers["maintenance_capex"] = {"state": "answered", "value": 0}
    interview_answers["capex_support"] = {
        "state": "answered",
        "value": "Asset register and replacement plan reviewed by the owner.",
    }
    intake["interview"] = {"version": 1, "answers": interview_answers}
    report_with_supported_zero = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )
    assert report_with_supported_zero.status_code == 201, report_with_supported_zero.text


@pytest.mark.asyncio
async def test_wizard_workspace_and_saved_company_documents_are_account_scoped(client, fresh_all_db):
    owner_email = "workspace-owner@example.com"
    owner_company_id = await _register_and_create_company(client, email=owner_email)
    ready_document_id = await _seed_source_document(
        owner_company_id, email=owner_email, status="done", label="workspace-ready"
    )
    failed_document_id = await _seed_source_document(
        owner_company_id, email=owner_email, status="failed", label="workspace-failed"
    )

    other_email = "workspace-other@example.com"
    other_company_id = await _register_and_create_company(client, email=other_email)
    await _seed_source_document(
        other_company_id, email=other_email, status="done", label="other-ready"
    )

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        for email, company_id in ((owner_email, owner_company_id), (other_email, other_company_id)):
            async with db.execute("SELECT id FROM users WHERE email=?", (email,)) as cur:
                user_id = (await cur.fetchone())[0]
            await db.execute(
                """INSERT INTO reports (company_id, user_id, report_type, status)
                   VALUES (?, ?, 'valuation_advisory', 'done')""",
                (company_id, user_id),
            )
        await db.commit()

    await client.post("/auth/login", data={"email": owner_email, "password": "password123"})
    financial_scenario = {
        "version": 1,
        "basis_signature": "verified annual source basis",
        "values": {"revenue": "1000000", "debt": "300000"},
        "result": None,
    }
    saved_application = await client.put("/wizard/draft", json={
        "step": "intake",
        "company_id": owner_company_id,
        "document_ids": [ready_document_id],
        "business_name": "Short Intake Limited",
        "report_type": "valuation_advisory",
        "intake_drafts": {"valuation_advisory": {"valuationAnswers": {"owner_dependency": "shared"}}},
        "financial_scenario": financial_scenario,
    })
    assert saved_application.status_code == 200, saved_application.text
    restored_application = await client.get(f"/wizard/draft?company_id={owner_company_id}")
    assert restored_application.status_code == 200, restored_application.text
    assert restored_application.json()["financial_scenario"] == financial_scenario
    workspace = await client.get("/wizard/workspace")
    assert workspace.status_code == 200, workspace.text
    businesses = workspace.json()["businesses"]
    assert len(businesses) == 1
    assert businesses[0]["company_id"] == owner_company_id
    assert businesses[0]["document_count"] == 2
    assert businesses[0]["ready_document_count"] == 1
    assert businesses[0]["failed_document_count"] == 1
    assert businesses[0]["report_count"] == 1
    assert businesses[0]["latest_report_status"] == "done"
    assert businesses[0]["saved_application_step"] == "intake"
    assert businesses[0]["saved_application_updated_at"]

    documents = await client.get(f"/wizard/company/{owner_company_id}/documents")
    assert documents.status_code == 200, documents.text
    assert documents.json()["business_name"] == "Short Intake Limited"
    assert {row["id"] for row in documents.json()["documents"]} == {
        ready_document_id,
        failed_document_id,
    }

    await client.post("/auth/login", data={"email": other_email, "password": "password123"})
    other_workspace = await client.get("/wizard/workspace")
    assert other_workspace.status_code == 200, other_workspace.text
    assert [row["company_id"] for row in other_workspace.json()["businesses"]] == [other_company_id]
    assert "saved_application_step" not in other_workspace.json()["businesses"][0]
    forbidden = await client.get(f"/wizard/company/{owner_company_id}/documents")
    assert forbidden.status_code == 404
    forbidden_draft = await client.get(f"/wizard/draft?company_id={owner_company_id}")
    assert forbidden_draft.status_code == 404


@pytest.mark.asyncio
async def test_workspace_pages_search_and_activity_are_account_scoped(client, fresh_all_db, monkeypatch):
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")
    owner = "portfolio-owner@example.com"
    first = await _register_and_create_company(client, email=owner)
    await _seed_source_document(first, email=owner)
    other = "portfolio-other@example.com"
    private = await _register_and_create_company(client, email=other)
    await _seed_source_document(private, email=other, status="processing")
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT user_id FROM companies WHERE id=?", (first,)) as cur:
            user_id = (await cur.fetchone())[0]
        ids = []
        for name, exchange in (("Ångström Foods", "Private"), ("Short Intake Limited", "NZX"), ("Zulu Services", "Private")):
            async with db.execute("INSERT INTO companies (name, exchange, user_id) VALUES (?, ?, ?)",
                                  (name, exchange, user_id)) as cur:
                ids.append(cur.lastrowid)
        await db.commit()
    for company_id, status in zip(ids, ("processing", "failed", "done")):
        await _seed_source_document(company_id, email=owner, status=status, label=f"portfolio-{company_id}")
    await client.post("/auth/login", data={"email": owner, "password": "password123"})
    await client.put("/wizard/draft", json={"step": "intake", "company_id": first})

    async def page(**params):
        response = await client.get("/wizard/workspace", params={"page_size": 2, "sort": "name", **params})
        assert response.status_code == 200, response.text
        return response.json()

    first_page = await page()
    second_page = await page(offset=first_page["next_offset"])
    rows = first_page["businesses"] + second_page["businesses"]
    assert first_page["total"] == first_page["matching"] == 4
    assert first_page["has_processing"] is True
    assert second_page["next_offset"] is None
    assert {row["company_id"] for row in rows} == {first, *ids}
    assert private not in {row["company_id"] for row in rows}
    assert all(row["name_count"] == 2 for row in rows if row["business_name"] == "Short Intake Limited")
    assert (await page(search="ÅNGSTRÖM"))["businesses"][0]["company_id"] == ids[0]
    assert (await page(activity="attention"))["businesses"][0]["company_id"] == ids[1]
    assert (await page(activity="processing"))["businesses"][0]["company_id"] == ids[0]
    assert (await page(activity="saved"))["businesses"][0]["company_id"] == first
    assert (await page(search="missing"))["matching"] == 0
    assert (await client.get("/wizard/workspace", params={"page_size": 101})).status_code == 422


@pytest.mark.asyncio
async def test_workspace_tracks_older_processing_reports_after_newer_report_finishes(client, fresh_all_db, monkeypatch):
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")
    owner = "concurrent-reports@example.com"
    company_id = await _register_and_create_company(client, email=owner)
    await _seed_source_document(company_id, email=owner)
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT user_id FROM companies WHERE id=?", (company_id,)) as cur:
            user_id = (await cur.fetchone())[0]
        await db.executemany(
            "INSERT INTO reports (company_id, user_id, report_type, status) VALUES (?, ?, ?, ?)",
            [(company_id, user_id, "bank_credit_paper", "generating"),
             (company_id, user_id, "valuation_advisory", "done")],
        )
        await db.commit()
    await client.post("/auth/login", data={"email": owner, "password": "password123"})
    for params in ({}, {"page_size": 10}, {"page_size": 10, "activity": "processing"}):
        response = await client.get("/wizard/workspace", params=params)
        assert response.status_code == 200, response.text
        business = response.json()["businesses"][0]
        assert business["latest_report_status"] == "done"
        assert business["processing_report_count"] == 1
        if params:
            assert response.json()["has_processing"] is True


@pytest.mark.asyncio
async def test_business_history_is_scoped_and_pages_without_missing_reports(client, fresh_all_db, monkeypatch):
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")
    owner = "history-owner@example.com"
    company_id = await _register_and_create_company(client, email=owner)
    document_id = await _seed_source_document(company_id, email=owner, status="done", label="history-source")
    other = "history-other@example.com"
    other_company_id = await _register_and_create_company(client, email=other)
    await _seed_source_document(other_company_id, email=other, status="done", label="other-source")
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT id FROM users WHERE email=?", (owner,)) as cur:
            owner_id = (await cur.fetchone())[0]
        for _ in range(23):
            cursor = await db.execute("INSERT INTO reports (company_id, user_id, report_type, status) VALUES (?, ?, 'valuation_advisory', 'done')",
                                      (company_id, owner_id))
        await db.execute("INSERT INTO pilot_reviews (report_id) VALUES (?)", (cursor.lastrowid,))
        await db.execute("INSERT INTO purchases (report_id, user_id, provider, amount_cents, status) VALUES (?, ?, 'e2e', 0, 'failed')",
                         (cursor.lastrowid - 1, owner_id))
        await db.commit()
    await client.post("/auth/login", data={"email": owner, "password": "password123"})
    first = await client.get(f"/wizard/company/{company_id}/history")
    assert first.status_code == 200, first.text
    page = first.json()
    assert [row["id"] for row in page["documents"]] == [document_id]
    assert len(page["reports"]) == 20 and page["next_before_report_id"] == page["reports"][-1]["id"]
    second = await client.get(f"/wizard/company/{company_id}/history", params={"before_report_id": page["next_before_report_id"]})
    assert second.status_code == 200
    assert second.json()["documents"] is None and second.json()["next_before_report_id"] is None
    ids = [row["id"] for row in page["reports"] + second.json()["reports"]]
    assert len(ids) == len(set(ids)) == 23 and ids == sorted(ids, reverse=True)
    assert page["reports"][0]["delivery_status"] == "awaiting_review"
    assert page["reports"][1]["purchase_status"] == "failed"
    assert all(row["delivery_status"] == "standard" for row in page["reports"][1:])
    workspace = await client.get("/wizard/workspace")
    assert workspace.status_code == 200
    assert workspace.json()["businesses"][0]["latest_report_delivery_status"] == "awaiting_review"
    assert (await client.get(f"/wizard/company/{company_id}/history?before_report_id=0")).status_code == 400
    assert (await client.get(f"/wizard/company/{other_company_id}/history")).status_code == 404
    await client.post("/auth/login", data={"email": other, "password": "password123"})
    assert (await client.get(f"/wizard/company/{company_id}/history")).status_code == 404
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "true")
    assert (await client.get(f"/wizard/company/{other_company_id}/history")).status_code == 403


@pytest.mark.asyncio
async def test_workspace_recent_activity_includes_newer_statements(client, fresh_all_db, monkeypatch):
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")
    email = "history-sort@example.com"
    first_id = await _register_and_create_company(client, email=email)
    await _seed_source_document(first_id, email=email, label="first-sort")
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        user_id = (await (await db.execute("SELECT id FROM users WHERE email=?", (email,))).fetchone())[0]
        second_id = (await db.execute("INSERT INTO companies (name, exchange, user_id) VALUES ('Second Business', 'Private', ?)", (user_id,))).lastrowid
        await db.execute("INSERT INTO documents (company_id, user_id, filename, filepath, extraction_status, created_at) VALUES (?, ?, 'second.pdf', '/tmp/second-sort.pdf', 'done', '2026-03-01 00:00:00')", (second_id, user_id))
        await db.execute("UPDATE companies SET created_at='2026-01-01 00:00:00' WHERE id IN (?, ?)", (first_id, second_id))
        await db.execute("UPDATE documents SET created_at='2026-04-01 00:00:00' WHERE company_id=?", (first_id,))
        await db.execute("INSERT INTO reports (company_id, user_id, report_type, status, created_at) VALUES (?, ?, 'valuation_advisory', 'done', '2026-02-01 00:00:00')", (first_id, user_id))
        await db.commit()
    await client.post("/auth/login", data={"email": email, "password": "password123"})
    response = await client.get("/wizard/workspace")
    assert response.status_code == 200
    assert [row["company_id"] for row in response.json()["businesses"]] == [first_id, second_id]
    assert response.json()["businesses"][0]["latest_activity_at"] == "2026-04-01 00:00:00"


def _use_isolated_erasure_store(monkeypatch, tmp_path: Path) -> tuple[Path, Path]:
    import db as db_module

    data_dir = tmp_path / "accountiq-erasure-store"
    data_dir.mkdir()
    db_path = data_dir / "accountiq.db"
    monkeypatch.setattr(db_module, "DB_PATH", db_path)
    monkeypatch.setattr(main_module, "DB_PATH", db_path)
    monkeypatch.setattr(main_module, "DATA_DIR", data_dir)
    monkeypatch.setattr(main_module, "PDF_DIR", data_dir / "pdfs")
    monkeypatch.setattr(main_module, "EXPORT_DIR", data_dir / "exports")
    db_module.init_db()
    return data_dir, db_path


@pytest.mark.asyncio
async def test_workspace_erasure_requires_exact_name_and_removes_only_the_owned_business(
    client, fresh_all_db, monkeypatch, tmp_path
):
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")
    data_dir, db_path = _use_isolated_erasure_store(monkeypatch, tmp_path)
    owner_email = "erase-owner@example.com"
    target_company_id = await _register_and_create_company(client, email=owner_email)
    other_email = "erase-other@example.com"
    other_company_id = await _register_and_create_company(client, email=other_email)

    async with aiosqlite.connect(db_path) as db:
        owner_id = (await (await db.execute("SELECT id FROM users WHERE email=?", (owner_email,))).fetchone())[0]
        other_id = (await (await db.execute("SELECT id FROM users WHERE email=?", (other_email,))).fetchone())[0]
        target_dir = data_dir / "pdfs" / str(target_company_id)
        other_dir = data_dir / "pdfs" / str(other_company_id)
        target_dir.mkdir(parents=True)
        other_dir.mkdir(parents=True)
        target_file = target_dir / "annual-accounts.pdf"
        other_file = other_dir / "annual-accounts.pdf"
        target_file.write_bytes(b"fictional target source")
        other_file.write_bytes(b"fictional other source")
        cursor = await db.execute(
            """INSERT INTO documents
               (company_id, filename, filepath, user_id, extraction_status)
               VALUES (?, ?, ?, ?, 'done')""",
            (target_company_id, target_file.name, str(target_file), owner_id),
        )
        target_document_id = cursor.lastrowid
        await db.execute(
            """INSERT INTO documents
               (company_id, filename, filepath, user_id, extraction_status)
               VALUES (?, ?, ?, ?, 'done')""",
            (other_company_id, other_file.name, str(other_file), other_id),
        )
        target_report_id = (await db.execute(
            """INSERT INTO reports (company_id, user_id, report_type, status)
               VALUES (?, ?, 'valuation_advisory', 'done')""",
            (target_company_id, owner_id),
        )).lastrowid
        other_report_id = (await db.execute(
            """INSERT INTO reports (company_id, user_id, report_type, status)
               VALUES (?, ?, 'valuation_advisory', 'done')""",
            (other_company_id, other_id),
        )).lastrowid
        await db.execute(
            """INSERT INTO report_intake (report_id, source_document_id, source_document_ids, answers)
               VALUES (?, ?, ?, '{}')""",
            (target_report_id, target_document_id, json.dumps([target_document_id])),
        )
        await db.execute(
            """INSERT INTO financial_rows
               (document_id, company_id, statement, row_key, row_label, period, value, source_text)
               VALUES (?, ?, 'pnl', 'revenue', 'Revenue', 'FY2025', 100000, 'Revenue')""",
            (target_document_id, target_company_id),
        )
        exports = data_dir / "exports"
        exports.mkdir()
        target_export = exports / f"report-{target_report_id}.pdf"
        other_export = exports / f"report-{other_report_id}.pdf"
        target_export.write_bytes(b"fictional report")
        other_export.write_bytes(b"other fictional report")
        await db.commit()

    await client.post("/auth/login", data={"email": owner_email, "password": "password123"})
    wrong_name = await client.request(
        "DELETE",
        f"/wizard/company/{target_company_id}",
        json={"confirm_business_name": "Not the business"},
    )
    assert wrong_name.status_code == 409
    assert target_file.exists()

    await client.post("/auth/login", data={"email": other_email, "password": "password123"})
    not_owned = await client.request(
        "DELETE",
        f"/wizard/company/{target_company_id}",
        json={"confirm_business_name": "Short Intake Limited"},
    )
    assert not_owned.status_code == 404
    assert target_file.exists()

    await client.post("/auth/login", data={"email": owner_email, "password": "password123"})
    deleted = await client.request(
        "DELETE",
        f"/wizard/company/{target_company_id}",
        json={"confirm_business_name": "Short Intake Limited"},
    )
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["deleted"] is True
    assert deleted.json()["source_documents_removed"] == 1
    assert deleted.json()["reports_removed"] == 1
    assert deleted.json()["backup_copies_removed"] is False
    assert deleted.json()["downloaded_or_delivered_copies_removed"] is False
    assert not target_file.exists()
    assert not target_dir.exists()
    assert not target_export.exists()
    assert other_file.exists()
    assert other_export.exists()
    assert (data_dir / "erasure-log.jsonl").is_file()

    async with aiosqlite.connect(db_path) as db:
        assert await (await db.execute("SELECT 1 FROM companies WHERE id=?", (target_company_id,))).fetchone() is None
        assert await (await db.execute("SELECT 1 FROM companies WHERE id=?", (other_company_id,))).fetchone() is not None
        assert await (await db.execute("SELECT 1 FROM documents WHERE company_id=?", (target_company_id,))).fetchone() is None
        assert await (await db.execute("SELECT 1 FROM reports WHERE id=?", (target_report_id,))).fetchone() is None
        assert await (await db.execute("SELECT 1 FROM reports WHERE id=?", (other_report_id,))).fetchone() is not None
        assert (await (await db.execute("PRAGMA integrity_check")).fetchone())[0] == "ok"


@pytest.mark.asyncio
async def test_workspace_erasure_blocks_processing_and_paid_or_released_records(
    client, fresh_all_db, monkeypatch, tmp_path
):
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")
    data_dir, db_path = _use_isolated_erasure_store(monkeypatch, tmp_path)
    email = "erase-retention@example.com"
    company_id = await _register_and_create_company(client, email=email)
    async with aiosqlite.connect(db_path) as db:
        user_id = (await (await db.execute("SELECT id FROM users WHERE email=?", (email,))).fetchone())[0]
        company_dir = data_dir / "pdfs" / str(company_id)
        company_dir.mkdir(parents=True)
        source = company_dir / "processing.pdf"
        source.write_bytes(b"fictional pending source")
        await db.execute(
            """INSERT INTO documents
               (company_id, filename, filepath, user_id, extraction_status)
               VALUES (?, ?, ?, ?, 'processing')""",
            (company_id, source.name, str(source), user_id),
        )
        report_id = (await db.execute(
            """INSERT INTO reports (company_id, user_id, report_type, status)
               VALUES (?, ?, 'valuation_advisory', 'done')""",
            (company_id, user_id),
        )).lastrowid
        await db.execute(
            """INSERT INTO purchases (report_id, user_id, provider, amount_cents, status)
               VALUES (?, ?, 'e2e', 199500, 'paid')""",
            (report_id, user_id),
        )
        await db.commit()

    await client.post("/auth/login", data={"email": email, "password": "password123"})
    blocked = await client.request(
        "DELETE",
        f"/wizard/company/{company_id}",
        json={"confirm_business_name": "Short Intake Limited"},
    )
    assert blocked.status_code == 409
    assert "finish processing" in blocked.json()["detail"]
    assert source.exists()

    async with aiosqlite.connect(db_path) as db:
        await db.execute("UPDATE documents SET extraction_status='done' WHERE company_id=?", (company_id,))
        await db.commit()
    blocked_paid = await client.request(
        "DELETE",
        f"/wizard/company/{company_id}",
        json={"confirm_business_name": "Short Intake Limited"},
    )
    assert blocked_paid.status_code == 409
    assert "paid or released" in blocked_paid.json()["detail"]
    assert source.exists()
    async with aiosqlite.connect(db_path) as db:
        assert await (await db.execute("SELECT 1 FROM companies WHERE id=?", (company_id,))).fetchone() is not None
        await db.execute("DELETE FROM purchases WHERE report_id=?", (report_id,))
        await db.execute(
            "INSERT INTO pilot_reviews (report_id, state, payment_status) VALUES (?, 'released', 'waived')",
            (report_id,),
        )
        await db.commit()
    blocked_released = await client.request(
        "DELETE",
        f"/wizard/company/{company_id}",
        json={"confirm_business_name": "Short Intake Limited"},
    )
    assert blocked_released.status_code == 409
    assert "paid or released" in blocked_released.json()["detail"]
    assert source.exists()


@pytest.mark.asyncio
async def test_workspace_erasure_stays_operator_only_in_private_pilot(client, fresh_all_db, monkeypatch):
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")
    company_id = await _register_and_create_company(client, email="erase-private-pilot@example.com")
    await client.post(
        "/auth/login",
        data={"email": "erase-private-pilot@example.com", "password": "password123"},
    )
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "true")

    response = await client.request(
        "DELETE",
        f"/wizard/company/{company_id}",
        json={"confirm_business_name": "Short Intake Limited"},
    )

    assert response.status_code == 403
    assert "operator" in response.json()["detail"]


@pytest.mark.asyncio
async def test_wizard_financial_review_exposes_generation_mode_for_intake_guidance(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client, email="financial-review-mode@example.com")
    document_id = await _seed_source_document(
        company_id,
        email="financial-review-mode@example.com",
        label="source",
    )
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_REPORT_GENERATION_MODE", "evidence")

    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )

    assert review.status_code == 200, review.text
    assert review.json()["generation_mode"] == "evidence"


@pytest.mark.asyncio
async def test_report_generation_requires_resolution_of_conflicting_duplicate_years(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "financial-conflict-gate@example.com"
    company_id = await _register_and_create_company(client, email=email)
    first_document_id = await _seed_source_document(company_id, email=email, label="first")
    second_document_id = await _seed_source_document(company_id, email=email, label="second")
    await _seed_financial_rows(
        company_id,
        first_document_id,
        [("pnl", "revenue", "Revenue", "2025", 1_000_000), ("pnl", "ebitda", "EBITDA", "2025", 100_000)],
    )
    await _seed_financial_rows(
        company_id,
        second_document_id,
        [("pnl", "revenue", "Revenue", "FY2025", 900_000), ("pnl", "ebitda", "EBITDA", "FY2025", 100_000)],
    )
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.setattr(main_module, "E2E_MODE", False)

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_ids": [first_document_id, second_document_id],
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )

    assert response.status_code == 409
    assert "different values for the same financial year" in response.json()["detail"]


def _complete_valuation_intake() -> dict:
    return {
        "valuation_purpose": "understand_value",
        "owner_dependency": "shared",
        "customer_concentration": "10_to_25",
        "revenue_quality": "mixed",
        "revenue_outlook": "not_sure",
        "normalisations": [],
        "valuation_date": "2026-11-28",
        "valuation_working_capital": {
            "ratio_pct": 12.5,
            "source": "Reviewed fictional operating balance budget.",
            "as_of": "2026-11-01",
            "confirmed": True,
        },
    }


async def _seed_failed_valuation_report(
    company_id: int,
    document_id: int,
    *,
    error_message: str = "temporary generation failure",
    intake_answers: dict | None = None,
) -> int:
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT user_id FROM companies WHERE id=?", (company_id,)) as cur:
            user_id = (await cur.fetchone())[0]
        async with db.execute(
            """
            INSERT INTO reports (company_id, user_id, report_type, status, error_message)
            VALUES (?, ?, 'valuation_advisory', 'failed', ?)
            """,
            (company_id, user_id, error_message),
        ) as cur:
            report_id = cur.lastrowid
        await db.execute(
            """
            INSERT INTO report_intake (report_id, source_document_id, answers)
            VALUES (?, ?, ?)
            """,
            (report_id, document_id, json.dumps(intake_answers or _complete_valuation_intake())),
        )
        await db.commit()
    return report_id


@pytest.mark.asyncio
async def test_report_retry_revalidates_and_preserves_private_identity_disclosure(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "identity-retry-owner@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="identity-retry")
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE companies SET name=? WHERE id=?",
            ("Harbour Panel Repairs Limited", company_id),
        )
        await db.execute(
            "UPDATE documents SET raw_provider_response=? WHERE id=?",
            (json.dumps({"source_pages": ["""Fictional Workshop Limited
Statement of Profit and Loss"""]}), document_id),
        )
        await db.commit()

    confirmation = await client.post(
        f"/wizard/document/{document_id}/identity-confirmation",
        json={
            "company_id": company_id,
            "source_entity_name": "Fictional Workshop Limited",
            "relationship": "same_business_other_name",
        },
    )
    assert confirmation.status_code == 200, confirmation.text

    stored_warning = (
        "Source identity limitation: prior confirmation must be rechecked against the original source."
    )
    report_id = await _seed_failed_valuation_report(
        company_id,
        document_id,
        intake_answers={
            **_complete_valuation_intake(),
            "_document_identity_warnings": [stored_warning],
        },
    )
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    captured = {}

    async def identity_only_readiness(db, **kwargs):
        document_ids = kwargs["source_document_ids"]
        await main_module._require_document_identity_confirmed(
            db,
            company_id=kwargs["company_id"],
            user_id=kwargs["user_id"],
            document_ids=document_ids,
        )
        return document_ids

    async def capture_generation(*args):
        captured["args"] = args

    monkeypatch.setattr(main_module, "_ensure_report_generation_ready", identity_only_readiness)
    monkeypatch.setattr(main_module, "_generate_report", capture_generation)

    response = await client.post(f"/wizard/report/{report_id}/retry")

    assert response.status_code == 200, response.text
    queued_answers = captured["args"][4]
    warnings = queued_answers["_document_identity_warnings"]
    assert len(warnings) == 1
    assert "Fictional Workshop Limited" in warnings[0]
    assert "not independently verified" in warnings[0]
    assert stored_warning not in warnings
    assert "_document_identity_warnings" not in main_module._public_report_intake_answers(queued_answers)
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT status, answers FROM reports r JOIN report_intake i ON i.report_id=r.id WHERE r.id=?",
            (report_id,),
        ) as cur:
            status, answers_json = await cur.fetchone()
    assert status == "queued"
    assert json.loads(answers_json)["_document_identity_warnings"] == warnings


@pytest.mark.asyncio
async def test_valuation_generate_rejects_missing_short_intake_answer(client, fresh_all_db):
    company_id = await _register_and_create_company(client)
    intake = _complete_valuation_intake()
    del intake["customer_concentration"]

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "five required valuation answers" in response.json()["detail"]
    assert "Largest customer" in response.json()["detail"]


@pytest.mark.asyncio
async def test_valuation_generate_rejects_invalid_option(client, fresh_all_db):
    company_id = await _register_and_create_company(client)
    intake = _complete_valuation_intake()
    intake["owner_dependency"] = "made_up_value"

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "Owner or key-person dependency" in response.json()["detail"]


@pytest.mark.parametrize(
    ("field", "value", "expected_detail"),
    [
        (
            "debt_override",
            "not a number",
            "Interest-bearing debt at valuation date must be a number",
        ),
        (
            "cash_override",
            "not a number",
            "Cash at valuation date must be a number",
        ),
        (
            "surplus_assets",
            -1,
            "Surplus or non-operating assets must be zero or greater",
        ),
        (
            "custom_growth_rate",
            125,
            "supported revenue-growth view must be between -50 and 100",
        ),
    ],
)
@pytest.mark.asyncio
async def test_valuation_generate_uses_friendly_optional_override_errors(
    client,
    fresh_all_db,
    monkeypatch,
    field,
    value,
    expected_detail,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake[field] = value

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert expected_detail in response.json()["detail"]


@pytest.mark.asyncio
async def test_valuation_generate_rejects_owner_supplied_technical_dcf_assumptions(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake.update(
        {
            "forecast_horizon": "7",
            "forecast_years_selected": "5",
            "terminal_growth_rate": "4.5",
            "terminal_growth_pct": "4.0",
            "terminal_growth_assumption": "3.5",
            "wacc": "12.0",
            "selected_wacc_case": "mid",
            "discount_rate_pct": "12.5",
            "valuation_discount_rate": "13.0",
            "cost_of_equity_pct": "14.0",
            "risk_free_rate": "4.2",
            "riskfree_rate_assumption": "4.0",
            "industry_beta": "1.2",
            "total_beta_assumption": "1.1",
            "equity_risk_premium": "6.0",
            "equity_risk_premium_pct": "6.2",
            "illiquidity_discount": "10.0",
            "revenue_growth_rate": "7.5",
        }
    )

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "derives technical valuation assumptions" in response.json()["detail"]
    assert "forecast horizon" in response.json()["detail"]
    assert "forecast period" in response.json()["detail"]
    assert "terminal growth rate" in response.json()["detail"]
    assert "WACC" in response.json()["detail"]
    assert "discount rate" in response.json()["detail"]
    assert "cost of equity" in response.json()["detail"]
    assert "risk-free rate" in response.json()["detail"]
    assert "industry beta" in response.json()["detail"]
    assert "equity risk premium" in response.json()["detail"]
    assert "illiquidity discount" in response.json()["detail"]
    assert "revenue growth rate" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_valuation_generate_rejects_legacy_scoring_questionnaire_fields(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake.update(
        {
            "rq_revenue_quality": "3",
            "rq_owner_dependency": "4",
        }
    )

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "five private valuation answers" in response.json()["detail"]
    assert "older detailed scoring fields are not used in this short valuation intake" in response.json()["detail"]
    assert "owner flow" not in response.json()["detail"]
    assert "rq_owner_dependency" in response.json()["detail"]
    assert "rq_revenue_quality" in response.json()["detail"]


@pytest.mark.asyncio
async def test_valuation_generate_rejects_unsupported_long_questionnaire_fields(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake.update(
        {
            "legacy_free_text": "Please provide a longer risk questionnaire.",
            "market_risk_score": 4,
        }
    )

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "short valuation intake" in response.json()["detail"]
    assert "legacy_free_text" in response.json()["detail"]
    assert "market_risk_score" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_wizard_generate_rejects_report_types_not_enabled_for_self_serve(client, fresh_all_db):
    company_id = await _register_and_create_company(client)

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "report_type": "financial_forecast",
            "intake_answers": {
                "forecast_horizon": "3 years",
                "revenue_growth_rate": 0.05,
            },
        },
    )

    assert response.status_code == 422
    assert "Only Valuation Advisory and Bank Credit Paper" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            report_count = (await cur.fetchone())[0]
    assert report_count == 0


@pytest.mark.asyncio
async def test_bank_credit_generate_accepts_focused_credit_intake(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "bank_credit_paper",
            "intake_answers": {
                "loan_purpose": "Refinance existing debt and fund fleet expansion",
                "amount_requested": 250_000,
                "proposed_term_years": 5,
                "conservative_funding_cost_pct": 8.5,
                "lvr_percent": 60,
                "security_package": "fleet_and_property",
                "security_value": 450_000,
                "repayment_profile": "principal_and_interest",
                "company_website": "https://example.co.nz",
                "company_location": "Auckland",
                "covenant_package_level": "more_control",
                "selected_covenants": [
                    "min_dscr",
                    "max_senior_leverage",
                    "information_reporting",
                    "collateral_reporting",
                ],
                "covenant_package_notes": "Use a tighter package until collateral values are confirmed.",
            },
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["status"] == "queued"
    assert payload["demo_mode"] is True


@pytest.mark.asyncio
async def test_bank_credit_generate_blocks_missing_core_financials_with_actionable_message(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_REPORT_GENERATION_MODE", "evidence")

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "bank_credit_paper",
            "intake_answers": {
                "loan_purpose": "Refinance existing debt",
                "amount_requested": 250_000,
                "proposed_term_years": 5,
                "conservative_funding_cost_pct": 8.5,
                "lvr_percent": 60,
                "security_package": "general_security",
                "repayment_profile": "principal_and_interest",
                "company_website": "https://example.co.nz",
            },
        },
    )

    assert response.status_code == 422
    assert "revenue" in response.json()["detail"]
    assert "balance sheet" in response.json()["detail"]


@pytest.mark.asyncio
async def test_bank_credit_generate_rejects_unknown_covenant_choice(
    client,
    fresh_all_db,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "bank_credit_paper",
            "intake_answers": {
                "loan_purpose": "Refinance existing debt and fund fleet expansion",
                "amount_requested": 250_000,
                "proposed_term_years": 5,
                "conservative_funding_cost_pct": 8.5,
                "lvr_percent": 60,
                "security_package": "fleet_and_property",
                "repayment_profile": "principal_and_interest",
                "covenant_package_level": "balanced",
                "selected_covenants": ["min_dscr", "invented_covenant"],
            },
        },
    )

    assert response.status_code == 422
    assert "Unknown covenant selection" in response.json()["detail"]


@pytest.mark.asyncio
async def test_valuation_generate_accepts_exact_five_answers_and_not_sure(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    await _seed_minimal_valuation_financials(company_id, document_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )

    assert response.status_code == 201, response.text
    assert response.json()["status"] == "queued"


@pytest.mark.asyncio
async def test_valuation_generate_accepts_collapsed_expert_growth_override(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    await _seed_minimal_valuation_financials(company_id, document_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake["custom_growth_rate"] = "6.5"

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 201, response.text
    assert response.json()["status"] == "queued"


@pytest.mark.asyncio
async def test_valuation_generate_normalises_optional_public_source_hints(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    await _seed_minimal_valuation_financials(company_id, document_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake.update(
        {
            "company_website": "source-hints.example",
            "company_location": "  Auckland,   New Zealand  ",
            "private_context": "  A key contract\n\nrenews next year.  ",
            "public_source_urls": (
                "companies-register.companiesoffice.govt.nz/source-hints\n"
                "https://www.linkedin.com/company/source-hints\n"
                "https://www.linkedin.com/company/source-hints"
            ),
        }
    )

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 201, response.text
    report_id = response.json()["report_id"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT answers, source_document_id FROM report_intake WHERE report_id=?",
            (report_id,),
        ) as cur:
            intake_row = await cur.fetchone()
            stored = json.loads(intake_row[0])
            stored_source_document_id = intake_row[1]
    assert stored["company_website"] == "https://source-hints.example"
    assert stored["company_location"] == "Auckland, New Zealand"
    assert stored["private_context"] == "A key contract renews next year."
    assert stored["public_source_urls"] == [
        "https://companies-register.companiesoffice.govt.nz/source-hints",
        "https://www.linkedin.com/company/source-hints",
    ]
    assert stored_source_document_id == document_id


@pytest.mark.asyncio
async def test_valuation_generate_normalises_earnings_review_adjustments(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    await _seed_minimal_valuation_financials(company_id, document_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake["normalisations"] = [
        {
            "label": "  Owner salary\nabove market  ",
            "amount": "35000",
            "rationale": "  Above market\nsalary adjustment.  ",
            "ignored": "not stored",
        }
    ]

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 201, response.text
    report_id = response.json()["report_id"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT answers FROM report_intake WHERE report_id=?",
            (report_id,),
        ) as cur:
            stored = json.loads((await cur.fetchone())[0])
    assert stored["normalisations"] == [
        {
            "label": "Owner salary above market",
            "amount": 35000.0,
            "rationale": "Above market salary adjustment.",
        }
    ]


@pytest.mark.asyncio
async def test_valuation_generate_ignores_blank_earnings_review_adjustment_rows(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    await _seed_minimal_valuation_financials(company_id, document_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake["normalisations"] = [
        {"label": "  ", "amount": "", "rationale": "\n\n"},
        {
            "label": "One-off legal costs",
            "amount": "12000",
            "rationale": "Non-recurring legal cost.",
        },
        {"label": "", "amount": None, "rationale": ""},
    ]

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 201, response.text
    report_id = response.json()["report_id"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT answers FROM report_intake WHERE report_id=?",
            (report_id,),
        ) as cur:
            stored = json.loads((await cur.fetchone())[0])
    assert stored["normalisations"] == [
        {
            "label": "One-off legal costs",
            "amount": 12000.0,
            "rationale": "Non-recurring legal cost.",
        }
    ]


@pytest.mark.asyncio
async def test_valuation_generate_rejects_incomplete_earnings_review_adjustments(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)

    intake = _complete_valuation_intake()
    intake["normalisations"] = [
        {
            "label": "Owner salary above market",
            "amount": "35000",
            "rationale": "",
        }
    ]
    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "Adjustment 1 rationale is required" in response.json()["detail"]

    intake = _complete_valuation_intake()
    intake["normalisations"] = [
        {
            "label": "Owner salary above market",
            "amount": "0",
            "rationale": "Owner salary normalisation.",
        }
    ]
    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "Adjustment 1 needs a non-zero amount" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.parametrize(
    ("normalisations", "expected_detail"),
    [
        ("not a list", "Earnings adjustments must be sent as a list"),
        ([{"label": "x", "amount": 1, "rationale": "x"}] * 51, "earnings review can include up to 50 adjustments"),
        (["not an object"], "Adjustment 1 must include a label, amount and rationale"),
    ],
)
@pytest.mark.asyncio
async def test_valuation_generate_uses_friendly_earnings_review_payload_errors(
    client,
    fresh_all_db,
    monkeypatch,
    normalisations,
    expected_detail,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake["normalisations"] = normalisations

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert expected_detail in response.json()["detail"]


def test_replacement_manager_cost_becomes_visible_earnings_deduction():
    normalisations = main_module._valuation_earnings_review_normalisations(
        {
            "normalisations": [
                {
                    "label": "Owner salary above market",
                    "amount": 35_000,
                    "rationale": "Above market salary adjustment.",
                }
            ],
            "replacement_manager_cost": 75_000,
        },
        [
            {
                "label": "Legacy adjustment",
                "amount": 999_999,
                "rationale": "Should not be used when wizard review is present.",
            }
        ],
    )

    assert normalisations == [
        {
            "label": "Owner salary above market",
            "amount": 35_000,
            "rationale": "Above market salary adjustment.",
        },
        {
            "label": "Replacement manager cost",
            "amount": -75_000,
            "rationale": (
                "Management-supplied replacement manager cost deducted to reflect "
                "maintainable earnings after replacing owner involvement."
            ),
        },
    ]
    assert sum(row["amount"] for row in normalisations) == -40_000


def test_replacement_manager_adds_back_only_expensed_owner_pay():
    answers = _complete_valuation_intake()
    answers.update(replacement_manager_cost=83_450.50, owner_remuneration_replaced=61_200.25)
    main_module._validate_valuation_intake_answers(answers)
    rows = main_module._valuation_earnings_review_normalisations(answers, [])
    assert [(row["label"], row["amount"]) for row in rows] == [
        ("Owner remuneration replaced", 61_200.25),
        ("Replacement manager cost", -83_450.50),
    ]
    assert sum(row["amount"] for row in rows) == -22_250.25
    from valuation import build_normalisation_schedule_table
    table = build_normalisation_schedule_table(rows, normalised_ebitda=100_000 - 22_250.25)
    assert table["rows"][0][1] == "$61,200.25"
    assert table["rows"][1][1] == "($83,450.50)"


@pytest.mark.parametrize("pay,cost", [(-1, 100), (float("nan"), 100), (100, None)])
def test_replacement_manager_requires_valid_paired_inputs(pay, cost):
    answers = _complete_valuation_intake()
    answers.update(replacement_manager_cost=cost, owner_remuneration_replaced=pay)
    with pytest.raises(HTTPException) as error:
        main_module._validate_valuation_intake_answers(answers)
    assert error.value.status_code == 422


@pytest.mark.asyncio
async def test_valuation_generate_rejects_invalid_public_source_hint(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake["public_source_urls"] = "not a valid url"

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "public source URL" in response.json()["detail"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("field", "value", "expected_label"),
    [
        ("company_website", "localhost:3000", "company website"),
        ("public_source_urls", "http://127.0.0.1/internal-source", "public source URL 1"),
        ("public_source_urls", "http://192.168.1.10/internal-source", "public source URL 1"),
    ],
)
async def test_valuation_generate_rejects_non_public_source_hints(
    client,
    fresh_all_db,
    monkeypatch,
    field,
    value,
    expected_label,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake[field] = value

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert expected_label in response.json()["detail"]
    assert "public http or https URL" in response.json()["detail"]


@pytest.mark.asyncio
async def test_valuation_generate_rejects_too_many_public_source_hints(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake["public_source_urls"] = [
        f"https://source-{index}.example.nz"
        for index in range(11)
    ]

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "public source URLs cannot contain more than 10 links" in response.json()["detail"]


@pytest.mark.asyncio
async def test_valuation_generate_rejects_too_long_normalisation_text(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake["normalisations"] = [
        {
            "label": "A" * 121,
            "amount": 10_000,
            "rationale": "One-off cost.",
        }
    ]

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "Adjustment 1 label is too long" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_valuation_generate_rejects_invalid_normalisation_text_characters(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake["normalisations"] = [
        {
            "label": "One-off cost",
            "amount": 10_000,
            "rationale": "Contains a null byte\x00",
        }
    ]

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "Adjustment 1 rationale contains invalid characters" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_valuation_generate_rejects_too_long_company_location(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake["company_location"] = "Auckland " * 30

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "company location is too long" in response.json()["detail"]


@pytest.mark.asyncio
async def test_valuation_generate_rejects_too_long_private_context(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake["private_context"] = "A" * 1201

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "private context is too long" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_valuation_generate_rejects_invalid_private_context_characters(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    intake = _complete_valuation_intake()
    intake["private_context"] = "Pipeline looks good.\x00"

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "private context contains invalid characters" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_report_generation_fails_before_queue_when_ai_connection_missing(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("ACCOUNTIQ_REPORT_GENERATION_MODE", "provider")

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )

    assert response.status_code == 503
    assert "temporarily unavailable" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_report_generation_treats_placeholder_ai_key_as_missing(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-YOUR_KEY_HERE")
    monkeypatch.setenv("ACCOUNTIQ_REPORT_GENERATION_MODE", "provider")

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )

    assert response.status_code == 503
    assert "temporarily unavailable" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_live_valuation_rejects_done_upload_without_core_financial_rows(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-live-looking-test-key")

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )

    assert response.status_code == 422
    assert "key valuation figures" in response.json()["detail"]
    assert "revenue and EBITDA or profit" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_live_valuation_readiness_uses_selected_upload_not_stale_company_rows(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    stale_document_id = await _seed_source_document(company_id, label="stale")
    selected_document_id = await _seed_source_document(company_id, label="selected")
    await _seed_financial_rows(
        company_id,
        stale_document_id,
        [
            ("pnl", "revenue", "Revenue", "2025", 1_000_000),
            ("pnl", "net_profit", "Net profit", "2025", 120_000),
        ],
    )
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-live-looking-test-key")

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": selected_document_id,
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )

    assert response.status_code == 422
    assert "key valuation figures" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_valuation_requires_both_bridge_confirmations_for_negative_cash(client, fresh_all_db, monkeypatch):
    email = "negative-cash@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email)
    await _seed_financial_rows(company_id, document_id, [
        ("pnl", "revenue", "Revenue", "2025", 1_100_000),
        ("pnl", "ebitda", "EBITDA", "2025", 210_000),
        ("pnl", "depreciation", "Depreciation", "2025", -20_000),
        ("bs", "cash_and_bank", "Cash and bank", "2025", -25_000),
        ("bs", "short_term_debt", "Current borrowings", "2025", 30_000),
        ("bs", "long_term_debt", "Non-current borrowings", "2025", 70_000),
    ])
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    captured = {}

    async def fake_generate_report(*args, **kwargs):
        captured["args"] = args

    monkeypatch.setattr(main_module, "_generate_report", fake_generate_report)
    body = {"company_id": company_id, "source_document_ids": [document_id],
            "report_type": "valuation_advisory", "intake_answers": _complete_valuation_intake()}
    response = await client.post("/wizard/report/generate", json=body)
    assert response.status_code == 422, response.text
    assert "debt" in response.json()["detail"] and "cash" in response.json()["detail"]
    body["intake_answers"].update(cash_override=0)
    assert (await client.post("/wizard/report/generate", json=body)).status_code == 422
    body["intake_answers"].update(debt_override=125_000)
    confirmed = await client.post("/wizard/report/generate", json=body)
    assert confirmed.status_code == 201, confirmed.text
    assert captured["args"][4]["cash_override"] == 0
    assert captured["args"][4]["debt_override"] == 125_000


@pytest.mark.asyncio
async def test_valuation_requires_explicit_debt_and_cash_confirmation_when_latest_lines_are_missing(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client, email="debt-confirmation@example.com")
    document_id = await _seed_source_document(company_id, email="debt-confirmation@example.com")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "2025", 1_100_000),
            ("pnl", "ebitda", "EBITDA", "2025", 210_000),
            ("pnl", "depreciation", "Depreciation", "2025", -20_000),
            ("bs", "unclassified_line", "Other balance-sheet item", "2025", 80_000),
        ],
    )
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    captured: dict[str, object] = {}

    async def fake_generate_report(*args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs

    monkeypatch.setattr(main_module, "_generate_report", fake_generate_report)
    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )

    assert review.status_code == 200, review.text
    readiness = review.json()["readiness"]["valuation_advisory"]
    assert readiness["requires_debt_confirmation"] is True
    assert readiness["requires_cash_confirmation"] is True
    assert any("Confirm interest-bearing debt" in item["label"] for item in readiness["follow_up_items"])
    assert any("Confirm cash" in item["label"] for item in readiness["follow_up_items"])

    body = {
        "company_id": company_id,
        "source_document_ids": [document_id],
        "report_type": "valuation_advisory",
        "intake_answers": _complete_valuation_intake(),
    }
    missing_confirmation = await client.post("/wizard/report/generate", json=body)
    assert missing_confirmation.status_code == 422
    assert "enter 0" in missing_confirmation.json()["detail"]
    assert "cash" in missing_confirmation.json()["detail"]

    body["intake_answers"] = {**_complete_valuation_intake(), "debt_override": 0}
    missing_cash_confirmation = await client.post("/wizard/report/generate", json=body)
    assert missing_cash_confirmation.status_code == 422
    assert "cash" in missing_cash_confirmation.json()["detail"]

    body["intake_answers"]["cash_override"] = 0
    confirmed_zero = await client.post("/wizard/report/generate", json=body)
    assert confirmed_zero.status_code == 201, confirmed_zero.text
    assert captured["args"][4]["debt_override"] == 0
    assert captured["args"][4]["cash_override"] == 0


@pytest.mark.asyncio
async def test_valuation_requires_debt_confirmation_when_latest_balance_sheet_line_is_undated(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "undated-debt-confirmation@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="undated-debt-confirmation")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "FY2025", 1_100_000),
            ("pnl", "ebitda", "EBITDA", "FY2025", 210_000),
            ("pnl", "depreciation", "Depreciation", "FY2025", -20_000),
            ("bs", "cash_and_bank", "Cash", "FY2025", 50_000),
            ("bs", "total_debt", "Total debt", "FY2025", 100_000),
        ],
    )
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE financial_rows SET source_period=? WHERE document_id=? AND row_key='cash_and_bank'",
            ("As at 31 March 2025", document_id),
        )
        await db.execute(
            "UPDATE financial_rows SET source_period=? WHERE document_id=? AND row_key='total_debt'",
            ("FY2025", document_id),
        )
        await db.commit()

    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    captured: dict[str, object] = {}

    async def fake_generate_report(*args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs

    monkeypatch.setattr(main_module, "_generate_report", fake_generate_report)

    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert review.status_code == 200, review.text
    readiness = review.json()["readiness"]["valuation_advisory"]
    assert readiness["requires_debt_confirmation"] is True
    assert readiness["requires_cash_confirmation"] is False
    assert any("do not state an exact source date" in warning for warning in readiness["warnings"])

    body = {
        "company_id": company_id,
        "source_document_ids": [document_id],
        "report_type": "valuation_advisory",
        "intake_answers": _complete_valuation_intake(),
    }
    missing_confirmation = await client.post("/wizard/report/generate", json=body)
    assert missing_confirmation.status_code == 422
    assert "confirm interest-bearing debt" in missing_confirmation.json()["detail"]

    body["intake_answers"]["debt_override"] = 100_000
    confirmed = await client.post("/wizard/report/generate", json=body)
    assert confirmed.status_code == 201, confirmed.text
    assert captured["args"][4]["debt_override"] == 100_000


@pytest.mark.asyncio
async def test_valuation_requires_confirmed_debt_when_reported_total_conflicts_with_components(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "debt-components-review@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="debt-components-review")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "FY2025", 1_100_000),
            ("pnl", "ebitda", "EBITDA", "FY2025", 210_000),
            ("pnl", "depreciation", "Depreciation", "FY2025", -20_000),
            ("bs", "cash_and_bank", "Cash", "FY2025", 50_000),
            ("bs", "total_debt", "Total debt", "FY2025", 120_000),
            ("bs", "short_term_debt", "Short-term debt", "FY2025", -30_000),
            ("bs", "long_term_debt", "Long-term debt", "FY2025", -100_000),
        ],
    )
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        for row_key, source_period in (
            ("revenue", "Year ended 31 March 2025"),
            ("ebitda", "Year ended 31 March 2025"),
            ("depreciation", "Year ended 31 March 2025"),
            ("cash_and_bank", "As at 31 March 2025"),
            ("total_debt", "As at 31 March 2025"),
            ("short_term_debt", "As at 31 March 2025"),
            ("long_term_debt", "As at 31 March 2025"),
        ):
            await db.execute(
                "UPDATE financial_rows SET source_period=?, currency='NZD' WHERE document_id=? AND row_key=?",
                (source_period, document_id, row_key),
            )
        await db.commit()

    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    captured: dict[str, object] = {}

    async def fake_generate_report(*args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs

    monkeypatch.setattr(main_module, "_generate_report", fake_generate_report)

    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert review.status_code == 200, review.text
    readiness = review.json()["readiness"]["valuation_advisory"]
    assert readiness["requires_debt_confirmation"] is True
    assert any("reported total debt and current/non-current debt components differ" in warning.lower()
               for warning in readiness["warnings"])

    body = {
        "company_id": company_id,
        "source_document_ids": [document_id],
        "report_type": "valuation_advisory",
        "intake_answers": _complete_valuation_intake(),
    }
    missing_confirmation = await client.post("/wizard/report/generate", json=body)
    assert missing_confirmation.status_code == 422
    assert "confirm interest-bearing debt" in missing_confirmation.json()["detail"]

    body["intake_answers"]["debt_override"] = 130_000
    confirmed = await client.post("/wizard/report/generate", json=body)
    assert confirmed.status_code == 201, confirmed.text
    assert captured["args"][4]["debt_override"] == 130_000


@pytest.mark.asyncio
async def test_valuation_requires_debt_confirmation_when_component_aliases_conflict_with_unsplit_debt(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "debt-alias-conflict-review@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email, label="debt-alias-conflict-review")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "FY2025", 500_000),
            ("pnl", "ebitda", "EBITDA", "FY2025", 50_000),
            ("pnl", "depreciation", "Depreciation", "FY2025", -10_000),
            ("bs", "cash_and_bank", "Cash", "FY2025", 10_000),
            ("bs", "short_term_debt", "Short-term debt", "FY2025", 30_000),
            ("bs", "current_borrowings", "Current borrowings", "FY2025", 5_000),
            ("bs", "long_term_debt", "Long-term debt", "FY2025", 50_000),
            ("bs", "debt_maturity_unspecified", "Other debt", "FY2025", 5_000),
        ],
    )
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE financial_rows SET source_period='Year ended 31 March 2025', currency='NZD' "
            "WHERE document_id=? AND statement='pnl'",
            (document_id,),
        )
        await db.execute(
            "UPDATE financial_rows SET source_period='As at 31 March 2025', currency='NZD' "
            "WHERE document_id=? AND statement='bs'",
            (document_id,),
        )
        await db.commit()

    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    captured: dict[str, object] = {}

    async def fake_generate_report(*args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs

    monkeypatch.setattr(main_module, "_generate_report", fake_generate_report)

    review = await client.post(
        "/wizard/financial-review",
        json={"company_id": company_id, "source_document_ids": [document_id]},
    )
    assert review.status_code == 200, review.text
    readiness = review.json()["readiness"]["valuation_advisory"]
    assert readiness["requires_debt_confirmation"] is True
    assert any("short-term debt figure was withheld" in warning.lower() for warning in readiness["warnings"])

    body = {
        "company_id": company_id,
        "source_document_ids": [document_id],
        "report_type": "valuation_advisory",
        "intake_answers": _complete_valuation_intake(),
    }
    missing_confirmation = await client.post("/wizard/report/generate", json=body)
    assert missing_confirmation.status_code == 422
    assert "confirm interest-bearing debt" in missing_confirmation.json()["detail"]

    body["intake_answers"]["debt_override"] = 90_000
    confirmed = await client.post("/wizard/report/generate", json=body)
    assert confirmed.status_code == 201, confirmed.text
    assert captured["args"][4]["debt_override"] == 90_000


@pytest.mark.asyncio
async def test_live_valuation_preflights_research_connection_before_queueing(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id, label="preflight-fail")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "2025", 1_000_000),
            ("pnl", "ebitda", "EBITDA", "2025", 180_000),
            ("pnl", "depreciation", "Depreciation", "2025", -20_000),
        ],
    )
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-live-preflight-fail")
    main_module._live_research_preflight_cache.clear()

    def fail_preflight(_api_key, _model):
        raise RuntimeError("invalid provider setup")

    monkeypatch.setattr(
        main_module,
        "_openai_live_research_preflight_sync",
        fail_preflight,
    )

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": {**_complete_valuation_intake(), "debt_override": 0, "cash_override": 0},
        },
    )

    assert response.status_code == 503
    assert "temporarily unavailable" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_live_valuation_queues_after_research_preflight_passes(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id, label="preflight-pass")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "2025", 1_000_000),
            ("pnl", "ebitda", "EBITDA", "2025", 180_000),
            ("pnl", "depreciation", "Depreciation", "2025", -20_000),
        ],
    )
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-live-preflight-pass")
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    main_module._live_research_preflight_cache.clear()

    preflight_calls: list[tuple[str, str]] = []

    def pass_preflight(api_key, model):
        preflight_calls.append((api_key, model))

    captured: dict[str, object] = {}

    async def fake_generate_report(
        queued_report_id,
        queued_company_id,
        queued_user_id,
        queued_report_type,
        queued_intake_answers,
        queued_source_document_id=None,
    ):
        captured.update(
            {
                "report_id": queued_report_id,
                "company_id": queued_company_id,
                "report_type": queued_report_type,
                "source_document_id": queued_source_document_id,
                "intake_answers": queued_intake_answers,
            }
        )

    monkeypatch.setattr(
        main_module,
        "_openai_live_research_preflight_sync",
        pass_preflight,
    )
    monkeypatch.setattr(main_module, "_generate_report", fake_generate_report)

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": {**_complete_valuation_intake(), "debt_override": 0, "cash_override": 0},
        },
    )

    assert response.status_code == 201, response.text
    assert response.json()["status"] == "queued"
    assert preflight_calls == [
        ("sk-live-preflight-pass", "gpt-5.4-mini")
    ]
    assert captured["company_id"] == company_id
    assert captured["report_type"] == "valuation_advisory"
    assert captured["source_document_id"] == document_id
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 1


@pytest.mark.asyncio
async def test_report_generation_can_continue_in_explicit_demo_mode_without_ai_key(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id)
    await _seed_minimal_valuation_financials(company_id, document_id)
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )

    assert response.status_code == 201, response.text
    assert response.json()["status"] == "queued"
    assert response.json()["demo_mode"] is True
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 1
        async with db.execute("SELECT demo_mode FROM reports") as cur:
            assert (await cur.fetchone())[0] == 1


@pytest.mark.asyncio
async def test_report_generation_uses_evidence_mode_without_an_ai_key(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client, email="evidence-mode-queue@example.com")
    document_id = await _seed_source_document(company_id, email="evidence-mode-queue@example.com")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "2025", 1_000_000),
            ("pnl", "ebitda", "EBITDA", "2025", 220_000),
            ("pnl", "depreciation", "Depreciation", "2025", -20_000),
            ("pnl", "net_profit", "Net profit", "2025", 145_000),
        ],
    )
    captured: dict[str, object] = {}

    async def fake_generate_report(*args):
        captured["args"] = args

    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ACCOUNTIQ_REPORT_GENERATION_MODE", raising=False)
    monkeypatch.setattr(main_module, "_generate_report", fake_generate_report)

    intake = _complete_valuation_intake()
    intake["company_website"] = ""
    intake["public_source_urls"] = []
    intake["public_source_unavailable"] = True
    intake["debt_override"] = 0
    intake["cash_override"] = 0
    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 201, response.text
    assert response.json()["demo_mode"] is False
    assert response.json()["generation_mode"] == "evidence"
    assert captured["args"][2]  # authenticated user id passed to background generation
    assert captured["args"][4]["public_source_unavailable"] is True
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT demo_mode, generation_mode FROM reports") as cur:
            demo_mode, generation_mode = await cur.fetchone()
    assert demo_mode == 0
    assert generation_mode == "evidence"


@pytest.mark.asyncio
async def test_report_generation_rejects_missing_source_choice_in_evidence_mode(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client, email="evidence-source-choice@example.com")
    document_id = await _seed_source_document(company_id, email="evidence-source-choice@example.com")
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ACCOUNTIQ_REPORT_GENERATION_MODE", raising=False)

    intake = _complete_valuation_intake()
    intake["company_website"] = ""
    intake["public_source_urls"] = []
    intake["debt_override"] = 0
    intake["cash_override"] = 0
    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": intake,
        },
    )

    assert response.status_code == 422
    assert "confirm that none is available" in response.json()["detail"]


@pytest.mark.asyncio
async def test_background_report_generation_uses_stored_demo_mode(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "stored-demo-generation@example.com"
    company_id = await _register_and_create_company(client, email=email)
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT user_id FROM companies WHERE id=?", (company_id,)) as cur:
            user_id = (await cur.fetchone())[0]
        async with db.execute(
            """
            INSERT INTO reports (company_id, user_id, report_type, status, demo_mode)
            VALUES (?, ?, 'valuation_advisory', 'queued', 1)
            """,
            (company_id, user_id),
        ) as cur:
            report_id = cur.lastrowid
        await db.commit()

    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    await main_module._generate_report(
        report_id,
        company_id,
        user_id,
        "valuation_advisory",
        _complete_valuation_intake(),
        None,
    )

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT status, content, demo_mode FROM reports WHERE id=?",
            (report_id,),
        ) as cur:
            status, content, demo_mode = await cur.fetchone()

    assert status == "done"
    assert demo_mode == 1
    assert "Demo figures and simulated research" in content


@pytest.mark.asyncio
async def test_report_worker_recalculates_opt_in_scenario_and_keeps_inputs_private(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(
        client,
        email="scenario-appendix-worker@example.com",
    )
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT user_id FROM companies WHERE id=?", (company_id,)) as cur:
            user_id = (await cur.fetchone())[0]
        async with db.execute(
            "INSERT INTO reports (company_id, user_id, report_type, status, demo_mode) "
            "VALUES (?, ?, 'valuation_advisory', 'queued', 1)",
            (company_id, user_id),
        ) as cur:
            report_id = cur.lastrowid
        await db.commit()

    scenario_payload = {
        "base": {
            "revenue": 1_000_000,
            "ebitda": 200_000,
            "cash": 100_000,
            "debt": 300_000,
            "operating_working_capital": 100_000,
            "currency": "NZD",
            "pnl_period": "Year ended 31 March 2025",
            "balance_sheet_period": "As at 31 March 2025",
        },
        "assumptions": {
            "revenue_growth_pct": 10,
            "ebitda_margin_pct": 20,
            "depreciation_pct": 5,
            "cash_tax_rate_pct": 28,
            "capex_pct": 3,
            "operating_working_capital_pct": 10,
            "interest_rate_pct": 10,
            "annual_principal_repayment": 30_000,
        },
    }
    scenario_payload.update(minimum_cash_reserve=150_000, include_reverse_stress=True)
    submitted_answers = {
        **_complete_valuation_intake(),
        "_financial_scenario_appendix_input": scenario_payload,
    }
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.setattr(main_module, "apply_market_intelligence_to_report_content", lambda content, *_args: content)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    await main_module._generate_report(
        report_id,
        company_id,
        user_id,
        "valuation_advisory",
        submitted_answers,
        None,
    )

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT status, content FROM reports WHERE id=?", (report_id,)) as cur:
            status, raw_content = await cur.fetchone()
    content = json.loads(raw_content)
    appendix = content["financial_scenario_appendix"]

    assert status == "done"
    assert appendix["income_scenario_table"]["rows"][0][1] == "NZD 1,100,000"
    assert appendix["income_scenario_table"]["rows"][1][1] == "NZD 220,000"
    assert appendix["operating_cash_bridge_table"]["rows"][-1][1] == "NZD 171,780"
    assert appendix["table"]["rows"][1] == ["Base P&L period", "Year ended 31 March 2025"]
    assert dict(appendix["cash_reserve_reverse_stress_table"]["rows"])["Cash observation basis"] == "Year-end"
    assert "_financial_scenario_appendix_input" not in raw_content
    assert submitted_answers["_financial_scenario_appendix_input"] == scenario_payload


@pytest.mark.asyncio
@pytest.mark.parametrize("delivery_failure", [None, "html", "pdf"])
@pytest.mark.parametrize("pilot_review", [False, True])
async def test_background_evidence_mode_generates_a_source_scoped_valuation_without_ai_key(
    client,
    fresh_all_db,
    monkeypatch,
    delivery_failure,
    pilot_review,
):
    from evidence_research import EvidenceResearchBrief, EvidenceSource

    email = "evidence-mode-generation@example.com"
    company_id = await _register_and_create_company(client, email=email)
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE companies SET sector=?, description=? WHERE id=?",
            (
                "Towing and recovery",
                "A specialised tow-truck fleet provides roadside recovery and secure vehicle storage.",
                company_id,
            ),
        )
        await db.commit()
    document_id = await _seed_source_document(company_id, email=email, label="evidence-mode")
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "2024", 900_000),
            ("pnl", "revenue", "Revenue", "2025", 1_000_000),
            ("pnl", "ebitda", "EBITDA", "2025", 220_000),
            ("pnl", "net_profit", "Net profit", "2025", 145_000),
            ("pnl", "depreciation_amortisation", "Depreciation", "2025", 20_000),
            ("bs", "cash_and_bank", "Cash", "2025", 75_000),
            ("bs", "trade_debtors", "Trade debtors", "2025", 135_000),
            ("bs", "trade_creditors", "Trade creditors", "2025", 105_000),
            ("bs", "short_term_debt", "Short-term debt", "2025", 0),
            ("bs", "long_term_debt", "Term debt", "2025", 180_000),
        ],
    )
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT user_id FROM companies WHERE id=?", (company_id,)) as cur:
            user_id = (await cur.fetchone())[0]
        async with db.execute(
            """
            INSERT INTO reports (company_id, user_id, report_type, status, demo_mode, generation_mode)
            VALUES (?, ?, 'valuation_advisory', 'queued', 0, 'evidence')
            """,
            (company_id, user_id),
        ) as cur:
            report_id = cur.lastrowid
        await db.commit()

    async def fake_evidence_research(**_kwargs):
        return EvidenceResearchBrief(
            company_summary=(
                "AccountIQ reviewed the official website. It describes the business as a towing and recovery operator "
                "providing roadside assistance and fleet support."
            ),
            sector_summary=(
                "The report treats the borrower as a towing and recovery business in Auckland. "
                "No open-web discovery or transaction database was used."
            ),
            comparable_transactions="No independent comparable transaction evidence was retrieved.",
            industry_category="Towing and recovery",
            sources=["https://example.co.nz"],
            evidence_sources=[
                EvidenceSource(
                    url="https://example.co.nz",
                    title="Example Towing",
                    source_type="company website",
                    retrieved_at="2026-07-17T00:00:00+00:00",
                    excerpt="Roadside assistance and fleet support across Auckland.",
                )
            ],
            limitations=[
                "Only the approved company website was reviewed; no open-web search was performed.",
                "Discount-rate and multiple inputs are documented model conventions where independent market evidence is unavailable.",
            ],
        )

    delivered = []
    notified = []

    # This thin narrative fixture is not an artifact acceptance case. Exercise
    # the real preparation gate and independently fail each delivery renderer.
    def fake_view(*_args):
        delivered.append("html")
        if delivery_failure == "html":
            raise ValueError("HTML delivery audit failed")

    async def fake_pdf(*_args):
        delivered.append("pdf")
        if delivery_failure == "pdf":
            raise ValueError("PDF delivery audit failed")

    async def fake_send_report_ready_email(*_args, **_kwargs):
        notified.append(True)

    monkeypatch.setattr(main_module, "_build_report_view", fake_view)
    monkeypatch.setattr(main_module, "_build_report_pdf", fake_pdf)
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(main_module, "collect_evidence_research", fake_evidence_research)
    monkeypatch.setattr(main_module, "send_report_ready_email", fake_send_report_ready_email)
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", str(pilot_review).lower())

    intake = _complete_valuation_intake()
    intake["company_website"] = "https://example.co.nz"
    intake["damodaran_industry"] = "Business & Consumer Services"
    intake["damodaran_industry_rationale"] = "The business provides vehicle recovery services."
    intake["public_source_urls"] = []

    await main_module._generate_report(
        report_id,
        company_id,
        user_id,
        "valuation_advisory",
        intake,
        document_id,
    )

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT status, content, demo_mode, generation_mode, research_evidence FROM reports WHERE id=?",
            (report_id,),
        ) as cur:
            status, content, demo_mode, generation_mode, research_evidence = await cur.fetchone()

    assert delivered == (["html"] if delivery_failure == "html" else ["html", "pdf"])
    if delivery_failure:
        assert status == "failed"
        assert content is None
        assert notified == []
        return
    assert status == "done"
    assert notified == ([] if pilot_review else [True])
    if pilot_review:
        async with aiosqlite.connect(main_module.DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            assert await main_module.delivery_state(db, report_id) == "awaiting_review"
    assert demo_mode == 0
    assert generation_mode == "evidence"
    assert "Evidence-mode generation" in content
    assert "https://example.co.nz" in content
    assert "without a commercial AI provider" in content
    assert "demo" not in content.lower()
    assert "openai" not in content.lower()
    assert "https://example.co.nz" in research_evidence
    assert "user-selected published industry" in content.lower()
    assert "selection has not been independently verified" in content.lower()
    assert "The business provides vehicle recovery services." in content
    assert "management-confirmed published industry" not in content.lower()
    assert "AccountIQ generic sector baseline" in content
    assert "New Zealand freight and supply chain strategy" in content
    assert "https://www.transport.govt.nz/area-of-interest/freight-and-logistics/new-zealand-freight-and-supply-chain-strategy" in content
    assert '"sector_id": "logistics"' in research_evidence
    assert '"subsector_id": "towing_recovery"' in research_evidence
    assert '"status": "curated"' in research_evidence


@pytest.mark.asyncio
async def test_report_status_returns_persisted_demo_mode_independent_of_current_environment(
    client,
    fresh_all_db,
    monkeypatch,
):
    email = "stored-demo-status@example.com"
    company_id = await _register_and_create_company(client, email=email)
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT user_id FROM companies WHERE id=?", (company_id,)) as cur:
            user_id = (await cur.fetchone())[0]
        async with db.execute(
            """
            INSERT INTO reports (company_id, user_id, report_type, status, content, completed_at, demo_mode)
            VALUES (?, ?, 'valuation_advisory', 'done', ?, datetime('now'), 1)
            """,
            (
                company_id,
                user_id,
                json.dumps({"executive_summary": {"narrative": "Demo figures and simulated research."}}),
            ),
        ) as cur:
            demo_report_id = cur.lastrowid
        async with db.execute(
            """
            INSERT INTO reports (company_id, user_id, report_type, status, content, completed_at, demo_mode)
            VALUES (?, ?, 'valuation_advisory', 'done', ?, datetime('now'), 0)
            """,
            (
                company_id,
                user_id,
                json.dumps({"executive_summary": {"narrative": "Live valuation report content."}}),
            ),
        ) as cur:
            live_report_id = cur.lastrowid
        await db.commit()

    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    demo_status = await client.get(f"/wizard/report/{demo_report_id}/status")

    assert demo_status.status_code == 200, demo_status.text
    assert demo_status.json()["demo_mode"] is True
    assert "content" not in demo_status.json()

    monkeypatch.setattr(main_module, "E2E_MODE", True)
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "true")
    live_status = await client.get(f"/wizard/report/{live_report_id}/status")

    assert live_status.status_code == 200, live_status.text
    assert live_status.json()["demo_mode"] is False
    assert "content" not in live_status.json()


@pytest.mark.asyncio
async def test_wizard_document_status_is_available_to_owning_regular_user(client, fresh_all_db):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id, status="processing")

    response = await client.get(f"/wizard/document/{document_id}/status")

    assert response.status_code == 200, response.text
    assert response.json()["extraction_status"] == "processing"
    assert "reading the financial statements" in response.json()["message"].lower()
    assert isinstance(response.json()["demo_mode"], bool)


@pytest.mark.asyncio
async def test_report_generation_waits_for_financial_extraction(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id, status="processing")
    monkeypatch.setattr(main_module, "E2E_MODE", True)

    response = await client.post(
        "/wizard/report/generate",
        json={
            "company_id": company_id,
            "source_document_id": document_id,
            "report_type": "valuation_advisory",
            "intake_answers": _complete_valuation_intake(),
        },
    )

    assert response.status_code == 409
    assert "still being processed" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM reports") as cur:
            assert (await cur.fetchone())[0] == 0


@pytest.mark.asyncio
async def test_report_retry_fails_before_requeue_when_ai_connection_missing(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id, label="retry-no-key")
    report_id = await _seed_failed_valuation_report(company_id, document_id)
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("ACCOUNTIQ_REPORT_GENERATION_MODE", "provider")

    response = await client.post(f"/wizard/report/{report_id}/retry")

    assert response.status_code == 503
    assert "temporarily unavailable" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT status, error_message FROM reports WHERE id=?",
            (report_id,),
        ) as cur:
            status, error_message = await cur.fetchone()
    assert status == "failed"
    assert error_message == "temporary generation failure"


@pytest.mark.asyncio
async def test_report_retry_waits_for_selected_upload_extraction(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id, status="processing", label="retry-processing")
    report_id = await _seed_failed_valuation_report(company_id, document_id)
    monkeypatch.setattr(main_module, "E2E_MODE", True)

    response = await client.post(f"/wizard/report/{report_id}/retry")

    assert response.status_code == 409
    assert "still being processed" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT status, error_message FROM reports WHERE id=?",
            (report_id,),
        ) as cur:
            status, error_message = await cur.fetchone()
    assert status == "failed"
    assert error_message == "temporary generation failure"


@pytest.mark.asyncio
async def test_live_valuation_retry_rejects_done_upload_without_core_financial_rows(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id, label="retry-thin")
    report_id = await _seed_failed_valuation_report(company_id, document_id)
    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-live-looking-test-key")

    response = await client.post(f"/wizard/report/{report_id}/retry")

    assert response.status_code == 422
    assert "key valuation figures" in response.json()["detail"]
    assert "revenue and EBITDA or profit" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT status, error_message FROM reports WHERE id=?",
            (report_id,),
        ) as cur:
            status, error_message = await cur.fetchone()
    assert status == "failed"
    assert error_message == "temporary generation failure"


@pytest.mark.asyncio
async def test_report_retry_reuses_original_selected_upload_context(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id, label="retry-source")
    await _seed_minimal_valuation_financials(company_id, document_id)

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT user_id FROM companies WHERE id=?", (company_id,)) as cur:
            user_id = (await cur.fetchone())[0]
        async with db.execute(
            """
            INSERT INTO reports (company_id, user_id, report_type, status, error_message)
            VALUES (?, ?, 'valuation_advisory', 'failed', 'temporary generation failure')
            """,
            (company_id, user_id),
        ) as cur:
            report_id = cur.lastrowid
        await db.execute(
            """
            INSERT INTO report_intake (report_id, source_document_id, answers)
            VALUES (?, ?, ?)
            """,
            (report_id, document_id, json.dumps(_complete_valuation_intake())),
        )
        await db.commit()

    captured: dict[str, object] = {}

    async def fake_generate_report(
        queued_report_id,
        queued_company_id,
        queued_user_id,
        queued_report_type,
        queued_intake_answers,
        queued_source_document_id=None,
    ):
        captured.update(
            {
                "report_id": queued_report_id,
                "company_id": queued_company_id,
                "user_id": queued_user_id,
                "report_type": queued_report_type,
                "intake_answers": queued_intake_answers,
                "source_document_id": queued_source_document_id,
            }
        )

    monkeypatch.setattr(main_module, "_generate_report", fake_generate_report)
    monkeypatch.setattr(main_module, "E2E_MODE", True)

    response = await client.post(f"/wizard/report/{report_id}/retry")

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "queued"
    assert captured["report_id"] == report_id
    assert captured["company_id"] == company_id
    assert captured["user_id"] == user_id
    assert captured["report_type"] == "valuation_advisory"
    assert captured["intake_answers"]["valuation_purpose"] == "understand_value"
    assert captured["source_document_id"] == document_id
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT status, error_message, completed_at FROM reports WHERE id=?",
            (report_id,),
        ) as cur:
            status, error_message, completed_at = await cur.fetchone()
    assert status == "queued"
    assert error_message is None
    assert completed_at is None


@pytest.mark.asyncio
async def test_interrupted_report_can_be_retried_through_normal_validation(client, fresh_all_db, monkeypatch):
    from scripts.recover_interrupted_reports import recover_reports

    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id, label="interrupted-retry")
    await _seed_minimal_valuation_financials(company_id, document_id)
    report_id = await _seed_failed_valuation_report(company_id, document_id)
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute("UPDATE reports SET status='generating' WHERE id=?", (report_id,))
        await db.commit()

    recovery = await asyncio.to_thread(
        recover_reports, main_module.DB_PATH, [report_id], apply=True, workers_stopped=True
    )
    assert recovery["applied"] is True
    queued = []

    async def capture_generation(*args):
        queued.append(args)

    monkeypatch.setattr(main_module, "_generate_report", capture_generation)
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    response = await client.post(f"/wizard/report/{report_id}/retry")
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "queued"
    assert queued[0][0] == report_id
    assert queued[0][-1] == document_id


@pytest.mark.asyncio
async def test_report_retry_revalidates_stored_short_valuation_intake(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id, label="retry-legacy-intake")
    intake = _complete_valuation_intake()
    intake.update(
        {
            "rq_owner_dependency": "4",
            "terminal_growth_rate": "3.5",
            "discount_rate_pct": "12.0",
            "risk_free_rate": "4.2",
            "legacy_free_text": "Please complete a longer valuation questionnaire.",
        }
    )
    report_id = await _seed_failed_valuation_report(
        company_id,
        document_id,
        intake_answers=intake,
    )
    monkeypatch.setattr(main_module, "E2E_MODE", True)

    response = await client.post(f"/wizard/report/{report_id}/retry")

    assert response.status_code == 422
    assert "older detailed scoring fields are not used in this short valuation intake" in response.json()["detail"]
    assert "owner flow" not in response.json()["detail"]
    assert "rq_owner_dependency" in response.json()["detail"]
    assert "discount rate" not in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT status, error_message FROM reports WHERE id=?",
            (report_id,),
        ) as cur:
            status, error_message = await cur.fetchone()
    assert status == "failed"
    assert error_message == "temporary generation failure"


@pytest.mark.asyncio
async def test_report_retry_rejects_stored_owner_supplied_technical_assumptions(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    document_id = await _seed_source_document(company_id, label="retry-technical-assumptions")
    intake = _complete_valuation_intake()
    intake.update(
        {
            "discount_rate_pct": "12.0",
            "valuation_discount_rate": "13.0",
            "terminal_growth_pct": "3.0",
            "selected_wacc_case": "mid",
            "risk_free_rate": "4.2",
            "riskfree_rate_assumption": "4.0",
            "industry_beta": "1.2",
            "total_beta_assumption": "1.1",
        }
    )
    report_id = await _seed_failed_valuation_report(
        company_id,
        document_id,
        intake_answers=intake,
    )
    monkeypatch.setattr(main_module, "E2E_MODE", True)

    response = await client.post(f"/wizard/report/{report_id}/retry")

    assert response.status_code == 422
    assert "derives technical valuation assumptions" in response.json()["detail"]
    assert "discount rate" in response.json()["detail"]
    assert "terminal growth" in response.json()["detail"]
    assert "WACC" in response.json()["detail"]
    assert "risk-free rate" in response.json()["detail"]
    assert "industry beta" in response.json()["detail"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT status, error_message FROM reports WHERE id=?",
            (report_id,),
        ) as cur:
            status, error_message = await cur.fetchone()
    assert status == "failed"
    assert error_message == "temporary generation failure"


@pytest.mark.asyncio
async def test_background_report_generation_uses_selected_upload_financial_rows(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(client)
    stale_document_id = await _seed_source_document(company_id, label="stale")
    selected_document_id = await _seed_source_document(company_id, label="selected")
    await _seed_financial_rows(
        company_id,
        stale_document_id,
        [
            ("pnl", "revenue", "Revenue", "2025", 9_999_999),
            ("pnl", "ebitda", "EBITDA", "2025", 8_888_888),
            ("pnl", "net_profit", "Net profit", "2025", 7_777_777),
        ],
    )
    await _seed_financial_rows(
        company_id,
        selected_document_id,
        [
            ("pnl", "revenue", "Revenue", "2024", 110_000),
            ("pnl", "revenue", "Revenue", "2025", 123_456),
            ("pnl", "revenue", "Revenue", "2026", 150_000),
            ("pnl", "ebitda", "EBITDA", "2025", 32_000),
            ("pnl", "net_profit", "Net profit", "2025", 21_000),
            ("bs", "cash_and_bank", "Cash and bank", "2025", 12_000),
            ("bs", "trade_debtors", "Trade debtors", "2025", 18_000),
            ("bs", "inventory", "Inventory", "2025", 6_000),
            ("bs", "trade_creditors", "Trade creditors", "2025", 9_000),
            ("bs", "other_current_assets", "Other current assets", "2025", 0),
            ("bs", "other_current_liab", "Other current liabilities", "2025", 0),
            ("bs", "short_term_debt", "Short-term debt", "2025", 5_000),
            ("bs", "long_term_debt", "Long-term debt", "2025", 10_000),
            ("bs", "total_current_assets", "Total current assets", "2024", 200_000),
            ("bs", "current_assets", "Current assets", "2024", 100_000),
            ("bs", "total_current_liabilities", "Total current liabilities", "2024", 50_000),
        ],
    )

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT user_id FROM companies WHERE id=?", (company_id,)) as cur:
            user_id = (await cur.fetchone())[0]
        await db.execute(
            """
            INSERT INTO ebitda_adjustments (company_id, label, amount, rationale)
            VALUES (?, 'Stale owner salary adjustment', 999999, 'Old company-level adjustment')
            """,
            (company_id,),
        )
        async with db.execute(
            """
            INSERT INTO reports (company_id, user_id, report_type, status)
            VALUES (?, ?, 'valuation_advisory', 'queued')
            """,
            (company_id, user_id),
        ) as cur:
            report_id = cur.lastrowid
        await db.commit()

    class FakeBrief(SimpleNamespace):
        def model_dump(self):
            return {
                "company_summary": "Selected upload scoped research summary.",
                "sector_summary": "Selected upload scoped sector summary.",
                "industry_category": "Business services",
                "risk_free_rate": self.risk_free_rate,
                "industry_beta": self.industry_beta,
                "erp": self.erp,
                "inflation_rate": self.inflation_rate,
                "ev_ebitda_low": self.ev_ebitda_low,
                "ev_ebitda_high": self.ev_ebitda_high,
                "comparable_transactions": [],
                "sources": ["https://www.rbnz.govt.nz/statistics"],
            }

    async def fake_research(**kwargs):
        captured["research_kwargs"] = kwargs
        return FakeBrief(
            risk_free_rate=4.0,
            industry_beta=1.0,
            erp=5.0,
            inflation_rate=2.5,
            ev_ebitda_low=3.5,
            ev_ebitda_high=5.0,
        )

    async def fake_company_evidence(**kwargs):
        from evidence_research import EvidenceResearchBrief, EvidenceSource
        return EvidenceResearchBrief(company_summary="Reviewed collision repairs", sector_summary="Client website", comparable_transactions="None", industry_category="General SME",
            evidence_sources=[EvidenceSource(url=kwargs["company_website"], title="Client services", source_type="company website", retrieved_at="2026-10-02", excerpt="We operate a collision repair workshop and repair damaged vehicles.")])

    captured: dict[str, object] = {}

    def fake_build_prompt(**kwargs):
        captured["financial_rows"] = kwargs["financial_rows"]
        captured["valuation_result"] = kwargs["valuation_result"]
        return "system", "user"

    async def fake_call_openai(*_args, **_kwargs):
        return main_module._e2e_report_content("valuation_advisory")

    async def fake_send_report_ready_email(*_args, **_kwargs):
        return None

    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.setattr(main_module, "run_valuation_research", fake_research)
    monkeypatch.setattr(main_module, "collect_evidence_research", fake_company_evidence)
    monkeypatch.setattr(main_module, "build_prompt", fake_build_prompt)
    monkeypatch.setattr(main_module, "_call_openai_for_report", fake_call_openai)
    monkeypatch.setattr(main_module, "_validate_generated_report_content", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(main_module, "_validate_valuation_report_figures", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(main_module, "send_report_ready_email", fake_send_report_ready_email)

    intake = _complete_valuation_intake()
    intake.update(
        {
            "company_website": "https://selected.example.co.nz",
            "public_source_urls": [
                "https://www.linkedin.com/company/selected-example",
                "https://www.rbnz.govt.nz/statistics",
            ],
            "debt_override": "15000",
            "revenue_growth_cagr": "99",
        }
    )
    from adaptive_intake import questions_for

    interview_answers = {
        question["key"]: {"state": "unknown"}
        for question in questions_for("valuation_advisory", intake, {"version": 1, "answers": {}})
    }
    interview_answers["maintenance_capex"] = {"state": "answered", "value": 4_000}
    interview_answers["capex_support"] = {
        "state": "answered",
        "value": "Asset register and equipment replacement plan.",
    }
    intake["interview"] = {"version": 1, "answers": interview_answers}

    await main_module._generate_report(
        report_id,
        company_id,
        user_id,
        "valuation_advisory",
        intake,
        selected_document_id,
    )

    grouped_rows = json.dumps(captured["financial_rows"])
    assert "123456" in grouped_rows
    assert "9999999" not in grouped_rows
    assert "8888888" not in grouped_rows
    assert captured["valuation_result"]["normalised_ebitda"] == 32_000
    assert captured["valuation_result"]["revenue_growth_pct"] == 12.0
    assert captured["valuation_result"]["growth_assumption_source"] == "historical_revenue_cagr_capped"
    assert captured["valuation_result"]["normalisation_schedule"]["rows"][0][0] == "No adjustments confirmed"
    assert captured["valuation_result"]["normalisation_schedule"]["rows"][1][1] == "$32,000"
    executive_rows = captured["valuation_result"]["executive_summary_table"]["rows"]
    wacc_rows = captured["valuation_result"]["wacc_assumptions_table"]["rows"]
    dcf_rows = captured["valuation_result"]["dcf_analysis_table"]["rows"]
    performance_rows = captured["valuation_result"]["financial_performance_table"]["rows"]
    ratio_rows = captured["valuation_result"]["financial_ratio_table"]["rows"]
    balance_rows = captured["valuation_result"]["balance_sheet_summary_table"]["rows"]
    valuation_rows = captured["valuation_result"]["valuation_summary_table"]["rows"]
    multiples_rows = captured["valuation_result"]["multiples_crosscheck_table"]["rows"]
    comparable_rows = captured["valuation_result"]["comparable_evidence_table"]["rows"]
    source_rows = captured["valuation_result"]["sources_table"]["rows"]
    sensitivity_rows = captured["valuation_result"]["sensitivity_table"]["rows"]
    assert any(row[0] == "Less: net debt" and "($3,000)" in row for row in executive_rows)
    assert captured["valuation_result"]["private_beta"]["total_unlevered_beta"] == pytest.approx(2.882775046714589)
    assert captured["valuation_result"]["research_brief"]["industry_beta"] != 1.0
    assert any(row[0] == "Unlevered required return (all-equity basis)" and "18.41%" in row for row in wacc_rows)
    assert any(row[0] == "Base revenue" and "$123,456" in row for row in dcf_rows)
    assert ["Model base period", "FY2025", "FY2025", "FY2025"] in dcf_rows
    assert ["Working-capital source period", *["Documented estimate as at 2026-11-01"] * 3] in dcf_rows
    assert any(row[0] == "Normalised EBITDA" and "$32,000" in row for row in dcf_rows)
    assert any(row[0] == "Base depreciation" and "$0" in row for row in dcf_rows)
    assert any(
        row[0] == "Depreciation basis"
        and "Not reported; no tax shield" in row
        for row in dcf_rows
    )
    assert any(row[0] == "Maintenance capex" and "$4,000" in row for row in dcf_rows)
    assert any(row[0] == "Revenue" and "$123,456" in row for row in performance_rows)
    assert any(row[0] == "EBITDA" and "$32,000" in row for row in performance_rows)
    assert all("9999999" not in json.dumps(row) for row in performance_rows)
    assert any(row[0] == "EBITDA margin" and "25.9%" in row for row in ratio_rows)
    current_ratio_row = next(row for row in ratio_rows if row[0] == "Current ratio")
    assert current_ratio_row[1] == "Review source lines"
    assert any(
        row[0] == "Quick ratio" and row[1:] == ["Not available", "Not available", "Not available"]
        for row in ratio_rows
    )
    assert any(row[0] == "Operating working capital" and "$15,000" in row for row in balance_rows)
    assert any(row[0] == "Cash and bank" and "$12,000" in row for row in balance_rows)
    assert any(row[0] == "Interest-bearing debt" and "$15,000" in row for row in balance_rows)
    assert any(
        row[0] == "Interest-bearing debt"
        and "$15,000" in row
        and "User-supplied debt override; verify against current source statements." in row
        for row in balance_rows
    )
    assert any(row[0] == "Net debt" and "$3,000" in row for row in balance_rows)
    assumption_source_rows = captured["valuation_result"]["assumption_source_trail"]["rows"]
    assumption_source_text = json.dumps(assumption_source_rows)
    assert "Debt: user-supplied debt override" in assumption_source_text
    assert "Debt: uploaded balance sheet borrowings where extracted" not in assumption_source_text
    assert "debt_override" not in assumption_source_text
    assert "Management-supplied replacement-spending estimate" in assumption_source_text
    assert "Not reported for FY2025; zero depreciation tax shield assumed." in assumption_source_text
    assert any(
        row[0] == "Multiples - low" and "$112,000" in row and "$109,000" in row
        for row in valuation_rows
    )
    assert any(row[0] == "Normalised EBITDA" and "$32,000" in row for row in multiples_rows)
    assert any(row[0] == "Indicated enterprise value" and "$112,000" in row for row in multiples_rows)
    assert any("https://www.rbnz.govt.nz/statistics" in json.dumps(row) for row in comparable_rows)
    assert any("https://www.rbnz.govt.nz/statistics" in json.dumps(row) for row in source_rows)
    assert any("https://selected.example.co.nz" in json.dumps(row) for row in source_rows)
    assert any("https://www.linkedin.com/company/selected-example" in json.dumps(row) for row in source_rows)
    assert any(
        "Management-supplied public source hint retained" in json.dumps(row)
        for row in source_rows
    )
    assert captured["research_kwargs"]["company_website"] == "https://selected.example.co.nz"
    assert captured["research_kwargs"]["public_source_urls"] == [
        "https://www.linkedin.com/company/selected-example",
        "https://www.rbnz.govt.nz/statistics",
    ]
    assert any(row[0] == "12.0% - base" for row in sensitivity_rows)


@pytest.mark.asyncio
async def test_background_valuation_failure_stores_customer_safe_message(
    client,
    fresh_all_db,
    monkeypatch,
):
    company_id = await _register_and_create_company(
        client,
        email="valuation-safe-error@example.com",
    )
    document_id = await _seed_source_document(
        company_id,
        email="valuation-safe-error@example.com",
        label="safe-error",
    )
    await _seed_financial_rows(
        company_id,
        document_id,
        [
            ("pnl", "revenue", "Revenue", "2025", 250_000),
            ("pnl", "ebitda", "EBITDA", "2025", 45_000),
            ("pnl", "net_profit", "Net profit", "2025", 32_000),
        ],
    )

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT user_id FROM companies WHERE id=?", (company_id,)) as cur:
            user_id = (await cur.fetchone())[0]
        async with db.execute(
            """
            INSERT INTO reports (company_id, user_id, report_type, status)
            VALUES (?, ?, 'valuation_advisory', 'queued')
            """,
            (company_id, user_id),
        ) as cur:
            report_id = cur.lastrowid
        await db.commit()

    async def fake_research(**_kwargs):
        raise RuntimeError(
            "OpenAI invalid_request_error returned an invalid JSON object "
            "after reading the system prompt for sk-secret"
        )

    monkeypatch.setattr(main_module, "E2E_MODE", False)
    monkeypatch.delenv("ACCOUNTIQ_DEMO_MODE", raising=False)
    monkeypatch.setattr(main_module, "run_valuation_research", fake_research)

    await main_module._generate_report(
        report_id,
        company_id,
        user_id,
        "valuation_advisory",
        _complete_valuation_intake(),
        document_id,
    )

    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute(
            "SELECT status, error_message FROM reports WHERE id=?",
            (report_id,),
        ) as cur:
            status, error_message = await cur.fetchone()

    assert status == "failed"
    assert error_message == (
        "We could not complete the valuation report quality checks. Please retry. "
        "If this keeps happening, contact the AccountIQ administrator."
    )
    lowered = error_message.lower()
    for forbidden in (
        "openai",
        "json",
        "system prompt",
        "sk-secret",
        "invalid_request_error",
    ):
        assert forbidden not in lowered


@pytest.mark.asyncio
async def test_wizard_lists_published_valuation_industries(client, fresh_all_db):
    await _register_and_create_company(client, email="beta-industries@example.com")
    response = await client.get("/wizard/valuation-industries")
    assert response.status_code == 200
    body = response.json()
    assert body["as_of_date"] == "2026-01-05"
    assert body["geography"] == "Australia, NZ and Canada"
    assert len(body["industries"]) == 94
    assert "Business & Consumer Services" in body["industries"]
    assert not any(name.startswith("Total Market") for name in body["industries"])


def test_private_beta_failure_guides_industry_review_without_internal_paths():
    detail = main_module._customer_safe_report_failure_message(ValueError("Private-company beta needs a confirmed Damodaran industry or specific business-activity evidence"), "valuation_advisory")
    assert "confirmed Damodaran industry" in detail
    detail = main_module._customer_safe_report_failure_message(ValueError("Private-company beta source is unavailable: /private/path/input.xls"), "valuation_advisory")
    assert "/private/path" not in detail
    assert "source" in detail


@pytest.mark.asyncio
async def test_generated_valuation_discloses_unmatched_working_capital_cutoff(
    client, fresh_all_db, monkeypatch
):
    email = "working-capital-cutoff@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email)
    await _seed_minimal_valuation_financials(company_id, document_id)
    await _seed_financial_rows(company_id, document_id, [
        ("bs", "trade_debtors", "Trade debtors", "FY2025", 100_000),
        ("bs", "trade_creditors", "Trade creditors", "FY2025", 25_000),
        ("bs", "inventory", "Inventory", "FY2025", 0),
        ("bs", "other_current_assets", "Other current assets", "FY2025", 0),
        ("bs", "other_current_liab", "Other current liabilities", "FY2025", 0),
    ])
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        await db.execute(
            "UPDATE financial_rows SET source_period=CASE WHEN statement='pnl' "
            "THEN 'Year ended 31 March 2025' ELSE 'As at 30 June 2025' END "
            "WHERE document_id=?", (document_id,),
        )
        await db.commit()

    monkeypatch.setattr(main_module, "E2E_MODE", True)
    response = await client.post("/wizard/report/generate", json={
        "company_id": company_id,
        "source_document_id": document_id,
        "report_type": "valuation_advisory",
        "intake_answers": _complete_valuation_intake(),
    })
    assert response.status_code == 201, response.text
    report_id = response.json()["report_id"]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT status, content, error_message FROM reports WHERE id=?", (report_id,)) as cur:
            status, content, error = await cur.fetchone()
    assert status == "done", error
    report_text = json.dumps(json.loads(content), ensure_ascii=False)
    assert "Documented estimate as at 2026-11-01" in report_text
    assert "Reviewed fictional operating balance budget." in report_text


@pytest.mark.asyncio
async def test_generated_valuation_withholds_partial_working_capital(client, fresh_all_db, monkeypatch):
    email = "partial-working-capital@example.com"
    company_id = await _register_and_create_company(client, email=email)
    document_id = await _seed_source_document(company_id, email=email)
    await _seed_minimal_valuation_financials(company_id, document_id)
    await _seed_financial_rows(company_id, document_id, [
        ("bs", "trade_debtors", "Trade debtors", "FY2025", 100_000),
        ("bs", "trade_creditors", "Trade creditors", "FY2025", 25_000),
    ])
    monkeypatch.setattr(main_module, "E2E_MODE", True)
    missing_premise = _complete_valuation_intake()
    missing_premise.pop("valuation_working_capital")
    rejected = await client.post("/wizard/report/generate", json={
        "company_id": company_id, "source_document_id": document_id,
        "report_type": "valuation_advisory", "intake_answers": missing_premise,
    })
    assert rejected.status_code == 422
    assert "documented forecast operating working-capital ratio" in rejected.json()["detail"]
    response = await client.post("/wizard/report/generate", json={
        "company_id": company_id, "source_document_id": document_id,
        "report_type": "valuation_advisory", "intake_answers": _complete_valuation_intake(),
    })
    assert response.status_code == 201, response.text
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        async with db.execute("SELECT status, content, error_message FROM reports WHERE id=?",
                              (response.json()["report_id"],)) as cur:
            status, content, error = await cur.fetchone()
    assert status == "done", error
    report = json.loads(content)
    report_text = json.dumps(report, ensure_ascii=False)
    assert "Documented estimate as at 2026-11-01" in report_text
    assert "Reviewed fictional operating balance budget." in report_text
