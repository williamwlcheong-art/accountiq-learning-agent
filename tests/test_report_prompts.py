"""Unit tests for build_prompt() valuation_advisory branch (Phase 05.1)."""
import copy
import json
import sys
from pathlib import Path
import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from report_prompts import (
    build_prompt,
    compute_bank_credit_figures,
    TABLE_SECTIONS_BANK_CREDIT,
    TABLE_SECTIONS_VALUATION,
    SECTION_SCHEMAS,
    VALUATION_REQUIRED_SUBTABLE_SCHEDULE_KEYS,
    VALUATION_TABLE_SCHEDULE_KEYS,
)
from rule_extractor import rule_based_extract


def _sample_valuation_result():
    return {
        "research_brief": {
            "company_summary": "Acme Ltd is a NZ digital agency...",
            "sector_summary": "The NZ agency sector...",
            "comparable_transactions": "Recent NZ deals: ...",
            "risk_free_rate": 4.65, "erp": 5.94, "industry_beta": 1.08,
            "industry_category": "Software (System & Application)",
            "inflation_rate": 2.5,
            "sources": ["https://rbnz.govt.nz/...", "https://pages.stern.nyu.edu/~adamodar/.../totalbeta.html"],
        },
        "wacc_scenarios_pct": {"high": 13.5, "mid": 11.07, "low": 8.7},
        "dcf_scenarios": {
            "high": {"enterprise_value_dcf": 4000000},
            "mid": {"enterprise_value_dcf": 5000000},
            "low": {"enterprise_value_dcf": 6500000},
        },
        "illiquidity_discount": {"rate": 0.12, "ev_adjusted": {"high": 3520000, "mid": 4400000, "low": 5720000}},
        "normalised_ebitda": 850000,
        "revenues": 5200000,
        "gross_debt": 350000,
        "net_debt": 200000,
        "cash": 150000,
        "surplus_assets": 50000,
        "forecast_years": 5,
        "revenue_growth_pct": 8.0,
        "growth_assumption_source": "management_outlook_modest_growth",
        "terminal_growth_pct": 2.5,
        "depreciation_base": 120000,
        "maintenance_capex": 120000,
        "operating_working_capital": 260000,
        "working_capital_ratio_pct": 5.0,
        "working_capital_source": "extracted_operating_line_items",
        "executive_summary_table": {
            "headers": ["Indicative valuation", "High valuation", "Midpoint", "Low valuation"],
            "rows": [
                ["Enterprise value", "$3,520,000", "$4,400,000", "$5,720,000"],
                ["Less: net debt", "($200,000)", "($200,000)", "($200,000)"],
                ["Add: surplus assets", "$50,000", "$50,000", "$50,000"],
                ["Indicative equity value", "$3,370,000", "$4,250,000", "$5,570,000"],
            ],
        },
        "wacc_assumptions_table": {
            "headers": ["Component", "High valuation", "Midpoint", "Low valuation"],
            "rows": [
                ["Risk-free rate", "4.7%", "4.7%", "4.7%"],
                ["Equity risk premium", "5.9%", "5.9%", "5.9%"],
                ["Industry beta", "1.08", "1.08", "1.08"],
                ["Private-company WACC", "13.5%", "11.1%", "8.7%"],
                ["Illiquidity discount", "12.0%", "12.0%", "12.0%"],
            ],
        },
        "dcf_analysis_table": {
            "headers": ["DCF item", "High valuation", "Midpoint", "Low valuation"],
            "rows": [
                ["WACC", "13.5%", "11.1%", "8.7%"],
                ["Terminal growth", "2.5%", "2.5%", "2.5%"],
                ["Base revenue", "$5,200,000", "$5,200,000", "$5,200,000"],
                ["Normalised EBITDA", "$850,000", "$850,000", "$850,000"],
                ["Base depreciation", "$120,000", "$120,000", "$120,000"],
                ["Maintenance capex", "$120,000", "$120,000", "$120,000"],
                ["Operating working capital / revenue", "5.0%", "5.0%", "5.0%"],
                ["Enterprise value before illiquidity", "$4,000,000", "$5,000,000", "$6,500,000"],
                ["Illiquidity discount", "12.0%", "12.0%", "12.0%"],
                ["Adjusted enterprise value", "$3,520,000", "$4,400,000", "$5,720,000"],
            ],
        },
        "financial_performance_table": {
            "headers": ["Metric", "2023", "2024", "2025"],
            "rows": [
                ["Revenue", "$980,000", "$1,110,000", "$1,250,000"],
                ["Gross profit", "$588,000", "$682,600", "$787,500"],
                ["EBITDA", "$165,000", "$205,000", "$240,000"],
                ["Net profit after tax", "$105,000", "$128,000", "$150,000"],
            ],
        },
        "financial_ratio_table": {
            "headers": ["Ratio", "2023", "2024", "2025"],
            "rows": [
                ["Revenue growth", "Not available", "13.3%", "12.6%"],
                ["Gross margin", "60.0%", "61.5%", "63.0%"],
                ["EBITDA margin", "16.8%", "18.5%", "19.2%"],
                ["Net profit margin", "10.7%", "11.5%", "12.0%"],
            ],
        },
        "balance_sheet_summary_table": {
            "headers": ["Item", "Value", "Source / treatment"],
            "rows": [
                ["Fixed assets (net)", "$185,000", "Uploaded balance sheet where extracted."],
                ["Operating working capital", "$260,000", "Uploaded balance sheet: operating working-capital line items"],
                ["Cash and bank", "$150,000", "Uploaded balance sheet cash balance."],
                ["Interest-bearing debt", "$350,000", "Uploaded balance sheet borrowings where extracted."],
                ["Net debt", "$200,000", "Interest-bearing debt less cash and bank."],
                ["Surplus / non-operating assets", "$50,000", "Management-supplied surplus or non-operating asset amount."],
                ["Midpoint enterprise value", "$4,400,000", "AccountIQ-calculated DCF midpoint after the illiquidity adjustment."],
                ["Less: net debt", "($200,000)", "Enterprise value to equity value bridge."],
                ["Add: surplus assets", "$50,000", "Separately identified assets not required for normal operations."],
                ["Midpoint equity value", "$4,250,000", "Midpoint enterprise value less net debt plus surplus assets."],
            ],
        },
        "valuation_summary_table": {
            "headers": ["Method / scenario", "Scenario / input", "Enterprise value", "Illiquidity-adjusted EV", "Equity value"],
            "rows": [
                ["DCF - high valuation", "13.5% WACC", "$4,000,000", "$3,520,000", "$3,370,000"],
                ["DCF - midpoint", "11.1% WACC", "$5,000,000", "$4,400,000", "$4,250,000"],
                ["DCF - low valuation", "8.7% WACC", "$6,500,000", "$5,720,000", "$5,570,000"],
                ["Multiples - low", "3.50x EBITDA", "$2,975,000", "Not applied", "$2,825,000"],
                ["Multiples - midpoint", "4.75x EBITDA", "$4,037,500", "Not applied", "$3,887,500"],
                ["Multiples - high", "6.00x EBITDA", "$5,100,000", "Not applied", "$4,950,000"],
            ],
        },
        "multiples_crosscheck_table": {
            "headers": ["Input", "Low", "Mid", "High"],
            "rows": [
                ["EV/EBITDA multiple", "3.50x", "4.75x", "6.00x"],
                ["Normalised EBITDA", "$850,000", "$850,000", "$850,000"],
                ["Indicated enterprise value", "$2,975,000", "$4,037,500", "$5,100,000"],
            ],
        },
        "comparable_evidence_table": {
            "headers": ["Evidence / transaction", "Date", "Metric or multiple", "Relevance and limitations", "Source"],
            "rows": [
                [
                    "Recent NZ digital agency M&A evidence",
                    "2024",
                    "6.0x",
                    "Indicative public evidence; comparability depends on scale and terms.",
                    "Damodaran Online - https://pages.stern.nyu.edu/~adamodar/New_Home_Page/data.html",
                ],
            ],
        },
        "sources_table": {
            "headers": ["Source", "URL", "Supports / used for"],
            "rows": [
                [
                    "Reserve Bank of New Zealand",
                    "https://rbnz.govt.nz/...",
                    "Risk-free-rate and New Zealand macroeconomic context",
                ],
                [
                    "Damodaran Online",
                    "https://pages.stern.nyu.edu/~adamodar/.../totalbeta.html",
                    "Equity risk premium, beta, multiples and private-company valuation inputs",
                ],
            ],
        },
        "assumption_source_trail": {
            "headers": ["Assumption / input", "Value used", "Primary source", "Why it matters"],
            "rows": [
                ["Normalised EBITDA", "$850,000", "Uploaded financial statements plus management-confirmed earnings adjustments", "Earnings base"],
                ["Revenue and earnings growth", "8.0%", "Management outlook: modest growth", "Forecast driver"],
                ["WACC scenarios", "8.7% / 11.1% / 13.5%", "Public research: RBNZ and Damodaran", "Discount rate"],
            ],
        },
        "normalisation_schedule": {
            "headers": ["Label", "Amount ($)", "Rationale"],
            "rows": [
                ["Owner salary", "$50,000", "above market"],
                ["Normalised EBITDA", "$850,000", "Uploaded earnings basis plus the confirmed adjustments above."],
            ],
        },
        "forecast_cash_flow_schedule": {
            "headers": ["Mid-case forecast", "Year 1", "Year 2"],
            "rows": [
                ["Revenue", 5_616_000, 6_065_280],
                ["Free cash flow to firm", 610_000, 658_800],
            ],
        },
        "sensitivity_matrix": {
            "growth_rates_pct": [6.0, 8.0, 10.0],
            "wacc_by_valuation_scenario_pct": {"high": 8.7, "mid": 11.07, "low": 13.5},
            "adjusted_enterprise_value_rows": [
                {"growth_pct": 6.0, "high": 5000000, "mid": 4200000, "low": 3500000},
                {"growth_pct": 8.0, "high": 5720000, "mid": 4400000, "low": 3520000},
                {"growth_pct": 10.0, "high": 6400000, "mid": 4900000, "low": 3900000},
            ],
        },
        "sensitivity_table": {
            "headers": [
                "Growth assumption",
                "High valuation / 8.7% WACC",
                "Mid valuation / 11.1% WACC",
                "Low valuation / 13.5% WACC",
            ],
            "rows": [
                ["6.0%", "$5,000,000", "$4,200,000", "$3,500,000"],
                ["8.0% - base", "$5,720,000", "$4,400,000", "$3,520,000"],
                ["10.0%", "$6,400,000", "$4,900,000", "$3,900,000"],
            ],
        },
        "specific_risk_factors": {
            "headers": ["Specific risk factor", "Management input", "Valuation relevance", "Report treatment"],
            "rows": [
                ["Owner or key-person transition", "Responsibility is shared across leadership and team", "Continuity", "Confirm handover depth"],
                ["Customer concentration", "10% to 25%", "Retention risk", "Review contract terms"],
            ],
        },
        "multiples_result": {
            "multiple_low": 3.5,
            "multiple_mid": 4.75,
            "multiple_high": 6.0,
            "enterprise_value_low": 2975000,
            "enterprise_value_mid": 4037500,
            "enterprise_value_high": 5100000,
            "normalised_ebitda": 850000,
        },
    }


