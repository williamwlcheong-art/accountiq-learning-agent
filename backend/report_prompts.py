"""
Report section schemas and OpenAI prompt builders for all 5 AccountIQ report types.

SECTION_SCHEMAS: stable section key lists used by generate_report() and Phase 7 templates.
build_prompt(): returns (system_prompt, user_message) tuple for OpenAI Responses API generation.
    compute_bank_credit_figures(): deterministic proposed-facility coverage proxies and sensitivities (D-09).
"""
from __future__ import annotations

import json
import math
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from financial_reconciliation import (
    CUSTOMER_FUNDS_KEYS,
    BALANCE_SHEET_CLASSIFICATIONS,
    has_customer_funds,
    currencies_compatible,
    expand_mixed_source_period_label,
    financial_alias_conflict_reasons,
    financial_period_end_date,
    financial_period_labels_compatible,
    financial_source_identity,
    financial_sources_compatible,
    normalise_financial_period,
)
from financial_metrics import build_balance_sheet_cash_flow_model
from valuation import (
    financial_period_display_labels,
    interest_bearing_debt_from_snapshot,
    growth_assumption_source_label,
    latest_balance_sheet_snapshot,
    report_answer_label,
    working_capital_source_label,
)

# ---------------------------------------------------------------------------
# Section schemas (D-10) — stable keys used by generate_report() + Phase 7 Jinja2
# ---------------------------------------------------------------------------

TABLE_SECTIONS_VALUATION = [
    "executive_summary",
    "market_position",
    "financial_performance",
    "financial_ratio_analysis",
    "normalisations_schedule",
    "balance_sheet_summary",
    "valuation_assumptions",
    "wacc_assumptions",
    "dcf_analysis",
    "valuation_summary",
    "multiples_crosscheck",
    "sensitivity_and_risks",
    "comparable_evidence",
    "sources",
]

TABLE_SECTIONS_BANK_CREDIT = [
    "executive_summary",
    "transaction_summary",
    "sources_and_uses",
    "facilities_requested",
    "security_package",
    "financial_performance_forecast",
    "coverage_and_sensitivity",
    "balance_sheet_debt_capacity",
    "industry_and_competitive_landscape",
    "proposed_covenants",
    "key_risks_and_mitigants",
    "conditions_precedent",
    "recommendation",
]

VALUATION_TABLE_SCHEDULE_KEYS = {
    "executive_summary": "executive_summary_table",
    "financial_performance": "financial_performance_table",
    "financial_ratio_analysis": "financial_ratio_table",
    "normalisations_schedule": "normalisation_schedule",
    "balance_sheet_summary": "balance_sheet_summary_table",
    "valuation_assumptions": "assumption_source_trail",
    "wacc_assumptions": "wacc_assumptions_table",
    "dcf_analysis": "dcf_analysis_table",
    "valuation_summary": "valuation_summary_table",
    "multiples_crosscheck": "multiples_crosscheck_table",
    "sensitivity_and_risks": "sensitivity_table",
    "comparable_evidence": "comparable_evidence_table",
    "sources": "sources_table",
}

VALUATION_REQUIRED_SUBTABLE_SCHEDULE_KEYS = {
    "dcf_analysis.cash_flow_schedule": "forecast_cash_flow_schedule",
    "sensitivity_and_risks.specific_risk_factors": "specific_risk_factors",
}

SECTION_SCHEMAS: dict[str, list[str]] = {
    "valuation_advisory": [
        "introduction",
        "executive_summary",
        "business_overview",
        "market_position",
        "about_business_valuations",
        "valuation_methodology",
        "financial_performance",
        "financial_ratio_analysis",
        "normalisations_schedule",
        "balance_sheet_summary",
        "valuation_assumptions",
        "wacc_assumptions",
        "dcf_analysis",
        "valuation_summary",
        "multiples_crosscheck",
        "sensitivity_and_risks",
        "comparable_evidence",
        "sources",
        "disclaimer",
        "general_principles",
        "glossary",
    ],
    "bank_credit_paper": [
        "executive_summary",
        "transaction_summary",
        "sources_and_uses",
        "borrower_and_sponsor_profile",
        "facilities_requested",
        "security_package",
        "financial_performance_forecast",
        "coverage_and_sensitivity",
        "balance_sheet_debt_capacity",
        "industry_and_competitive_landscape",
        "proposed_covenants",
        "key_risks_and_mitigants",
        "conditions_precedent",
        "recommendation",
        "disclaimer",
    ],
    "financial_forecast": [
        "executive_summary",
        "historical_performance",
        "key_assumptions",
        "base_scenario",
        "bull_scenario",
        "bear_scenario",
        "disclaimer",
    ],
    "capital_raising": [
        "executive_summary",
        "investment_thesis",
        "business_overview",
        "financial_performance",
        "use_of_funds",
        "management_team",
        "disclaimer",
    ],
    "information_memorandum": [
        "executive_summary",
        "business_overview",
        "products_and_services",
        "operations",
        "management_team",
        "financial_performance",
        "financial_projections",
        "growth_opportunities",
        "transaction_structure",
        "disclaimer",
    ],
}

BANK_CREDIT_COVENANT_PACKAGE_LABELS = {
    "light_touch": "Light touch",
    "balanced": "Balanced",
    "more_control": "More protective",
}

BANK_CREDIT_COVENANT_DEFINITIONS = {
    "min_dscr": "Minimum DSCR",
    "min_interest_cover": "Minimum EBITDA interest cover",
    "max_senior_leverage": "Maximum senior leverage",
    "liquidity_minimum": "Minimum liquidity",
    "no_additional_debt": "No additional debt",
    "distribution_lockup": "Distribution lock-up",
    "capex_controls": "Capex / asset-disposal controls",
    "information_reporting": "Information reporting",
    "collateral_reporting": "Collateral reporting",
    "borrowing_base_reporting": "Borrowing-base reporting",
}

BANK_CREDIT_COVENANT_PACKAGE_DEFAULTS = {
    "light_touch": [
        "min_dscr",
        "max_senior_leverage",
        "information_reporting",
    ],
    "balanced": [
        "min_dscr",
        "min_interest_cover",
        "max_senior_leverage",
        "distribution_lockup",
        "information_reporting",
        "collateral_reporting",
    ],
    "more_control": [
        "min_dscr",
        "min_interest_cover",
        "max_senior_leverage",
        "liquidity_minimum",
        "no_additional_debt",
        "distribution_lockup",
        "capex_controls",
        "information_reporting",
        "collateral_reporting",
        "borrowing_base_reporting",
    ],
}

# ---------------------------------------------------------------------------
# Disclaimer requirement (REPT-06) — injected into every prompt
# ---------------------------------------------------------------------------

_DISCLAIMER_INSTRUCTION = (
    "IMPORTANT COMPLIANCE REQUIREMENT (REPT-06): "
    "The dedicated 'disclaimer' section must state that the report is indicative only, "
    "does not constitute financial advice, should not be relied on as a substitute for "
    "independent professional advice, and is subject to the Financial Markets Conduct Act "
    "(FMCA). Do not repeat disclaimer wording at the end of every other section."
)

_SYSTEM_BASE = (
    "You are a professional financial report writer producing completed professional reports for New Zealand and "
    "Australian SMEs. Write in clear, professional business English. Be specific and data-driven — "
    "reference the exact numbers provided. Do not invent numbers or assumptions not given to you. "
    "Preserve each tax line's source label and sign. If its direction is not established, do not call it a tax "
    "expense or benefit or use it to derive earnings or credit metrics; disclose the limitation. "
    "Return your response as a single valid JSON object using the exact section schema supplied below. "
    "Do not use markdown code fences around the JSON. "
    "\n\n"
    + _DISCLAIMER_INSTRUCTION
)


# ---------------------------------------------------------------------------
# Helper: format financial rows for prompt context
# ---------------------------------------------------------------------------

def _format_financials(financial_rows: list[dict]) -> str:
    """Group financial_rows by statement type and format as a readable table."""
    by_type: dict[str, list] = {}
    for row in financial_rows:
        st = row.get("statement", "pnl")
        by_type.setdefault(st, []).append(row)

    lines = []
    stmt_labels = {"pnl": "P&L / Income Statement", "bs": "Balance Sheet",
                   "cf": "Cash Flow Statement", "eq": "Statement of Changes in Equity"}
    for st in ("pnl", "bs", "cf", "eq"):
        if st not in by_type:
            continue
        lines.append(f"\n### {stmt_labels.get(st, st.upper())}")
        for row in by_type[st]:
            vals = row.get("values", {})
            period_labels = row.get("period_labels", {})
            if isinstance(vals, dict):
                vals_str = "; ".join(
                    f"{period_labels.get(yr, yr) if isinstance(period_labels, dict) else yr}: {v:,.0f}"
                    for yr, v in sorted(vals.items()) if v is not None
                )
            else:
                vals_str = str(vals)
            key = row.get("canonical_key") or row.get("row_key", "?")
            if st == "cf" and key == "depreciation_addback":
                source_labels = row.get("source_labels")
                captions = sorted({
                    str(label).strip()
                    for label in (source_labels.values() if isinstance(source_labels, dict) else [])
                    if str(label).strip()
                })
                source_details = row.get("source_details")
                detail_parts = []
                if isinstance(source_details, dict):
                    for period, detail in sorted(source_details.items()):
                        if not isinstance(detail, dict):
                            continue
                        source = str(detail.get("filename") or "").strip()
                        exact_period = str(detail.get("source_period") or period)
                        try:
                            page = int(detail.get("source_page"))
                        except (TypeError, ValueError):
                            page = 0
                        if page > 0:
                            source = f"{source}, PDF page {page}" if source else f"PDF page {page}"
                        if source:
                            detail_parts.append(f"{period} (source period {exact_period}): {source}")
                label = "Supplemental D&A from supporting cash-flow reconciliation (not a cash-flow activity)"
                if captions:
                    label += "; source caption: " + "; ".join(captions)
                if detail_parts:
                    label += "; source file/page: " + "; ".join(detail_parts)
                lines.append(f"  {label}: {vals_str}")
            else:
                lines.append(f"  {key}: {vals_str}")

    return "\n".join(lines) if lines else "No financial data extracted."


def _require_valuation_table_schedules(valuation_result: dict) -> None:
    """Require every valuation table section to have an AccountIQ-calculated schedule."""
    missing: list[str] = []
    for section, schedule_key in VALUATION_TABLE_SCHEDULE_KEYS.items():
        table = valuation_result.get(schedule_key)
        rows = table.get("rows") if isinstance(table, dict) else None
        headers = table.get("headers") if isinstance(table, dict) else None
        if not isinstance(headers, list) or not isinstance(rows, list) or not rows:
            missing.append(f"{section}->{schedule_key}")

    for section, schedule_key in VALUATION_REQUIRED_SUBTABLE_SCHEDULE_KEYS.items():
        table = valuation_result.get(schedule_key)
        rows = table.get("rows") if isinstance(table, dict) else None
        headers = table.get("headers") if isinstance(table, dict) else None
        if not isinstance(headers, list) or not isinstance(rows, list) or not rows:
            missing.append(f"{section}->{schedule_key}")

    if missing:
        raise ValueError(
            "valuation_result is missing required AccountIQ-calculated valuation table schedules: "
            + ", ".join(missing)
        )


_VALUATION_INTAKE_FIELD_LABELS = {
    "valuation_purpose": "Valuation purpose",
    "owner_dependency": "Owner or key-person dependency",
    "customer_concentration": "Largest-customer concentration",
    "revenue_quality": "Revenue predictability",
    "revenue_outlook": "Revenue outlook",
    "private_context": "Other private context",
    "business_address": "Business / premises address",
    "instructing_party": "Instructing party / intended recipient",
    "valuation_date": "Preferred valuation date",
    "source_information": "Source inventory",
    "operations_and_services": "Operations and services",
    "forecast_pipeline_evidence": "Forecast / pipeline support",
    "premises_and_lease": "Premises / lease context",
    "management_continuity": "Management continuity",
    "debt_override": "Interest-bearing debt override",
    "cash_override": "Cash at valuation date",
    "surplus_assets": "Surplus or non-operating assets",
    "replacement_manager_cost": "Replacement manager cost",
    "owner_remuneration_replaced": "Owner remuneration already expensed and replaced",
    "custom_growth_rate": "Specific supported annual revenue growth",
}

_VALUATION_OWNER_LABEL_FIELDS = {
    "valuation_purpose",
    "owner_dependency",
    "customer_concentration",
    "revenue_quality",
    "revenue_outlook",
}

_VALUATION_PRIVATE_INTAKE_FIELDS = (
    "valuation_purpose",
    "owner_dependency",
    "customer_concentration",
    "revenue_quality",
    "revenue_outlook",
    "private_context",
    "business_address",
    "instructing_party",
    "valuation_date",
    "source_information",
    "operations_and_services",
    "forecast_pipeline_evidence",
    "premises_and_lease",
    "management_continuity",
)

_VALUATION_OPTIONAL_EXPERT_FIELDS = {
    "debt_override",
    "cash_override",
    "surplus_assets",
    "replacement_manager_cost",
    "owner_remuneration_replaced",
    "custom_growth_rate",
}


def _format_valuation_private_intake(intake_answers: dict) -> str:
    """Format valuation intake for the live prompt using report-ready labels."""
    lines: list[str] = []
    intake_answers = intake_answers or {}
    for key in _VALUATION_PRIVATE_INTAKE_FIELDS:
        value = intake_answers.get(key)
        if value in (None, ""):
            continue
        field_label = _VALUATION_INTAKE_FIELD_LABELS.get(key, key.replace("_", " ").title())
        if key in _VALUATION_OWNER_LABEL_FIELDS:
            display_value = report_answer_label(key, str(value))
        else:
            display_value = str(value).strip()
        lines.append(f"- {field_label}: {display_value}")
    return "\n".join(lines) or "Not provided."


def _format_valuation_optional_expert_overrides(intake_answers: dict) -> str:
    """Format collapsed advanced valuation inputs separately from private facts."""
    lines: list[str] = []
    for key in (
        "replacement_manager_cost",
        "owner_remuneration_replaced",
        "debt_override",
        "cash_override",
        "surplus_assets",
        "custom_growth_rate",
    ):
        value = (intake_answers or {}).get(key)
        if value in (None, ""):
            continue
        field_label = _VALUATION_INTAKE_FIELD_LABELS.get(key, key.replace("_", " ").title())
        lines.append(f"- {field_label}: {str(value).strip()}")
    return "\n".join(lines) or "Not provided."


# ---------------------------------------------------------------------------
# Bank Credit Paper: compute proposed-facility coverage and sensitivity (D-09)
# ---------------------------------------------------------------------------

def normalise_bank_credit_covenant_selection(intake_answers: dict | None) -> dict:
    """Return a safe covenant package and ordered covenant key selection."""
    intake_answers = intake_answers or {}
    package_level = str(intake_answers.get("covenant_package_level") or "balanced").strip()
    if package_level not in BANK_CREDIT_COVENANT_PACKAGE_DEFAULTS:
        package_level = "balanced"

    raw_selection = intake_answers.get("selected_covenants")
    selected: list[str] = []
    if isinstance(raw_selection, str):
        selected = [
            item.strip()
            for item in raw_selection.replace("\n", ",").split(",")
            if item.strip()
        ]
    elif isinstance(raw_selection, (list, tuple, set)):
        selected = [str(item).strip() for item in raw_selection if str(item).strip()]

    if selected:
        selected = [
            key
            for key in BANK_CREDIT_COVENANT_DEFINITIONS
            if key in selected
        ]
    else:
        selected = list(BANK_CREDIT_COVENANT_PACKAGE_DEFAULTS[package_level])

    if not selected:
        selected = list(BANK_CREDIT_COVENANT_PACKAGE_DEFAULTS["balanced"])

    raw_notes = str(intake_answers.get("covenant_package_notes") or "").strip()
    notes = " ".join(raw_notes.split())

    return {
        "level": package_level,
        "label": BANK_CREDIT_COVENANT_PACKAGE_LABELS.get(package_level, "Balanced"),
        "selected_keys": selected,
        "selected_labels": [BANK_CREDIT_COVENANT_DEFINITIONS[key] for key in selected],
        "notes": notes,
    }


def _build_bank_credit_covenants_table(
    selected_covenants: list[str],
    *,
    min_dscr: float,
    min_icr: float,
    max_leverage: float,
    lvr_pct: float,
) -> dict:
    """Build the proposed-covenant table from user-selected covenant keys."""
    rows_by_key = {
        "min_dscr": [
            "Minimum DSCR",
            f">= {min_dscr:.2f}x",
            "Test quarterly on trailing 12-month lender EBITDA / cash interest plus scheduled principal.",
            "Protects principal and interest serviceability.",
        ],
        "min_interest_cover": [
            "Minimum EBITDA interest cover",
            f">= {min_icr:.2f}x",
            "Illustrative lender EBITDA / cash interest test; confirm the bank's contractual ratio definition and EBITDA adjustments.",
            "Shows proposed-facility interest headroom when funding cost changes.",
        ],
        "max_senior_leverage": [
            "Maximum senior leverage",
            f"<= {max_leverage:.2f}x",
            "Debt / latest uploaded EBITDA until formal lender EBITDA and permitted adjustments are agreed.",
            "Constrains over-leverage and keeps debt sized to maintainable cash earnings.",
        ],
        "liquidity_minimum": [
            "Minimum liquidity",
            "To be agreed with lender",
            "Set as a minimum cash / undrawn headroom test once seasonality and working-capital needs are confirmed.",
            "Gives early warning where cash conversion weakens before a payment default.",
        ],
        "no_additional_debt": [
            "No additional debt",
            "No new financial indebtedness without lender consent",
            "Permit ordinary-course trade creditors but restrict new loans, leases, asset finance or subordinated debt.",
            "Prevents security dilution, hidden leverage and cash-flow leakage.",
        ],
        "distribution_lockup": [
            "Distribution lock-up",
            f"Lock-up if contractual DSCR < {max(min_dscr + 0.10, 1.50):.2f}x",
            "Permit debt-service distributions but restrict discretionary dividends, drawings or shareholder repayments while stressed.",
            "Preserves cash for the lender when coverage headroom narrows.",
        ],
        "capex_controls": [
            "Capex / asset-disposal controls",
            "Outside approved budget requires lender consent",
            "Set annual capex and disposal permissions after fleet, plant or property schedules are reviewed.",
            "Protects collateral quality and prevents cash drain from unfunded growth.",
        ],
        "information_reporting": [
            "Information reporting",
            "Monthly management accounts; annual accounts; compliance certificate",
            "Timing, template and officer certification to be agreed with the bank.",
            "Lets the lender monitor trading, covenant headroom and early-warning indicators.",
        ],
        "collateral_reporting": [
            "Collateral reporting",
            "AR/AP/stock aging, fleet/property valuation and insurance schedule where relevant",
            "Required where receivables, stock, fixed assets, fleet or property support the lend.",
            "Confirms borrowing-base support, security value and insurance coverage.",
        ],
        "borrowing_base_reporting": [
            "Borrowing-base reporting",
            f"Eligibility and advance rates to be agreed; target LVR / advance-rate input is {lvr_pct:.1f}%" if lvr_pct else "Eligibility and advance rates to be agreed",
            "Use receivables, stock and fixed-asset schedules to reconcile eligible collateral against outstanding debt.",
            "Helps right-size working-capital or asset-backed facilities as collateral moves.",
        ],
    }
    return {
        "headers": ["Covenant / control", "Proposed threshold or requirement", "Mechanics / headroom", "Why it matters"],
        "rows": [
            rows_by_key[key]
            for key in selected_covenants
            if key in rows_by_key
        ],
    }


