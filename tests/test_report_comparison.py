import json

import aiosqlite
import pytest

import main
from valuation import build_valuation_summary_table
from report_comparison import (
    NZD_REPORTING_NOTE, credit_comparison_sections, equity_changes, has_nzd_basis,
    valuation_comparison_rows,
)
from report_prompts import compute_bank_credit_figures


def test_valuation_comparison_rejects_duplicate_and_malformed_scenarios():
    table = build_valuation_summary_table(
        dcf_scenarios={scenario: {"enterprise_value": 1000} for scenario in ("low", "mid", "high")},
        enterprise_values={}, wacc_by_valuation_scenario_pct={"low": 12, "mid": 10, "high": 8},
        multiples_result={"enterprise_value_low": 1000, "enterprise_value_mid": 1000, "enterprise_value_high": 1000},
        gross_debt=10, cash=0, surplus_assets=0, illiquidity_discount=0.1,
    )
    sections = {"valuation_summary": {"table": table}}
    assert len(valuation_comparison_rows(sections)) == 6
    table["rows"].append(table["rows"][0].copy())
    with pytest.raises(ValueError, match="Duplicate"):
        valuation_comparison_rows(sections)
    table["rows"].pop()
    table["rows"].append(["DCF - midpoint", "incomplete"])
    with pytest.raises(ValueError, match="Invalid"):
        valuation_comparison_rows(sections)


def credit_content(amount=100000):
    figures = compute_bank_credit_figures([], {"amount_requested": amount, "loan_purpose": "Equipment"})
    sections = {"executive_summary": {}, "facilities_requested": {}}
    return main._compile_bank_credit_report_tables(sections, figures)


def test_credit_comparison_preserves_published_schedules_and_rejects_incomplete_tables():
    content = credit_content()
    comparison = credit_comparison_sections(content)
    assert comparison["screening"] == content["executive_summary"]["table"]
    assert comparison["facility"] == content["facilities_requested"]["table"]
    content["executive_summary"]["table"]["rows"].pop(0)
    with pytest.raises(ValueError):
        credit_comparison_sections(content)


@pytest.mark.asyncio
async def test_credit_comparison_requires_same_owned_released_business(client, fresh_all_db):
    owner = (await client.post("/auth/register", data={"email": "credit-compare@example.invalid", "password": "password123"})).json()["id"]
    async with aiosqlite.connect(main.DB_PATH) as db:
        async def company(name):
            return (await db.execute("INSERT INTO companies (name, exchange, user_id) VALUES (?, 'Private', ?)", (name, owner))).lastrowid
        business, other = await company("Credit Harbour"), await company("Other")
        async def report(company_id, kind, content):
            return (await db.execute("INSERT INTO reports (company_id, user_id, report_type, status, content) VALUES (?, ?, ?, 'done', ?)",
                                     (company_id, owner, kind, json.dumps(content)))).lastrowid
        first = await report(business, "bank_credit_paper", credit_content())
        second = await report(business, "bank_credit_paper", credit_content(200000))
        different = await report(other, "bank_credit_paper", credit_content())
        valuation = await report(business, "valuation_advisory", {})
        incomplete = await report(business, "bank_credit_paper", {})
        held = await report(business, "bank_credit_paper", credit_content())
        await db.execute("INSERT INTO pilot_reviews (report_id) VALUES (?)", (held,))
        await db.commit()
    async def compare(a, b):
        return await client.get("/wizard/report-comparison", params={"first": a, "second": b})
    response = await compare(first, second)
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    result = response.json()
    assert result["report_type"] == "bank_credit_paper"
    assert result["reports"][0]["credit_sections"] == credit_comparison_sections(credit_content())
    assert result["reports"][1]["credit_sections"] == credit_comparison_sections(credit_content(200000))
    assert (await compare(first, different)).status_code == 400
    assert (await compare(first, valuation)).status_code == 400
    assert (await compare(first, incomplete)).status_code == 422
    assert (await compare(first, held)).status_code == 403
    await client.post("/auth/register", data={"email": "other-credit-compare@example.invalid", "password": "password123"})
    assert (await compare(first, second)).status_code == 404