def test_build_prompt_valuation_includes_table_instruction():
    sys_p, usr = build_prompt(
        report_type="valuation_advisory",
        company_name="Acme Ltd", industry="Digital Agency", description="A NZ agency.",
        financial_rows=[],
        intake_answers={
            "normalisations": [{"label": "Owner salary", "amount": 50000, "rationale": "above market"}],
            "company_website": "https://acme.example",
            "public_source_urls": ["https://companies-register.companiesoffice.govt.nz/acme"],
            "valuation_purpose": "sale_or_transaction",
            "company_location": "Auckland, New Zealand",
            "owner_dependency": "shared",
            "customer_concentration": "10_to_25",
            "revenue_quality": "mixed",
            "revenue_outlook": "not_sure",
            "private_context": "A key contract renews next year.",
            "custom_growth_rate": 8.0,
            "rq_revenue_quality": "3",
            "rq_owner_dependency": "2",
            "legacy_free_text": "Please provide more information in a long valuation questionnaire.",
            "revenue_growth_rate": "7.5",
            "revenue_growth_cagr": "99.0",
            "forecast_horizon": "3 years",
            "terminal_growth_rate": "4.5",
            "wacc": "12.0",
        },
        management_team=[], ebitda_adjustments=[],
        valuation_result=_sample_valuation_result(),
    )
    assert (
        "Return a JSON object with exactly these keys (in this order): "
        f"{json.dumps(SECTION_SCHEMAS['valuation_advisory'])}"
    ) in sys_p
    for s in TABLE_SECTIONS_VALUATION:
        assert s in sys_p, f"system prompt missing table section name: {s}"
    assert "table" in sys_p and "narrative" in sys_p
    assert "Acme Ltd" in usr
    assert "Propellerhead and Marina Terrace indicative valuation report standard" in usr
    assert "Propellerhead/Bayleys" not in usr
    assert "Public Research Brief" in usr
    assert "OpenAI-researched" not in usr
    assert "DCF Scenarios" in usr or "dcf_scenarios" in usr
    assert "Owner salary" in usr
    assert '"maintenance_capex": 120000' in usr
    assert '"working_capital_ratio_pct": 5.0' in usr
    assert '"growth_assumption_source": "Management outlook: modest growth"' in usr
    assert '"working_capital_source": "Uploaded balance sheet: operating working-capital line items"' in usr
    assert "AccountIQ-Calculated Executive Valuation Snapshot" in usr
    assert '"executive_summary_table"' in usr
    assert '"Indicative equity value"' in usr
    assert "AccountIQ-Calculated WACC Assumptions Table" in usr
    assert '"wacc_assumptions_table"' in usr
    assert "AccountIQ-Calculated DCF Analysis Table" in usr
    assert '"dcf_analysis_table"' in usr
    assert "AccountIQ-Calculated Financial Performance Table" in usr
    assert "AccountIQ-Calculated Financial Ratio Table" in usr
    assert '"financial_performance_table"' in usr
    assert '"financial_ratio_table"' in usr
    assert "AccountIQ-Calculated Balance Sheet Summary and EV-to-Equity Bridge" in usr
    assert '"balance_sheet_summary_table"' in usr
    assert '"Midpoint equity value"' in usr
    assert "AccountIQ-Calculated Valuation Summary Table" in usr
    assert '"valuation_summary_table"' in usr
    assert '"Multiples - midpoint"' in usr
    assert "AccountIQ-Calculated Multiples Cross-check Table" in usr
    assert '"multiples_crosscheck_table"' in usr
    assert "AccountIQ-Calculated Comparable Evidence Table" in usr
    assert '"comparable_evidence_table"' in usr
    assert "Recent NZ digital agency M&A evidence" in usr
    assert "AccountIQ-Calculated Sources Table" in usr
    assert '"sources_table"' in usr
    assert '"Gross margin"' in usr
    assert '"12.6%"' in usr
    assert '"assumption_source_trail"' in usr
    assert "AccountIQ-Calculated Normalisation Schedule" in usr
    assert '"normalisation_schedule"' in usr
    assert '"Owner salary"' in usr
    assert "management-confirmed earnings adjustments" in usr
    private_intake_block = usr.split(
        "## Management Intake — Private Facts and Judgement\n", 1
    )[1].split("\n\n## Optional Expert Overrides", 1)[0]
    optional_overrides_block = usr.split(
        "## Optional Expert Overrides (collapsed advanced inputs; do not treat as required management questions)\n", 1
    )[1].split("\n\n## Management-Supplied Public Source Hints", 1)[0]
    source_hints_block = usr.split(
        "## Management-Supplied Public Source Hints (corroboration hints, not standalone proof)\n", 1
    )[1].split("\n\n## Earnings Review — Normalisation Schedule", 1)[0]
    normalised_source_hints_block = " ".join(source_hints_block.split())
    assert "- Valuation purpose: Prepare for a sale or transaction" in usr
    assert "- Main location: Auckland, New Zealand" not in private_intake_block
    assert "- Main location: Auckland, New Zealand" in source_hints_block
    assert "- Owner or key-person dependency: Responsibility is shared across leadership and team" in usr
    assert "- Largest-customer concentration: 10% to 25%" in usr
    assert "- Revenue predictability: A mix of recurring and one-off revenue" in usr
    assert "- Revenue outlook: No specific forecast provided; growth derived from uploaded financial history" in usr
    assert "- Other private context: A key contract renews next year." in usr
    assert "Specific supported annual revenue growth" not in private_intake_block
    assert "- Specific supported annual revenue growth: 8.0" in optional_overrides_block
    assert "sale_or_transaction" not in usr
    assert "10_to_25" not in usr
    assert "not_sure" not in usr
    assert "owner_outlook_modest_growth" not in usr
    assert "management_outlook_modest_growth" not in usr
    assert "rq_revenue_quality" not in usr
    assert "rq_owner_dependency" not in usr
    assert "legacy_free_text" not in usr
    assert "legacy" not in usr.lower()
    assert "long valuation questionnaire" not in usr
    assert "revenue growth rate: 7.5" not in usr.lower()
    assert "revenue_growth_cagr" not in usr
    assert "revenue growth cagr: 99.0" not in usr.lower()
    assert "forecast_horizon" not in usr
    assert "forecast horizon: 3 years" not in usr.lower()
    assert "terminal_growth_rate" not in usr
    assert "terminal growth rate: 4.5" not in usr.lower()
    assert '"wacc": "12.0"' not in usr
    assert "extracted_operating_line_items" not in usr
    assert '"forecast_cash_flow_schedule"' in usr
    assert "cash_flow_schedule" in usr
    assert "Mid-case forecast" in usr
    assert '"sensitivity_matrix"' in usr
    assert "AccountIQ-Calculated Sensitivity Analysis Table" in usr
    assert '"sensitivity_table"' in usr
    assert '"8.0% - base"' in usr
    assert '"specific_risk_factors"' in usr
    assert "specific_risk_factors" in usr
    assert "EBIT after tax plus depreciation" in usr
    assert "Management-Supplied Public Source Hints" in usr
    assert "Owner-Supplied Public Source Hints" not in usr
    assert "Owner Judgement" not in usr
    assert "required owner questions" not in usr
    assert "Earnings Review — Normalisation Schedule" in usr
    assert "User Intake — Normalisation Schedule" not in usr
    assert "Official website: https://acme.example" in usr
    assert "https://companies-register.companiesoffice.govt.nz/acme" in usr
    assert "Do not treat them as standalone proof" in normalised_source_hints_block
    assert "Any public fact included in the report must be supported by a source URL retained" in normalised_source_hints_block
    assert "0–1 scale" not in usr
    assert "risk-adjusted" not in usr.lower()
    assert "executive_summary" in sys_p
    assert "Preserve each tax line's source label and sign." in sys_p
    assert "sensitivity_and_risks" in sys_p
    assert "completed professional reports" in sys_p
    assert "completed report drafts" not in sys_p
    assert "executive_summary_table verbatim" in usr
    assert "using wacc_assumptions_table verbatim" in usr
    assert "using dcf_analysis_table verbatim" in usr
    assert "financial_ratio_analysis" in sys_p
    assert "using financial_performance_table verbatim" in usr
    assert "Preserve any Review source lines, Not comparable, Currency mismatch or Currency not identified cells" in usr
    assert "Describe an EBITDA margin only when the revenue and EBITDA source periods, durations and currencies are compatible" in usr
    assert "the source does not establish an expense or benefit" in usr
    assert "using financial_ratio_table verbatim" in usr
    assert "do not combine periods or conflicting caption aliases to fill gaps" in usr
    assert "Review source lines for conflicting captions" in usr
    assert "using balance_sheet_summary_table verbatim" in usr
    assert "using valuation_summary_table verbatim" in usr
    assert "using multiples_crosscheck_table verbatim" in usr
    assert "using sensitivity_table verbatim" in usr
    assert "using comparable_evidence_table verbatim" in usr
    assert "using sources_table verbatim" in usr
    assert 'Each row\'s "Supports / used for" text must explain' in usr
    assert 'do not use generic labels such as "website", "source", "online reference"' in usr
    assert 'vague status words such as "covered"' in usr
    assert "comparable_evidence" in sys_p
    assert "general_principles" in sys_p
    assert "glossary" in sys_p
    assert "sources" in sys_p
    assert "readers, management and market participants should think about risk and uncertainty" in usr
    assert "prospective buyer may assess risk" not in usr
    assert "specific to an SME owner" not in usr
    assert "plain-English, management-friendly language" in usr
    assert "owner-friendly language" not in usr
    assert "Python-Built" not in usr
    assert "Python-Computed" not in usr
    assert "Python-computed" not in usr
    assert "Finished-report discipline" in usr
    assert "not a questionnaire or request for more information" in usr
    assert "Do not ask management, the user or client to provide more documents" in usr
    assert "Do not ask the owner, user or client" not in usr
    assert "Do not introduce extra required valuation questions" in usr
    assert "All figures in the structured blocks above are AccountIQ-calculated" in usr


def test_build_prompt_valuation_suppresses_legacy_addbacks_when_wizard_review_present():
    valuation_result = _sample_valuation_result()
    valuation_result["normalisation_schedule"] = {
        "headers": ["Label", "Amount ($)", "Rationale"],
        "rows": [
            [
                "No adjustments confirmed",
                "$0",
                "The earnings review did not identify genuine one-off, owner-specific or non-operating items for this upload.",
            ],
            [
                "Normalised EBITDA",
                "$850,000",
                "Uploaded earnings basis plus the confirmed adjustments above.",
            ],
        ],
    }
    _, usr = build_prompt(
        report_type="valuation_advisory",
        company_name="Acme Ltd", industry="Digital Agency", description="A NZ agency.",
        financial_rows=[],
        intake_answers={
            "normalisations": [],
            "valuation_purpose": "understand_value",
            "owner_dependency": "shared",
            "customer_concentration": "10_to_25",
            "revenue_quality": "mixed",
            "revenue_outlook": "steady",
        },
        management_team=[],
        ebitda_adjustments=[
            {
                "label": "Stale owner salary adjustment",
                "amount": 999999,
                "rationale": "Old company-level adjustment",
            }
        ],
        valuation_result=valuation_result,
    )

    assert "earnings-review schedule below is authoritative" in usr
    assert "No normalisation items provided." in usr
    assert "No adjustments confirmed" in usr
    assert "Stale owner salary adjustment" not in usr
    assert "999,999" not in usr
    assert "Old company-level adjustment" not in usr


def test_build_prompt_valuation_requires_valuation_result():
    with pytest.raises(ValueError, match="valuation_result is required"):
        build_prompt(
            report_type="valuation_advisory", company_name="A", industry="", description="",
            financial_rows=[], intake_answers={}, management_team=[], ebitda_adjustments=[],
            valuation_result=None,
        )


@pytest.mark.parametrize("purchase,expected,status", [
    (300_000, "$0", "Balanced"),
    (310_000, "$-10,000", "Funding gap"),
    (290_000, "$10,000", "Surplus"),
    (300_000.25, "$-0.25", "Funding gap"),
])
def test_credit_sources_and_uses_reconcile_only_confirmed_cash_uses(purchase, expected, status):
    answers = {
        "loan_purpose": "Acquisition and refinancing", "amount_requested": 250_000,
        "proposed_term_years": 5, "conservative_funding_cost_pct": 8,
        "lvr_percent": 60, "security_package": "general_security",
        "transaction_value": 900_000, "purchase_consideration": purchase,
        "refinance_amount": 20_000, "transaction_costs": 10_000,
        "working_capital_buffer": 5_000, "equity_contribution": 85_000,
        "sponsor_bridge_amount": 0,
    }
    rows = compute_bank_credit_figures([], answers)["sources_and_uses_table"]["rows"]
    result = next(row for row in rows if row[0] == "Sources less uses")
    assert result[1:4] == [expected, "Reconciliation", status]
    assert next(row for row in rows if row[0] == "Refinance existing debt")[3] == "Not allocated"
    assert next(row for row in rows if row[0] == "Purchase price / asset value for LVR")[1] == "$900,000"
    del answers["sponsor_bridge_amount"]
    incomplete = compute_bank_credit_figures([], answers)["sources_and_uses_table"]["rows"]
    assert not any(row[0] == "Sources less uses" for row in incomplete)
    assert "separate bridge funding" in next(row[4] for row in incomplete if row[0] == "Funding reconciliation")


def test_compute_bank_credit_figures_includes_balance_sheet_strength_and_debt_capacity():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "revenue", "statement": "pnl", "values": {"2024": 900000, "2025": 1000000}},
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"2024": 180000, "2025": 240000}},
            {"canonical_key": "net_profit", "statement": "pnl", "values": {"2024": 110000, "2025": 150000}},
            {"canonical_key": "cash_and_bank", "statement": "bs", "values": {"2025": 95000}},
            {"canonical_key": "trade_debtors", "statement": "bs", "values": {"2025": 210000}},
            {"canonical_key": "inventory", "statement": "bs", "values": {"2025": 65000}},
            {"canonical_key": "total_current_assets", "statement": "bs", "values": {"2025": 370000}},
            {"canonical_key": "fixed_assets_net", "statement": "bs", "values": {"2025": 185000}},
            {"canonical_key": "trade_creditors", "statement": "bs", "values": {"2025": 155000}},
            {"canonical_key": "other_current_liab", "statement": "bs", "values": {"2025": 45000}},
            {"canonical_key": "short_term_debt", "statement": "bs", "values": {"2025": 60000}},
            {"canonical_key": "total_current_liab", "statement": "bs", "values": {"2025": 260000}},
            {"canonical_key": "long_term_debt", "statement": "bs", "values": {"2025": 100000}},
            {"canonical_key": "shareholders_equity", "statement": "bs", "values": {"2025": 430000}},
        ],
        {
            "loan_purpose": "Fleet expansion",
            "amount_requested": 250000,
            "proposed_term_years": 5,
            "conservative_funding_cost_pct": 8.5,
            "lvr_percent": 60,
            "security_package": "fleet_and_property",
            "security_value": 450000,
            "repayment_profile": "principal_and_interest",
        },
    )

    assert figures["requested_facility_summary"]["amount_requested"] == "$250,000"
    assert figures["requested_facility_summary"]["calculated_lvr"] == "55.6%"
    assert figures["balance_sheet_strength"]["accounts_receivable"] == "$210,000"
    assert figures["balance_sheet_strength"]["stock_inventory"] == "$65,000"
    assert figures["balance_sheet_strength"]["fixed_assets"] == "$185,000"
    assert figures["balance_sheet_strength"]["ntoa"] == "$260,000"
    constraints = {row["constraint"]: row for row in figures["debt_capacity_table"]}
    assert constraints["Collateral / LVR limit"]["supportable_debt"] == "$270,000"
    assert constraints["Balance-sheet / NTOA support"]["supportable_debt"] == "$195,000"
    assert figures["binding_constraint"] == "Balance-sheet / NTOA support"
    assert figures["facility_terms_table"]["rows"]
    assert figures["sources_and_uses_table"]["headers"] == [
        "Uses",
        "Amount",
        "Sources",
        "Amount",
        "Credit comment",
    ]
    assert figures["security_analysis_table"]["rows"]
    assert figures["credit_metrics_table"]["rows"]
    assert any(
        row[0] == "Gross screening debt ceiling"
        and "not additional borrowing capacity" in row[3]
        for row in figures["credit_metrics_table"]["rows"]
    )
    assert figures["financial_trend_table"]["rows"][-1][0] == "2025"
    assert figures["amortisation_profile_table"]["rows"][0][0] == "Year 1"
    assert figures["proposed_covenants_table"]["rows"]
    assert figures["key_risks_mitigants_table"]["rows"]
    assert figures["conditions_precedent_table"]["rows"]


def test_bank_credit_tables_disclose_lease_liabilities_grouped_with_borrowings():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2026": 200_000}},
            {"canonical_key": "cash_and_bank", "statement": "bs", "values": {"FY2026": 50_000}},
            {
                "canonical_key": "short_term_debt",
                "statement": "bs",
                "values": {"FY2026": 10_000},
                "source_labels": {"FY2026": "Loans and borrowings; Lease liabilities"},
            },
            {
                "canonical_key": "long_term_debt",
                "statement": "bs",
                "values": {"FY2026": 40_000},
                "source_labels": {"FY2026": "Loans and borrowings; Lease liabilities"},
            },
        ],
        {},
    )

    debt_rows = {row[0]: row for row in figures["balance_sheet_strength_table"]["rows"]}
    assert "include lease liabilities" in debt_rows["Gross interest-bearing debt"][3]
    assert "Confirm the loan/lease split" in debt_rows["Short-term debt"][3]
    assert "lease liabilities" in figures["coverage_scope_note"].lower()
    assert "Existing classified debt" in {
        row[0] for row in figures["credit_metrics_table"]["rows"]
    }


def test_bank_credit_balance_sheet_table_reports_intangible_biological_assets_and_reconciliation():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2026": 200_000}},
            {"canonical_key": "fixed_assets_net", "statement": "bs", "values": {"FY2026": 29_063_000}},
            {"canonical_key": "right_of_use_assets", "statement": "bs", "values": {"FY2026": 8_799_000}},
            {"canonical_key": "intangible_assets", "statement": "bs", "values": {"FY2026": 225_000}},
            {"canonical_key": "biological_assets", "statement": "bs", "values": {"FY2026": 1_668_000}},
            {"canonical_key": "other_noncurrent_assets", "statement": "bs", "values": {"FY2026": 561_000}},
            {"canonical_key": "total_noncurrent_assets", "statement": "bs", "values": {"FY2026": 40_316_000}},
        ],
        {},
        balance_sheet_review={
            "periods": [{
                "period": "FY2026",
                "period_label": "As at 30 June 2026",
                "checks": [{
                    "name": "Non-current asset components",
                    "status": "reconciled",
                    "difference": 0,
                }],
            }],
            "warnings": [],
        },
    )

    rows = {row[0]: row for row in figures["balance_sheet_strength_table"]["rows"]}
    assert rows["Intangible assets and goodwill"][1] == "$225,000"
    assert rows["Biological assets"][1] == "$1,668,000"
    assert rows["Non-current asset components check"][1] == "Reconciled within 1%"