def compute_bank_credit_figures(
    financial_rows: list[dict],
    intake_answers: dict,
    *,
    cash_flow_review: dict | None = None,
    balance_sheet_review: dict | None = None,
) -> dict:
    """
    Deterministic computations for Bank Credit Paper:
    - proposed-facility EBITDA debt-service and interest-cover proxies
    - 3-year financial trend table (revenue, EBITDA, net profit)
    - Historical cash-flow analysis with source periods and reconciliation status
    - Rate and EBITDA downside sensitivity
    - Balance-sheet strength and NTOA view
    - Debt-capacity constraints using leverage, coverage, collateral/LVR and NTOA

    The language model may explain these figures, but must not recalculate them.
    """
    intake_answers = intake_answers or {}

    def _answer_number(key: str, default: float = 0.0) -> float:
        value = intake_answers.get(key, default)
        try:
            return float(value or default)
        except (TypeError, ValueError):
            return default

    def _get_values(rows: list[dict], key: str, statement: str = "pnl") -> dict:
        """Return the period->value dict for a given row key and statement type."""
        for r in rows:
            canonical = r.get("canonical_key") or r.get("row_key", "")
            if canonical == key and r.get("statement") == statement:
                vals = r.get("values", {})
                if isinstance(vals, dict):
                    return vals
                # Handle financial_rows from main.py format (period/value columns)
                return {}
        return {}

    def _first_values(statement: str, *keys: str) -> dict:
        for key in keys:
            values = _get_values(financial_rows, key, statement)
            if values:
                return values
        return {}

    def _latest(values: dict) -> float:
        if not values:
            return 0.0
        latest_period = sorted(values.keys())[-1]
        try:
            return float(values.get(latest_period) or 0.0)
        except (TypeError, ValueError):
            return 0.0

    def _latest_optional(values: dict) -> float | None:
        """Return an extracted value without turning a missing line into zero."""
        if not values:
            return None
        latest_period = sorted(values.keys())[-1]
        value = values.get(latest_period)
        if value in (None, ""):
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _latest_for(statement: str, *keys: str) -> float:
        return _latest(_first_values(statement, *keys))

    def _latest_for_optional(statement: str, *keys: str) -> float | None:
        return _latest_optional(_first_values(statement, *keys))

    def _periods_for_values(values: dict) -> list[str]:
        labels = {
            normalise_financial_period(period)
            for period in values
            if str(period or "").strip()
        }
        return sorted(labels)

    def _latest_period_for(statement: str, *keys: str) -> str:
        periods = _periods_for_values(_first_values(statement, *keys))
        if not periods:
            return "Not available"
        latest_period = periods[-1]
        return financial_period_display_labels(financial_rows, statement).get(
            latest_period,
            latest_period,
        )

    def _latest_statement_periods(statement: str) -> list[str]:
        latest_by_row = []
        for row in financial_rows:
            if row.get("statement") != statement:
                continue
            values = row.get("values")
            if isinstance(values, dict):
                periods = _periods_for_values(values)
                if periods:
                    latest_by_row.append(periods[-1])
        return sorted(set(latest_by_row))

    def _period_order_key(period: str) -> tuple[int, int, str]:
        if period.startswith("FY") and period[2:].isdigit():
            return (0, int(period[2:]), period)
        return (1, 0, period)

    def _period_value_map(values: dict) -> dict[str, float | None]:
        """Normalise period labels for same-period matching without filling gaps."""
        mapped: dict[str, float | None] = {}
        for period, value in values.items():
            label = normalise_financial_period(period)
            try:
                mapped[label] = None if value in (None, "") else float(value)
            except (TypeError, ValueError):
                mapped[label] = None
        return mapped

    def _financial_line_series(keys: tuple[str, ...], statement: str = "pnl") -> dict[str, dict]:
        """Resolve P&L aliases without choosing conflicting rows silently."""
        candidates_by_period: dict[str, list[dict]] = {}
        for row in financial_rows or []:
            if not isinstance(row, dict) or str(row.get("statement") or "").lower() != statement:
                continue
            key = str(row.get("canonical_key") or row.get("row_key") or "").strip().lower()
            if key not in keys:
                continue
            row_values = row.get("values")
            period_values = (
                row_values.items()
                if isinstance(row_values, dict)
                else [(row.get("period"), row.get("value"))]
            )
            row_currencies = row.get("currencies")
            row_period_labels = row.get("period_labels")
            for raw_period, raw_value in period_values:
                if not raw_period or raw_value in (None, ""):
                    continue
                try:
                    value = float(raw_value)
                except (TypeError, ValueError):
                    continue
                if not math.isfinite(value):
                    continue
                raw_period_text = str(raw_period).strip()
                period = normalise_financial_period(raw_period_text)
                source_period = (
                    row_period_labels.get(raw_period_text)
                    if isinstance(row_period_labels, dict)
                    else None
                )
                if not source_period and (
                    not isinstance(row_values, dict)
                    or raw_period_text == str(row.get("period") or "").strip()
                ):
                    source_period = row.get("period_label") or row.get("source_period")
                currency = (
                    row_currencies.get(raw_period_text)
                    if isinstance(row_currencies, dict) and raw_period_text in row_currencies
                    else row.get("currency")
                )
                candidates_by_period.setdefault(period, []).append({
                    "row_key": key,
                    "value": value,
                    "currency": str(currency or "").strip().upper() or None,
                    "source_period": expand_mixed_source_period_label(source_period or raw_period_text),
                    "identity": financial_source_identity(row, raw_period_text),
                })

        result: dict[str, dict] = {}
        for period, candidates in candidates_by_period.items():
            reasons = financial_alias_conflict_reasons(candidates, period)
            known_currencies = {
                str(item.get("currency") or "").strip().upper()
                for item in candidates
                if item.get("currency")
            }
            status = None
            source_conflict = any(
                left["row_key"] == right["row_key"]
                and not financial_sources_compatible([left["identity"], right["identity"]])
                for index, left in enumerate(candidates)
                for right in candidates[index + 1:]
            )
            if "values" in reasons or source_conflict:
                status = "Review source lines"
            elif "reporting dates" in reasons or not financial_period_labels_compatible(
                [set(item["source_period"]) for item in candidates],
                period,
                allow_annual_continuation=True,
            ):
                status = "Not comparable"
            elif "currencies" in reasons or not currencies_compatible(
                [item.get("currency") for item in candidates]
            ):
                status = "Currency mismatch" if len(known_currencies) > 1 else "Currency not identified"

            selected = next(
                item
                for key in keys
                for item in candidates
                if item["row_key"] == key
            )
            result[period] = {
                "value": float(selected["value"]) if status is None else None,
                "currency": selected.get("currency"),
                "labels": set().union(*(set(item["source_period"]) for item in candidates)),
                "identity": selected["identity"],
                "status": status,
            }
        return result

    def _trend_margin_status(period: str, revenue: dict | None, ebitda: dict | None) -> str | None:
        infos = [revenue, ebitda]
        if any(info and info.get("status") == "Review source lines" for info in infos):
            return "Review source lines"
        if any(info and info.get("status") == "Not comparable" for info in infos):
            return "Not comparable"
        if any(info and info.get("status") in {"Currency mismatch", "Currency not identified"} for info in infos):
            return next(
                info["status"]
                for info in infos
                if info and info.get("status") in {"Currency mismatch", "Currency not identified"}
            )
        if any(info is None or info.get("value") is None for info in infos):
            return "Not available"
        labels = [set(info["labels"]) for info in infos if info]
        if not financial_period_labels_compatible(
            labels, period, allow_annual_continuation=True
        ):
            return "Not comparable"
        currencies = [info.get("currency") for info in infos if info]
        if not currencies_compatible(currencies):
            known = {currency for currency in currencies if currency}
            return "Currency mismatch" if len(known) > 1 else "Currency not identified"
        return None

    def _trend_period_label(period: str, infos: list[tuple[str, dict | None]]) -> str:
        display_period = financial_period_display_labels(financial_rows, "pnl").get(period, period)
        if "mixed source periods" in display_period.lower():
            display_period = period
        details: list[tuple[str, str]] = []
        for metric, info in infos:
            if not info:
                continue
            labels = sorted(str(label).strip() for label in info.get("labels", set()) if str(label).strip())
            descriptive = [
                label for label in labels
                if label.casefold() not in {
                    period.casefold(),
                    period.replace("FY", "").casefold(),
                    display_period.casefold(),
                }
                and len(label) > 6
            ]
            if descriptive:
                details.append((metric, " / ".join(descriptive)))
        if not details:
            return display_period
        distinct_labels = {label for _metric, label in details}
        if len(distinct_labels) == 1:
            return f"{display_period} — {next(iter(distinct_labels))}"
        return f"{display_period} — " + "; ".join(
            f"{metric}: {label}" for metric, label in details
        )

    def _pnl_period_source_context(period: str) -> tuple[set[str], list[str | None]]:
        labels: set[str] = set()
        currencies: list[str | None] = []
        for row in financial_rows or []:
            if not isinstance(row, dict) or str(row.get("statement") or "").lower() != "pnl":
                continue
            row_values = row.get("values")
            period_values = (
                row_values.items()
                if isinstance(row_values, dict)
                else [(row.get("period"), row.get("value"))]
            )
            row_currencies = row.get("currencies")
            row_period_labels = row.get("period_labels")
            for raw_period, raw_value in period_values:
                if not raw_period or raw_value in (None, ""):
                    continue
                raw_period_text = str(raw_period).strip()
                if normalise_financial_period(raw_period_text) != period:
                    continue
                source_period = (
                    row_period_labels.get(raw_period_text)
                    if isinstance(row_period_labels, dict)
                    else None
                )
                if not source_period and (
                    not isinstance(row_values, dict)
                    or raw_period_text == str(row.get("period") or "").strip()
                ):
                    source_period = row.get("period_label") or row.get("source_period")
                labels.update(expand_mixed_source_period_label(source_period or raw_period_text))
                currency = (
                    row_currencies.get(raw_period_text)
                    if isinstance(row_currencies, dict) and raw_period_text in row_currencies
                    else row.get("currency")
                )
                currencies.append(str(currency or "").strip().upper() or None)
        return labels or {period}, currencies

    def _combined_period_label(*periods: str) -> str:
        labels = sorted({period for period in periods if period != "Not available"})
        if not labels:
            return "Not available"
        return labels[0] if len(labels) == 1 else "Mixed: " + ", ".join(labels)

    def _fmt_amount(value: float | None) -> str:
        if value is None:
            return "Not available"
        return f"${value:,.0f}"

    def _fmt_coverage_ebitda(value: float | None) -> str:
        if value is None:
            return "Not available"
        # Keep at least three decimals in millions, and retain cents when
        # rounding to thousands would conceal a material amount.
        digits = f"{abs(value) / 1_000_000:,.8f}"
        whole, fraction = digits.split(".")
        fraction = fraction.rstrip("0").ljust(3, "0")
        compact = f"${whole}.{fraction}m"
        return f"({compact})" if value < 0 else compact

    def _fmt_signed_amount(value: float | None) -> str:
        if value is None:
            return "Not available"
        return f"(${abs(value):,.0f})" if value < 0 else _fmt_amount(value)

    def _fmt_cash_flow_amount(value: float | None) -> str:
        if value is None:
            return "Not available"
        return f"(${abs(value):,.0f})" if value < 0 else f"${value:,.0f}"

    def _fmt_ratio(value: float | None, suffix: str = "x") -> str:
        if value is None:
            return "N/M"
        return f"{value:.2f}{suffix}"

    def _coverage_ratio(earnings: float | None, debt_service: float) -> str:
        if earnings is None:
            return "Not available"
        if debt_service <= 0:
            return "N/M"
        return _fmt_ratio(round(earnings / debt_service, 2))

    def _fmt_percent(value: float | None) -> str:
        if value is None:
            return "Not available"
        return f"{value:.1f}%"

    def _answer_text(key: str, default: str = "Not provided") -> str:
        value = intake_answers.get(key)
        if value in (None, ""):
            return default
        return str(value).strip()

    def _friendly_choice(value: object) -> str:
        text = str(value or "").strip()
        return text.replace("_", " ") if text else "Not provided"

    amount = _answer_number("amount_requested")
    raw_term = intake_answers.get("proposed_term_years", 1.0)
    try:
        if isinstance(raw_term, bool):
            raise ValueError
        term = float(raw_term)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("The facility term must be between 0.25 and 30 years.") from None
    if not math.isfinite(term) or not 0.25 <= term <= 30:
        raise ValueError("The facility term must be between 0.25 and 30 years.")
    term_display = f"{term:.1f}" if term.is_integer() else f"{term:g}"
    funding_cost_pct = _answer_number("conservative_funding_cost_pct", _answer_number("interest_rate", 0.0))
    funding_rate = funding_cost_pct / 100.0 if funding_cost_pct else 0.0
    lvr_pct = _answer_number("lvr_percent", 0.0)
    lvr_rate = lvr_pct / 100.0 if lvr_pct else 0.0
    security_value = _answer_number("security_value", 0.0)
    repayment_profile = str(intake_answers.get("repayment_profile") or "principal_and_interest")
    amortising = repayment_profile != "interest_only"
    interest_only_period = 0
    if repayment_profile == "interest_only_then_amortising":
        try:
            raw_interest_only_period = float(intake_answers.get("interest_only_period_years"))
        except (TypeError, ValueError):
            raise ValueError("A whole-year interest-only period is required for staged amortisation.")
        if (
            not math.isfinite(raw_interest_only_period)
            or not raw_interest_only_period.is_integer()
            or not term.is_integer()
            or term < 2
            or raw_interest_only_period <= 0
            or raw_interest_only_period >= term
        ):
            raise ValueError("Staged amortisation requires a whole-year term of at least two years and a shorter positive whole-year interest-only period.")
        interest_only_period = int(raw_interest_only_period)
    amortisation_years = term - interest_only_period if amortising else 0.0
    annual_principal = amount / amortisation_years if amount > 0 and amortising and amortisation_years > 0 else 0.0
    annual_interest = amount * funding_rate if amount > 0 and funding_rate > 0 else 0.0
    annual_debt_service = annual_interest + annual_principal
    first_year_fraction = min(term, 1.0)
    year_one_principal = 0.0 if interest_only_period else annual_principal * first_year_fraction
    year_one_debt_service = annual_interest * first_year_fraction + year_one_principal
    min_dscr = _answer_number("minimum_dscr", 1.40) or 1.40
    min_icr = _answer_number("minimum_interest_cover", 3.00) or 3.00
    max_leverage = _answer_number("maximum_senior_leverage", 2.50) or 2.50
    covenant_package = normalise_bank_credit_covenant_selection(intake_answers)
    transaction_value = _answer_number("transaction_value", _answer_number("purchase_price", 0.0))
    refinance_amount = _answer_number(
        "refinance_amount" if intake_answers.get("refinance_amount") not in (None, "") else "existing_debt_to_refinance"
    )
    transaction_costs = _answer_number(
        "transaction_costs" if intake_answers.get("transaction_costs") not in (None, "") else "transaction_fees"
    )
    working_capital_buffer = _answer_number("working_capital_buffer", 0.0)
    equity_contribution = _answer_number("equity_contribution", 0.0)
    sponsor_bridge_amount = _answer_number("sponsor_bridge_amount", 0.0)
    sponsor_bridge_term_months = _answer_number("sponsor_bridge_term_months", 0.0)

    from financial_metrics import derive_ebitda_values
    revenue_lines = _financial_line_series(("revenue", "sales", "turnover", "operating_revenue"))
    net_profit_lines = _financial_line_series(("net_profit", "net_profit_after_tax"))
    operating_cash_lines = _financial_line_series(("operating_cashflow",), "cf")
    ebitda_lines = _financial_line_series(("ebitda",))
    for source_period, value in derive_ebitda_values(financial_rows).items():
        period = normalise_financial_period(source_period)
        if period in ebitda_lines:
            continue
        source_labels, source_currencies = _pnl_period_source_context(period)
        status = None
        if not financial_period_labels_compatible(
            [source_labels], period, allow_annual_continuation=True
        ):
            status = "Not comparable"
        elif not currencies_compatible(source_currencies):
            known = {currency for currency in source_currencies if currency}
            status = "Currency mismatch" if len(known) > 1 else "Currency not identified"
        ebitda_lines[period] = {
            "value": float(value) if status is None else None,
            "currency": next((currency for currency in source_currencies if currency), None),
            "labels": source_labels,
            "status": status,
        }
    revenue_vals = {
        period: float(info["value"])
        for period, info in revenue_lines.items()
        if info.get("value") is not None and not info.get("status")
    }
    net_profit_vals = {
        period: float(info["value"])
        for period, info in net_profit_lines.items()
        if info.get("value") is not None and not info.get("status")
    }
    ebitda_vals = {
        period: float(info["value"])
        for period, info in ebitda_lines.items()
        if info.get("value") is not None and not info.get("status")
    }
    interest_vals = _get_values(financial_rows, "interest_expense")
    depreciation_vals = _first_values("pnl", "depreciation_amortisation", "depreciation")

    # Keep historical cash-flow statement lines separate from EBITDA-based
    # debt-service coverage. Period matching is explicit and missing cells are
    # never inferred from the P&L or balance sheet.
    cash_flow_keys = (
        "operating_cashflow",
        "investing_cashflow",
        "financing_cashflow",
        "effect_of_exchange_rate_changes",
        "net_change_in_cash",
    )
    cash_flow_values = {
        key: _period_value_map(_first_values("cf", key))
        for key in cash_flow_keys
    }
    cash_flow_periods = sorted(
        {period for values in cash_flow_values.values() for period in values},
        key=_period_order_key,
    )[-3:]
    net_profit_by_period = _period_value_map(net_profit_vals)
    cash_flow_review_by_period = {
        normalise_financial_period(item.get("period")): item
        for item in (cash_flow_review or {}).get("periods", [])
        if isinstance(item, dict) and item.get("period")
    }

    def _format_cash_flow_check(period: str, values: dict[str, float | None]) -> str:
        review = cash_flow_review_by_period.get(period)
        if review is not None:
            checks = [check for check in review.get("checks", []) if isinstance(check, dict)]
            check_statuses = [str(check.get("status") or "").lower() for check in checks]
            review_checks = [check for check in checks if str(check.get("status") or "").lower() == "review"]
            if review_checks:
                review_details = []
                for check in review_checks:
                    name = str(check.get("name") or "Cash-flow reconciliation")
                    if "balance-sheet cash" in name.lower():
                        label = "balance-sheet cash movement variance"
                    elif "activity total" in name.lower() or "net cash movement" in name.lower():
                        label = "activity total variance"
                    else:
                        label = "reconciliation variance"
                    try:
                        amount = _fmt_cash_flow_amount(float(check.get("difference")))
                    except (TypeError, ValueError):
                        amount = "Not available"
                    review_details.append(f"{label} {amount}")
                return "Review: " + "; ".join(review_details)
            missing = review.get("missing_categories") or []
            if missing:
                labels = {
                    "operating_cashflow": "operating cash flow",
                    "investing_cashflow": "investing cash flow",
                    "financing_cashflow": "financing cash flow",
                    "net_change_in_cash": "net change in cash",
                }
                missing_labels = ", ".join(labels.get(key, str(key)) for key in missing)
                return f"Incomplete: missing {missing_labels}"
            if review.get("activity_periods_aligned") is False:
                return "Not comparable: cash-flow activity lines use different reporting periods"
            if review.get("activity_sources_aligned") is False:
                return "Not comparable: cash-flow activity lines come from different source files"
            if review.get("separate_exchange_source"):
                return "Not comparable: exchange-rate effect comes from a separate source file; confirm the statement and reporting perimeter"
            if check_statuses:
                return "Reconciled"
            return "Not checked"

        required_components = (
            "operating_cashflow",
            "investing_cashflow",
            "financing_cashflow",
            "net_change_in_cash",
        )
        components = [values.get(key) for key in required_components]
        if all(value is not None for value in components):
            activity_total = sum(float(values[key]) for key in required_components[:3])
            if values.get("effect_of_exchange_rate_changes") is not None:
                activity_total += float(values["effect_of_exchange_rate_changes"])
            reported_change = float(values["net_change_in_cash"])
            difference = reported_change - activity_total
            tolerance = max(1.0, abs(reported_change) * 0.005)
            if abs(difference) <= tolerance:
                return "Reconciled"
            return f"Review: cash-flow total variance {_fmt_cash_flow_amount(difference)}"
        if any(value is not None for value in components):
            return "Incomplete: one or more cash-flow lines were not extracted"
        return "Not checked"

    historical_cash_flow_rows: list[list[str]] = []
    for period in cash_flow_periods:
        period_values = {
            key: values.get(period)
            for key, values in cash_flow_values.items()
        }
        net_profit = net_profit_by_period.get(period)
        operating_cash = period_values["operating_cashflow"]
        cash_flow_review_item = cash_flow_review_by_period.get(period)
        cash_conversion_status = (
            str(cash_flow_review_item.get("operating_cash_conversion_status") or "")
            if cash_flow_review_item
            else ""
        )
        if cash_conversion_status == "source_mismatch":
            cash_conversion = "Not comparable (different sources)"
        elif cash_conversion_status == "period_mismatch":
            cash_conversion = "Not comparable"
        elif cash_conversion_status == "not_meaningful":
            cash_conversion = "N/M"
        elif cash_conversion_status == "available":
            conversion_value = cash_flow_review_item.get("operating_cash_conversion")
            cash_conversion = (
                _fmt_ratio(float(conversion_value))
                if conversion_value is not None
                else "Not available"
            )
        elif cash_conversion_status:
            cash_conversion = "Not available"
        else:
            # A caller may omit the reconciliation review. Apply the same
            # source, period and currency checks before calculating a ratio.
            cash_info = operating_cash_lines.get(period)
            profit_info = net_profit_lines.get(period)
            conversion_status = _trend_margin_status(period, cash_info, profit_info)
            if conversion_status == "Not comparable":
                cash_conversion = "Not comparable"
            elif conversion_status:
                cash_conversion = "Not available"
            elif not financial_sources_compatible([cash_info["identity"], profit_info["identity"]]):
                cash_conversion = "Not comparable (different sources)"
            elif profit_info["value"] <= 0:
                cash_conversion = "N/M"
            else:
                cash_conversion = _fmt_ratio(cash_info["value"] / profit_info["value"])
        historical_cash_flow_rows.append([
            str((cash_flow_review_by_period.get(period) or {}).get("period_label") or period),
            *[
                _fmt_cash_flow_amount(period_values[key])
                for key in cash_flow_keys
                if key != "effect_of_exchange_rate_changes"
                or any(value is not None for value in cash_flow_values[key].values())
            ],
            cash_conversion,
            _format_cash_flow_check(period, period_values),
        ])
    if historical_cash_flow_rows:
        display_cash_flow_keys = [
            key for key in cash_flow_keys
            if key != "effect_of_exchange_rate_changes"
            or any(value is not None for value in cash_flow_values[key].values())
        ]
        cash_flow_labels = {
            "operating_cashflow": "Operating cash flow",
            "investing_cashflow": "Investing cash flow",
            "financing_cashflow": "Financing cash flow",
            "effect_of_exchange_rate_changes": "Exchange-rate effect on cash",
            "net_change_in_cash": "Net change in cash",
        }
        historical_cash_flow_table = {
            "headers": [
                "Source period",
                *[cash_flow_labels[key] for key in display_cash_flow_keys],
                "Operating CF / net profit",
                "Cash-flow check",
            ],
            "rows": historical_cash_flow_rows,
        }
    else:
        historical_cash_flow_table = {
            "headers": ["Analysis", "Status"],
            "rows": [[
                "Historical cash-flow analysis",
                "Unavailable - no cash-flow statement period extracted",
            ]],
        }
    has_historical_cash_flow_data = bool(cash_flow_periods)

    trend_periods = set(revenue_lines) | set(ebitda_lines) | set(net_profit_lines)
    years = sorted(trend_periods, key=_period_order_key)[-3:]
    balance_sheet_periods = _latest_statement_periods("bs")
    balance_sheet_snapshot = latest_balance_sheet_snapshot(financial_rows)
    latest_earnings_periods = _latest_statement_periods("pnl")
    latest_earnings_period = latest_earnings_periods[-1] if latest_earnings_periods else "Not available"
    latest_balance_sheet_period = balance_sheet_snapshot.get("period") or "Not available"
    latest_balance_sheet_period_label = balance_sheet_snapshot.get("period_label") or latest_balance_sheet_period
    debt_source_labels: list[str] = []
    latest_debt_period = normalise_financial_period(latest_balance_sheet_period)
    for row in financial_rows or []:
        if (
            not isinstance(row, dict)
            or str(row.get("statement") or "").lower() != "bs"
            or str(row.get("canonical_key") or row.get("row_key") or "").lower()
            not in {"short_term_debt", "long_term_debt", "current_debt", "current_borrowings", "non_current_debt", "non_current_borrowings"}
        ):
            continue
        source_labels = row.get("source_labels")
        if isinstance(source_labels, dict):
            debt_source_labels.extend(
                str(label)
                for period, label in source_labels.items()
                if normalise_financial_period(period) == latest_debt_period and label
            )
        elif row.get("raw_label") or row.get("row_label"):
            debt_source_labels.append(str(row.get("raw_label") or row.get("row_label")))
    lease_liabilities_in_debt = any(
        "lease liabilit" in label.casefold() for label in debt_source_labels
    )
    debt_composition_note = (
        "The extracted debt balances include lease liabilities grouped with loans and borrowings in the source captions. "
        "Confirm the loan/lease split, maturity, principal and payment schedule before relying on leverage or repayment capacity."
        if lease_liabilities_in_debt
        else "Confirm whether lease liabilities are included in the extracted debt totals against the current debt schedule."
    )
    latest_earnings_period_label = (
        financial_period_display_labels(financial_rows, "pnl").get(
            latest_earnings_period,
            latest_earnings_period,
        )
        if latest_earnings_period != "Not available"
        else latest_earnings_period
    )
    if not balance_sheet_periods:
        period_alignment_note = "No balance-sheet period was identified in the selected uploads."
    elif len(balance_sheet_periods) > 1:
        period_alignment_note = (
            f"Latest available balance-sheet line items span different periods. Derived balance-sheet calculations use only "
            f"the {latest_balance_sheet_period} snapshot; older lines are not carried forward. "
            f"Latest P&L / EBITDA period is {latest_earnings_period}; refresh and reconcile the debt/cash position."
        )
    elif latest_balance_sheet_period == latest_earnings_period:
        balance_sheet_end_date = financial_period_end_date(latest_balance_sheet_period_label)
        earnings_end_date = financial_period_end_date(latest_earnings_period_label)
        if (
            latest_balance_sheet_period_label == latest_earnings_period_label
            or (
                balance_sheet_end_date is not None
                and earnings_end_date is not None
                and balance_sheet_end_date == earnings_end_date
            )
        ):
            period_alignment_note = "Balance-sheet and latest P&L / EBITDA source periods align."
        elif balance_sheet_end_date is not None and earnings_end_date is not None:
            period_alignment_note = (
                "The normalized fiscal-year keys match, but the balance-sheet date "
                f"({balance_sheet_end_date.isoformat()}) differs from the P&L / EBITDA period end "
                f"({earnings_end_date.isoformat()}). Confirm comparability before relying on this debt/cash alignment."
            )
        else:
            period_alignment_note = (
                "The normalized fiscal-year keys match, but the exact balance-sheet and P&L / EBITDA source-period labels differ. "
                "Confirm the statements cover compatible dates before relying on this debt/cash alignment."
            )
    elif latest_earnings_period != "Not available" and latest_balance_sheet_period < latest_earnings_period:
        period_alignment_note = (
            f"Latest P&L / EBITDA is {latest_earnings_period}; cash and debt are from an older balance sheet. "
            "Refresh and reconcile the balance sheet before lender reliance."
        )
    else:
        period_alignment_note = (
            f"Latest P&L / EBITDA is {latest_earnings_period}; the periods differ. "
            "Reconcile debt and cash to the credit assessment date."
        )
    if balance_sheet_snapshot.get("warnings"):
        period_alignment_note += " " + " ".join(balance_sheet_snapshot["warnings"])

    trend_table: dict[str, dict] = {}
    financial_trend_rows: list[list[str]] = []
    for yr in years:
        revenue_info = revenue_lines.get(yr)
        ebitda_info = ebitda_lines.get(yr)
        net_profit_info = net_profit_lines.get(yr)
        revenue_value = revenue_info.get("value") if revenue_info else None
        ebitda_value = ebitda_info.get("value") if ebitda_info else None
        net_profit_value = net_profit_info.get("value") if net_profit_info else None
        trend_table[yr] = {
            "revenue": revenue_value,
            "ebitda": ebitda_value,
            "net_profit": net_profit_value,
            "revenue_status": (revenue_info or {}).get("status") or ("available" if revenue_value is not None else "not_available"),
            "ebitda_status": (ebitda_info or {}).get("status") or ("available" if ebitda_value is not None else "not_available"),
            "net_profit_status": (net_profit_info or {}).get("status") or ("available" if net_profit_value is not None else "not_available"),
        }
        margin_status = _trend_margin_status(yr, revenue_info, ebitda_info)
        if margin_status:
            ebitda_margin_cell = margin_status
        elif float(revenue_value) <= 0:
            ebitda_margin_cell = "N/M"
        else:
            ebitda_margin_cell = _fmt_percent(float(ebitda_value) / float(revenue_value) * 100.0)
        trend_period = _trend_period_label(yr, [
            ("Revenue", revenue_info),
            ("EBITDA", ebitda_info),
            ("Net profit", net_profit_info),
        ])

        def _trend_line_cell(info: dict | None) -> str:
            if info is None:
                return "Not available"
            if info.get("status"):
                return str(info["status"])
            return _fmt_amount(float(info["value"])) if info.get("value") is not None else "Not available"

        financial_trend_rows.append([
            trend_period,
            _trend_line_cell(revenue_info),
            _trend_line_cell(ebitda_info),
            _trend_line_cell(net_profit_info),
            ebitda_margin_cell,
        ])
    financial_trend_table = {
        "headers": ["Period", "Revenue", "EBITDA", "Net profit", "EBITDA margin"],
        "rows": financial_trend_rows,
    }

    # Reuse the shared period/currency-aware balance-sheet and cash-flow model
    # so the credit paper reports the same indicators shown in financial review.
    historical_financial_model = build_balance_sheet_cash_flow_model(financial_rows)
    historical_model_labels = historical_financial_model.get("period_labels") or {}
    historical_metrics = {
        metric.get("key"): metric
        for metric in historical_financial_model.get("metrics", [])
        if isinstance(metric, dict)
    }
    historical_ratio_specs = (
        (
            "gross_debt_to_ebitda",
            "Gross debt / EBITDA",
            "Point-in-time interest-bearing debt divided by same-period annual EBITDA; reconcile debt components to the current debt schedule.",
        ),
        (
            "net_debt_to_ebitda",
            "Net debt / EBITDA",
            "Same-period interest-bearing debt less cash divided by annual EBITDA; confirm debt and cash at the credit assessment date.",
        ),
        (
            "operating_cash_flow_to_ebitda",
            "Operating cash flow / EBITDA",
            "Cash-conversion indicator only; it is not DSCR, free cash flow or cash available for debt service.",
        ),
    )
    historical_credit_ratio_rows: list[list[str]] = [[
        "Historical DSCR",
        "Not available",
        "Not calculated",
        "The compiled inputs do not establish both comparable historical cash available for debt service and scheduled historical principal and interest. The proposed-facility EBITDA debt-service proxy is a separate screening measure.",
    ]]
    for metric_key, metric_label, interpretation in historical_ratio_specs:
        metric = historical_metrics.get(metric_key)
        if not metric:
            continue
        values = metric.get("values") or {}
        statuses = metric.get("statuses") or {}
        for period in historical_financial_model.get("periods", []):
            if period not in values:
                continue
            status = statuses.get(period, "not_available")
            raw_value = values.get(period)
            if status == "period_mismatch":
                displayed_value = "Not comparable"
                status_note = "Exact source-period alignment is not established; no ratio calculated."
            elif status == "not_meaningful":
                displayed_value = "N/M"
                status_note = "Ratio is not meaningful with zero or negative EBITDA."
            elif status == "source_conflict":
                displayed_value = "Not available"
                status_note = "The reported debt total does not reconcile to its current and non-current components; no debt ratio was calculated."
            elif status == "available" and raw_value is not None:
                displayed_value = f"{float(raw_value):.2f}x"
                status_note = "Calculated from extracted inputs on a matching period and currency basis where identified."
            else:
                displayed_value = "Not available"
                status_note = "Required source inputs could not be matched by period and currency."
            historical_credit_ratio_rows.append([
                metric_label,
                str(historical_model_labels.get(period) or period),
                displayed_value,
                f"{interpretation} {status_note}",
            ])
    if len(historical_credit_ratio_rows) == 1:
        historical_credit_ratio_rows.append([
            "Historical leverage and cash conversion",
            "Not available",
            "Not available",
            "No matching annual debt, cash-flow and EBITDA inputs were extracted.",
        ])
    historical_credit_ratio_table = {
        "headers": ["Historical ratio", "Source period", "Result", "Interpretation / status"],
        "rows": historical_credit_ratio_rows,
    }

    # Sensitivity: EBITDA downside and funding-cost stress on the most recent year.
    last_yr = years[-1] if years else None
    last_ebitda = float(ebitda_vals[last_yr]) if last_yr in ebitda_vals else None
    last_interest = abs(float(interest_vals.get(last_yr) or 0)) if last_yr else 0.0

    # A downside reduces earnings by a percentage of the absolute base.
    # Multiplying a loss by 0.9 or 0.8 would improve it under stress.
    stressed_earnings = {
        label: last_ebitda - abs(last_ebitda) * pct if last_ebitda is not None else None
        for pct, label in [(0.10, "minus_10pct"), (0.20, "minus_20pct")]
    }
    sensitivity: dict[str, Optional[float]] = {}
    for label, stressed_ebitda in stressed_earnings.items():
        sensitivity[label] = (
            round(stressed_ebitda / annual_debt_service, 2)
            if stressed_ebitda is not None and annual_debt_service > 0
            else None
        )

    rate_stress_pct = funding_cost_pct + 1.50 if funding_cost_pct else 0.0
    rate_stress_interest = amount * (rate_stress_pct / 100.0) if amount > 0 and rate_stress_pct else 0.0
    rate_stress_service = rate_stress_interest + annual_principal
    coverage_table = []
    if interest_only_period:
        coverage_table.append({
            "case": "Year 1 interest-only period",
            "ebitda": _fmt_coverage_ebitda(last_ebitda),
            "funding_cost": f"{funding_cost_pct:.2f}%" if funding_cost_pct else "Not provided",
            "cash_interest": _fmt_amount(annual_interest),
            "annual_principal": _fmt_amount(0),
            "dscr": _coverage_ratio(last_ebitda, annual_interest),
            "ebitda_interest_cover": _coverage_ratio(last_ebitda, annual_interest),
        })
    coverage_table.extend([
        {
            "case": "First amortising year — base case" if interest_only_period else "Base case",
            "ebitda": _fmt_coverage_ebitda(last_ebitda),
            "funding_cost": f"{funding_cost_pct:.2f}%" if funding_cost_pct else "Not provided",
            "cash_interest": _fmt_amount(annual_interest),
            "annual_principal": _fmt_amount(annual_principal),
            "dscr": _coverage_ratio(last_ebitda, annual_debt_service),
            "ebitda_interest_cover": _coverage_ratio(last_ebitda, annual_interest),
        },
        {
            "case": "First amortising year — rate stress +1.50%" if interest_only_period else "Rate stress +1.50%",
            "ebitda": _fmt_coverage_ebitda(last_ebitda),
            "funding_cost": f"{rate_stress_pct:.2f}%" if rate_stress_pct else "Not provided",
            "cash_interest": _fmt_amount(rate_stress_interest),
            "annual_principal": _fmt_amount(annual_principal),
            "dscr": _coverage_ratio(last_ebitda, rate_stress_service),
            "ebitda_interest_cover": _coverage_ratio(last_ebitda, rate_stress_interest),
        },
        {
            "case": "First amortising year — EBITDA downside -10%" if interest_only_period else "EBITDA downside -10%",
            "ebitda": _fmt_coverage_ebitda(stressed_earnings["minus_10pct"]),
            "funding_cost": f"{funding_cost_pct:.2f}%" if funding_cost_pct else "Not provided",
            "cash_interest": _fmt_amount(annual_interest),
            "annual_principal": _fmt_amount(annual_principal),
            "dscr": _fmt_ratio(sensitivity["minus_10pct"]),
            "ebitda_interest_cover": _coverage_ratio(stressed_earnings["minus_10pct"], annual_interest),
        },
        {
            "case": "First amortising year — EBITDA downside -20%" if interest_only_period else "EBITDA downside -20%",
            "ebitda": _fmt_coverage_ebitda(stressed_earnings["minus_20pct"]),
            "funding_cost": f"{funding_cost_pct:.2f}%" if funding_cost_pct else "Not provided",
            "cash_interest": _fmt_amount(annual_interest),
            "annual_principal": _fmt_amount(annual_principal),
            "dscr": _fmt_ratio(sensitivity["minus_20pct"]),
            "ebitda_interest_cover": _coverage_ratio(stressed_earnings["minus_20pct"], annual_interest),
        },
    ])

    cash_value = _latest_for_optional("bs", "cash_and_bank", "cash_and_equivalents", "cash")
    receivables_value = _latest_for_optional("bs", "trade_debtors", "accounts_receivable", "debtors")
    combined_receivables_value = _latest_for_optional("bs", "trade_and_other_receivables")
    inventory_value = _latest_for_optional("bs", "inventory", "stock")
    fixed_assets_value = _latest_for_optional("bs", "fixed_assets_net", "fixed_assets", "property_plant_equipment")
    right_of_use_assets_value = _latest_for_optional("bs", "right_of_use_assets")
    intangible_assets_value = _latest_for_optional("bs", "intangible_assets")
    biological_assets_value = _latest_for_optional("bs", "biological_assets")
    total_assets_value = _latest_for_optional("bs", "total_assets")
    payables_value = _latest_for_optional("bs", "trade_creditors", "accounts_payable", "creditors")
    combined_payables_value = _latest_for_optional("bs", "trade_and_other_payables")
    short_term_debt_value = _latest_for_optional("bs", "short_term_debt", "current_borrowings")
    long_term_debt_value = _latest_for_optional("bs", "long_term_debt", "non_current_borrowings")
    debt_maturity_unspecified_value = _latest_for_optional("bs", "debt_maturity_unspecified")
    total_liabilities_value = _latest_for_optional("bs", "total_liabilities")
    shareholders_equity = _latest_for_optional("bs", "shareholders_equity", "net_assets")

    conflicted_alias_groups = set(balance_sheet_snapshot.get("conflicted_alias_groups") or [])
    if "cash_and_bank" in conflicted_alias_groups:
        cash_value = None
    if "trade_debtors" in conflicted_alias_groups:
        receivables_value = None
    if "inventory" in conflicted_alias_groups:
        inventory_value = None
    if "fixed_assets" in conflicted_alias_groups:
        fixed_assets_value = None
    if "trade_creditors" in conflicted_alias_groups:
        payables_value = None
    if "short_term_debt" in conflicted_alias_groups:
        short_term_debt_value = None
    if "long_term_debt" in conflicted_alias_groups:
        long_term_debt_value = None
    if "shareholders_equity" in conflicted_alias_groups:
        shareholders_equity = None

    snapshot_values = balance_sheet_snapshot.get("values") or {}

    def _snapshot_optional(*keys: str) -> float | None:
        for key in keys:
            value = snapshot_values.get(key)
            if value in (None, ""):
                continue
            try:
                return float(value)
            except (TypeError, ValueError):
                continue
        return None

    def _snapshot_abs(*keys: str) -> float | None:
        value = _snapshot_optional(*keys)
        return abs(value) if value is not None else None

    # Individual line items remain visible with their own source dates, while
    # every combined balance-sheet calculation uses this one dated snapshot.
    cash_value = None if "cash_and_bank" in conflicted_alias_groups else _snapshot_optional(
        "cash_and_bank", "cash_and_equivalents", "cash"
    )
    cash = cash_value if cash_value is not None and cash_value >= 0 else None
    if cash_value is not None and cash_value < 0:
        period_alignment_note += (
            " Reported cash is negative. Confirm available cash and whether the overdraft is included in debt; "
            "net debt and operating working capital are withheld pending review."
        )
    receivables = _snapshot_abs("trade_debtors", "accounts_receivable", "debtors")
    inventory = _snapshot_abs("inventory", "stock")
    total_current_assets = _snapshot_abs("total_current_assets", "current_assets")
    fixed_assets = _snapshot_abs(
        "fixed_assets_net", "fixed_assets", "property_plant_equipment"
    )
    payables = _snapshot_abs("trade_creditors", "accounts_payable", "creditors")
    short_term_debt = _snapshot_abs(
        "short_term_debt", "current_borrowings", "current_debt"
    )
    long_term_debt = _snapshot_abs(
        "long_term_debt", "non_current_borrowings", "non_current_debt"
    )
    total_current_liabilities = _snapshot_abs(
        "total_current_liab", "total_current_liabilities"
    )
    reported_total_debt = _snapshot_optional("total_debt", "borrowings", "bank_debt")
    explicit_other_current_assets = _snapshot_optional("other_current_assets")
    explicit_other_current_liabilities = _snapshot_optional(
        "other_current_liab", "other_current_liabilities"
    )
    combined_receivables_in_snapshot = _snapshot_optional("trade_and_other_receivables")
    combined_payables_in_snapshot = _snapshot_optional("trade_and_other_payables")
    has_combined_working_capital_caption = (
        combined_receivables_in_snapshot is not None
        or combined_payables_in_snapshot is not None
    )
    working_capital_issues: list[str] = []
    if "cash_and_bank" in conflicted_alias_groups:
        working_capital_issues.append("cash source lines conflict; confirm cash and overdraft classification")
    if cash_value is not None and cash_value < 0:
        working_capital_issues.append(
            "the reported cash balance is negative; confirm available cash and overdraft classification against the debt schedule"
        )
    customer_funds_present = has_customer_funds(snapshot_values)
    if customer_funds_present:
        working_capital_issues.append(
            "the statement identifies customer funds; confirm segregated balances and operating liabilities separately"
        )
    borrowing_base_calculation_note = (
        "Not calculated because the receivables caption is combined; confirm eligible trade receivables and lender criteria first."
        if combined_receivables_in_snapshot is not None
        else "Illustrative 75% identified trade receivables, 50% stock and 50% fixed-asset support before lender eligibility checks."
    )
    extracted_interest_bearing_debt: float | None
    extracted_interest_bearing_debt = interest_bearing_debt_from_snapshot(
        snapshot_values, conflicted_alias_groups
    )

    other_operating_current_assets: float | None = None
    if (
        total_current_assets is not None
        and cash is not None
        and receivables is not None
        and inventory is not None
    ):
        identified_current_assets = cash + receivables + inventory
        tolerance = max(1.0, total_current_assets * 0.01)
        if explicit_other_current_assets is not None:
            identified_current_assets += abs(explicit_other_current_assets)
            difference = identified_current_assets - total_current_assets
            if abs(difference) > tolerance:
                direction = "exceed" if difference > 0 else "fall short of"
                working_capital_issues.append(
                    "identified current asset components "
                    f"{direction} reported total current assets by ${abs(difference):,.0f}"
                )
            else:
                other_operating_current_assets = abs(explicit_other_current_assets)
        else:
            residual = total_current_assets - identified_current_assets
            if residual < -tolerance:
                working_capital_issues.append(
                    "cash, receivables, and inventory exceed reported total current assets "
                    f"by ${abs(residual):,.0f}"
                )
            else:
                other_operating_current_assets = max(residual, 0.0)
    elif explicit_other_current_assets is not None:
        other_operating_current_assets = abs(explicit_other_current_assets)

    other_operating_current_liabilities: float | None = None
    if (
        total_current_liabilities is not None
        and payables is not None
        and short_term_debt is not None
    ):
        identified_current_liabilities = payables + short_term_debt
        tolerance = max(1.0, total_current_liabilities * 0.01)
        if explicit_other_current_liabilities is not None:
            identified_current_liabilities += abs(explicit_other_current_liabilities)
            difference = identified_current_liabilities - total_current_liabilities
            if abs(difference) > tolerance:
                direction = "exceed" if difference > 0 else "fall short of"
                working_capital_issues.append(
                    "identified current liability components "
                    f"{direction} reported total current liabilities by ${abs(difference):,.0f}"
                )
            else:
                other_operating_current_liabilities = abs(explicit_other_current_liabilities)
        else:
            residual = total_current_liabilities - identified_current_liabilities
            if residual < -tolerance:
                working_capital_issues.append(
                    "trade payables and short-term debt exceed reported total current liabilities "
                    f"by ${abs(residual):,.0f}"
                )
            else:
                other_operating_current_liabilities = max(residual, 0.0)
    elif explicit_other_current_liabilities is not None:
        other_operating_current_liabilities = abs(explicit_other_current_liabilities)

    if working_capital_issues:
        working_capital_calculation_note = (
            "Not calculated because " + "; ".join(working_capital_issues)
            + ". Reconcile the extracted balance-sheet lines before using working capital or NTOA."
        )
    elif has_combined_working_capital_caption:
        working_capital_calculation_note = (
            "Not calculated because combined trade-and-other receivables/payables are present; "
            "confirm their composition before calculating working capital or NTOA."
        )
    else:
        working_capital_calculation_note = (
            "Receivables plus stock and other operating current assets less operating current liabilities."
        )

    operating_working_capital: float | None = None
    if (
        not has_combined_working_capital_caption
        and not customer_funds_present
        and "cash_and_bank" not in conflicted_alias_groups
        and not (cash_value is not None and cash_value < 0)
        and receivables is not None
        and inventory is not None
        and payables is not None
        and other_operating_current_assets is not None
        and other_operating_current_liabilities is not None
    ):
        operating_working_capital = (
            receivables
            + inventory
            + other_operating_current_assets
            - payables
            - other_operating_current_liabilities
        )
    ntoa = (
        operating_working_capital + fixed_assets
        if operating_working_capital is not None and fixed_assets is not None
        else None
    )
    borrowing_base_proxy = (
        (receivables * 0.75) + (inventory * 0.50) + (fixed_assets * 0.50)
        if combined_receivables_in_snapshot is None
        and receivables is not None and inventory is not None and fixed_assets is not None
        else None
    )
    net_debt = (
        extracted_interest_bearing_debt - cash
        if extracted_interest_bearing_debt is not None and cash is not None
        else None
    )
    calculated_lvr = (amount / security_value * 100.0) if amount > 0 and security_value > 0 else None
    implied_security_value = (amount / lvr_rate) if amount > 0 and lvr_rate > 0 and security_value == 0 else None
    transaction_lvr = (amount / transaction_value * 100.0) if amount > 0 and transaction_value > 0 else None

    balance_sheet_strength = {
        "cash": _fmt_signed_amount(cash_value),
        "accounts_receivable": _fmt_amount(abs(receivables_value) if receivables_value is not None else None),
        "combined_trade_and_other_receivables": _fmt_amount(abs(combined_receivables_value) if combined_receivables_value is not None else None),
        "stock_inventory": _fmt_amount(abs(inventory_value) if inventory_value is not None else None),
        "fixed_assets": _fmt_amount(abs(fixed_assets_value) if fixed_assets_value is not None else None),
        "right_of_use_assets": _fmt_amount(abs(right_of_use_assets_value) if right_of_use_assets_value is not None else None),
        "intangible_assets": _fmt_amount(abs(intangible_assets_value) if intangible_assets_value is not None else None),
        "biological_assets": _fmt_amount(abs(biological_assets_value) if biological_assets_value is not None else None),
        "accounts_payable": _fmt_amount(abs(payables_value) if payables_value is not None else None),
        "combined_trade_and_other_payables": _fmt_amount(abs(combined_payables_value) if combined_payables_value is not None else None),
        "short_term_debt": _fmt_amount(abs(short_term_debt_value) if short_term_debt_value is not None else None),
        "long_term_debt": _fmt_amount(abs(long_term_debt_value) if long_term_debt_value is not None else None),
        "total_debt_maturity_unsplit": _fmt_amount(abs(debt_maturity_unspecified_value) if debt_maturity_unspecified_value is not None else None),
        "interest_bearing_debt": _fmt_amount(extracted_interest_bearing_debt),
        "net_debt": _fmt_signed_amount(net_debt),
        "shareholders_equity": _fmt_signed_amount(shareholders_equity),
        "operating_working_capital": _fmt_amount(operating_working_capital),
        "ntoa": _fmt_amount(ntoa),
        "borrowing_base_proxy": _fmt_amount(borrowing_base_proxy),
        "total_assets": _fmt_amount(abs(total_assets_value) if total_assets_value is not None else None),
        "total_liabilities": _fmt_amount(abs(total_liabilities_value) if total_liabilities_value is not None else None),
    }
    debt_reconciliation_row = None
    review_periods = (balance_sheet_review or {}).get("periods") or []
    review_warnings = (balance_sheet_review or {}).get("warnings") or []
    latest_normalised_period = normalise_financial_period(latest_balance_sheet_period)
    period_review = next(
        (
            item for item in review_periods
            if isinstance(item, dict)
            and normalise_financial_period(item.get("period")) == latest_normalised_period
        ),
        None,
    )
    noncurrent_asset_check_row = None
    if period_review:
        noncurrent_asset_check = next(
            (
                item for item in (period_review.get("checks") or [])
                if isinstance(item, dict)
                and item.get("name") == "Non-current asset components"
            ),
            None,
        )
        noncurrent_asset_warnings = [
            str(warning) for warning in review_warnings
            if str(warning).startswith(
                f"{period_review.get('period')}: reported non-current assets"
            )
        ]
        if noncurrent_asset_check:
            noncurrent_asset_period = str(
                period_review.get("period_label") or latest_balance_sheet_period_label
            )
            if noncurrent_asset_check.get("status") == "reconciled" and not noncurrent_asset_warnings:
                noncurrent_asset_check_row = [
                    "Non-current asset components check",
                    "Reconciled within 1%",
                    noncurrent_asset_period,
                    "Reported non-current assets agree with the extracted components within the review tolerance.",
                ]
            else:
                try:
                    noncurrent_asset_variance = _fmt_signed_amount(
                        float(noncurrent_asset_check.get("difference"))
                    )
                except (TypeError, ValueError):
                    noncurrent_asset_variance = "Not available"
                noncurrent_asset_check_row = [
                    "Non-current asset components check",
                    f"Review variance {noncurrent_asset_variance}",
                    noncurrent_asset_period,
                    noncurrent_asset_warnings[0] if noncurrent_asset_warnings else (
                        "Reported non-current assets differ from the extracted components; check missing or unclassified source lines."
                    ),
                ]
        debt_check = next(
            (
                item for item in (period_review.get("checks") or [])
                if isinstance(item, dict)
                and item.get("name") == "Reported total debt vs current + non-current debt"
            ),
            None,
        )
        debt_warnings = [
            str(warning) for warning in review_warnings
            if str(warning).startswith(f"{period_review.get('period')}: reported total debt")
        ]
        if debt_check:
            if debt_check.get("status") == "reconciled":
                debt_check_value = "Reconciled within 1%"
                debt_check_note = (
                    "Reported total debt agrees with the current and non-current debt lines within the review tolerance."
                )
            else:
                difference = debt_check.get("difference")
                try:
                    variance = _fmt_signed_amount(float(difference))
                except (TypeError, ValueError):
                    variance = "Not available"
                debt_check_value = f"Review variance {variance}"
                debt_check_note = debt_warnings[0] if debt_warnings else (
                    "Reported total debt differs from extracted current and non-current debt components; confirm the debt schedule."
                )
            debt_reconciliation_row = [
                "Reported debt components check",
                debt_check_value,
                str(period_review.get("period_label") or latest_balance_sheet_period_label),
                debt_check_note,
            ]
        elif debt_warnings:
            debt_reconciliation_row = [
                "Reported debt components check",
                "Not compared",
                str(period_review.get("period_label") or latest_balance_sheet_period_label),
                " ".join(debt_warnings),
            ]
    balance_sheet_strength_table = {
        "headers": ["Balance-sheet item", "Latest extracted value", "Source period", "Credit relevance"],
        "rows": [
            ["Period alignment", latest_balance_sheet_period_label, f"Latest P&L / EBITDA: {latest_earnings_period_label}", period_alignment_note],
            ["Total assets", balance_sheet_strength["total_assets"], _latest_period_for("bs", "total_assets"), "Reported asset base; this is not a collateral valuation."],
            ["Total liabilities", balance_sheet_strength["total_liabilities"], _latest_period_for("bs", "total_liabilities"), "Reported liabilities; reconcile debt, payables and other obligations to supporting schedules."],
            ["Shareholders' equity / net assets", balance_sheet_strength["shareholders_equity"], _latest_period_for("bs", "shareholders_equity", "net_assets"), "Reported residual net-asset position; negative equity is shown as a deficit."],
            ["Gross interest-bearing debt", balance_sheet_strength["interest_bearing_debt"], latest_balance_sheet_period_label, "Uses an explicitly reported total or sums distinct extracted current, non-current and maturity-unspecified debt components from the latest snapshot; reconcile to the debt schedule. " + debt_composition_note],
            ["Net debt / (net cash)", balance_sheet_strength["net_debt"], latest_balance_sheet_period_label, "Interest-bearing debt less cash from the same snapshot; confirm against the full debt schedule. " + debt_composition_note],
            ["Cash", balance_sheet_strength["cash"], latest_balance_sheet_period_label, (
                "Reported cash is negative. Confirm overdraft classification and debt inclusion before calculating net debt."
                if cash_value is not None and cash_value < 0 else
                "Reported cash and bank used for the net-debt offset; separately identified customer funds are excluded. Confirm availability and restrictions."
            )],
            *[[BALANCE_SHEET_CLASSIFICATIONS[key], _fmt_amount(_snapshot_optional(key)),
               _latest_period_for("bs", key),
               "Customer funds are excluded from available cash, operating working capital and collateral proxies. Confirm the legal restrictions and cash-flow perimeter."]
              for key in sorted(CUSTOMER_FUNDS_KEYS) if _snapshot_optional(key) is not None],
            ["Accounts receivable", balance_sheet_strength["accounts_receivable"], _latest_period_for("bs", "trade_debtors", "accounts_receivable", "debtors"), "Core working-capital asset and borrowing-base support, subject to aging and eligibility."],
            ["Trade and other receivables (combined)", balance_sheet_strength["combined_trade_and_other_receivables"], _latest_period_for("bs", "trade_and_other_receivables"), "Combined source caption; composition is not established. Excluded from pure trade-receivables, working-capital, NTOA and borrowing-base calculations until a breakdown is confirmed."],
            ["Stock / inventory", balance_sheet_strength["stock_inventory"], _latest_period_for("bs", "inventory", "stock"), "Potential asset support if saleable and lender-eligible."],
            ["Fixed assets", balance_sheet_strength["fixed_assets"], _latest_period_for("bs", "fixed_assets_net", "fixed_assets", "property_plant_equipment"), "Tangible asset support for fleet, equipment or plant security where appraisals are available."],
            ["Right-of-use assets", balance_sheet_strength["right_of_use_assets"], _latest_period_for("bs", "right_of_use_assets"), "Reported separately from owned fixed assets; book value is not a collateral appraisal and is excluded from NTOA and borrowing-base proxies."],
            ["Intangible assets and goodwill", balance_sheet_strength["intangible_assets"], _latest_period_for("bs", "intangible_assets"), "Reported balance-sheet context; book value is not a collateral appraisal and is excluded from NTOA and borrowing-base proxies."],
            ["Biological assets", balance_sheet_strength["biological_assets"], _latest_period_for("bs", "biological_assets"), "Reported balance-sheet context; valuation and eligible security require separate evidence and are excluded from NTOA and borrowing-base proxies."],
            ["Accounts payable", balance_sheet_strength["accounts_payable"], _latest_period_for("bs", "trade_creditors", "accounts_payable", "creditors"), "Operating liabilities that reduce net tangible operating asset support."],
            ["Trade and other payables (combined)", balance_sheet_strength["combined_trade_and_other_payables"], _latest_period_for("bs", "trade_and_other_payables"), "Combined source caption; composition is not established. Excluded from pure trade-payables, working-capital and NTOA calculations until a breakdown is confirmed."],
            ["Short-term debt", balance_sheet_strength["short_term_debt"], _latest_period_for("bs", "short_term_debt", "current_borrowings"), "Current classified debt and refinance risk. " + debt_composition_note],
            ["Long-term debt", balance_sheet_strength["long_term_debt"], _latest_period_for("bs", "long_term_debt", "non_current_borrowings"), "Non-current classified debt and security priority. " + debt_composition_note],
            ["Debt component (maturity not stated)", balance_sheet_strength["total_debt_maturity_unsplit"], _latest_period_for("bs", "debt_maturity_unspecified"), "Extracted debt-related lines whose maturity is not stated in the balance-sheet presentation; check the borrowings notes and debt schedule, including lease treatment, before assessing refinance risk or repayment capacity."],
            ["Operating working capital", balance_sheet_strength["operating_working_capital"], _combined_period_label(
                _latest_period_for("bs", "trade_debtors", "accounts_receivable", "debtors"),
                _latest_period_for("bs", "inventory", "stock"),
                _latest_period_for("bs", "trade_creditors", "accounts_payable", "creditors"),
            ), working_capital_calculation_note],
            ["NTOA", balance_sheet_strength["ntoa"], _combined_period_label(
                _latest_period_for("bs", "trade_debtors", "accounts_receivable", "debtors"),
                _latest_period_for("bs", "inventory", "stock"),
                _latest_period_for("bs", "fixed_assets_net", "fixed_assets", "property_plant_equipment"),
                _latest_period_for("bs", "trade_creditors", "accounts_payable", "creditors"),
            ), working_capital_calculation_note],
            ["Borrowing-base proxy", balance_sheet_strength["borrowing_base_proxy"], _combined_period_label(
                _latest_period_for("bs", "trade_debtors", "accounts_receivable", "debtors"),
                _latest_period_for("bs", "inventory", "stock"),
                _latest_period_for("bs", "fixed_assets_net", "fixed_assets", "property_plant_equipment"),
            ), borrowing_base_calculation_note],
        ],
    }
    if noncurrent_asset_check_row:
        noncurrent_asset_row_index = next(
            (
                index for index, row in enumerate(balance_sheet_strength_table["rows"])
                if row and row[0] == "Biological assets"
            ),
            None,
        )
        if noncurrent_asset_row_index is not None:
            balance_sheet_strength_table["rows"].insert(
                noncurrent_asset_row_index + 1,
                noncurrent_asset_check_row,
            )
    debt_maturity_review_row = None
    if reported_total_debt is not None and not (
        short_term_debt is not None and long_term_debt is not None
    ):
        debt_maturity_review_row = [
            "Existing debt maturity split",
            "Not established from extracted rows",
            latest_balance_sheet_period_label,
            (
                "The extracted balance sheet gives aggregate interest-bearing debt without both current and non-current principal amounts. "
                "Review the borrowings notes and a current lender debt schedule. Contractual cash-flow maturity amounts can include interest and other liabilities; do not treat them as balance-sheet principal buckets."
            ),
        ]
    if debt_reconciliation_row:
        debt_row_index = next(
            (
                index for index, row in enumerate(balance_sheet_strength_table["rows"])
                if row and row[0] == "Gross interest-bearing debt"
            ),
            4,
        )
        balance_sheet_strength_table["rows"].insert(debt_row_index + 1, debt_reconciliation_row)
    if debt_maturity_review_row:
        insert_after = next(
            (
                index for index, row in enumerate(balance_sheet_strength_table["rows"])
                if row and row[0] == "Reported debt components check"
            ),
            None,
        )
        if insert_after is None:
            insert_after = next(
                (
                    index for index, row in enumerate(balance_sheet_strength_table["rows"])
                    if row and row[0] == "Gross interest-bearing debt"
                ),
                4,
            )
        balance_sheet_strength_table["rows"].insert(
            insert_after + 1, debt_maturity_review_row
        )

    leverage_capacity = (
        last_ebitda * max_leverage
        if last_ebitda is not None and last_ebitda > 0
        else 0.0 if last_ebitda is not None else None
    )
    interest_capacity = (
        last_ebitda / (min_icr * funding_rate)
        if last_ebitda is not None and last_ebitda > 0 and funding_rate > 0
        else 0.0 if last_ebitda is not None and last_ebitda <= 0 else None
    )
    service_factor = funding_rate + ((1.0 / amortisation_years) if amortising and amortisation_years > 0 else 0.0)
    dscr_capacity = (
        last_ebitda / (min_dscr * service_factor)
        if last_ebitda is not None and last_ebitda > 0 and service_factor > 0
        else 0.0 if last_ebitda is not None and last_ebitda <= 0 else None
    )
    collateral_capacity = (
        security_value * lvr_rate
        if security_value > 0 and lvr_rate > 0
        else borrowing_base_proxy
    )
    ntoa_capacity = max(ntoa * 0.75, 0.0) if ntoa is not None else None

    constraints = [
        {
            "constraint": "Leverage limit",
            "supportable_debt": leverage_capacity,
            "basis": f"{max_leverage:.2f}x latest uploaded EBITDA",
            "caveat": "Illustrative senior-debt leverage ceiling; final appetite depends on business quality and lender policy.",
        },
        {
            "constraint": "EBITDA interest-cover limit",
            "supportable_debt": interest_capacity,
            "basis": f"{min_icr:.2f}x minimum EBITDA interest cover at {funding_cost_pct:.2f}% funding cost",
            "caveat": "Uses EBITDA / proposed cash interest as a screening proxy; the lender must confirm its contractual ratio definition and EBITDA adjustments.",
        },
        {
            "constraint": "EBITDA debt-service proxy limit",
            "supportable_debt": dscr_capacity,
            "basis": (
                f"{min_dscr:.2f}x illustrative coverage threshold over {amortisation_years:.1f} amortising years "
                f"after {interest_only_period} interest-only years"
                if interest_only_period
                else f"{min_dscr:.2f}x illustrative coverage threshold over a {term_display}-year term"
            ),
            "caveat": (
                "Uses uploaded EBITDA divided by proposed-facility interest plus scheduled principal; it excludes "
                "tax, capex, working-capital cash needs and existing debt service. Confirm the lender's contractual DSCR definition."
            ),
        },
        {
            "constraint": "Collateral / LVR limit",
            "supportable_debt": collateral_capacity,
            "basis": (
                f"{lvr_pct:.1f}% LVR on supplied security value"
                if security_value > 0 and lvr_rate > 0
                else (
                    "Uploaded balance-sheet borrowing-base proxy: 75% debtors, 50% stock, 50% fixed assets"
                    if borrowing_base_proxy is not None
                    else "Not available; balance-sheet collateral evidence was not extracted"
                )
            ),
            "caveat": "Requires actual security valuation, ownership, lien priority and lender eligibility checks.",
        },
        {
            "constraint": "Balance-sheet / NTOA support",
            "supportable_debt": ntoa_capacity,
            "basis": "75% of net tangible operating assets from uploaded balance-sheet items",
            "caveat": "NTOA is an operating balance-sheet strength proxy, not a formal collateral valuation.",
        },
    ]
    available_constraints = [row for row in constraints if row["supportable_debt"] is not None]
    supportable_debt = (
        min(row["supportable_debt"] for row in available_constraints)
        if last_ebitda is not None and available_constraints
        else None
    )
    binding = next(
        (row for row in available_constraints if row["supportable_debt"] == supportable_debt),
        None,
    )
    # A new facility's service schedule cannot establish whole-borrower headroom.
    # Missing debt categories are unknown, not zero; refinance prose is not a
    # quantified repayment/retention schedule.
    existing_debt_unresolved = extracted_interest_bearing_debt is None or extracted_interest_bearing_debt > 0
    known_debt_parts = [value for value in (short_term_debt, long_term_debt) if value is not None]
    existing_debt_display = (
        _fmt_amount(extracted_interest_bearing_debt) if extracted_interest_bearing_debt is not None
        else f"At least {_fmt_amount(sum(known_debt_parts))}" if known_debt_parts
        else "Not available"
    )
    capacity_headroom = (
        supportable_debt - amount
        if not existing_debt_unresolved and supportable_debt is not None and amount > 0 else None
    )
    ebitda_downside_basis_note = (
        "EBITDA downside reduces earnings by 10% or 20% of the absolute base amount. "
        "A zero base produces no additional loss under this percentage stress."
        if last_ebitda is not None and last_ebitda <= 0 else ""
    )
    coverage_scope_note = (
        "The coverage and amortisation schedules test the proposed facility only. "
        "Coverage compares annual EBITDA with annualised service on the opening balance. "
        "The payment schedule prorates interest for a final partial year. "
        "The proposed-facility coverage figure is EBITDA divided by modelled facility interest plus principal, "
        "before tax, capital expenditure and working-capital cash needs; it is not a historical or cash-flow DSCR "
        "and is not a coverage assessment of all borrower debt. "
        + (ebitda_downside_basis_note + " " if ebitda_downside_basis_note else "")
        + ("For an interest-only facility, the annual coverage proxy excludes the balloon principal due at maturity; "
           "the borrower must evidence a repayment or refinance source. "
           if repayment_profile == "interest_only" else "")
        + (f"The coverage base case uses the first amortising year after {interest_only_period} interest-only years. "
           if interest_only_period else "")
        + f"Existing classified debt in the uploaded accounts: {existing_debt_display}. {debt_composition_note} "
        + ("Additional borrowing headroom is not established. Reconcile retained, refinanced and subordinated "
           "balances, interest, repayments and security priority before concluding the request is supportable."
           if existing_debt_unresolved else "Confirm the current debt position and cash-flow conversion before lending reliance.")
    )
    debt_capacity_table = [
        {
            "constraint": row["constraint"],
            "supportable_debt": _fmt_amount(row["supportable_debt"]),
            "basis": row["basis"],
            "binding": "Yes" if binding and row["constraint"] == binding["constraint"] else "No",
            "caveat": row["caveat"],
        }
        for row in constraints
    ]

    requested_facility_summary = {
        "amount_requested": _fmt_amount(amount),
        "loan_purpose": str(intake_answers.get("loan_purpose") or "Not provided"),
        "transaction_value": _fmt_amount(transaction_value) if transaction_value else "Not provided",
        "term": f"{term_display} years",
        "funding_cost": f"{funding_cost_pct:.2f}%" if funding_cost_pct else "Not provided",
        "repayment_profile": repayment_profile.replace("_", " "),
        "interest_only_period": (
            f"{interest_only_period:.1f} years"
            if interest_only_period
            else f"{term_display} years (full term)" if repayment_profile == "interest_only"
            else "Not applicable"
        ),
        "annual_interest": _fmt_amount(annual_interest),
        "annual_principal": _fmt_amount(annual_principal),
        "annual_debt_service": _fmt_amount(annual_debt_service),
        "year_one_debt_service": _fmt_amount(year_one_debt_service),
        "security_package": str(intake_answers.get("security_package") or "Not provided").replace("_", " "),
        "security_value": _fmt_amount(security_value) if security_value else "Not provided",
        "target_lvr": f"{lvr_pct:.1f}%" if lvr_pct else "Not provided",
        "calculated_lvr": f"{calculated_lvr:.1f}%" if calculated_lvr is not None else "Not available",
        "transaction_lvr": f"{transaction_lvr:.1f}%" if transaction_lvr is not None else "Not available",
        "implied_security_value": _fmt_amount(implied_security_value) if implied_security_value else "Not available",
        "supportable_debt": _fmt_amount(supportable_debt),
        "capacity_headroom": (
            _fmt_amount(capacity_headroom)
            if capacity_headroom is not None
            else "Not available"
        ),
        "existing_borrowings": existing_debt_display,
        "binding_constraint": binding["constraint"] if binding else "Not available",
    }
    repayment_source_answer = _answer_text("source_of_repayment")
    repayment_source_key = repayment_source_answer.strip().casefold().replace("’", "'")
    repayment_source_unknown = repayment_source_key in {
        "not provided", "unknown", "not known", "to be confirmed",
        "i don't know yet", "i don't know", "don't know", "not sure",
    }
    repayment_source_value = "Not confirmed" if repayment_source_unknown else repayment_source_answer
    repayment_source_treatment = (
        "Primary repayment source is not established. Obtain a supported cash budget or evidence another source before relying on debt-service capacity."
        if repayment_source_unknown
        else "Management-stated source; verify against a supported cash budget, existing debt service and timing before lending reliance."
    )
    facility_terms_table = {
        "headers": ["Facility term", "Proposed / supplied detail", "Credit treatment"],
        "rows": [
            ["Borrower / structure", _answer_text("borrower_structure"), "Confirm legal borrower, guarantors and obligors before credit committee."],
            ["Transaction / group structure", _answer_text("transaction_structure"), "Sets the legal perimeter, obligors and whether acquisition and refinance debt are consolidated."],
            ["Ownership and sponsor", _answer_text("ownership_and_sponsor"), "Confirms sponsor rollover, investor contribution, control and key-person continuity."],
            ["Acquisition rationale", _answer_text("acquisition_rationale"), "Explains the commercial reason for the transaction and any claimed contract or synergy support."],
            ["Existing debt / refinance context", _answer_text("refinance_context"), "Confirms which existing facilities are being repaid and whether security is being consolidated."],
            ["Facility type", _answer_text("facility_type", "Senior secured term debt"), "Used as the base structure for lender screening."],
            ["Facility structure", _answer_text("facility_structure"), "Separates senior operating debt from any sponsor, bridge or ancillary facility."],
            ["Amount requested", requested_facility_summary["amount_requested"], "Compared with cash-flow, LVR, collateral and balance-sheet capacity."],
            ["Purpose", requested_facility_summary["loan_purpose"], "Use of funds drives sources-and-uses and required diligence."],
            ["Term", requested_facility_summary["term"], "Determines scheduled amortisation and DSCR pressure."],
            ["Repayment profile", requested_facility_summary["repayment_profile"], "Shows the selected repayment pattern; confirm the executed facility terms."],
            ["Interest-only period", requested_facility_summary["interest_only_period"], "No principal is scheduled during this period; refinance and maturity repayment sources remain to be confirmed."],
            ["Conservative funding cost", requested_facility_summary["funding_cost"], "Used for proposed-facility cash interest and EBITDA interest-cover sensitivity."],
            ["Annual interest", requested_facility_summary["annual_interest"], "Annualised interest on the opening facility balance."],
            ["Annual principal", requested_facility_summary["annual_principal"], "Annualised straight-line principal during amortisation; zero during an interest-only period."],
            ["Annual debt service", requested_facility_summary["annual_debt_service"], "Annualised proposed-facility interest plus principal used in the EBITDA coverage proxy."],
            ["Year 1 debt service", requested_facility_summary["year_one_debt_service"], "First-year scheduled interest and principal, prorated for a term shorter than one year. Interest-only maturity balloons are shown separately."],
            ["Source of repayment", repayment_source_value, repayment_source_treatment],
            ["Security package", requested_facility_summary["security_package"], "Controls LVR and collateral diligence requirements."],
            ["Target LVR / advance rate", requested_facility_summary["target_lvr"], "Conservative lender advance-rate assumption supplied by the user."],
        ],
    }
    def funding_cents(value):
        return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def funding_amount(value):
        value = funding_cents(value)
        places = 0 if value == value.to_integral_value() else 2
        return f"${value:,.{places}f}"

    source_use_rows = [[
        "Stated purpose",
        "Not allocated",
        "Requested senior facility",
        requested_facility_summary["amount_requested"],
        "Purpose: " + requested_facility_summary["loan_purpose"] + ". Proposed funding requires commitment evidence.",
    ]]
    if transaction_value:
        source_use_rows.append([
            "Purchase price / asset value for LVR",
            funding_amount(transaction_value),
            "Funding allocation", "Not allocated",
            "Value may be collateral context. Only confirmed purchase consideration is included as a use below.",
        ])
    if intake_answers.get("equity_contribution") not in (None, ""):
        source_use_rows.append([
            "No use allocated", "Not allocated", "Equity contribution", funding_amount(equity_contribution),
            "Confirm the contribution and its availability at settlement.",
        ])
    purchase_consideration = _answer_number("purchase_consideration")
    if intake_answers.get("purchase_consideration") not in (None, ""):
        source_use_rows.append([
            "Purchase consideration payable", funding_amount(purchase_consideration),
            "Funding allocation", "Not allocated", "Confirm against the sale agreement and settlement statement.",
        ])
    if refinance_amount:
        source_use_rows.append([
            "Refinance existing debt",
            funding_amount(refinance_amount),
            "Funding allocation",
            "Not allocated",
            "Confirm funding allocation, debt schedule and payout letters before credit committee.",
        ])
    if transaction_costs:
        source_use_rows.append([
            "Transaction / advisory costs",
            funding_amount(transaction_costs),
            "Facility or equity funding",
            "Not allocated",
            "Legal, advisory, bank and diligence costs should be supported by invoices or estimates.",
        ])
    if working_capital_buffer:
        source_use_rows.append([
            "Working-capital / integration buffer",
            funding_amount(working_capital_buffer),
            "Facility or retained cash",
            "Not allocated",
            "Buffer should be checked against monthly trading seasonality and creditor terms.",
        ])
    if sponsor_bridge_amount:
        bridge_repayment_source = _answer_text("sponsor_bridge_repayment_source")
        source_use_rows.append([
            "No use allocated",
            "Not allocated",
            "Separate bridge funding",
            funding_amount(sponsor_bridge_amount),
            (
                f"Indicative {sponsor_bridge_term_months:.0f}-month bridge; repayment source: {bridge_repayment_source}."
                if sponsor_bridge_term_months
                else f"Separate bridge repayment source: {bridge_repayment_source}."
            ),
        ])
    # An omitted amount is unknown. A reconciliation requires explicit zeroes
    # for uses or sources that do not apply. Asset value is never a cash use.
    required_uses_sources = {
        "purchase consideration": ("purchase_consideration",),
        "refinance": ("refinance_amount", "existing_debt_to_refinance"),
        "transaction costs": ("transaction_costs", "transaction_fees"),
        "working-capital buffer": ("working_capital_buffer",),
        "equity contribution": ("equity_contribution",),
        "separate bridge funding": ("sponsor_bridge_amount",),
    }
    def supplied_amount(keys):
        for key in keys:
            if intake_answers.get(key) not in (None, ""):
                return _answer_number(key)
        return None

    amounts = {label: supplied_amount(keys) for label, keys in required_uses_sources.items()}
    missing_amounts = [label for label, value in amounts.items() if value is None]
    if missing_amounts:
        source_use_rows.append([
            "Funding reconciliation", "Not established", "Missing amounts", "Not available",
            "Confirm " + ", ".join(missing_amounts) + ". Enter zero only where verified not applicable.",
        ])
    else:
        total_uses = sum(funding_cents(amounts[key]) for key in ("purchase consideration", "refinance", "transaction costs", "working-capital buffer"))
        total_sources = sum(funding_cents(value) for value in (amount, amounts["equity contribution"], amounts["separate bridge funding"]))
        difference = total_sources - total_uses
        source_use_rows.append([
            "Total supplied uses", funding_amount(total_uses), "Total proposed sources", funding_amount(total_sources),
            "Includes the requested senior facility, equity and any separate bridge once each.",
        ])
        source_use_rows.append([
            "Sources less uses", funding_amount(difference), "Reconciliation",
            "Balanced" if difference == 0 else "Surplus" if difference > 0 else "Funding gap",
            "Confirm the settlement funds flow and all funding commitments. A balanced schedule does not establish availability.",
        ])
    sources_and_uses_table = {
        "headers": ["Uses", "Amount", "Sources", "Amount", "Credit comment"],
        "rows": source_use_rows,
    }
    security_analysis_table = {
        "headers": ["Security / LVR item", "Value", "Credit comment"],
        "rows": [
            ["Security package", _friendly_choice(intake_answers.get("security_package")), "Confirms whether GSA, fleet, property, guarantee or unsecured treatment is being tested."],
            ["Security notes", _answer_text("security_notes"), "Operational detail to verify through PPSR, title, fleet schedule, property valuation or guarantees."],
            ["Security and guarantee structure", _answer_text("security_structure"), "Confirms GSAs, cross-guarantees, share pledges, property security and priority assumptions."],
            ["Supplied security value", requested_facility_summary["security_value"], "Used for calculated LVR where supplied."],
            ["Target LVR / advance rate", requested_facility_summary["target_lvr"], "Conservative advance-rate assumption used for debt-capacity screening."],
            ["Calculated LVR on supplied security", requested_facility_summary["calculated_lvr"], "Shows facility amount divided by supplied collateral value."],
            ["Transaction LVR / LTV", requested_facility_summary["transaction_lvr"], "Shows facility amount divided by supplied transaction or asset value where provided."],
            ["Implied security value needed", requested_facility_summary["implied_security_value"], "Security value implied by the requested amount and target LVR when no appraised value is supplied."],
            ["Lien / priority checks", "Required before credit committee", "PPSR, property title, prior-ranking debt, insurance and lender form-security documents required."],
            ["Sponsor bridge security", _answer_text("sponsor_bridge_security"), "Keep any personal bridge security separate from OpCo security and test its own enforceability."],
        ],
    }
    credit_metrics_table = {
        "headers": ["Metric", "Base case", "Threshold / interpretation", "Comment"],
        "rows": [
            ["Latest uploaded EBITDA", _fmt_amount(last_ebitda), "Credit anchor", f"Based on {last_yr or 'the latest uploaded period'}."],
            ["Requested senior debt", _fmt_amount(amount), "Facility amount", "Compared with EBITDA, debt service, LVR and NTOA constraints."],
            ["Existing classified debt", existing_debt_display, "Uploaded accounts", "Repayment, refinance, lease treatment and subordination terms require a current debt schedule. " + debt_composition_note],
            ["Senior leverage", "Not available" if last_ebitda is None else _fmt_ratio(round(amount / last_ebitda, 2) if last_ebitda > 0 and amount > 0 else None), f"Illustrative max {max_leverage:.2f}x", "Proposed facility only, divided by latest uploaded EBITDA."],
            ["Base EBITDA interest cover", _coverage_ratio(last_ebitda, annual_interest), f"Minimum {min_icr:.2f}x", "EBITDA / proposed-facility cash interest only; excludes existing debt service and is not a lender-defined covenant calculation."],
            ["Base EBITDA debt-service proxy", _coverage_ratio(last_ebitda, annual_debt_service), f"Illustrative {min_dscr:.2f}x threshold", "Uses the first amortising-year payment where an interest-only period applies; before tax, capex and working capital. This is not a historical or cash-flow DSCR."],
            ["Target LVR", requested_facility_summary["target_lvr"], "Security advance-rate assumption", "Must be confirmed against lender collateral policy."],
            ["Gross screening debt ceiling", requested_facility_summary["supportable_debt"], "Before existing debt", "Gross screening capacity only; not additional borrowing capacity or approval."],
            ["Headroom / shortfall", requested_facility_summary["capacity_headroom"], "Additional borrowing not established" if existing_debt_unresolved else "Illustrative headroom", "Requires a reconciled existing-debt and repayment schedule."],
            ["Binding constraint", requested_facility_summary["binding_constraint"], "Most conservative available limit", "Gross screening constraint, subject to existing debt and lender policy."],
        ],
    }
    amortisation_rows: list[list[str]] = []
    opening_debt = amount
    # The validated term is at most 30 years. Include the full term so a
    # staged facility's amortisation and maturity remain visible.
    years_to_show = max(1, int(math.ceil(term)))
    for year_index in range(1, years_to_show + 1):
        if opening_debt <= 0:
            break
        principal = (
            min(annual_principal, opening_debt)
            if amortising and year_index > interest_only_period
            else 0.0
        )
        period_fraction = min(1.0, max(0.0, term - (year_index - 1)))
        interest = opening_debt * funding_rate * period_fraction if funding_rate > 0 else 0.0
        closing_debt = max(opening_debt - principal, 0.0)
        leverage = opening_debt / last_ebitda if last_ebitda is not None and last_ebitda > 0 else None
        amortisation_rows.append([
            f"Year {year_index}",
            _fmt_amount(opening_debt),
            _fmt_amount(principal),
            _fmt_amount(interest),
            _fmt_amount(closing_debt),
            "Not available" if last_ebitda is None else _fmt_ratio(round(leverage, 2) if leverage is not None else None),
        ])
        opening_debt = closing_debt
    if repayment_profile == "interest_only" and amount > 0:
        amortisation_rows.append([
            "At maturity — balloon principal due",
            _fmt_amount(opening_debt),
            _fmt_amount(opening_debt),
            "Not modelled",
            "0 after repayment; repayment source not modelled",
            "Not modelled",
        ])
    amortisation_profile_table = {
        "headers": ["Period", "Opening debt", "Principal", "Interest", "Closing debt", "Debt / EBITDA"],
        "rows": amortisation_rows,
    }
    proposed_covenants_table = _build_bank_credit_covenants_table(
        covenant_package["selected_keys"],
        min_dscr=min_dscr,
        min_icr=min_icr,
        max_leverage=max_leverage,
        lvr_pct=lvr_pct,
    )
    key_risks_mitigants_table = {
        "headers": ["Risk", "Credit impact", "Mitigant / condition"],
        "rows": [
            ["Trading variance", "Lower EBITDA reduces the proposed-facility coverage proxy, EBITDA interest cover and leverage headroom.", "Anchor the credit case on the latest uploaded EBITDA and require monthly management accounts before committee."],
            ["Interest-rate sensitivity", "Higher funding cost compresses EBITDA interest cover and the proposed-facility coverage proxy.", "Use the conservative funding cost and +1.50% rate stress; consider hedging or fixed-rate tranche if bank policy requires."],
            ["Collateral value / lien priority", "LVR support can fail if fleet/property values are stale or prior-ranking debt exists.", "Require appraisals, PPSR/title searches, insurance, and bank-form security documents."],
            ["Balance-sheet support", "Weak receivables, stock or fixed-asset support can make NTOA debt capacity binding.", "Require AR/AP/stock aging, debt schedule and fixed-asset/fleet register."],
            ["Documentation and committee readiness", "The paper is screening-only without signed terms, debt schedules, tax position and security documents.", "Treat missing documents as conditions precedent before credit committee."],
            ["Management / key-person dependence", "Owner/operator reliance can affect continuity and repayment source.", "Confirm management bench, succession cover, key-person insurance and guarantor support where relevant."],
        ],
    }
    conditions_precedent_table = {
        "headers": ["Priority", "Required before credit committee", "Why it matters", "Likely source / owner"],
        "rows": [
            ["1", "Latest management accounts and final FY financial statements", "Confirms the EBITDA anchor, trading trend and cash conversion.", "Borrower / accountant"],
            ["1", "Current debt schedule, payout letters and lender statements", "Confirms existing debt, refinance need, pricing and security priority.", "Borrower / existing lender"],
            ["1", "Signed or draft term sheet with facility amount, tenor, pricing, fees and repayment profile", "Locks the structure tested in the paper.", "Bank / borrower"],
            ["1", "Security schedule: fleet/equipment list, property title, PPSR searches and appraisals where applicable", "Confirms collateral value, ownership and lien priority.", "Borrower / valuer / solicitor"],
            ["2", "AR, AP and stock aging reports", "Tests working-capital quality and borrowing-base eligibility.", "Borrower / accountant"],
            ["2", "Tax status, GST/PAYE position and insurance certificates", "Identifies leakage, arrears and asset-protection issues.", "Borrower / accountant / broker"],
            ["2", "Companies Office extracts, ownership chart and guarantor information", "Confirms borrower perimeter and guarantee/security parties.", "Solicitor / borrower"],
            ["3", "Customer, contract, fleet, property or integration diligence relevant to the loan purpose", "Supports risks and mitigants specific to the transaction.", "Borrower / adviser"],
        ],
    }

    return {
        "trend_table": trend_table,
        "financial_trend_table": financial_trend_table,
        "historical_credit_ratio_table": historical_credit_ratio_table,
        "historical_cash_flow_table": historical_cash_flow_table,
        "has_historical_cash_flow_data": has_historical_cash_flow_data,
        "sensitivity": sensitivity,
        "annual_principal": annual_principal,
        "requested_facility_summary": requested_facility_summary,
        "sources_and_uses_table": sources_and_uses_table,
        "facility_terms_table": facility_terms_table,
        "security_analysis_table": security_analysis_table,
        "credit_metrics_table": credit_metrics_table,
        "coverage_table": coverage_table,
        "amortisation_profile_table": amortisation_profile_table,
        "balance_sheet_strength": balance_sheet_strength,
        "balance_sheet_strength_table": balance_sheet_strength_table,
        "debt_capacity_table": debt_capacity_table,
        "covenant_package": covenant_package,
        "proposed_covenants_table": proposed_covenants_table,
        "key_risks_mitigants_table": key_risks_mitigants_table,
        "conditions_precedent_table": conditions_precedent_table,
        "supportable_debt": supportable_debt,
        "capacity_headroom": capacity_headroom,
        "existing_debt_unresolved": existing_debt_unresolved,
        "coverage_scope_note": coverage_scope_note,
        "ebitda_downside_basis_note": ebitda_downside_basis_note,
        "binding_constraint": binding["constraint"] if binding else None,
    }