def test_equity_change_requires_explicit_basis_and_valid_published_values():
    sections = {key: {"narrative": NZD_REPORTING_NOTE} for key in ("financial_performance", "dcf_analysis")}
    assert has_nzd_basis(sections)
    assert not has_nzd_basis({"financial_performance": sections["financial_performance"]})
    assert not has_nzd_basis([])
    first = {"mid": ["input", "$-1,200"], "low": ["input", "Not available"]}
    second = {"mid": ["input", "$300"], "low": ["input", "$1"]}
    assert equity_changes(first, second, comparable_basis=True) == {"mid": 1500, "low": None}
    assert equity_changes(first, second, comparable_basis=False) is None
    assert equity_changes({"mid": ["$9,999,999,999,999,999"]}, {"mid": ["$0"]}, comparable_basis=True) == {"mid": None}
    assert equity_changes({"mid": ["$1,00"]}, {"mid": ["$0"]}, comparable_basis=True) == {"mid": None}


@pytest.mark.asyncio
async def test_comparison_preserves_report_rows_and_enforces_delivery_and_ownership(client, fresh_all_db):
    owner = (await client.post("/auth/register", data={"email": "compare-owner@example.com", "password": "password123"})).json()["id"]
    def content(amount, with_basis=True):
        value = float(amount.removeprefix("$"))
        table = build_valuation_summary_table(
            dcf_scenarios={scenario: {"enterprise_value": value} for scenario in ("low", "mid", "high")},
            enterprise_values={}, wacc_by_valuation_scenario_pct={"low": 12, "mid": 10, "high": 8},
            multiples_result={"enterprise_value_low": value, "enterprise_value_mid": value, "enterprise_value_high": value},
            gross_debt=10, cash=0, surplus_assets=0, illiquidity_discount=0.1,
        )
        sections = {"valuation_summary": {"table": table},
                    "financial_performance": {"narrative": "Financial history"},
                    "dcf_analysis": {"narrative": "DCF assumptions"}}
        if with_basis:
            main._append_report_currency_basis(sections, "valuation_advisory", {"ready": True, "currency": "NZD"})
        return json.dumps(sections)

    async with aiosqlite.connect(main.DB_PATH) as db:
        async def company(name):
            return (await db.execute("INSERT INTO companies (name, exchange, user_id) VALUES (?, 'Private', ?)", (name, owner))).lastrowid
        business, other = await company("Harbour"), await company("Other")
        async def report(company_id, amount, kind="valuation_advisory"):
            return (await db.execute("INSERT INTO reports (company_id, user_id, report_type, status, content) VALUES (?, ?, ?, 'done', ?)",
                                     (company_id, owner, kind, content(amount)))).lastrowid
        first, second = await report(business, "$100"), await report(business, "$200")
        await db.execute("INSERT INTO report_intake (report_id, answers) VALUES (?, ?)",
                         (first, json.dumps({"valuation_date": "2026-06-30", "valuation_purpose": "sale"})))
        different, credit, held = await report(other, "$100"), await report(business, "$100", "bank_credit_paper"), await report(business, "$100")
        await db.execute("INSERT INTO pilot_reviews (report_id) VALUES (?)", (held,))
        await db.commit()

    async def compare(a, b):
        return await client.get("/wizard/report-comparison", params={"first": a, "second": b})
    response = await compare(first, second)
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    assert response.json()["reports"][1]["rows"]["DCF - midpoint"][1] == "$200"
    assert response.json()["equity_change_nzd"]["DCF - midpoint"] == 90
    assert response.json()["reports"][0]["requested_valuation_date"] == "2026-06-30"
    assert response.json()["reports"][1]["requested_valuation_date"] is None
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute("UPDATE reports SET content=? WHERE id=?", (content("$200", with_basis=False), second))
        await db.commit()
    assert (await compare(first, second)).json()["equity_change_nzd"] is None
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute("UPDATE reports SET content=?, demo_mode=1 WHERE id=?", (content("$200"), second))
        await db.commit()
    assert (await compare(first, second)).json()["equity_change_nzd"] is None
    duplicate = json.loads(content("$200"))
    duplicate["valuation_summary"]["table"]["rows"].append(
        duplicate["valuation_summary"]["table"]["rows"][0].copy()
    )
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute("UPDATE reports SET content=? WHERE id=?", (json.dumps(duplicate), second))
        await db.commit()
    assert (await compare(first, second)).status_code == 422
    assert (await compare(first, first)).status_code == 400
    assert (await compare(first, different)).status_code == 400
    assert (await compare(first, credit)).status_code == 400
    assert (await compare(first, held)).status_code == 403
    await client.post("/auth/register", data={"email": "compare-other@example.com", "password": "password123"})
    assert (await compare(first, second)).status_code == 404