def test_credit_paper_discloses_noncurrent_asset_variance_within_tolerance():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2026": 200_000}},
            {"canonical_key": "total_noncurrent_assets", "statement": "bs", "values": {"FY2026": 100_000}},
        ],
        {},
        balance_sheet_review={
            "periods": [{"period": "FY2026", "checks": [{
                "name": "Non-current asset components", "status": "reconciled", "difference": 500,
            }]}],
            "warnings": ["FY2026: reported non-current assets less extracted components differ by $500 within the 1% review tolerance."],
        },
    )
    rows = {row[0]: row for row in figures["balance_sheet_strength_table"]["rows"]}
    assert rows["Non-current asset components check"][1] == "Review variance $500"
    assert "within the 1% review tolerance" in rows["Non-current asset components check"][3]


def test_coverage_sensitivity_uses_compact_ebitda_values():
    figures = compute_bank_credit_figures(
        [{"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2026": 23_010_000}}],
        {
            "amount_requested": 250_000,
            "proposed_term_years": 5,
            "conservative_funding_cost_pct": 8.5,
            "lvr_percent": 60,
        },
    )

    assert figures["coverage_table"][0]["ebitda"] == "$23.010m"


def test_interest_only_then_amortising_profile_models_the_io_period_and_later_principal():
    figures = compute_bank_credit_figures(
        [{"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 300_000}}],
        {
            "loan_purpose": "Equipment purchase",
            "amount_requested": 300_000,
            "proposed_term_years": 5,
            "conservative_funding_cost_pct": 8,
            "lvr_percent": 60,
            "security_package": "fleet",
            "repayment_profile": "interest_only_then_amortising",
            "interest_only_period_years": 2,
        },
    )

    facility = figures["requested_facility_summary"]
    assert facility["annual_principal"] == "$100,000"
    assert facility["interest_only_period"] == "2.0 years"
    assert facility["supportable_debt"] == "$518,433"
    assert figures["coverage_table"][0]["case"] == "Year 1 interest-only period"
    assert figures["coverage_table"][0]["annual_principal"] == "$0"
    assert figures["coverage_table"][1]["case"] == "First amortising year — base case"
    assert figures["coverage_table"][1]["annual_principal"] == "$100,000"
    assert figures["coverage_table"][1]["dscr"] == "2.42x"
    schedule = figures["amortisation_profile_table"]["rows"]
    assert [row[2] for row in schedule] == ["$0", "$0", "$100,000", "$100,000", "$100,000"]
    assert [row[4] for row in schedule] == ["$300,000", "$300,000", "$200,000", "$100,000", "$0"]


@pytest.mark.parametrize(
    ("ebitda", "downside_10", "downside_20", "coverage_10", "coverage_20"),
    [
        (-100_000, "($0.110m)", "($0.120m)", "-1.31x", "-1.43x"),
        (0, "$0.000m", "$0.000m", "0.00x", "0.00x"),
        (100_000, "$0.090m", "$0.080m", "1.07x", "0.95x"),
        (None, "Not available", "Not available", "N/M", "N/M"),
    ],
)
def test_credit_downside_never_improves_an_ebitda_loss(
    ebitda, downside_10, downside_20, coverage_10, coverage_20,
):
    from main import _compile_bank_credit_report_tables, _demo_report_content_from_inputs, _validate_generated_report_content

    rows = [{"canonical_key": "revenue", "statement": "pnl", "values": {"FY2025": 1_000_000}}]
    if ebitda is not None:
        rows.append({"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": ebitda}})
    intake = {"amount_requested": 300_000, "proposed_term_years": 5,
              "conservative_funding_cost_pct": 8, "repayment_profile": "principal_and_interest"}
    figures = compute_bank_credit_figures(rows, intake)
    cases = {row["case"]: row for row in figures["coverage_table"]}
    assert cases["EBITDA downside -10%"]["ebitda"] == downside_10
    assert cases["EBITDA downside -20%"]["ebitda"] == downside_20
    assert cases["EBITDA downside -10%"]["dscr"] == coverage_10
    assert cases["EBITDA downside -20%"]["dscr"] == coverage_20
    if ebitda is not None and ebitda <= 0:
        assert "absolute base amount" in figures["coverage_scope_note"]
    content = _demo_report_content_from_inputs(
        report_type="bank_credit_paper", company_name="Fictional Ltd", financial_rows=rows,
        valuation_result=None, bank_credit_figures=figures, credit_research_brief={}, intake_answers=intake,
    )
    _compile_bank_credit_report_tables(content, figures)
    table = content["coverage_and_sensitivity"]["table"]
    assert any(row[0] == "EBITDA downside -10%" and row[1] == downside_10 for row in table["rows"])
    assert any(row[0] == "EBITDA downside -20%" and row[1] == downside_20 for row in table["rows"])
    if ebitda is not None and ebitda <= 0:
        note = figures["ebitda_downside_basis_note"]
        content["coverage_and_sensitivity"]["narrative"] = "Credit review."
        _compile_bank_credit_report_tables(content, figures)
        _compile_bank_credit_report_tables(content, figures)
        assert content["coverage_and_sensitivity"]["narrative"].count(note) == 1
        content["coverage_and_sensitivity"]["narrative"] = "Credit review without the stress basis."
        with pytest.raises(ValueError, match="absolute-base disclosure"):
            _validate_generated_report_content(content, "bank_credit_paper", bank_credit_figures=figures)


def test_credit_coverage_preserves_small_ebitda_amounts():
    rows = [{"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 125.50}}]
    figures = compute_bank_credit_figures(rows, {
        "amount_requested": 1000, "proposed_term_years": 5,
        "conservative_funding_cost_pct": 8,
    })
    assert figures["coverage_table"][0]["ebitda"] == "$0.0001255m"


def test_credit_funding_gap_is_visible_in_html_and_pdf(tmp_path):
    import pdfplumber
    from main import _compile_bank_credit_report_tables, _demo_report_content_from_inputs, _render_report_sections_html
    from report_rendering import write_report_pdf

    rows = [{"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 100_000}}]
    intake = {
        "loan_purpose": "Acquisition", "amount_requested": 250_000, "proposed_term_years": 5,
        "conservative_funding_cost_pct": 8, "purchase_consideration": 300_000.25,
        "refinance_amount": 20_000, "transaction_costs": 10_000,
        "working_capital_buffer": 5_000, "equity_contribution": 85_000, "sponsor_bridge_amount": 0,
    }
    figures = compute_bank_credit_figures(rows, intake)
    content = _demo_report_content_from_inputs(
        report_type="bank_credit_paper", company_name="Fictional Ltd", financial_rows=rows,
        valuation_result=None, bank_credit_figures=figures, credit_research_brief={}, intake_answers=intake,
    )
    _compile_bank_credit_report_tables(content, figures)
    section = {"sources_and_uses": content["sources_and_uses"]}
    html = _render_report_sections_html(section, list(section), "bank_credit_paper")
    output = tmp_path / "credit-funding.pdf"
    write_report_pdf(
        output, company_name="Fictional Ltd", report_label="Bank Credit Paper", report_type="bank_credit_paper",
        sections=section, section_order=list(section), section_titles={"sources_and_uses": "Sources and uses"},
        report_id=1, generated_at="2026-12-18",
    )
    with pdfplumber.open(output) as pdf:
        pdf_text = " ".join(" ".join(page.extract_text() or "" for page in pdf.pages).split())
    for rendered in (html, pdf_text):
        assert "Sources less uses" in rendered
        assert "Funding gap" in rendered
        assert "$-0.25" in rendered


def test_credit_loss_downside_is_visible_in_html_and_pdf(tmp_path):
    import pdfplumber
    from main import _compile_bank_credit_report_tables, _demo_report_content_from_inputs, _render_report_sections_html
    from report_rendering import write_report_pdf

    rows = [
        {"canonical_key": "revenue", "statement": "pnl", "values": {"FY2025": 1_000_000}},
        {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": -100_000}},
    ]
    intake = {"amount_requested": 300_000, "proposed_term_years": 5,
              "conservative_funding_cost_pct": 8, "repayment_profile": "principal_and_interest"}
    figures = compute_bank_credit_figures(rows, intake)
    content = _demo_report_content_from_inputs(
        report_type="bank_credit_paper", company_name="Fictional Ltd", financial_rows=rows,
        valuation_result=None, bank_credit_figures=figures, credit_research_brief={}, intake_answers=intake,
    )
    _compile_bank_credit_report_tables(content, figures)
    section = {"coverage_and_sensitivity": content["coverage_and_sensitivity"]}
    html = _render_report_sections_html(section, list(section), "bank_credit_paper")
    output = tmp_path / "credit-loss.pdf"
    write_report_pdf(
        output, company_name="Fictional Ltd", report_label="Bank Credit Paper", report_type="bank_credit_paper",
        sections=section, section_order=list(section), section_titles={"coverage_and_sensitivity": "Coverage"},
        report_id=1, generated_at="2026-12-16",
    )
    with pdfplumber.open(output) as pdf:
        pdf_text = " ".join(" ".join(page.extract_text() or "" for page in pdf.pages).split())
    for rendered in (html, pdf_text):
        assert "absolute base amount" in rendered
        assert "-1.31x" in rendered
        assert "-1.43x" in rendered


def test_credit_stress_methodology_does_not_authorise_other_narrative_figures():
    from main import _validate_bank_credit_narrative_figures

    figures = compute_bank_credit_figures(
        [{"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": -100_000}}],
        {"amount_requested": 300_000, "proposed_term_years": 5, "conservative_funding_cost_pct": 8},
    )
    note = figures["ebitda_downside_basis_note"]
    _validate_bank_credit_narrative_figures({"executive_summary": {"narrative": note}}, figures)
    with pytest.raises(ValueError, match="unsupported financial figure"):
        _validate_bank_credit_narrative_figures(
            {"executive_summary": {"narrative": note + " Revenue growth is 99.9%."}}, figures
        )


def test_interest_only_profile_discloses_unmodelled_maturity_balloon():
    figures = compute_bank_credit_figures(
        [{"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 300_000}}],
        {
            "loan_purpose": "Equipment purchase",
            "amount_requested": 300_000,
            "proposed_term_years": 5,
            "conservative_funding_cost_pct": 8,
            "lvr_percent": 60,
            "security_package": "fleet",
            "repayment_profile": "interest_only",
        },
    )

    schedule = figures["amortisation_profile_table"]["rows"]
    assert figures["requested_facility_summary"]["interest_only_period"] == "5.0 years (full term)"
    assert schedule[-1][0] == "At maturity — balloon principal due"
    assert schedule[-1][2] == "$300,000"
    assert "balloon principal" in figures["coverage_scope_note"].lower()


def test_long_staged_credit_schedule_includes_amortisation_and_maturity(tmp_path):
    figures = compute_bank_credit_figures([], {
        "amount_requested": 300_000, "proposed_term_years": 30,
        "conservative_funding_cost_pct": 8, "repayment_profile": "interest_only_then_amortising",
        "interest_only_period_years": 20,
    })
    rows = figures["amortisation_profile_table"]["rows"]
    assert len(rows) == 30
    assert rows[19][:5] == ["Year 20", "$300,000", "$0", "$24,000", "$300,000"]
    assert rows[20][:5] == ["Year 21", "$300,000", "$30,000", "$24,000", "$270,000"]
    assert rows[29][:5] == ["Year 30", "$30,000", "$30,000", "$2,400", "$0"]
    import pdfplumber
    from report_rendering import write_report_pdf
    section = {"coverage_and_sensitivity": {
        "narrative": "Illustrative proposed-facility schedule.",
        "amortisation_profile_table": figures["amortisation_profile_table"],
    }}
    output = tmp_path / "long-credit.pdf"
    write_report_pdf(output, company_name="Fictional Ltd", report_label="Bank Credit Paper",
                     report_type="bank_credit_paper", intake_answers={}, sections=section,
                     section_order=list(section), section_titles={"coverage_and_sensitivity": "Coverage"},
                     report_id=1, generated_at="2026-12-18")
    with pdfplumber.open(output) as pdf:
        text = " ".join(" ".join(page.extract_text() or "" for page in pdf.pages).split())
    assert "Year 21" in text and "Year 30" in text


def test_long_interest_only_schedule_places_balloon_after_final_year():
    figures = compute_bank_credit_figures([], {
        "amount_requested": 300_000, "proposed_term_years": 15,
        "conservative_funding_cost_pct": 8, "repayment_profile": "interest_only",
    })
    rows = figures["amortisation_profile_table"]["rows"]
    assert len(rows) == 16
    assert rows[-2][:5] == ["Year 15", "$300,000", "$0", "$24,000", "$300,000"]
    assert rows[-1][0:3] == ["At maturity — balloon principal due", "$300,000", "$300,000"]


@pytest.mark.parametrize("term,profile,first_service,first_interest,second_interest", [
    (0.25, "principal_and_interest", "$306,000", "$6,000", None),
    (0.25, "interest_only", "$6,000", "$6,000", None),
    (1.5, "principal_and_interest", "$224,000", "$24,000", "$4,000"),
])
def test_fractional_credit_terms_prorate_scheduled_interest_and_first_year_service(
    term, profile, first_service, first_interest, second_interest
):
    figures = compute_bank_credit_figures([], {
        "amount_requested": 300_000, "proposed_term_years": term,
        "conservative_funding_cost_pct": 8, "repayment_profile": profile,
    })
    assert figures["requested_facility_summary"]["year_one_debt_service"] == first_service
    rows = figures["amortisation_profile_table"]["rows"]
    assert rows[0][3] == first_interest
    if second_interest:
        assert rows[1][3] == second_interest
    if profile == "interest_only":
        assert rows[-1][0] == "At maturity — balloon principal due"
        assert rows[-1][2] == "$300,000"
    assert figures["requested_facility_summary"]["term"] == f"{term:g} years"


def test_staged_repayment_claims_map_year_one_and_amortising_year_separately():
    from main import _credit_semantic_metric_value

    figures = compute_bank_credit_figures(
        [{"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 300_000}}],
        {
            "amount_requested": 300_000,
            "proposed_term_years": 5,
            "conservative_funding_cost_pct": 8,
            "repayment_profile": "interest_only_then_amortising",
            "interest_only_period_years": 2,
        },
    )

    assert _credit_semantic_metric_value(
        "annual_debt_service", figures, "Year 1 annual debt service is $24,000."
    ) == ("money", 24_000)
    assert _credit_semantic_metric_value(
        "annual_debt_service", figures, "First amortising year debt service is $124,000."
    ) == ("money", 124_000)
    assert _credit_semantic_metric_value(
        "base_dscr", figures, "First amortising year base coverage is 2.42x."
    ) == ("multiple", "2.42x")


def test_credit_historical_ratio_table_uses_matched_model_inputs_and_compiles_verbatim():
    from main import _evidence_mode_report_content_from_inputs, _validate_generated_report_content

    financial_rows = [
        {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 200_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
        {"statement": "bs", "canonical_key": "total_debt", "values": {"FY2025": 100_000}, "period_labels": {"FY2025": "As at 31 March 2025"}, "currency": "NZD"},
        {"statement": "bs", "canonical_key": "cash_and_bank", "values": {"FY2025": 20_000}, "period_labels": {"FY2025": "As at 31 March 2025"}, "currency": "NZD"},
        {"statement": "cf", "canonical_key": "operating_cashflow", "values": {"FY2025": 80_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
    ]
    figures = compute_bank_credit_figures(
        financial_rows,
        {"amount_requested": 100_000, "proposed_term_years": 5, "conservative_funding_cost_pct": 8.0},
    )
    rows = {
        row[0]: row
        for row in figures["historical_credit_ratio_table"]["rows"]
    }

    assert rows["Gross debt / EBITDA"][1:3] == ["Year ended 31 March 2025", "0.50x"]
    assert rows["Net debt / EBITDA"][1:3] == ["Year ended 31 March 2025", "0.40x"]
    assert rows["Operating cash flow / EBITDA"][1:3] == ["Year ended 31 March 2025", "0.40x"]
    assert "not DSCR" in rows["Operating cash flow / EBITDA"][3]
    assert rows["Historical DSCR"][1:3] == ["Not available", "Not calculated"]
    assert "do not establish both comparable historical cash available" in rows["Historical DSCR"][3]
    assert "separate screening measure" in rows["Historical DSCR"][3]

    content = _evidence_mode_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Matched Ratio Test Limited",
        financial_rows=financial_rows,
        valuation_result=None,
        bank_credit_figures=figures,
        research_brief={},
        intake_answers={},
    )
    section = content["coverage_and_sensitivity"]
    assert section["historical_credit_ratio_table"] == figures["historical_credit_ratio_table"]
    _validate_generated_report_content(content, "bank_credit_paper", bank_credit_figures=figures)

    changed_content = copy.deepcopy(content)
    changed_content["coverage_and_sensitivity"]["historical_credit_ratio_table"] = {
        **figures["historical_credit_ratio_table"],
        "rows": [["Gross debt / EBITDA", "FY2025", "9.99x", "Changed value"]],
    }
    with pytest.raises(ValueError, match="Python-computed historical_credit_ratio_table"):
        _validate_generated_report_content(
            changed_content,
            "bank_credit_paper",
            bank_credit_figures=figures,
        )


def test_credit_compilation_subtracts_source_labelled_tax_benefit_in_derived_ebitda():
    financial_rows = [
        {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2026": 300_000},
         "period_labels": {"FY2026": "Year ended 31 March 2026"},
         "source_labels": {"FY2026": "Revenue"}, "currency": "NZD"},
        {"statement": "pnl", "canonical_key": "net_profit", "values": {"FY2026": 110_000},
         "period_labels": {"FY2026": "Year ended 31 March 2026"},
         "source_labels": {"FY2026": "Net profit after tax"}, "currency": "NZD"},
        {"statement": "pnl", "canonical_key": "tax", "values": {"FY2026": 10_000},
         "period_labels": {"FY2026": "Year ended 31 March 2026"},
         "source_labels": {"FY2026": "Income tax benefit"}, "currency": "NZD"},
        {"statement": "pnl", "canonical_key": "interest_expense", "values": {"FY2026": 0},
         "period_labels": {"FY2026": "Year ended 31 March 2026"},
         "source_labels": {"FY2026": "Interest expense"}, "currency": "NZD"},
        {"statement": "pnl", "canonical_key": "depreciation", "values": {"FY2026": 10_000},
         "period_labels": {"FY2026": "Year ended 31 March 2026"},
         "source_labels": {"FY2026": "Depreciation"}, "currency": "NZD"},
        {"statement": "bs", "canonical_key": "total_debt", "values": {"FY2026": 220_000},
         "period_labels": {"FY2026": "As at 31 March 2026"}, "currency": "NZD"},
        {"statement": "bs", "canonical_key": "cash_and_bank", "values": {"FY2026": 0},
         "period_labels": {"FY2026": "As at 31 March 2026"}, "currency": "NZD"},
    ]

    figures = compute_bank_credit_figures(financial_rows, {})
    rows = {row[0]: row for row in figures["historical_credit_ratio_table"]["rows"]}

    # The $10k tax benefit is already in net profit. EBITDA is $110k, not
    # $130k, so $220k debt / EBITDA is 2.00x.
    assert rows["Gross debt / EBITDA"][2] == "2.00x"
    from main import _evidence_mode_report_content_from_inputs

    content = _evidence_mode_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Tax Benefit Bridge Limited",
        financial_rows=financial_rows,
        valuation_result=None,
        bank_credit_figures=figures,
        research_brief={},
        intake_answers={},
    )
    assert (
        content["coverage_and_sensitivity"]["historical_credit_ratio_table"]
        == figures["historical_credit_ratio_table"]
    )


def test_credit_historical_ratios_flag_date_and_currency_mismatches():
    date_mismatch = compute_bank_credit_figures(
        [
            {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 200_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
            {"statement": "bs", "canonical_key": "total_debt", "values": {"FY2025": 100_000}, "period_labels": {"FY2025": "As at 31 December 2025"}, "currency": "NZD"},
            {"statement": "bs", "canonical_key": "cash_and_bank", "values": {"FY2025": 20_000}, "period_labels": {"FY2025": "As at 31 December 2025"}, "currency": "NZD"},
        ],
        {},
    )
    date_rows = {row[0]: row for row in date_mismatch["historical_credit_ratio_table"]["rows"]}
    assert date_rows["Gross debt / EBITDA"][2] == "Not comparable"
    assert date_rows["Net debt / EBITDA"][2] == "Not comparable"

    currency_mismatch = compute_bank_credit_figures(
        [
            {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 200_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
            {"statement": "bs", "canonical_key": "total_debt", "values": {"FY2025": 100_000}, "period_labels": {"FY2025": "As at 31 March 2025"}, "currency": "USD"},
        ],
        {},
    )
    currency_rows = {row[0]: row for row in currency_mismatch["historical_credit_ratio_table"]["rows"]}
    assert currency_rows["Gross debt / EBITDA"][2] == "Not available"
    assert "period and currency" in currency_rows["Gross debt / EBITDA"][3]


def test_credit_financial_trend_withholds_margin_when_revenue_aliases_conflict():
    figures = compute_bank_credit_figures(
        [
            {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2025": 1_000_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
            {"statement": "pnl", "canonical_key": "sales", "values": {"FY2025": 800_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
            {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 200_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
            {"statement": "pnl", "canonical_key": "net_profit", "values": {"FY2025": 100_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
        ],
        {},
    )

    row = figures["financial_trend_table"]["rows"][0]
    assert row[1] == "Review source lines"
    assert row[2] == "$200,000"
    assert row[4] == "Review source lines"
    from main import _evidence_mode_report_content_from_inputs

    compiled = _evidence_mode_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Revenue Alias Review Limited",
        financial_rows=[],
        valuation_result=None,
        bank_credit_figures=figures,
        research_brief={},
        intake_answers={},
    )
    assert compiled["financial_performance_forecast"]["table"]["rows"][0] == row


def test_credit_financial_trend_does_not_repeat_source_period_label():
    source_period = "Year ended 31 March 2026"
    figures = compute_bank_credit_figures(
        [
            {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2026": 1_440_000}, "period_labels": {"FY2026": source_period}, "currency": "NZD"},
            {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2026": 210_000}, "period_labels": {"FY2026": source_period}, "currency": "NZD"},
            {"statement": "pnl", "canonical_key": "net_profit", "values": {"FY2026": 113_760}, "period_labels": {"FY2026": source_period}, "currency": "NZD"},
        ],
        {},
    )

    row = figures["financial_trend_table"]["rows"][0]
    assert row[0] == source_period
    assert row[0].count(source_period) == 1

    from main import _evidence_mode_report_content_from_inputs

    compiled = _evidence_mode_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Period Label Review Limited",
        financial_rows=[],
        valuation_result=None,
        bank_credit_figures=figures,
        research_brief={},
        intake_answers={},
    )
    compiled_row = compiled["financial_performance_forecast"]["table"]["rows"][0]
    assert compiled_row == row
    assert compiled_row[0].count(source_period) == 1


def test_credit_financial_trend_discloses_and_does_not_mix_pnl_cutoffs():
    figures = compute_bank_credit_figures(
        [
            {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2025": 1_000_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
            {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 200_000}, "period_labels": {"FY2025": "Year ended 30 June 2025"}, "currency": "NZD"},
            {"statement": "pnl", "canonical_key": "net_profit", "values": {"FY2025": 100_000}, "period_labels": {"FY2025": "Year ended 30 June 2025"}, "currency": "NZD"},
        ],
        {},
    )

    row = figures["financial_trend_table"]["rows"][0]
    assert "Revenue: Year ended 31 March 2025" in row[0]
    assert "EBITDA: Year ended 30 June 2025" in row[0]
    assert row[1:4] == ["$1,000,000", "$200,000", "$100,000"]
    assert row[4] == "Not comparable"
    from main import _evidence_mode_report_content_from_inputs

    compiled = _evidence_mode_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="P and L Cutoff Review Limited",
        financial_rows=[],
        valuation_result=None,
        bank_credit_figures=figures,
        research_brief={},
        intake_answers={},
    )
    assert compiled["financial_performance_forecast"]["table"]["rows"][0] == row


def test_credit_financial_trend_withholds_margin_for_currency_mismatch():
    figures = compute_bank_credit_figures(
        [
            {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2025": 1_000_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
            {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 200_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "USD"},
            {"statement": "pnl", "canonical_key": "net_profit", "values": {"FY2025": 100_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
        ],
        {},
    )

    assert figures["financial_trend_table"]["rows"][0][4] == "Currency mismatch"


def test_credit_financial_trend_flags_unidentified_currency_on_one_margin_input():
    figures = compute_bank_credit_figures(
        [
            {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2025": 1_000_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
            {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 200_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}},
        ],
        {},
    )

    assert figures["financial_trend_table"]["rows"][0][4] == "Currency not identified"


def test_credit_financial_trend_withholds_conflicting_net_profit_alias():
    figures = compute_bank_credit_figures(
        [
            {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2025": 1_000_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
            {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 200_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
            {"statement": "pnl", "canonical_key": "net_profit", "values": {"FY2025": 100_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
            {"statement": "pnl", "canonical_key": "net_profit_after_tax", "values": {"FY2025": 80_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
        ],
        {},
    )

    row = figures["financial_trend_table"]["rows"][0]
    assert row[2] == "$200,000"
    assert row[3] == "Review source lines"
    assert row[4] == "20.0%"


def test_credit_balance_sheet_table_shows_unsplit_total_debt_with_period():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "revenue", "statement": "pnl", "values": {"FY2026": 450_171_000}, "period_labels": {"FY2026": "Year ended 31 March 2026"}},
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2026": 60_000_000}, "period_labels": {"FY2026": "Year ended 31 March 2026"}},
            {"canonical_key": "cash_and_bank", "statement": "bs", "values": {"FY2026": 20_243_000}, "period_labels": {"FY2026": "As at 31 March 2026"}},
            {"canonical_key": "debt_maturity_unspecified", "statement": "bs", "values": {"FY2026": 586_322_000}, "period_labels": {"FY2026": "As at 31 March 2026"}},
        ],
        {},
    )

    rows = {row[0]: row for row in figures["balance_sheet_strength_table"]["rows"]}
    assert rows["Debt component (maturity not stated)"][1:3] == ["$586,322,000", "As at 31 March 2026"]
    assert "maturity is not stated" in rows["Debt component (maturity not stated)"][3]
    assert figures["balance_sheet_strength"]["interest_bearing_debt"] == "$586,322,000"


def test_credit_report_displays_right_of_use_assets_outside_collateral_proxies():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "revenue", "statement": "pnl", "values": {"FY2025": 1_000_000}},
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 200_000}},
            {"canonical_key": "cash_and_bank", "statement": "bs", "values": {"FY2025": 10}},
            {"canonical_key": "trade_debtors", "statement": "bs", "values": {"FY2025": 100}},
            {"canonical_key": "inventory", "statement": "bs", "values": {"FY2025": 50}},
            {"canonical_key": "other_current_assets", "statement": "bs", "values": {"FY2025": 10}},
            {"canonical_key": "total_current_assets", "statement": "bs", "values": {"FY2025": 170}},
            {"canonical_key": "fixed_assets_net", "statement": "bs", "values": {"FY2025": 40}},
            {"canonical_key": "right_of_use_assets", "statement": "bs", "values": {"FY2025": 900}},
            {"canonical_key": "trade_creditors", "statement": "bs", "values": {"FY2025": 20}},
            {"canonical_key": "short_term_debt", "statement": "bs", "values": {"FY2025": 10}},
            {"canonical_key": "other_current_liab", "statement": "bs", "values": {"FY2025": 5}},
            {"canonical_key": "total_current_liab", "statement": "bs", "values": {"FY2025": 35}},
        ],
        {},
    )

    strength = figures["balance_sheet_strength"]
    assert strength["right_of_use_assets"] == "$900"
    assert strength["ntoa"] == "$175"
    assert strength["borrowing_base_proxy"] == "$120"
    rows = {row[0]: row for row in figures["balance_sheet_strength_table"]["rows"]}
    assert rows["Right-of-use assets"][1] == "$900"
    assert "excluded from NTOA and borrowing-base proxies" in rows["Right-of-use assets"][3]


def test_credit_balance_sheet_table_flags_total_debt_without_a_complete_maturity_split():
    financial_rows = [
        {"canonical_key": "revenue", "statement": "pnl", "values": {"FY2026": 450_171_000}, "period_labels": {"FY2026": "Year ended 31 March 2026"}},
        {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2026": 60_000_000}, "period_labels": {"FY2026": "Year ended 31 March 2026"}},
        {"canonical_key": "cash_and_bank", "statement": "bs", "values": {"FY2026": 20_243_000}, "period_labels": {"FY2026": "As at 31 March 2026"}},
        {"canonical_key": "total_debt", "statement": "bs", "values": {"FY2026": 586_322_000}, "period_labels": {"FY2026": "As at 31 March 2026"}},
    ]
    figures = compute_bank_credit_figures(financial_rows, {})

    rows = {row[0]: row for row in figures["balance_sheet_strength_table"]["rows"]}
    assert rows["Existing debt maturity split"][1:3] == [
        "Not established from extracted rows",
        "As at 31 March 2026",
    ]
    assert "current and non-current principal amounts" in rows["Existing debt maturity split"][3]
    assert "do not treat them as balance-sheet principal buckets" in rows["Existing debt maturity split"][3]

    from main import _evidence_mode_report_content_from_inputs
    content = _evidence_mode_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Synthetic Debt Maturity Test Limited",
        financial_rows=financial_rows,
        valuation_result=None,
        bank_credit_figures=figures,
        research_brief={},
        intake_answers={},
    )
    compiled_rows = {
        row[0]: row
        for row in content["balance_sheet_debt_capacity"]["table"]["rows"]
    }
    assert compiled_rows["Existing debt maturity split"][1:3] == [
        "Not established from extracted rows",
        "As at 31 March 2026",
    ]


def test_credit_paper_shows_reported_debt_component_mismatch():
    from financial_reconciliation import reconcile_financial_rows
    from main import _evidence_mode_report_content_from_inputs

    source_date = "As at 31 March 2025"
    source_rows = [
        {
            "document_id": 1,
            "filename": "accounts.pdf",
            "statement": "bs",
            "row_key": key,
            "row_label": key.replace("_", " ").title(),
            "period": "FY2025",
            "source_period": source_date,
            "value": value,
            "currency": "NZD",
            "unit": "whole",
            "confidence": 0.9,
        }
        for key, value in (
            ("total_debt", 120_000),
            ("short_term_debt", 30_000),
            ("long_term_debt", 100_000),
        )
    ]
    reconciliation = reconcile_financial_rows(source_rows)
    financial_rows = [
        {
            "statement": "bs",
            "canonical_key": row["row_key"],
            "values": {"FY2025": row["value"]},
            "period_labels": {"FY2025": source_date},
            "currency": "NZD",
        }
        for row in source_rows
    ] + [{
        "statement": "pnl",
        "canonical_key": "ebitda",
        "values": {"FY2025": 50_000},
        "period_labels": {"FY2025": "Year ended 31 March 2025"},
        "currency": "NZD",
    }]

    figures = compute_bank_credit_figures(
        financial_rows,
        {},
        balance_sheet_review=reconciliation["balance_sheet"],
    )
    table_rows = {
        row[0]: row for row in figures["balance_sheet_strength_table"]["rows"]
    }

    debt_check = table_rows["Reported debt components check"]
    assert debt_check[1:3] == ["Review variance ($10,000)", source_date]
    assert "confirm debt coverage and classification" in debt_check[3]
    assert figures["balance_sheet_strength"]["interest_bearing_debt"] == "Not available"
    assert figures["balance_sheet_strength"]["net_debt"] == "Not available"
    assert figures["existing_debt_unresolved"] is True
    assert figures["requested_facility_summary"]["capacity_headroom"] == "Not available"
    historical_ratio = next(
        row for row in figures["historical_credit_ratio_table"]["rows"]
        if row[0] == "Gross debt / EBITDA"
    )
    assert historical_ratio[2] == "Not available"
    assert "does not reconcile" in historical_ratio[3]

    content = _evidence_mode_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Debt Reconciliation Limited",
        financial_rows=financial_rows,
        valuation_result=None,
        bank_credit_figures=figures,
        research_brief={},
        intake_answers={},
    )
    compiled_rows = {
        row[0]: row for row in content["balance_sheet_debt_capacity"]["table"]["rows"]
    }
    assert compiled_rows["Reported debt components check"] == debt_check


def test_credit_paper_withholds_partial_debt_total_when_component_aliases_conflict():
    from report_prompts import compute_bank_credit_figures

    source_date = "As at 31 March 2025"
    financial_rows = [
        {
            "statement": statement,
            "canonical_key": key,
            "values": {"FY2025": value},
            "period_labels": {"FY2025": period_label},
            "currency": "NZD",
        }
        for statement, key, period_label, value in (
            ("pnl", "ebitda", "Year ended 31 March 2025", 50_000),
            ("bs", "short_term_debt", source_date, 30_000),
            ("bs", "current_borrowings", source_date, 5_000),
            ("bs", "long_term_debt", source_date, 50_000),
            ("bs", "debt_maturity_unspecified", source_date, 5_000),
            ("bs", "cash_and_bank", source_date, 10_000),
        )
    ]

    figures = compute_bank_credit_figures(financial_rows, {})

    period_treatment_row = next(
        row for row in figures["balance_sheet_strength_table"]["rows"]
        if row[0] == "Period alignment"
    )
    assert "short-term debt figure was withheld" in period_treatment_row[3]
    assert "complete interest-bearing debt, net debt and leverage were not calculated" in period_treatment_row[3]
    assert figures["balance_sheet_strength"]["interest_bearing_debt"] == "Not available"
    assert figures["balance_sheet_strength"]["net_debt"] == "Not available"
    assert figures["existing_debt_unresolved"] is True
    assert figures["requested_facility_summary"]["capacity_headroom"] == "Not available"


def test_credit_compiler_restores_and_validates_every_python_built_table():
    from main import (
        _bank_credit_report_tables,
        _compile_bank_credit_report_tables,
        _demo_report_content_from_inputs,
        _validate_generated_report_content,
    )

    financial_rows = [
        {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2025": 1_000_000}},
        {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 240_000}},
        {"statement": "pnl", "canonical_key": "net_profit", "values": {"FY2025": 150_000}},
        {"statement": "bs", "canonical_key": "cash_and_bank", "values": {"FY2025": 100_000}},
        {"statement": "bs", "canonical_key": "total_assets", "values": {"FY2025": 500_000}},
        {"statement": "bs", "canonical_key": "total_liabilities", "values": {"FY2025": 300_000}},
        {"statement": "bs", "canonical_key": "shareholders_equity", "values": {"FY2025": 200_000}},
        {"statement": "bs", "canonical_key": "total_current_assets", "values": {"FY2025": 300_000}},
        {"statement": "bs", "canonical_key": "total_current_liab", "values": {"FY2025": 150_000}},
        {"statement": "bs", "canonical_key": "trade_debtors", "values": {"FY2025": 100_000}},
        {"statement": "bs", "canonical_key": "inventory", "values": {"FY2025": 50_000}},
        {"statement": "bs", "canonical_key": "fixed_assets_net", "values": {"FY2025": 200_000}},
        {"statement": "bs", "canonical_key": "trade_creditors", "values": {"FY2025": 60_000}},
        {"statement": "bs", "canonical_key": "short_term_debt", "values": {"FY2025": 30_000}},
        {"statement": "bs", "canonical_key": "long_term_debt", "values": {"FY2025": 90_000}},
        {"statement": "cf", "canonical_key": "operating_cashflow", "values": {"FY2025": 100_000}},
        {"statement": "cf", "canonical_key": "investing_cashflow", "values": {"FY2025": -20_000}},
        {"statement": "cf", "canonical_key": "financing_cashflow", "values": {"FY2025": -30_000}},
        {"statement": "cf", "canonical_key": "net_change_in_cash", "values": {"FY2025": 50_000}},
    ]
    intake_answers = {
        "amount_requested": 250_000,
        "proposed_term_years": 5,
        "conservative_funding_cost_pct": 8,
        "security_value": 400_000,
        "lvr_percent": 60,
        "repayment_profile": "principal_and_interest",
    }
    figures = compute_bank_credit_figures(financial_rows, intake_answers)
    content = _demo_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Deterministic Tables Limited",
        financial_rows=financial_rows,
        valuation_result=None,
        bank_credit_figures=figures,
        credit_research_brief={},
        intake_answers=intake_answers,
    )

    table_count = 0
    for section_name, tables in _bank_credit_report_tables(figures).items():
        for table_key, expected_table in tables.items():
            if not isinstance(expected_table, dict) or not expected_table.get("rows"):
                continue
            table_count += 1
            tampered = copy.deepcopy(content)
            tampered[section_name][table_key]["rows"][0][0] = "Altered by generated report"
            with pytest.raises(ValueError, match="Python-computed"):
                _validate_generated_report_content(
                    tampered,
                    "bank_credit_paper",
                    bank_credit_figures=figures,
                )

            _compile_bank_credit_report_tables(tampered, figures)
            _validate_generated_report_content(
                tampered,
                "bank_credit_paper",
                bank_credit_figures=figures,
            )
            assert tampered[section_name][table_key] == expected_table

    assert table_count >= 14


def test_credit_report_rejects_unsupported_financial_claims_in_narrative():
    from main import _demo_report_content_from_inputs, _validate_generated_report_content

    financial_rows = [
        {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2025": 1_000_000}},
        {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 240_000}},
        {"statement": "bs", "canonical_key": "total_assets", "values": {"FY2025": 500_000}},
        {"statement": "bs", "canonical_key": "total_liabilities", "values": {"FY2025": 300_000}},
        {"statement": "bs", "canonical_key": "shareholders_equity", "values": {"FY2025": 200_000}},
        {"statement": "bs", "canonical_key": "short_term_debt", "values": {"FY2025": 30_000}},
        {"statement": "bs", "canonical_key": "long_term_debt", "values": {"FY2025": 90_000}},
    ]
    intake_answers = {
        "amount_requested": 250_000,
        "proposed_term_years": 5,
        "conservative_funding_cost_pct": 8,
        "security_value": 400_000,
        "lvr_percent": 60,
    }
    figures = compute_bank_credit_figures(financial_rows, intake_answers)
    content = _demo_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Narrative Controls Limited",
        financial_rows=financial_rows,
        valuation_result=None,
        bank_credit_figures=figures,
        credit_research_brief={},
        intake_answers=intake_answers,
    )
    _validate_generated_report_content(
        content,
        "bank_credit_paper",
        bank_credit_figures=figures,
    )

    supported_stress = copy.deepcopy(content)
    supported_stress["coverage_and_sensitivity"]["narrative"] += (
        " Under the rate stress case, funding cost is 9.50%, annual interest is "
        "$23,750 and DSCR is 3.25x."
    )
    _validate_generated_report_content(
        supported_stress,
        "bank_credit_paper",
        bank_credit_figures=figures,
    )

    unsupported_claim = copy.deepcopy(content)
    unsupported_claim["executive_summary"]["narrative"] += (
        " The requested facility is $999,999 at 42% annual interest."
    )
    with pytest.raises(ValueError, match="unsupported financial figure"):
        _validate_generated_report_content(
            unsupported_claim,
            "bank_credit_paper",
            bank_credit_figures=figures,
        )

    mislabelled_claim = copy.deepcopy(content)
    mislabelled_claim["executive_summary"]["narrative"] += (
        " The gross screening debt ceiling before existing debt is $250,000."
    )
    with pytest.raises(ValueError, match="does not match the computed"):
        _validate_generated_report_content(
            mislabelled_claim,
            "bank_credit_paper",
            bank_credit_figures=figures,
        )

    mislabelled_ratio = copy.deepcopy(content)
    mislabelled_ratio["executive_summary"]["narrative"] += " Base DSCR is 12.00x."
    with pytest.raises(ValueError, match="does not match the computed"):
        _validate_generated_report_content(
            mislabelled_ratio,
            "bank_credit_paper",
            bank_credit_figures=figures,
        )

    false_historical_coverage = copy.deepcopy(content)
    false_historical_coverage["coverage_and_sensitivity"]["narrative"] += (
        f" Historical DSCR was {figures['coverage_table'][0]['dscr']}."
    )
    with pytest.raises(ValueError, match="cannot state a historical DSCR"):
        _validate_generated_report_content(
            false_historical_coverage,
            "bank_credit_paper",
            bank_credit_figures=figures,
        )


def test_credit_report_rejects_source_value_attached_to_wrong_statement_metric():
    from main import _demo_report_content_from_inputs, _validate_generated_report_content

    financial_rows = [
        {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2024": 900_000, "FY2025": 1_000_000}},
        {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2024": 205_000, "FY2025": 240_000}},
        {"statement": "bs", "canonical_key": "total_assets", "values": {"FY2024": 450_000, "FY2025": 500_000}},
        {"statement": "bs", "canonical_key": "total_liabilities", "values": {"FY2024": 270_000, "FY2025": 300_000}},
        {"statement": "bs", "canonical_key": "shareholders_equity", "values": {"FY2024": 180_000, "FY2025": 200_000}},
    ]
    intake_answers = {
        "amount_requested": 250_000,
        "proposed_term_years": 5,
        "conservative_funding_cost_pct": 8,
    }
    figures = compute_bank_credit_figures(financial_rows, intake_answers)
    content = _demo_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Narrative Controls Limited",
        financial_rows=financial_rows,
        valuation_result=None,
        bank_credit_figures=figures,
        credit_research_brief={},
        intake_answers=intake_answers,
    )
    supported = copy.deepcopy(content)
    supported["executive_summary"]["narrative"] += " FY2025 revenue was $1,000,000."
    _validate_generated_report_content(
        supported,
        "bank_credit_paper",
        bank_credit_figures=figures,
        financial_rows=financial_rows,
    )

    # $500,000 is present as FY2025 total assets, but not FY2025 revenue. A
    # document-wide evidence check alone would incorrectly accept it.
    mislabelled_metric = copy.deepcopy(content)
    mislabelled_metric["executive_summary"]["narrative"] += " FY2025 revenue was $500,000."

    with pytest.raises(ValueError, match="does not match the source statement"):
        _validate_generated_report_content(
            mislabelled_metric,
            "bank_credit_paper",
            bank_credit_figures=figures,
            financial_rows=financial_rows,
        )

    # The $1,000,000 revenue belongs to FY2025, not FY2024.
    mislabelled_period = copy.deepcopy(content)
    mislabelled_period["executive_summary"]["narrative"] += " FY2024 revenue was $1,000,000."
    with pytest.raises(ValueError, match="does not match the source statement"):
        _validate_generated_report_content(
            mislabelled_period,
            "bank_credit_paper",
            bank_credit_figures=figures,
            financial_rows=financial_rows,
        )


@pytest.mark.parametrize(
    ("narrative", "financial_rows"),
    [
        (
            "FY2025 total liabilities were $500,000.",
            [
                {"statement": "bs", "canonical_key": "total_assets", "values": {"FY2025": 500_000}},
                {"statement": "bs", "canonical_key": "total_liabilities", "values": {"FY2025": 300_000}},
            ],
        ),
        (
            "FY2025 operating cash flow was ($35,000).",
            [
                {"statement": "cf", "canonical_key": "operating_cashflow", "values": {"FY2025": 80_000}},
                {"statement": "cf", "canonical_key": "investing_cashflow", "values": {"FY2025": -35_000}},
            ],
        ),
    ],
)
def test_credit_statement_amounts_cannot_borrow_balance_sheet_or_cashflow_values(narrative, financial_rows):
    from main import _validate_statement_metric_claims

    with pytest.raises(ValueError, match="does not match the source statement"):
        _validate_statement_metric_claims(
            "balance_sheet_debt_capacity",
            narrative,
            financial_rows,
        )


@pytest.mark.parametrize(
    ("narrative", "financial_rows"),
    [
        (
            "FY2025 total liabilities were $300,000.",
            [{"statement": "bs", "canonical_key": "total_liabilities", "values": {"FY2025": 300_000}}],
        ),
        (
            "FY2025 operating cash flow was $80,000.",
            [{"statement": "cf", "canonical_key": "operating_cashflow", "values": {"FY2025": 80_000}}],
        ),
    ],
)
def test_credit_statement_amounts_pass_when_metric_and_source_period_match(narrative, financial_rows):
    from main import _validate_statement_metric_claims

    _validate_statement_metric_claims(
        "balance_sheet_debt_capacity",
        narrative,
        financial_rows,
    )


def test_credit_statement_metric_binding_checks_every_amount_in_a_clause():
    from main import _validate_statement_metric_claims

    financial_rows = [
        {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2024": 900_000, "FY2025": 1_000_000}},
    ]

    # The second amount is not another FY2025 revenue value. Checking only
    # the amount nearest to the label would silently accept this clause.
    with pytest.raises(ValueError, match="does not match the source statement"):
        _validate_statement_metric_claims(
            "financial_performance_forecast",
            "FY2025 revenue was $1,000,000 and $500,000.",
            financial_rows,
        )


def test_credit_report_rejects_cash_flow_sign_flip_in_narrative():
    from main import _demo_report_content_from_inputs, _validate_generated_report_content

    financial_rows = [
        {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2025": 1_000_000}},
        {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 240_000}},
        {"statement": "bs", "canonical_key": "total_assets", "values": {"FY2025": 500_000}},
        {"statement": "bs", "canonical_key": "total_liabilities", "values": {"FY2025": 300_000}},
        {"statement": "bs", "canonical_key": "shareholders_equity", "values": {"FY2025": 200_000}},
        {"statement": "cf", "canonical_key": "investing_cashflow", "values": {"FY2025": -20_000}},
    ]
    intake_answers = {
        "amount_requested": 250_000,
        "proposed_term_years": 5,
        "conservative_funding_cost_pct": 8,
    }
    figures = compute_bank_credit_figures(financial_rows, intake_answers)
    content = _demo_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Cash Flow Sign Limited",
        financial_rows=financial_rows,
        valuation_result=None,
        bank_credit_figures=figures,
        credit_research_brief={},
        intake_answers=intake_answers,
    )
    content["financial_performance_forecast"]["narrative"] += (
        " Investing cash flow was a positive $20,000."
    )
    with pytest.raises(ValueError, match="unsupported financial figure"):
        _validate_generated_report_content(
            content,
            "bank_credit_paper",
            bank_credit_figures=figures,
            financial_rows=financial_rows,
        )


def test_credit_report_allows_financial_claims_retained_in_research_brief():
    from main import _demo_report_content_from_inputs, _validate_generated_report_content

    financial_rows = [
        {"statement": "pnl", "canonical_key": "revenue", "values": {"FY2025": 1_000_000}},
        {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 240_000}},
        {"statement": "bs", "canonical_key": "total_assets", "values": {"FY2025": 500_000}},
        {"statement": "bs", "canonical_key": "total_liabilities", "values": {"FY2025": 300_000}},
        {"statement": "bs", "canonical_key": "shareholders_equity", "values": {"FY2025": 200_000}},
    ]
    research = {
        "evidence_sources": [
            {"url": "https://example.com/sector", "excerpt": "Sector sales were NZ$35m, up 4.2%."}
        ]
    }
    intake_answers = {
        "amount_requested": 250_000,
        "proposed_term_years": 5,
        "conservative_funding_cost_pct": 8,
    }
    figures = compute_bank_credit_figures(financial_rows, intake_answers)
    content = _demo_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Research Evidence Limited",
        financial_rows=financial_rows,
        valuation_result=None,
        bank_credit_figures=figures,
        credit_research_brief=research,
        intake_answers=intake_answers,
    )
    content["industry_and_competitive_landscape"]["narrative"] += (
        " Retained research reports sector sales of NZ$35m and annual growth of 4.2%."
    )
    _validate_generated_report_content(
        content,
        "bank_credit_paper",
        bank_credit_figures=figures,
        financial_rows=financial_rows,
        credit_research_brief=research,
    )


def test_credit_paper_compilation_uses_tied_borrowings_note_split_and_residual_debt():
    parsed = rule_based_extract([
        """Consolidated Statement of Financial Position
        for the year ended 31 March 2026
        2026 2025
        $'000 $'000
        Cash and cash equivalents 20,243 22,039
        Borrowings 586,322 446,059
        Lease liabilities 20,065 22,120
        """,
        """Notes to the financial statements for the year ended 31 March 2026
        8.2 Borrowings
        2026 2025
        $'000 $'000
        Total borrowings 586,322 446,059
        Current 79,692 16,343
        Non-current 506,630 429,716
        Covenant disclosure as at 31 March 2026
        """,
    ])

    figures = compute_bank_credit_figures(parsed["rows"], {})
    balance = figures["balance_sheet_strength"]
    assert balance["short_term_debt"] == "$79,692"
    assert balance["long_term_debt"] == "$506,630"
    assert balance["total_debt_maturity_unsplit"] == "$20,065"
    assert balance["interest_bearing_debt"] == "$606,387"
    assert "mixed source periods" not in str(figures["balance_sheet_strength_table"]).lower()

    table_rows = {row[0]: row for row in figures["balance_sheet_strength_table"]["rows"]}
    assert table_rows["Short-term debt"][1:3] == ["$79,692", "for the year ended 31 March 2026"]
    assert table_rows["Long-term debt"][1:3] == ["$506,630", "for the year ended 31 March 2026"]
    assert table_rows["Debt component (maturity not stated)"][1] == "$20,065"
    assert "Existing debt maturity split" not in table_rows


def test_credit_balance_sheet_table_preserves_negative_equity_and_shows_reported_totals():
    financial_rows = [
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 200_000}},
            {"canonical_key": "total_assets", "statement": "bs", "values": {"FY2025": 100_000}},
            {"canonical_key": "total_liabilities", "statement": "bs", "values": {"FY2025": 120_000}},
            {"canonical_key": "shareholders_equity", "statement": "bs", "values": {"FY2025": -20_000}},
            {"canonical_key": "cash_and_bank", "statement": "bs", "values": {"FY2025": 10_000}},
            {"canonical_key": "short_term_debt", "statement": "bs", "values": {"FY2025": 60_000}},
            {"canonical_key": "long_term_debt", "statement": "bs", "values": {"FY2025": 30_000}},
        ]
    figures = compute_bank_credit_figures(financial_rows, {})

    strength = figures["balance_sheet_strength"]
    assert strength["shareholders_equity"] == "($20,000)"
    assert strength["interest_bearing_debt"] == "$90,000"
    assert strength["net_debt"] == "$80,000"

    table_rows = {row[0]: row for row in figures["balance_sheet_strength_table"]["rows"]}
    assert table_rows["Total assets"][1:3] == ["$100,000", "FY2025"]
    assert table_rows["Total liabilities"][1:3] == ["$120,000", "FY2025"]
    assert table_rows["Shareholders' equity / net assets"][1:3] == ["($20,000)", "FY2025"]
    assert table_rows["Gross interest-bearing debt"][1:3] == ["$90,000", "FY2025"]
    assert table_rows["Net debt / (net cash)"][1:3] == ["$80,000", "FY2025"]

    from main import _evidence_mode_report_content_from_inputs
    content = _evidence_mode_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Synthetic Equity Test Limited",
        financial_rows=financial_rows,
        valuation_result=None,
        bank_credit_figures=figures,
        research_brief={},
        intake_answers={},
    )
    report_rows = {
        row[0]: row
        for row in content["balance_sheet_debt_capacity"]["table"]["rows"]
    }
    assert report_rows["Shareholders' equity / net assets"][1:3] == ["($20,000)", "FY2025"]


def test_credit_report_withholds_conflicting_balance_sheet_alias_figures():
    financial_rows = [
        {"canonical_key": "revenue", "statement": "pnl", "values": {"FY2025": 1_000_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}},
        {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 200_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}},
        {"canonical_key": "cash_and_bank", "statement": "bs", "values": {"FY2025": 80_000}, "period_labels": {"FY2025": "As at 31 March 2025"}, "currency": "NZD"},
        {"canonical_key": "cash", "statement": "bs", "values": {"FY2025": 20_000}, "period_labels": {"FY2025": "As at 31 March 2025"}, "currency": "NZD"},
        {"canonical_key": "total_debt", "statement": "bs", "values": {"FY2025": 150_000}, "period_labels": {"FY2025": "As at 31 March 2025"}, "currency": "NZD"},
        {"canonical_key": "borrowings", "statement": "bs", "values": {"FY2025": 95_000}, "period_labels": {"FY2025": "As at 31 March 2025"}, "currency": "NZD"},
    ]

    figures = compute_bank_credit_figures(financial_rows, {})
    strength = figures["balance_sheet_strength"]
    assert strength["cash"] == "Not available"
    assert strength["interest_bearing_debt"] == "Not available"
    assert strength["net_debt"] == "Not available"

    table_rows = {row[0]: row for row in figures["balance_sheet_strength_table"]["rows"]}
    alignment = table_rows["Period alignment"][3]
    assert "cash_and_bank" in alignment and "cash" in alignment
    assert "total_debt" in alignment and "borrowings" in alignment
    assert table_rows["Cash"][1] == "Not available"


def test_credit_balance_sheet_calculations_do_not_combine_different_dates_in_one_fiscal_year():
    financial_rows = [
        {"canonical_key": "revenue", "statement": "pnl", "values": {"FY2025": 1_000_000}, "period_labels": {"FY2025": "Year ended 31 December 2025"}},
        {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 200_000}, "period_labels": {"FY2025": "Year ended 31 December 2025"}},
        {"canonical_key": "cash_and_bank", "statement": "bs", "values": {"FY2025": 60_000}, "period_labels": {"FY2025": "As at 31 March 2025"}},
        {"canonical_key": "long_term_debt", "statement": "bs", "values": {"FY2025": 40_000}, "period_labels": {"FY2025": "As at 31 March 2025"}},
        {"canonical_key": "short_term_debt", "statement": "bs", "values": {"FY2025": 50_000}, "period_labels": {"FY2025": "As at 31 December 2025"}},
    ]

    figures = compute_bank_credit_figures(financial_rows, {})

    assert figures["balance_sheet_strength"]["interest_bearing_debt"] == "Not available"
    assert figures["balance_sheet_strength"]["net_debt"] == "Not available"
    alignment_row = next(row for row in figures["balance_sheet_strength_table"]["rows"] if row[0] == "Period alignment")
    assert alignment_row[1] == "As at 31 December 2025"
    assert "multiple exact source dates" in alignment_row[3]

    from main import _evidence_mode_report_content_from_inputs
    content = _evidence_mode_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Mixed Date Balance Sheet Test Limited",
        financial_rows=financial_rows,
        valuation_result=None,
        bank_credit_figures=figures,
        research_brief={},
        intake_answers={},
    )
    compiled_rows = {
        row[0]: row
        for row in content["balance_sheet_debt_capacity"]["table"]["rows"]
    }
    assert compiled_rows["Gross interest-bearing debt"][1:3] == [
        "Not available", "As at 31 December 2025"
    ]
    assert "multiple exact source dates" in compiled_rows["Period alignment"][3]


def test_credit_paper_withholds_undated_debt_from_exact_date_balance_sheet_and_ebitda_ratios():
    figures = compute_bank_credit_figures(
        [
            {"statement": "pnl", "canonical_key": "ebitda", "values": {"FY2025": 200_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
            {"statement": "bs", "canonical_key": "cash_and_bank", "values": {"FY2025": 20_000}, "period_labels": {"FY2025": "As at 31 March 2025"}, "currency": "NZD"},
            {"statement": "bs", "canonical_key": "total_debt", "values": {"FY2025": 100_000}, "period_labels": {"FY2025": "FY2025"}, "currency": "NZD"},
        ],
        {},
    )

    assert figures["balance_sheet_strength"]["interest_bearing_debt"] == "Not available"
    assert figures["balance_sheet_strength"]["net_debt"] == "Not available"
    alignment_row = next(
        row for row in figures["balance_sheet_strength_table"]["rows"]
        if row[0] == "Period alignment"
    )
    assert "do not state an exact source date" in alignment_row[3]
    ratio_rows = {
        row[0]: row
        for row in figures["historical_credit_ratio_table"]["rows"]
    }
    assert ratio_rows["Gross debt / EBITDA"][2] == "Not comparable"
    assert "Exact source-period alignment is not established" in ratio_rows["Gross debt / EBITDA"][3]


def test_bank_credit_model_keeps_missing_ebitda_unavailable_instead_of_zero():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "revenue", "statement": "pnl", "values": {"FY2025": 1_000_000}},
            {"canonical_key": "net_profit", "statement": "pnl", "values": {"FY2025": 100_000}},
            {"canonical_key": "depreciation", "statement": "pnl", "values": {"FY2025": -10_000}},
            {"canonical_key": "interest_expense", "statement": "pnl", "values": {"FY2025": -5_000}},
        ],
        {
            "amount_requested": 100_000,
            "proposed_term_years": 5,
            "conservative_funding_cost_pct": 8.0,
        },
    )

    assert figures["financial_trend_table"]["rows"][0][2] == "Not available"
    assert "dscr_table" not in figures
    assert figures["coverage_table"][0]["ebitda"] == "Not available"
    assert figures["coverage_table"][0]["dscr"] == "Not available"
    assert figures["requested_facility_summary"]["supportable_debt"] == "Not available"


def test_bank_credit_historical_cash_flow_table_preserves_periods_gaps_and_reconciliation():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "net_profit", "statement": "pnl", "values": {"2024": 100_000, "2025": -20_000}},
            {"canonical_key": "operating_cashflow", "statement": "cf", "values": {"2024": 120_000, "2025": -5_000}},
            {"canonical_key": "investing_cashflow", "statement": "cf", "values": {"2024": -30_000}},
            {"canonical_key": "financing_cashflow", "statement": "cf", "values": {"2024": -20_000, "2025": 1_000}},
            {"canonical_key": "net_change_in_cash", "statement": "cf", "values": {"2024": 70_000}},
        ],
        {},
        cash_flow_review={
            "periods": [
                {
                    "period": "FY2024",
                    "missing_categories": [],
                    "checks": [{"status": "reconciled"}],
                },
                {
                    "period": "FY2025",
                    "period_label": "Quarter ended 31 March 2025",
                    "missing_categories": ["investing_cashflow", "net_change_in_cash"],
                    "checks": [],
                },
            ]
        },
    )

    table = figures["historical_cash_flow_table"]
    assert table["headers"] == [
        "Source period",
        "Operating cash flow",
        "Investing cash flow",
        "Financing cash flow",
        "Net change in cash",
        "Operating CF / net profit",
        "Cash-flow check",
    ]
    assert table["rows"] == [
        ["FY2024", "$120,000", "($30,000)", "($20,000)", "$70,000", "1.20x", "Reconciled"],
        [
            "Quarter ended 31 March 2025", "($5,000)", "Not available", "$1,000", "Not available", "N/M",
            "Incomplete: missing investing cash flow, net change in cash",
        ],
    ]


def test_bank_credit_historical_cash_conversion_uses_reconciled_period_alignment():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "net_profit", "statement": "pnl", "values": {"FY2025": 75_000}},
            {"canonical_key": "operating_cashflow", "statement": "cf", "values": {"FY2025": 100_000}},
            {"canonical_key": "investing_cashflow", "statement": "cf", "values": {"FY2025": -35_000}},
            {"canonical_key": "financing_cashflow", "statement": "cf", "values": {"FY2025": -20_000}},
            {"canonical_key": "net_change_in_cash", "statement": "cf", "values": {"FY2025": 45_000}},
        ],
        {},
        cash_flow_review={
            "periods": [{
                "period": "FY2025",
                "period_label": "Quarter ended 31 March 2025",
                "missing_categories": [],
                "checks": [{"status": "reconciled"}],
                "operating_cash_conversion": None,
                "operating_cash_conversion_status": "period_mismatch",
            }]
        },
    )

    row = figures["historical_cash_flow_table"]["rows"][0]
    assert row[0] == "Quarter ended 31 March 2025"
    assert row[5] == "Not comparable"
    assert row[6] == "Reconciled"


def test_credit_cash_conversion_different_files_is_withheld_with_or_without_review():
    financial_rows = [
        {"statement": "pnl", "canonical_key": "net_profit", "values": {"FY2025": 75_000},
         "currency": "NZD", "document_id": 1, "filename": "accounts.pdf"},
        {"statement": "cf", "canonical_key": "operating_cashflow", "values": {"FY2025": 100_000},
         "currency": "NZD", "document_id": 2, "filename": "cashflow.pdf"},
    ]
    review = {"periods": [{"period": "FY2025", "operating_cash_conversion": None,
                           "operating_cash_conversion_status": "source_mismatch"}]}
    for cash_flow_review in (None, review):
        figures = compute_bank_credit_figures(financial_rows, {}, cash_flow_review=cash_flow_review)
        assert figures["historical_cash_flow_table"]["rows"][0][-2] == "Not comparable (different sources)"


@pytest.mark.parametrize(
    ("cash_period", "cash_currency", "expected"),
    [
        ("Year ended 31 March 2025", "NZD", "1.33x"),
        ("Year ended 30 June 2025", "NZD", "Not comparable"),
        ("Quarter ended 31 March 2025", "NZD", "Not comparable"),
        ("Year ended 31 March 2025", "USD", "Not available"),
        ("Year ended 31 March 2025", None, "Not available"),
    ],
)
def test_credit_cash_conversion_without_review_checks_source_basis(cash_period, cash_currency, expected):
    financial_rows = [
        {"statement": "pnl", "canonical_key": "net_profit", "values": {"FY2025": 75_000},
         "period_labels": {"FY2025": "Year ended 31 March 2025"}, "currency": "NZD"},
        {"statement": "cf", "canonical_key": "operating_cashflow", "values": {"FY2025": 100_000},
         "period_labels": {"FY2025": cash_period}, "currency": cash_currency},
    ]
    figures = compute_bank_credit_figures(financial_rows, {})
    assert figures["historical_cash_flow_table"]["rows"][0][-2] == expected
    from main import _evidence_mode_report_content_from_inputs

    content = _evidence_mode_report_content_from_inputs(
        report_type="bank_credit_paper", company_name="Fictional Limited",
        financial_rows=financial_rows, valuation_result=None, bank_credit_figures=figures,
        research_brief={}, intake_answers={},
    )
    assert content["financial_performance_forecast"]["historical_cash_flow_table"]["rows"][0][-2] == expected


def test_bank_credit_historical_cash_conversion_preserves_net_profit_source_conflict():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "net_profit", "statement": "pnl", "values": {"FY2025": 75_000}},
            {"canonical_key": "operating_cashflow", "statement": "cf", "values": {"FY2025": 100_000}},
            {"canonical_key": "investing_cashflow", "statement": "cf", "values": {"FY2025": -35_000}},
            {"canonical_key": "financing_cashflow", "statement": "cf", "values": {"FY2025": -20_000}},
            {"canonical_key": "net_change_in_cash", "statement": "cf", "values": {"FY2025": 45_000}},
        ],
        {},
        cash_flow_review={
            "periods": [{
                "period": "FY2025",
                "period_label": "FY2025",
                "missing_categories": [],
                "checks": [{"status": "reconciled"}],
                "operating_cash_conversion": None,
                "operating_cash_conversion_status": "source_conflict",
            }]
        },
    )

    row = figures["historical_cash_flow_table"]["rows"][0]
    assert row[5] == "Not available"
    assert row[6] == "Reconciled"