# ---------------------------------------------------------------------------
# Prompt builders — one per report type
# ---------------------------------------------------------------------------

def build_prompt(
    report_type: str,
    company_name: str,
    industry: str,
    description: str,
    financial_rows: list[dict],
    intake_answers: dict,
    management_team: list[dict],
    ebitda_adjustments: list[dict],
    valuation_result: Optional[dict] = None,
    bank_credit_figures: Optional[dict] = None,
    credit_research_brief: Optional[dict] = None,
) -> tuple[str, str]:
    """
    Build the (system_prompt, user_message) tuple for OpenAI Responses API generation.

    report_type must be a key in SECTION_SCHEMAS.
    valuation_result: output of compute_valuation() — required for valuation_advisory.
    bank_credit_figures: output of compute_bank_credit_figures() — required for bank_credit_paper.

    REPT-06 disclaimer language is injected via _SYSTEM_BASE into every prompt.
    """
    if report_type not in SECTION_SCHEMAS:
        raise ValueError(
            f"Unknown report type: '{report_type}'. "
            f"Valid types: {list(SECTION_SCHEMAS)}"
        )

    sections = SECTION_SCHEMAS[report_type]
    sections_spec = json.dumps(sections)

    if report_type == "valuation_advisory":
        table_sections_spec = json.dumps(TABLE_SECTIONS_VALUATION)
        sections_instruction = (
            f"Return a JSON object with exactly these keys (in this order): {sections_spec}. "
            f"For the keys in this list: {table_sections_spec}, the value MUST be a JSON object "
            f"with two keys: 'narrative' (a non-empty string) and 'table' (an object with 'headers' "
            f"(array of strings) and 'rows' (array of arrays of strings)). "
            f"For dcf_analysis only, also include 'cash_flow_schedule' with the same table shape. "
            f"For sensitivity_and_risks only, also include 'specific_risk_factors' with the same table shape. "
            f"For all other keys, the value MUST be a non-empty plain string. "
            f"Do not include any keys not in this list."
        )
    elif report_type == "bank_credit_paper":
        table_sections_spec = json.dumps(TABLE_SECTIONS_BANK_CREDIT)
        sections_instruction = (
            f"Return a JSON object with exactly these keys (in this order): {sections_spec}. "
            f"For the keys in this list: {table_sections_spec}, the value MUST be a JSON object "
            "with two keys: 'narrative' (a non-empty string) and 'table' (an object with 'headers' "
            "(array of strings) and 'rows' (array of arrays of strings)). "
            "For coverage_and_sensitivity only, also include 'amortisation_profile_table' with the same table shape. "
            "For coverage_and_sensitivity only, also include 'historical_credit_ratio_table' with the same table shape and copy the supplied Python-computed headers and rows exactly. "
            "For balance_sheet_debt_capacity only, also include 'debt_capacity_table' with the same table shape. "
            "For financial_performance_forecast only, always include 'historical_cash_flow_table' and copy its headers and rows exactly, including the explicit no-data status row when no source periods were extracted. "
            "For all other keys, the value MUST be a non-empty plain string. "
            "Do not include any keys not in this list."
        )
    else:
        sections_instruction = (
            f"Return a JSON object with exactly these keys (in this order): {sections_spec}. "
            "Each value must be a non-empty string containing the section content. "
            "Do not include any keys not in this list. No nested objects or arrays."
        )

    system_prompt = _SYSTEM_BASE + "\n\n" + sections_instruction

    financials_text = _format_financials(financial_rows)

    mgmt_text = (
        "\n".join(
            f"- {m.get('name', '?')} ({m.get('title', 'N/A')}): {m.get('bio', '')}"
            for m in management_team
        )
        or "Not provided."
    )

    ebitda_text = (
        "\n".join(
            f"- {a.get('label', '?')}: ${float(a.get('amount', 0)):,.0f}"
            + (f" — {a['rationale']}" if a.get("rationale") else "")
            for a in ebitda_adjustments
        )
        or "No add-backs provided."
    )

    intake_text = "\n".join(f"- {k}: {v}" for k, v in intake_answers.items())

    # Report-type-specific user messages
    if report_type == "valuation_advisory":
        if valuation_result is None:
            raise ValueError("valuation_result is required for valuation_advisory report type")
        _require_valuation_table_schedules(valuation_result)

        research_brief_text = json.dumps(valuation_result.get("research_brief", {}), indent=2)
        dcf_block = {
            "wacc_scenarios_pct": valuation_result.get("wacc_scenarios_pct", {}),
            "dcf_scenarios": valuation_result.get("dcf_scenarios", {}),
            "illiquidity_discount": valuation_result.get("illiquidity_discount", {}),
            "normalised_ebitda": valuation_result.get("normalised_ebitda"),
            "revenues": valuation_result.get("revenues"),
            "gross_debt": valuation_result.get("gross_debt"),
            "net_debt": valuation_result.get("net_debt"),
            "cash": valuation_result.get("cash"),
            "surplus_assets": valuation_result.get("surplus_assets"),
            "forecast_years": valuation_result.get("forecast_years"),
            "revenue_growth_pct": valuation_result.get("revenue_growth_pct"),
            "growth_assumption_source": growth_assumption_source_label(
                valuation_result.get("growth_assumption_source") or ""
            ),
            "terminal_growth_pct": valuation_result.get("terminal_growth_pct"),
            "depreciation_base": valuation_result.get("depreciation_base"),
            "maintenance_capex": valuation_result.get("maintenance_capex"),
            "operating_working_capital": valuation_result.get("operating_working_capital"),
            "working_capital_ratio_pct": valuation_result.get("working_capital_ratio_pct"),
            "working_capital_source": working_capital_source_label(
                valuation_result.get("working_capital_source") or ""
            ),
            "executive_summary_table": valuation_result.get("executive_summary_table"),
            "wacc_assumptions_table": valuation_result.get("wacc_assumptions_table"),
            "dcf_analysis_table": valuation_result.get("dcf_analysis_table"),
            "financial_performance_table": valuation_result.get("financial_performance_table"),
            "financial_ratio_table": valuation_result.get("financial_ratio_table"),
            "balance_sheet_summary_table": valuation_result.get("balance_sheet_summary_table"),
            "valuation_summary_table": valuation_result.get("valuation_summary_table"),
            "multiples_crosscheck_table": valuation_result.get("multiples_crosscheck_table"),
            "assumption_source_trail": valuation_result.get("assumption_source_trail"),
            "comparable_evidence_table": valuation_result.get("comparable_evidence_table"),
            "sources_table": valuation_result.get("sources_table"),
            "normalisation_schedule": valuation_result.get("normalisation_schedule"),
            "forecast_cash_flow_schedule": valuation_result.get("forecast_cash_flow_schedule"),
            "sensitivity_matrix": valuation_result.get("sensitivity_matrix"),
            "sensitivity_table": valuation_result.get("sensitivity_table"),
            "specific_risk_factors": valuation_result.get("specific_risk_factors"),
            "financial_period_warnings": valuation_result.get("financial_period_warnings") or [],
        }
        dcf_block_text = json.dumps(dcf_block, indent=2)
        multiples_result = valuation_result.get("multiples_result") or {}
        multiples_block_text = json.dumps(multiples_result, indent=2)

        normalisations = intake_answers.get("normalisations", []) if isinstance(intake_answers, dict) else []
        public_source_urls = intake_answers.get("public_source_urls", []) if isinstance(intake_answers, dict) else []
        if isinstance(public_source_urls, str):
            public_source_urls = [public_source_urls] if public_source_urls.strip() else []
        company_website = (intake_answers.get("company_website") or "") if isinstance(intake_answers, dict) else ""
        source_hint_lines = []
        if company_website:
            source_hint_lines.append(f"- Official website: {company_website}")
        company_location = (intake_answers.get("company_location") or "") if isinstance(intake_answers, dict) else ""
        if company_location:
            source_hint_lines.append(f"- Main location: {company_location}")
        source_hint_lines.extend(f"- {url}" for url in public_source_urls if str(url).strip())
        source_hint_text = "\n".join(source_hint_lines) or "Not provided."
        narrative_intake_text = _format_valuation_private_intake(intake_answers or {})
        optional_overrides_text = _format_valuation_optional_expert_overrides(intake_answers or {})
        has_wizard_normalisations = isinstance(intake_answers, dict) and "normalisations" in intake_answers
        prior_ebitda_text = (
            "Not used for this valuation. The earnings-review schedule below is authoritative "
            "for the normalisations_schedule table and normalised EBITDA calculation."
            if has_wizard_normalisations
            else ebitda_text
        )
        norm_lines = (
            "\n".join(
                f"- {n.get('label', '?')}: ${float(n.get('amount', 0) or 0):,.0f}"
                + (f" — {n.get('rationale')}" if n.get('rationale') else "")
                for n in normalisations
            )
            or "No normalisation items provided."
        )

        user_message = f"""Generate a Valuation Advisory report for {company_name} matching the Propellerhead and Marina Terrace indicative valuation report standard.

## Company Information
- Name: {company_name}
- Industry: {industry or 'Not specified'}
- Business Description: {description or 'Not provided'}

## Extracted Financials
{financials_text}

## Financial period limitations
{json.dumps(valuation_result.get('financial_period_warnings') or [], indent=2)}
If interim periods were excluded, state that the model uses the annual P&L base shown in the schedules and that the excluded interim results were not annualized.

## Management Team
{mgmt_text}

## Earlier EBITDA Add-backs (used only when no earnings-review schedule is supplied)
{prior_ebitda_text}

## Management Intake — Private Facts and Judgement
{narrative_intake_text}

## Optional Expert Overrides (collapsed advanced inputs; do not treat as required management questions)
{optional_overrides_text}

## Management-Supplied Public Source Hints (corroboration hints, not standalone proof)
{source_hint_text}

Use these optional links only to identify and corroborate the correct business. Do not treat them as
standalone proof. Any public fact included in the report must be supported by a source URL retained
in the AccountIQ-calculated sources or comparable-evidence tables.

## Earnings Review — Normalisation Schedule (use these to populate the normalisations_schedule table)
{norm_lines}

## AccountIQ-Calculated Executive Valuation Snapshot (use verbatim for executive_summary.table)
```json
{json.dumps(valuation_result.get("executive_summary_table") or {}, indent=2)}
```

## AccountIQ-Calculated Financial Performance Table (use verbatim for financial_performance.table)
```json
{json.dumps(valuation_result.get("financial_performance_table") or {}, indent=2)}
```

## AccountIQ-Calculated Financial Ratio Table (use verbatim for financial_ratio_analysis.table)
```json
{json.dumps(valuation_result.get("financial_ratio_table") or {}, indent=2)}
```

## AccountIQ-Calculated Balance Sheet Summary and EV-to-Equity Bridge (use verbatim for balance_sheet_summary.table)
```json
{json.dumps(valuation_result.get("balance_sheet_summary_table") or {}, indent=2)}
```

## AccountIQ-Calculated Valuation Summary Table (use verbatim for valuation_summary.table)
```json
{json.dumps(valuation_result.get("valuation_summary_table") or {}, indent=2)}
```

## Private-owner discount-rate basis
{json.dumps({key: valuation_result.get("private_beta", {}).get(key) for key in ("industry", "total_unlevered_beta", "as_of_date", "geography", "selection_rationale", "limitations")} if valuation_result.get("private_beta") else {}, indent=2)}
{json.dumps(valuation_result.get("private_discount") or {}, indent=2)}
For a supplied private-owner basis, use the dataset-selected total unlevered beta; never substitute a researched scalar, market beta or beta 1.
When basis is unlevered_all_equity, describe the rate as an unlevered required return under an all-equity operating valuation premise.
No financing tax shield is assumed. Actual net debt still belongs in the enterprise-to-equity bridge.
Risk-free rate and ERP are separate inputs and must not be attributed to the supplied beta workbook.
Do not reset terminal beta to 1 or invent a target capital structure, cost of debt or size premium.

## AccountIQ-Calculated WACC Assumptions Table (use verbatim for wacc_assumptions.table)
```json
{json.dumps(valuation_result.get("wacc_assumptions_table") or {}, indent=2)}
```

## AccountIQ-Calculated DCF Analysis Table (use verbatim for dcf_analysis.table)
```json
{json.dumps(valuation_result.get("dcf_analysis_table") or {}, indent=2)}
```

## AccountIQ-Calculated Multiples Cross-check Table (use verbatim for multiples_crosscheck.table)
```json
{json.dumps(valuation_result.get("multiples_crosscheck_table") or {}, indent=2)}
```

## AccountIQ-Calculated Comparable Evidence Table (use verbatim for comparable_evidence.table)
```json
{json.dumps(valuation_result.get("comparable_evidence_table") or {}, indent=2)}
```

## AccountIQ-Calculated Sources Table (use verbatim for sources.table)
```json
{json.dumps(valuation_result.get("sources_table") or {}, indent=2)}
```

## AccountIQ-Calculated Sensitivity Analysis Table (use verbatim for sensitivity_and_risks.table)
```json
{json.dumps(valuation_result.get("sensitivity_table") or {}, indent=2)}
```

## AccountIQ-Calculated Normalisation Schedule (use verbatim for normalisations_schedule.table)
```json
{json.dumps(valuation_result.get("normalisation_schedule") or {}, indent=2)}
```

## Public Research Brief (do NOT modify any figure here)
```json
{research_brief_text}
```

## AccountIQ-Calculated DCF Scenarios and Marketability Discount (do NOT change any number)
```json
{dcf_block_text}
```

## AccountIQ-Calculated Comparable Multiples Method (do NOT change any number)
```json
{multiples_block_text}
```

## Finished-report discipline
- Write as a completed professional valuation report, not a questionnaire or request for more information.
- Do not ask management, the user or client to provide more documents, answers, assumptions or technical valuation inputs.
- If a fact is unavailable, disclose the limitation using professional report language and the supplied schedules; do not say the report cannot be completed.
- Do not introduce extra required valuation questions beyond the five private facts and earnings-adjustment review already captured.

## Section-specific instructions
- introduction: Engagement scope, client, purpose, valuation date, sources of information, basis of valuation, liability and confidentiality, and indicative/FMCA compliance.
- executive_summary: Lead with the DCF valuation range and midpoint, then explain the purpose, primary method, key earnings base, and the two or three assumptions with the greatest valuation impact. Keep it decision-useful and concise. Use executive_summary_table verbatim {{headers: executive_summary_table.headers, rows: executive_summary_table.rows}}.
- business_overview: Use research_brief.company_summary; do not invent facts.
- market_position: Return narrative plus a non-empty table. Use research_brief.sector_summary and research_brief.market_intelligence; reference credible NZ-specific competitors, regulators, macro indicators or market evidence where available. Preserve each statistic's period, unit and industry boundary. Describe private-industry monetary measures as sector turnover/scale proxies, not market capitalisation, and do not infer the subject company's market share.
- about_business_valuations: Explain enterprise value versus equity value, going-concern value, maintainable earnings, why a range is more appropriate than false precision, and how readers, management and market participants should think about risk and uncertainty. Keep this educational and specific to an SME valuation audience.
- valuation_methodology: Explain that DCF is the primary method and researched comparable market multiples are an independent cross-check. Explain why these methods are appropriate for this business and do not refer to a user risk score.
- financial_performance: narrative + table using financial_performance_table verbatim {{headers: financial_performance_table.headers, rows: financial_performance_table.rows}}. Preserve any Review source lines, Not comparable, Currency mismatch or Currency not identified cells and any Source-period detail row exactly. Explain mixed source periods as separate uploaded figures; do not imply they form one annual trend. Describe an EBITDA margin only when the revenue and EBITDA source periods, durations and currencies are compatible. The commentary must walk through the summary P&L in plain language: revenue, direct costs or cost of sales, gross profit, other income where reported, operating expenses, EBITDA, depreciation/amortisation where available, EBIT and net profit. Where the table includes key expense breakdown rows, explain the major cost categories such as wages/salaries and rent/occupancy, and call out other material expenses shown in the table. Explain the bridge from revenue to EBITDA and why expense rows matter for the earnings view. Treat a reported total other-income line as an amount already reflected in earnings, not an additional add-back; do not assume it is recurring or non-recurring without evidence. Describe “Reconciliation to EBITDA (derived)” as an arithmetic residual, not a separately reported account or an estimate of total other income. If depreciation and amortisation is labelled as sourced from a supporting cash-flow reconciliation, state that it is supplemental note data, not a P&L-reported subtotal or cash-flow activity, and preserve the displayed source caption/page trail. If the tax row says its direction is unconfirmed or its value is unavailable, state that the source does not establish an expense or benefit; do not infer either or use it to bridge net profit to profit before tax. If owner/shareholder remuneration is shown, explain that it is already included in reported EBITDA and is displayed as source detail outside the operating-expense subtotal; the reconciliation excludes it to avoid counting it twice. It is not an automatic add-back; any adjustment requires a confirmed arm's-length replacement cost. Explain only trends that are visible in the uploaded financials; do not invent missing periods or metrics.
- financial_ratio_analysis: narrative + table using financial_ratio_table verbatim {{headers: financial_ratio_table.headers, rows: financial_ratio_table.rows}}. Explain that the current ratio is current assets divided by current liabilities, the quick ratio is cash plus receivables divided by current liabilities, and total liabilities / equity is a balance-sheet leverage measure. Use only compatible source dates, reporting durations and currencies; do not combine periods or conflicting caption aliases to fill gaps. Explain Review source lines for conflicting captions, Not comparable where dates or durations do not align, currency warnings where amounts cannot be combined, N/M where a denominator makes a ratio not meaningful, and Not available where a required input is missing. Do not compare the results with unsupported industry benchmarks or present them as lending covenants or a cash-flow coverage test.
- normalisations_schedule: narrative + table using normalisation_schedule verbatim {{headers: normalisation_schedule.headers, rows: normalisation_schedule.rows}}. If the table says no adjustments were confirmed, explain that maintainable earnings equal the uploaded earnings basis and do not invent add-backs.
- balance_sheet_summary: narrative + table using balance_sheet_summary_table verbatim {{headers: balance_sheet_summary_table.headers, rows: balance_sheet_summary_table.rows}}. Explain the balance-sheet position in plain language, including accounts receivable, stock/inventory, fixed assets, right-of-use assets when reported, accounts payable, current and non-current debt, current assets, current liabilities, total assets, total liabilities and shareholders' equity where available. Explain when source captions group lease liabilities with borrowings and retain the source-period debt-treatment note. Show right-of-use assets separately from owned fixed assets; do not describe their book value as owned collateral. Preserve the balance-sheet period row. If the latest balance-sheet period differs from the latest P&L / EBITDA period, state that the debt/cash bridge and equity value are provisional pending a current balance sheet. Explain the net tangible operating assets (NTOA) row as operating tangible assets less operating liabilities before cash and interest-bearing debt. Then explain the enterprise-value-to-equity-value bridge and note any 'Not available' extracted balance-sheet line without inventing replacements.
- valuation_assumptions: narrative + table using assumption_source_trail verbatim {{headers: assumption_source_trail.headers, rows: assumption_source_trail.rows}}. Explain the selected maintainable earnings base, explicit forecast period, revenue/earnings growth, terminal growth and tax assumptions. State that maintenance capex uses a supported management replacement-spending estimate where supplied, otherwise the reported depreciation proxy. Explain the depreciation and tax-shield basis exactly as shown in the table; never describe an unavailable depreciation amount as a reported zero. Explain the extracted operating working-capital amount, its capped percentage of revenue, and working_capital_source. Use growth_assumption_source to state whether growth came from a management input, an override, or uploaded historical revenue; distinguish management-confirmed private inputs, uploaded financial data, model conventions and public research.
- wacc_assumptions: narrative + table using wacc_assumptions_table verbatim {{headers: wacc_assumptions_table.headers, rows: wacc_assumptions_table.rows}}. State whether the model uses an unlevered all-equity operating return or a financed WACC. For the all-equity convention, explain that sourced total unlevered beta and the equity risk premium determine the return; actual debt is still deducted in the separate equity bridge. The high valuation uses the lowest required return and the low valuation uses the highest.
- dcf_analysis: Narrative + table using dcf_analysis_table verbatim {{headers: dcf_analysis_table.headers, rows: dcf_analysis_table.rows}}. Include terminal_cash_flow_schedule verbatim {{headers: terminal_cash_flow_schedule.headers, rows: terminal_cash_flow_schedule.rows}} and cash_flow_schedule using forecast_cash_flow_schedule verbatim {{headers: forecast_cash_flow_schedule.headers, rows: forecast_cash_flow_schedule.rows}}. Explain that EBIT is EBITDA less depreciation and amortisation, and FCFF is EBIT after tax plus depreciation and amortisation, less capex and change in operating working capital. Explain terminal net reinvestment and its return hurdle from the schedule. State that the scenario discount rate is used as the growth-reinvestment return hurdle when terminal NOPAT and growth are positive, and that the scaled maintenance-capex assumption remains a floor. If the return method is not applied, state the reason and need for review. Show raw enterprise value, less net debt, plus surplus assets, equity before marketability discount, discount rate and amount, and final indicated equity. The cash_flow_schedule must show the mid-case yearly revenue, EBITDA, depreciation and amortisation, EBIT, tax, maintenance capex, change in operating working capital, free cash flow to firm and discounted free cash flow.
- valuation_summary: narrative + table using valuation_summary_table verbatim {{headers: valuation_summary_table.headers, rows: valuation_summary_table.rows}}. Keep DCF-implied EV/EBITDA as raw enterprise value divided by normalised EBITDA; never calculate a post-marketability enterprise-value multiple. For both DCF and selected-multiple methods, bridge enterprise value to equity first, then apply the marketability discount only to positive equity. Conclude with whether the researched market range supports the DCF conclusion.
- multiples_crosscheck: narrative + table using multiples_crosscheck_table verbatim {{headers: multiples_crosscheck_table.headers, rows: multiples_crosscheck_table.rows}}. Explain how the range is used as a reasonableness check and the material comparability limitations.
- sensitivity_and_risks: narrative + table using sensitivity_table verbatim {{headers: sensitivity_table.headers, rows: sensitivity_table.rows}}. The matrix reports indicated equity after the enterprise-to-equity bridge and marketability discount. Also include specific_risk_factors using specific_risk_factors verbatim: {{headers: specific_risk_factors.headers, rows: specific_risk_factors.rows}}. Identify the base case, then cover owner or key-person dependency, customer concentration, revenue quality, contract security, pipeline and any other private context supplied by the user. Clearly distinguish the quantified required-return/growth sensitivity from unquantified business risks.
- comparable_evidence: narrative + table using comparable_evidence_table verbatim {{headers: comparable_evidence_table.headers, rows: comparable_evidence_table.rows}}. Clearly state when evidence is indicative, broad-sector or not directly comparable. Use natural-language explanations of how each evidence point informs the cross-check; avoid vague status words such as "covered".
- sources: narrative + table using sources_table verbatim {{headers: sources_table.headers, rows: sources_table.rows}}. Include URLs verbatim and do not invent or alter URLs. Each row's "Supports / used for" text must explain the assumption, benchmark, company fact or market context supported by that URL; do not use generic labels such as "website", "source", "online reference" or vague status words such as "covered".
- disclaimer: Full FMCA-compliant disclaimer paragraph containing: 'indicative', 'does not constitute financial advice', 'FMCA' or 'Financial Markets Conduct', and 'not relied' or 'should not be relied'.
- general_principles: Explain the report's core assumptions: willing buyer/willing seller, arm's-length transaction, going concern, reasonable knowledge, no compulsion, and valuation-date sensitivity.
- glossary: Define at least DCF, enterprise value, equity value, EBITDA, maintainable earnings, terminal value, WACC where applicable, marketability discount, normalisation and FMCA in clear plain-English, management-friendly language. Explain that the marketability discount is applied after the debt/cash/surplus-asset bridge to positive equity, never to enterprise value. Each definition should be a useful explanatory sentence or short paragraph, not just a brief label.

All figures in the structured blocks above are AccountIQ-calculated — copy them verbatim into the report. Do not estimate, round, or recalculate. This report is indicative only and does not constitute financial advice."""

    elif report_type == "bank_credit_paper":
        if bank_credit_figures is None:
            raise ValueError("bank_credit_figures is required for bank_credit_paper report type")
        credit_research_text = json.dumps(credit_research_brief or {}, indent=2)
        user_message = f"""Generate a Bank Credit Paper for {company_name} in the style and depth of a professional SME lender credit paper.

## Company Information
- Name: {company_name}
- Industry: {industry or 'Not specified'}
- Business Description: {description or 'Not provided'}

## Extracted Financials
{financials_text}

## Financial period limitations
{json.dumps(bank_credit_figures.get('financial_period_warnings') or [], indent=2)}
If interim periods were excluded, state that the annual credit metrics use annual P&L figures only and that the excluded interim results were not annualized.

## Public Research / Client Context
```json
{credit_research_text}
```

Use public research to describe the business, sector, competitive position and operating context. Do not invent client facts. If the research brief is thin, say that the public-source context is limited and rely on uploaded financials plus user-supplied debt inputs.

## Proposed Facility Details and Credit Questions (User-supplied)
{intake_text}

## Python-Computed Credit Figures (DO NOT change these numbers)
Requested facility summary: {json.dumps(bank_credit_figures.get('requested_facility_summary') or {}, indent=2)}
3-year financial trend: {json.dumps(bank_credit_figures.get('trend_table') or {}, indent=2)}
Financial trend table: {json.dumps(bank_credit_figures.get('financial_trend_table') or {}, indent=2)}
Historical cash-flow table: {json.dumps(bank_credit_figures.get('historical_cash_flow_table') or {}, indent=2)}
Historical leverage and cash-conversion ratios: {json.dumps(bank_credit_figures.get('historical_credit_ratio_table') or {}, indent=2)}
Historical DSCR: unavailable. The uploaded evidence does not establish both historical cash available for debt service and scheduled historical principal and interest. Do not calculate a historical DSCR from reported EBITDA and the current proposed-facility terms.
Sources and uses table: {json.dumps(bank_credit_figures.get('sources_and_uses_table') or {}, indent=2)}
Facility terms table: {json.dumps(bank_credit_figures.get('facility_terms_table') or {}, indent=2)}
Security and LVR table: {json.dumps(bank_credit_figures.get('security_analysis_table') or {}, indent=2)}
Credit metrics table: {json.dumps(bank_credit_figures.get('credit_metrics_table') or {}, indent=2)}
Coverage and rate/downside sensitivity: {json.dumps(bank_credit_figures.get('coverage_table') or [], indent=2)}
Amortisation / deleveraging profile: {json.dumps(bank_credit_figures.get('amortisation_profile_table') or {}, indent=2)}
Balance-sheet strength and NTOA: {json.dumps(bank_credit_figures.get('balance_sheet_strength') or {}, indent=2)}
Balance-sheet strength table: {json.dumps(bank_credit_figures.get('balance_sheet_strength_table') or {}, indent=2)}
Debt-capacity constraints: {json.dumps(bank_credit_figures.get('debt_capacity_table') or [], indent=2)}
Selected covenant package: {json.dumps(bank_credit_figures.get('covenant_package') or {}, indent=2)}
Proposed covenants table: {json.dumps(bank_credit_figures.get('proposed_covenants_table') or {}, indent=2)}
Key risks and mitigants table: {json.dumps(bank_credit_figures.get('key_risks_mitigants_table') or {}, indent=2)}
Conditions precedent table: {json.dumps(bank_credit_figures.get('conditions_precedent_table') or {}, indent=2)}
Indicative gross screening debt ceiling before existing debt: {(bank_credit_figures.get('requested_facility_summary') or {}).get('supportable_debt', 'Not available')}
Capacity headroom / shortfall: {bank_credit_figures.get('capacity_headroom')}
Binding constraint: {bank_credit_figures.get('binding_constraint') or 'Not available'}
Annual principal repayment: ${bank_credit_figures['annual_principal']:,.0f}
Year 1 debt service: {(bank_credit_figures.get('requested_facility_summary') or {}).get('year_one_debt_service', 'Not available')}
Coverage scope: {bank_credit_figures.get('coverage_scope_note', 'Not available')}
Mandatory assessment scope: {bank_credit_figures.get('coverage_scope_note', '')}

## Credit-paper discipline
- Write as a completed lender credit paper, not a questionnaire.
- Follow the section order exactly. The shape should be similar to a bank paper: executive summary, transaction summary, sources and uses, borrower profile, facilities requested, security, financial performance, coverage/sensitivity, balance-sheet debt capacity, industry context, covenants, risks/mitigants, conditions precedent, recommendation and disclaimer.
- Use the uploaded financials and Python-computed credit schedules as the controlling numbers. Do not recalculate, round differently or invent missing financials.
- If the extracted financials show supplemental depreciation and amortisation from a supporting cash-flow reconciliation, explain that this note supports a derived EBITDA bridge, is not a P&L subtotal or cash-flow activity, and retain its source caption and file/page detail. Do not include it in operating, investing, financing or net-cash-movement totals.
- Include the mandatory assessment scope in the executive summary, coverage and recommendation. Describe the calculated limit as a gross screening debt ceiling before existing obligations. Where additional borrowing headroom is not established, do not imply that the ceiling is available for a new facility. Existing debt cannot be assumed repaid or subordinated from free-text context.
- Explicitly discuss LVR, conservative funding cost, term, annual interest, annual principal, the proposed-facility EBITDA debt-service proxy, the EBITDA / proposed cash-interest cover proxy, security type, security value where supplied, and whether fleet/property/general security appears available. Do not call either EBITDA-based proxy historical or cash-flow DSCR, EBIT interest cover, or an agreed contractual covenant; the lender's definitions must be confirmed.
- The balance_sheet_debt_capacity section must explain accounts receivable, stock/inventory, fixed assets, accounts payable, current and non-current debt, any lease-liability inclusion disclosed in the deterministic debt table, operating working capital, NTOA and the debt-capacity constraint table.
- Do not say a facility is bank-approved. Use lender-screening language such as indicative, proposed, supportable, not supportable, proceed-to-diligence, revise structure or not committee-ready.
- Where collateral values, covenant definitions, debt agreements, AR aging, stock aging, fleet/property appraisals or lender term sheets are not supplied, list them as conditions precedent or required before credit committee.
- Use the selected covenant package and proposed_covenants_table as the controlling covenant list. Do not add extra proposed covenants to that section; if an additional control may be useful, describe it as a possible mitigant or condition to discuss.

## Section-specific instructions
- executive_summary: narrative + table using credit_metrics_table verbatim {{headers: credit_metrics_table.headers, rows: credit_metrics_table.rows}}. Lead with the requested facility, purpose, funding cost, term, security package, LVR and the gross screening debt ceiling before existing obligations. Keep the ceiling distinct from incremental borrowing headroom. State whether the request appears supportable, supportable only with conditions, or requires revised structure based on the computed figures.
- transaction_summary: narrative + table using facility_terms_table verbatim {{headers: facility_terms_table.headers, rows: facility_terms_table.rows}}. Explain the proposed use of funds, borrower structure, facility type, term, repayment profile and source of repayment.
- sources_and_uses: narrative + table using sources_and_uses_table verbatim {{headers: sources_and_uses_table.headers, rows: sources_and_uses_table.rows}}. Explain the supplied funding reconciliation or identify the missing amounts. Asset value used for LVR is not a cash use. Do not allocate refinancing to the facility unless the evidence establishes that allocation. Proposed sources require commitment verification.
- borrower_and_sponsor_profile: Use public research, company description and user context to describe business model, owner/sponsor, operating footprint, market position and repayment source.
- facilities_requested: narrative + table using facility_terms_table verbatim. Detail amount, tenor, pricing/funding cost, repayment profile, interest-only period where supplied, annual interest, annual principal during amortising years, first-year debt service, fees if supplied, and the borrower/lender request. For pure interest-only terms, disclose the balloon principal due at maturity and whether its repayment source is established.
- security_package: narrative + table using security_analysis_table verbatim {{headers: security_analysis_table.headers, rows: security_analysis_table.rows}}. Explain the security indicated by the user: fleet, property, general security, guarantees or unsecured. Discuss calculated LVR, supplied security value, implied security value and documents required to confirm collateral value and lien priority.
- financial_performance_forecast: narrative + table using financial_trend_table verbatim {{headers: financial_trend_table.headers, rows: financial_trend_table.rows}} and always include historical_cash_flow_table verbatim. Preserve exact source periods and any Review source lines, Not comparable, Currency mismatch or Currency not identified cells. Explain mixed source periods as separate uploaded figures; do not imply they form one annual trend. Calculate or describe EBITDA margin only when revenue and EBITDA share a compatible reporting period, duration and currency. When the table contains extracted periods, explain the uploaded operating, investing, financing and net cash movement lines with their source periods and cash-flow check. Treat operating CF / net profit as a cash-conversion indicator, never as DSCR. When the ratio is marked “Not comparable”, explain that the cash-flow and profit periods do not align and do not interpret it as a conversion measure. When it contains the explicit no-data status row, state that no cash-flow statement periods were extracted, so historical cash generation and cash conversion cannot be analysed; request the statements or a supported cash budget. Do not imply cash-flow values are shown when they are unavailable. Do not equate investing cash flow with maintenance capex or free cash flow because it may include acquisitions, disposals or other investing activity. Do not invent forecasts or fill missing statement lines.
- coverage_and_sensitivity: narrative + table using the coverage_table converted into headers/rows with columns case, EBITDA, funding cost, cash interest, annual principal, EBITDA debt-service proxy and EBITDA interest cover. Also include amortisation_profile_table and historical_credit_ratio_table verbatim as additional tables. Keep Year 1 interest-only service separate from the first amortising-year base case; apply staged amortisation only after the stated interest-only period. For pure interest-only facilities, state that the annual coverage proxy excludes the maturity balloon, which must be repaid or refinanced from an evidenced source. Explain the proposed-facility EBITDA debt-service proxy, EBITDA interest-cover proxy, rate stress, EBITDA downside and deleveraging through the debt term. State that historical DSCR is unavailable unless both historical cash available for debt service and scheduled historical principal and interest are supported. Clearly distinguish historical gross/net debt-to-EBITDA from proposed-facility-only leverage and coverage proxies. State that the lender must confirm contractual ratio definitions and EBITDA adjustments. Explain that operating cash flow / EBITDA is a cash-conversion indicator, not DSCR, free cash flow or debt-service cash available. Preserve any Not comparable, N/M or Not available status.
- balance_sheet_debt_capacity: narrative + table using balance_sheet_strength_table verbatim, including its Source period column and Period alignment row. Preserve the sign of shareholders' equity; describe a negative value as an equity deficit, never as positive net assets. The table includes reported total assets, total liabilities, equity, gross debt and net debt alongside operating assets and liabilities. Show right-of-use assets separately from owned fixed assets; do not describe their book value as owned collateral or include it in NTOA or borrowing-base proxies. If balance-sheet and earnings periods differ or balance-sheet line items span periods, state that current cash/debt requires refresh and reconciliation before lender reliance. Also include debt_capacity_table verbatim as an additional table. Explain NTOA as operating tangible assets less operating liabilities before cash/debt. Identify the binding debt-capacity constraint.
- industry_and_competitive_landscape: Return narrative plus a non-empty table. Use public research and credit_research_brief.market_intelligence for business/sector context, macro conditions, competitive position, regulatory or contract drivers, and cyclicality. Preserve each statistic's period, unit and industry boundary. Describe private-industry monetary measures as sector turnover/scale proxies, not market capitalisation, and keep unsupported claims appropriately caveated.
- proposed_covenants: narrative + table using proposed_covenants_table verbatim {{headers: proposed_covenants_table.headers, rows: proposed_covenants_table.rows}}. Label these as proposed, not agreed.
- key_risks_and_mitigants: narrative + table using key_risks_mitigants_table verbatim {{headers: key_risks_mitigants_table.headers, rows: key_risks_mitigants_table.rows}}. Cover trading variance, customer/contract concentration, rate sensitivity, collateral valuation, liquidity, management/key person, refinancing and documentation gaps.
- conditions_precedent: narrative + table using conditions_precedent_table verbatim {{headers: conditions_precedent_table.headers, rows: conditions_precedent_table.rows}}. List exact items required before credit committee.
- recommendation: narrative + table using credit_metrics_table verbatim. Conclude with a lender-readable recommendation and posture. Be clear if the package is screening-only or not committee-ready until open items are satisfied.
- disclaimer: Full FMCA-compliant disclaimer paragraph containing: 'indicative', 'does not constitute financial advice', 'FMCA' or 'Financial Markets Conduct', and 'not relied' or 'should not be relied'.

All figures are indicative only and do not constitute financial advice."""

    elif report_type == "financial_forecast":
        user_message = f"""Generate a Financial Forecast report for {company_name}.

## Company Information
- Name: {company_name}
- Industry: {industry or 'Not specified'}
- Business Description: {description or 'Not provided'}

## Historical Extracted Financials (most recent years where available)
{financials_text}

## Forecast Inputs (User-supplied — use these assumptions exactly as stated)
{intake_text}

Write the Financial Forecast. The key_assumptions section must list every user-supplied input verbatim. The base_scenario must use the stated growth rate. The bull_scenario must use the stated growth rate plus 5 percentage points. The bear_scenario must use the stated growth rate minus 5 percentage points. All projection figures must be derived from the historical financials and stated assumptions — do not invent base figures. All projections are forward-looking estimates and indicative only."""

    elif report_type == "capital_raising":
        user_message = f"""Generate a Capital Raising Document for {company_name}.

## Company Information
- Name: {company_name}
- Industry: {industry or 'Not specified'}
- Business Description: {description or 'Not provided'}

## Extracted Financials
{financials_text}

## Capital Raise Details (User-supplied)
{intake_text}

## Management Team
{mgmt_text}

Write the Capital Raising Document. The use_of_funds section must itemise every use of proceeds from the intake answers. The management_team section must draw from the profile data above. All financial projections must be clearly labelled as forward-looking estimates and indicative only."""

    elif report_type == "information_memorandum":
        user_message = f"""Generate an Information Memorandum for {company_name}.

## Company Information
- Name: {company_name}
- Industry: {industry or 'Not specified'}
- Business Description: {description or 'Not provided'}

## Extracted Financials
{financials_text}

## EBITDA Add-backs
{ebitda_text}

## Management Team
{mgmt_text}

## Sale / Transaction Details (User-supplied)
{intake_text}

Write the Information Memorandum with all 10 standard sections. Every section must contain company-specific content — no generic placeholders. The management_team section must draw from the profile data above. The transaction_structure section must reference the user's stated preferences. The growth_opportunities section must include the user's stated opportunities verbatim. Risk factors must be balanced — identify both genuine risks and mitigating factors. This report is indicative only and does not constitute financial advice."""

    else:
        # Should never reach here due to guard at top of function
        raise ValueError(f"Unhandled report type: {report_type}")

    return system_prompt, user_message