@pytest.mark.parametrize(("aligned", "separate_fx", "expected"), [
    (False, False, "Not comparable: cash-flow activity lines come from different source files"),
    (True, True, "Not comparable: exchange-rate effect comes from a separate source file; confirm the statement and reporting perimeter"),
])
def test_credit_cash_flow_table_preserves_source_cautions(aligned, separate_fx, expected):
    figures = compute_bank_credit_figures(
        [{"canonical_key": key, "statement": "cf", "values": {"FY2025": value}}
         for key, value in (("operating_cashflow", 100), ("investing_cashflow", -35),
                            ("financing_cashflow", -20), ("net_change_in_cash", 45))],
        {},
        cash_flow_review={"periods": [{
            "period": "FY2025", "checks": [{"status": "reconciled"}] if aligned else [],
            "activity_sources_aligned": aligned, "separate_exchange_source": separate_fx,
        }]},
    )
    assert figures["historical_cash_flow_table"]["rows"][0][-1] == expected


def test_bank_credit_cash_flow_table_shows_exchange_effect_separately_and_reconciles():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "operating_cashflow", "statement": "cf", "values": {"FY2025": 100_000}},
            {"canonical_key": "investing_cashflow", "statement": "cf", "values": {"FY2025": -35_000}},
            {"canonical_key": "financing_cashflow", "statement": "cf", "values": {"FY2025": -20_000}},
            {"canonical_key": "effect_of_exchange_rate_changes", "statement": "cf", "values": {"FY2025": 1_250}},
            {"canonical_key": "net_change_in_cash", "statement": "cf", "values": {"FY2025": 46_250}},
        ],
        {},
    )

    table = figures["historical_cash_flow_table"]
    assert table["headers"] == [
        "Source period",
        "Operating cash flow",
        "Investing cash flow",
        "Financing cash flow",
        "Exchange-rate effect on cash",
        "Net change in cash",
        "Operating CF / net profit",
        "Cash-flow check",
    ]
    assert table["rows"][0] == [
        "FY2025", "$100,000", "($35,000)", "($20,000)", "$1,250",
        "$46,250", "Not available", "Reconciled",
    ]


def test_bank_credit_historical_cash_flow_check_explains_mismatched_activity_periods():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "operating_cashflow", "statement": "cf", "values": {"FY2025": 100_000}},
            {"canonical_key": "investing_cashflow", "statement": "cf", "values": {"FY2025": -35_000}},
            {"canonical_key": "financing_cashflow", "statement": "cf", "values": {"FY2025": -20_000}},
            {"canonical_key": "net_change_in_cash", "statement": "cf", "values": {"FY2025": 45_000}},
        ],
        {},
        cash_flow_review={
            "periods": [{
                "period": "FY2025",
                "period_label": "FY2025 (mixed source periods)",
                "missing_categories": [],
                "checks": [],
                "activity_periods_aligned": False,
                "operating_cash_conversion": None,
                "operating_cash_conversion_status": "not_available",
            }]
        },
    )

    assert figures["historical_cash_flow_table"]["rows"][0][0] == "FY2025 (mixed source periods)"
    assert figures["historical_cash_flow_table"]["rows"][0][-1] == (
        "Not comparable: cash-flow activity lines use different reporting periods"
    )
def test_bank_credit_historical_cash_flow_table_explains_missing_statement_data():
    figures = compute_bank_credit_figures(
        [{"canonical_key": "net_profit", "statement": "pnl", "values": {"2025": 100_000}}],
        {},
    )

    assert figures["has_historical_cash_flow_data"] is False
    assert figures["historical_cash_flow_table"] == {
        "headers": ["Analysis", "Status"],
        "rows": [[
            "Historical cash-flow analysis",
            "Unavailable - no cash-flow statement period extracted",
        ]],
    }


def test_credit_report_does_not_infer_a_repayment_source_from_missing_cash_flow_evidence():
    figures = compute_bank_credit_figures(
        [{"canonical_key": "net_profit", "statement": "pnl", "values": {"FY2025": 100_000}}],
        {},
    )

    source_row = next(
        row for row in figures["facility_terms_table"]["rows"] if row[0] == "Source of repayment"
    )
    assert source_row[1] == "Not confirmed"
    assert "not established" in source_row[2].lower()
    assert "supported cash budget" in source_row[2].lower()


def test_credit_report_labels_a_user_supplied_repayment_source_as_unverified():
    figures = compute_bank_credit_figures(
        [],
        {"source_of_repayment": "Operating cash flow from the business"},
    )

    source_row = next(
        row for row in figures["facility_terms_table"]["rows"] if row[0] == "Source of repayment"
    )
    assert source_row[1] == "Operating cash flow from the business"
    assert "management-stated" in source_row[2].lower()
    assert "verify against a supported cash budget" in source_row[2].lower()


def test_bank_credit_historical_cash_flow_table_shows_reconciliation_variance():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "operating_cashflow", "statement": "cf", "values": {"2025": 50_000}},
            {"canonical_key": "investing_cashflow", "statement": "cf", "values": {"2025": -10_000}},
            {"canonical_key": "financing_cashflow", "statement": "cf", "values": {"2025": -5_000}},
            {"canonical_key": "net_change_in_cash", "statement": "cf", "values": {"2025": 45_500}},
        ],
        {},
        cash_flow_review={
            "periods": [{
                "period": "FY2025",
                "missing_categories": [],
                "checks": [{
                    "name": "Operating + investing + financing = net cash movement",
                    "status": "review",
                    "difference": 10_500,
                }],
            }]
        },
    )

    assert figures["historical_cash_flow_table"]["rows"][0][-1] == (
        "Review: activity total variance $10,500"
    )


def test_compute_bank_credit_figures_keeps_missing_balance_sheet_values_unavailable():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "revenue", "statement": "pnl", "values": {"2025": 1_000_000}},
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"2025": 240_000}},
            {"canonical_key": "net_profit", "statement": "pnl", "values": {"2025": 150_000}},
        ],
        {
            "loan_purpose": "Refinance existing debt",
            "amount_requested": 250_000,
            "proposed_term_years": 5,
            "conservative_funding_cost_pct": 8.5,
            "lvr_percent": 60,
            "security_package": "general_security",
            "repayment_profile": "principal_and_interest",
        },
    )

    strength = figures["balance_sheet_strength"]
    assert strength["cash"] == "Not available"
    assert strength["accounts_receivable"] == "Not available"
    assert strength["ntoa"] == "Not available"
    assert strength["net_debt"] == "Not available"

    constraints = {row["constraint"]: row for row in figures["debt_capacity_table"]}
    assert constraints["Collateral / LVR limit"]["supportable_debt"] == "Not available"
    assert constraints["Balance-sheet / NTOA support"]["supportable_debt"] == "Not available"
    assert figures["requested_facility_summary"]["binding_constraint"] in {
        "Leverage limit",
        "Interest-cover limit",
        "EBITDA debt-service proxy limit",
    }

    balance_values = " ".join(row[1] for row in figures["balance_sheet_strength_table"]["rows"])
    assert "$0" not in balance_values


@pytest.mark.parametrize("debt_rows, expected", [
    ([], "Not available"),
    ([{"canonical_key": "short_term_debt", "statement": "bs", "values": {"2025": 300000}}], "At least $300,000"),
    ([{"canonical_key": "total_debt", "statement": "bs", "values": {"2025": 300000}}], "$300,000"),
])
def test_credit_headroom_is_not_claimed_without_existing_debt_reconciliation(debt_rows, expected):
    from main import _evidence_mode_report_content_from_inputs
    rows = [{"canonical_key": "ebitda", "statement": "pnl", "values": {"2025": 500000}}, *debt_rows]
    answers = {"amount_requested": 50000, "proposed_term_years": 5,
               "conservative_funding_cost_pct": 10, "repayment_profile": "principal_and_interest",
               "refinance_context": "All debt will be refinanced"}
    figures = compute_bank_credit_figures(rows, answers)
    assert figures["supportable_debt"] > 50000
    assert figures["capacity_headroom"] is None
    assert figures["requested_facility_summary"]["existing_borrowings"] == expected
    content = _evidence_mode_report_content_from_inputs(report_type="bank_credit_paper",
        company_name="Unseen Borrower Limited", financial_rows=rows, valuation_result=None,
        bank_credit_figures=figures, research_brief={}, intake_answers=answers)
    repayment_row = next(
        row for row in content["facilities_requested"]["table"]["rows"]
        if row[0] == "Source of repayment"
    )
    assert repayment_row[1] == "Not confirmed"
    assert "Primary repayment source is not established" in repayment_row[2]
    for key in ["executive_summary", "recommendation", "coverage_and_sensitivity"]:
        narrative = content[key]["narrative"]
        assert "appears supportable" not in narrative
        assert "Additional borrowing headroom is not established" in narrative
        assert "proposed facility only" in narrative
        assert expected in narrative
        assert "supportable debt is" not in narrative
    for key in ["executive_summary", "recommendation"]:
        narrative = content[key]["narrative"]
        assert "gross screening debt ceiling before existing obligations" in narrative
    capacity_row = next(
        row for row in content["executive_summary"]["table"]["rows"]
        if row[0] == "Gross screening debt ceiling"
    )
    assert "not additional borrowing capacity" in capacity_row[3]


def test_compute_bank_credit_figures_respects_selected_covenant_package():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "revenue", "statement": "pnl", "values": {"2025": 1000000}},
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"2025": 240000}},
            {"canonical_key": "net_profit", "statement": "pnl", "values": {"2025": 150000}},
        ],
        {
            "loan_purpose": "Fleet expansion",
            "amount_requested": 250000,
            "proposed_term_years": 5,
            "conservative_funding_cost_pct": 8.5,
            "lvr_percent": 60,
            "security_package": "fleet_and_property",
            "repayment_profile": "principal_and_interest",
            "covenant_package_level": "light_touch",
            "selected_covenants": ["min_dscr", "information_reporting"],
            "covenant_package_notes": "Keep the package light while collateral support is confirmed.",
        },
    )

    covenant_rows = figures["proposed_covenants_table"]["rows"]
    assert [row[0] for row in covenant_rows] == ["Minimum DSCR", "Information reporting"]
    assert "Minimum EBITDA interest cover" not in {row[0] for row in covenant_rows}
    assert figures["covenant_package"]["label"] == "Light touch"
    assert figures["covenant_package"]["selected_labels"] == ["Minimum DSCR", "Information reporting"]
    assert "Keep the package light" in figures["covenant_package"]["notes"]


def test_credit_interest_cover_is_named_and_explained_as_an_ebitda_proxy():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "revenue", "statement": "pnl", "values": {"FY2025": 1_000_000}},
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 240_000}},
            {"canonical_key": "net_profit", "statement": "pnl", "values": {"FY2025": 150_000}},
        ],
        {
            "amount_requested": 250_000,
            "proposed_term_years": 5,
            "conservative_funding_cost_pct": 10,
            "minimum_interest_cover": 3,
            "covenant_package_level": "balanced",
            "selected_covenants": ["min_interest_cover"],
        },
    )

    base_case = figures["coverage_table"][0]
    assert base_case["ebitda_interest_cover"] == "9.60x"
    assert "icr" not in base_case
    capacity = next(
        row for row in figures["debt_capacity_table"]
        if row["constraint"] == "EBITDA interest-cover limit"
    )
    assert "lender must confirm its contractual ratio definition" in capacity["caveat"]
    covenant = figures["proposed_covenants_table"]["rows"][0]
    assert covenant[0] == "Minimum EBITDA interest cover"
    assert "contractual ratio definition" in covenant[2]


def test_compute_bank_credit_figures_more_control_package_adds_covenants():
    base_answers = {
        "loan_purpose": "Acquisition funding",
        "amount_requested": 250000,
        "proposed_term_years": 5,
        "conservative_funding_cost_pct": 8.5,
        "lvr_percent": 60,
        "security_package": "fleet_and_property",
        "repayment_profile": "principal_and_interest",
    }
    financial_rows = [
        {"canonical_key": "revenue", "statement": "pnl", "values": {"2025": 1000000}},
        {"canonical_key": "ebitda", "statement": "pnl", "values": {"2025": 240000}},
        {"canonical_key": "net_profit", "statement": "pnl", "values": {"2025": 150000}},
    ]
    balanced = compute_bank_credit_figures(financial_rows, base_answers)
    more_control = compute_bank_credit_figures(
        financial_rows,
        {**base_answers, "covenant_package_level": "more_control"},
    )

    balanced_labels = {row[0] for row in balanced["proposed_covenants_table"]["rows"]}
    stronger_labels = {row[0] for row in more_control["proposed_covenants_table"]["rows"]}
    assert len(stronger_labels) > len(balanced_labels)
    assert "Minimum liquidity" in stronger_labels
    assert "No additional debt" in stronger_labels
    assert more_control["covenant_package"]["label"] == "More protective"


def test_build_prompt_bank_credit_uses_table_backed_credit_paper_contract():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "revenue", "statement": "pnl", "values": {"2024": 900000, "2025": 1000000}},
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"2024": 180000, "2025": 240000}},
            {"canonical_key": "net_profit", "statement": "pnl", "values": {"2024": 110000, "2025": 150000}},
            {"canonical_key": "operating_cashflow", "statement": "cf", "values": {"2024": 112000, "2025": 143000}},
            {"canonical_key": "investing_cashflow", "statement": "cf", "values": {"2024": -23000, "2025": -18000}},
            {"canonical_key": "financing_cashflow", "statement": "cf", "values": {"2024": -50000, "2025": -99000}},
            {"canonical_key": "net_change_in_cash", "statement": "cf", "values": {"2024": 39000, "2025": 26000}},
        ],
        {
            "loan_purpose": "Acquisition funding",
            "amount_requested": 250000,
            "proposed_term_years": 5,
            "conservative_funding_cost_pct": 8.5,
            "lvr_percent": 60,
            "security_package": "fleet_and_property",
            "repayment_profile": "principal_and_interest",
            "transaction_value": 500000,
            "equity_contribution": 250000,
        },
    )

    figures["financial_period_warnings"] = [
        "Explicit interim P&L periods (Quarter ended 31 March 2025) are not annualized and are excluded from annual trend and debt-service analysis."
    ]
    system_prompt, user_message = build_prompt(
        report_type="bank_credit_paper",
        company_name="Towing Example Ltd",
        industry="Towing",
        description="A towing and recovery operator.",
        financial_rows=[{
            "canonical_key": "operating_cashflow",
            "statement": "cf",
            "values": {"FY2025": 75_000},
            "period_labels": {"FY2025": "Quarter ended 31 March 2025"},
        }],
        intake_answers={
            "loan_purpose": "Acquisition funding",
            "amount_requested": 250000,
            "proposed_term_years": 5,
            "conservative_funding_cost_pct": 8.5,
            "lvr_percent": 60,
            "security_package": "fleet_and_property",
            "repayment_profile": "principal_and_interest",
        },
        management_team=[],
        ebitda_adjustments=[],
        bank_credit_figures=figures,
        credit_research_brief={"company_summary": "Public profile summary."},
    )

    assert json.dumps(TABLE_SECTIONS_BANK_CREDIT) in system_prompt
    assert "Preserve each tax line's source label and sign." in system_prompt
    assert "amortisation_profile_table" in system_prompt
    assert "debt_capacity_table" in system_prompt
    assert "historical_cash_flow_table" in system_prompt
    assert "always include 'historical_cash_flow_table'" in system_prompt
    assert "no cash-flow statement periods were extracted" in user_message.lower()
    assert "Financial trend table" in user_message
    assert "Historical cash-flow table" in user_message
    assert "Historical DSCR by year" not in user_message
    assert "Historical DSCR: unavailable" in user_message
    assert "Quarter ended 31 March 2025" in user_message
    assert "not annualized" in user_message
    assert "Operating CF / net profit" in user_message
    assert "Preserve exact source periods" in user_message
    assert "Calculate or describe EBITDA margin only when revenue and EBITDA share a compatible reporting period" in user_message
    assert "Sources and uses table" in user_message
    assert "Facility terms table" in user_message
    assert "Security and LVR table" in user_message
    assert "Selected covenant package" in user_message
    assert "Proposed covenants table" in user_message
    assert "write as a completed lender credit paper" in user_message.lower()


def test_credit_balance_sheet_table_discloses_source_period_and_stale_earnings_gap():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "revenue", "statement": "pnl", "values": {"FY2025": 4_955_764, "FY2026": 4_423_903}},
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 1_283_846, "FY2026": 886_245}},
            {"canonical_key": "cash_and_bank", "statement": "bs", "values": {"FY2024": 772_675, "FY2025": 67_967}},
            {"canonical_key": "long_term_debt", "statement": "bs", "values": {"FY2024": 2_018_130, "FY2025": 1_582_742}},
        ],
        {},
    )

    table = figures["balance_sheet_strength_table"]
    assert table["headers"] == [
        "Balance-sheet item", "Latest extracted value", "Source period", "Credit relevance"
    ]
    rows = {row[0]: row for row in table["rows"]}
    assert rows["Period alignment"][1:3] == ["FY2025", "Latest P&L / EBITDA: FY2026"]
    assert "older balance sheet" in rows["Period alignment"][3]
    assert rows["Cash"][1:3] == ["$67,967", "FY2025"]
    assert rows["Long-term debt"][1:3] == ["$1,582,742", "FY2025"]


def test_credit_alignment_does_not_call_different_source_dates_aligned_by_fiscal_year_key():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "revenue", "statement": "pnl", "values": {"FY2025": 1_000_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}},
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 200_000}, "period_labels": {"FY2025": "Year ended 31 March 2025"}},
            {"canonical_key": "cash_and_bank", "statement": "bs", "values": {"FY2025": 50_000}, "period_labels": {"FY2025": "30 June 2025"}},
            {"canonical_key": "total_assets", "statement": "bs", "values": {"FY2025": 500_000}, "period_labels": {"FY2025": "30 June 2025"}},
        ],
        {},
    )

    period_alignment = next(
        row for row in figures["balance_sheet_strength_table"]["rows"]
        if row[0] == "Period alignment"
    )
    assert period_alignment[1:3] == ["30 June 2025", "Latest P&L / EBITDA: Year ended 31 March 2025"]
    assert "balance-sheet date (2025-06-30) differs from the P&L / EBITDA period end (2025-03-31)" in period_alignment[3]


def test_credit_alignment_accepts_different_labels_with_the_same_exact_date():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "revenue", "statement": "pnl", "values": {"FY2025": 1_000_000}, "period_labels": {"FY2025": "For the year ended 30 June 2025"}},
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 200_000}, "period_labels": {"FY2025": "For the year ended 30 June 2025"}},
            {"canonical_key": "cash_and_bank", "statement": "bs", "values": {"FY2025": 50_000}, "period_labels": {"FY2025": "As at 30 June 2025"}},
            {"canonical_key": "total_assets", "statement": "bs", "values": {"FY2025": 500_000}, "period_labels": {"FY2025": "As at 30 June 2025"}},
        ],
        {},
    )

    period_alignment = next(
        row for row in figures["balance_sheet_strength_table"]["rows"]
        if row[0] == "Period alignment"
    )
    assert period_alignment[1:3] == ["As at 30 June 2025", "Latest P&L / EBITDA: For the year ended 30 June 2025"]
    assert period_alignment[3] == "Balance-sheet and latest P&L / EBITDA source periods align."


def test_credit_balance_sheet_capacity_does_not_combine_different_snapshot_dates():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "revenue", "statement": "pnl", "values": {"FY2025": 1_000_000}},
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 200_000}},
            {"canonical_key": "cash_and_bank", "statement": "bs", "values": {"FY2025": 50_000}},
            {"canonical_key": "total_current_assets", "statement": "bs", "values": {"FY2025": 180_000}},
            {"canonical_key": "total_current_liab", "statement": "bs", "values": {"FY2025": 90_000}},
            {"canonical_key": "trade_debtors", "statement": "bs", "values": {"FY2024": 250_000}},
            {"canonical_key": "inventory", "statement": "bs", "values": {"FY2024": 100_000}},
            {"canonical_key": "fixed_assets_net", "statement": "bs", "values": {"FY2024": 300_000}},
            {"canonical_key": "trade_creditors", "statement": "bs", "values": {"FY2024": 80_000}},
            {"canonical_key": "short_term_debt", "statement": "bs", "values": {"FY2024": 40_000, "FY2025": 60_000}},
            {"canonical_key": "long_term_debt", "statement": "bs", "values": {"FY2024": 160_000}},
        ],
        {},
    )

    strength = figures["balance_sheet_strength"]
    assert strength["cash"] == "$50,000"
    assert strength["accounts_receivable"] == "$250,000"
    assert strength["net_debt"] == "Not available"
    assert strength["operating_working_capital"] == "Not available"
    assert strength["ntoa"] == "Not available"
    assert strength["borrowing_base_proxy"] == "Not available"
    assert figures["requested_facility_summary"]["existing_borrowings"] == "At least $60,000"

    alignment = figures["balance_sheet_strength_table"]["rows"][0][3]
    assert "only the FY2025 snapshot" in alignment
    rows = {row[0]: row for row in figures["balance_sheet_strength_table"]["rows"]}
    assert rows["Operating working capital"][1] == "Not available"
    assert rows["NTOA"][1] == "Not available"
    assert rows["Borrowing-base proxy"][1] == "Not available"


def test_combined_trade_captions_do_not_feed_credit_ar_ap_working_capital_or_collateral():
    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "revenue", "statement": "pnl", "values": {"FY2025": 1_000_000}},
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 200_000}},
            {"canonical_key": "trade_and_other_receivables", "statement": "bs", "values": {"FY2025": 220_000}},
            {"canonical_key": "trade_and_other_payables", "statement": "bs", "values": {"FY2025": 90_000}},
            {"canonical_key": "inventory", "statement": "bs", "values": {"FY2025": 50_000}},
            {"canonical_key": "fixed_assets_net", "statement": "bs", "values": {"FY2025": 120_000}},
            {"canonical_key": "total_current_assets", "statement": "bs", "values": {"FY2025": 300_000}},
            {"canonical_key": "total_current_liab", "statement": "bs", "values": {"FY2025": 150_000}},
        ],
        {},
    )

    strength = figures["balance_sheet_strength"]
    assert strength["accounts_receivable"] == "Not available"
    assert strength["combined_trade_and_other_receivables"] == "$220,000"
    assert strength["accounts_payable"] == "Not available"
    assert strength["combined_trade_and_other_payables"] == "$90,000"
    assert strength["operating_working_capital"] == "Not available"
    assert strength["ntoa"] == "Not available"
    assert strength["borrowing_base_proxy"] == "Not available"
    rows = {row[0]: row for row in figures["balance_sheet_strength_table"]["rows"]}
    assert "excluded from pure trade-receivables" in rows["Trade and other receivables (combined)"][3].lower()
    assert "excluded from pure trade-payables" in rows["Trade and other payables (combined)"][3].lower()
    assert "not calculated because combined trade-and-other" in rows["Operating working capital"][3].lower()
    assert "not calculated because the receivables caption is combined" in rows["Borrowing-base proxy"][3].lower()


@pytest.mark.parametrize(
    ("asset_total", "payables", "short_term_debt", "liability_total", "expected_note"),
    [
        (180_000, 60_000, 10_000, 100_000, "cash, receivables, and inventory exceed reported total current assets by $20,000"),
        (250_000, 120_000, 10_000, 100_000, "trade payables and short-term debt exceed reported total current liabilities by $30,000"),
    ],
)
def test_credit_working_capital_withheld_when_extracted_components_exceed_reported_totals(
    asset_total, payables, short_term_debt, liability_total, expected_note
):
    from main import _evidence_mode_report_content_from_inputs

    financial_rows = [
        {"statement": "bs", "canonical_key": "cash_and_bank", "values": {"FY2025": 50_000}},
        {"statement": "bs", "canonical_key": "trade_debtors", "values": {"FY2025": 100_000}},
        {"statement": "bs", "canonical_key": "inventory", "values": {"FY2025": 50_000}},
        {"statement": "bs", "canonical_key": "total_current_assets", "values": {"FY2025": asset_total}},
        {"statement": "bs", "canonical_key": "fixed_assets_net", "values": {"FY2025": 200_000}},
        {"statement": "bs", "canonical_key": "trade_creditors", "values": {"FY2025": payables}},
        {"statement": "bs", "canonical_key": "short_term_debt", "values": {"FY2025": short_term_debt}},
        {"statement": "bs", "canonical_key": "total_current_liab", "values": {"FY2025": liability_total}},
    ]

    figures = compute_bank_credit_figures(financial_rows, {})

    assert figures["balance_sheet_strength"]["operating_working_capital"] == "Not available"
    assert figures["balance_sheet_strength"]["ntoa"] == "Not available"
    strength_rows = {row[0]: row for row in figures["balance_sheet_strength_table"]["rows"]}
    assert strength_rows["Operating working capital"][1] == "Not available"
    assert strength_rows["NTOA"][1] == "Not available"
    assert expected_note in strength_rows["Operating working capital"][3]

    # The deterministic report compiler must carry the unavailable value and
    # reconciliation explanation into the actual credit-paper section.
    content = _evidence_mode_report_content_from_inputs(
        report_type="bank_credit_paper",
        company_name="Reconciliation Check Limited",
        financial_rows=financial_rows,
        valuation_result=None,
        bank_credit_figures=figures,
        research_brief={},
        intake_answers={},
    )
    compiled_rows = {
        row[0]: row
        for row in content["balance_sheet_debt_capacity"]["table"]["rows"]
    }
    assert compiled_rows["Operating working capital"][1] == "Not available"
    assert expected_note in compiled_rows["Operating working capital"][3]


def test_build_prompt_other_report_types_unchanged_format():
    with pytest.raises(ValueError, match="bank_credit_figures is required"):
        build_prompt(
            report_type="bank_credit_paper", company_name="A", industry="", description="",
            financial_rows=[], intake_answers={}, management_team=[], ebitda_adjustments=[],
            bank_credit_figures=None,
        )
    sys_p, _ = build_prompt(
        report_type="financial_forecast", company_name="A", industry="", description="",
        financial_rows=[],
        intake_answers={"forecast_horizon": "3 years", "revenue_growth_rate": 0.05},
        management_team=[], ebitda_adjustments=[],
    )
    assert "non-empty string" in sys_p
    assert "financial_performance" not in sys_p


def test_table_sections_cover_all_quantitative_valuation_schedules():
    assert len(TABLE_SECTIONS_VALUATION) == 14
    assert set(TABLE_SECTIONS_VALUATION).issubset(set(SECTION_SCHEMAS["valuation_advisory"]))
    assert "sources" in TABLE_SECTIONS_VALUATION
    assert set(VALUATION_TABLE_SCHEDULE_KEYS) == (
        set(TABLE_SECTIONS_VALUATION) - {"market_position"}
    )
    assert VALUATION_REQUIRED_SUBTABLE_SCHEDULE_KEYS == {
        "dcf_analysis.cash_flow_schedule": "forecast_cash_flow_schedule",
        "sensitivity_and_risks.specific_risk_factors": "specific_risk_factors",
    }


def test_build_prompt_valuation_requires_python_built_table_schedules():
    valuation_result = copy.deepcopy(_sample_valuation_result())
    del valuation_result["valuation_summary_table"]

    with pytest.raises(ValueError, match="valuation_summary->valuation_summary_table"):
        build_prompt(
            report_type="valuation_advisory",
            company_name="Acme Ltd",
            industry="Digital Agency",
            description="A NZ agency.",
            financial_rows=[],
            intake_answers={
                "normalisations": [],
                "valuation_purpose": "understand_value",
                "owner_dependency": "shared",
                "customer_concentration": "10_to_25",
                "revenue_quality": "mixed",
                "revenue_outlook": "steady",
            },
            management_team=[],
            ebitda_adjustments=[],
            valuation_result=valuation_result,
        )
