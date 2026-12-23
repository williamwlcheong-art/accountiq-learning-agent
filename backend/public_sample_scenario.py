"""Reproducible, fictional scenario used by the public sample reports guide."""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from financial_scenario import build_financial_cash_flow_scenario
from scenario_reverse_stress import reverse_stress_cash_reserve


_PAYLOAD: dict[str, Any] = {
    "base": {
        "revenue": 1_440_000,
        "ebitda": 210_000,
        "cash": 80_000,
        "debt": 140_000,
        "operating_working_capital": 120_000,
        "total_assets": 700_000,
        "total_liabilities": 300_000,
        "equity": 400_000,
        "fixed_assets": 360_000,
        "operating_current_assets": 260_000,
        "operating_current_liabilities": 140_000,
        "currency": "NZD",
        "pnl_period": "Year ended 31 March 2026",
        "balance_sheet_period": "As at 31 March 2026",
    },
    "assumptions": {
        "revenue_growth_pct": 5,
        "ebitda_margin_pct": 210_000 / 1_440_000 * 100,
        "depreciation_pct": 40_000 / 1_440_000 * 100,
        "cash_tax_rate_pct": 28,
        "capex_pct": 3,
        "operating_working_capital_pct": 120_000 / 1_440_000 * 100,
        "operating_current_assets_pct": 260_000 / 1_440_000 * 100,
        "operating_current_liabilities_pct": 140_000 / 1_440_000 * 100,
        "interest_rate_pct": 8.5,
        "annual_principal_repayment": 20_000,
        "annual_owner_distributions": 0,
    },
    "downside_sensitivity": {
        "revenue_growth_reduction_pp": 5,
        "ebitda_margin_reduction_pp": 2,
        "interest_rate_increase_pp": 2,
    },
}


class PublicSampleChoices(BaseModel):
    """Only predefined fictional choices may be sent to the public model."""

    model_config = ConfigDict(extra="forbid", strict=True)
    growth: Literal["slower", "steady", "faster"]
    margin: Literal["lower", "current", "higher"]
    investment: Literal["lower", "standard", "higher"]


class PublicSampleWorkbookChoices(PublicSampleChoices):
    timing: Literal["even", "early"] | None = None


def public_sample_timing_schedule(timing: str) -> list[dict[str, list[int]]]:
    """The same fictional basis-point allocations used by the public preview."""
    if timing not in ("even", "early"):
        raise ValueError("Unknown fictional timing preset.")
    even = [833] * 11 + [837]
    year = {
        "operations": [0] * 3 + [1111] * 8 + [1112] if timing == "early" else list(even),
        "investing": [10000] + [0] * 11 if timing == "early" else list(even),
        "financing": list(even),
    }
    return [{key: list(values) for key, values in year.items()} for _ in range(3)]


_EXPLORATION_OPTIONS = {
    "growth": [
        {"value": "slower", "label": "Slower growth (−5% a year)"},
        {"value": "steady", "label": "Steady growth (+5% a year)"},
        {"value": "faster", "label": "Faster growth (+12% a year)"},
    ],
    "margin": [
        {"value": "lower", "label": "Lower EBITDA margin (−2 percentage points)"},
        {"value": "current", "label": "Starting EBITDA margin"},
        {"value": "higher", "label": "Higher EBITDA margin (+2 percentage points)"},
    ],
    "investment": [
        {"value": "lower", "label": "No capital expenditure (0% of revenue)"},
        {"value": "standard", "label": "Standard investment (3% of revenue)"},
        {"value": "higher", "label": "Higher investment (8% of revenue)"},
    ],
}
_DEFAULT_CHOICES = {"growth": "steady", "margin": "current", "investment": "standard"}


@lru_cache(maxsize=27)
def _public_sample_stress(growth: str, margin: str, investment: str) -> dict[str, Any]:
    choices = PublicSampleChoices(growth=growth, margin=margin, investment=investment)
    payload, _ = _sample_payload(choices)
    payload["minimum_cash_reserve"] = 100_000
    return reverse_stress_cash_reserve(payload)


def build_public_sample_stress(choices: PublicSampleChoices) -> dict[str, Any]:
    """Evaluate only the 27 predefined fictional combinations."""
    return dict(_public_sample_stress(choices.growth, choices.margin, choices.investment))

_CASH_FLOW_FIELDS = (
    "year",
    "period_label",
    "revenue",
    "ebitda",
    "cash_flow_from_operations",
    "change_in_operating_working_capital",
    "cash_flow_from_investing",
    "cash_flow_from_financing",
    "net_cash_movement",
    "opening_cash",
    "cash_available_for_debt_service",
    "modelled_debt_service",
    "cash_available_to_debt_service_coverage",
    "closing_cash",
    "opening_interest_bearing_debt",
    "interest",
    "principal_repayment",
    "net_debt",
    "closing_interest_bearing_debt",
    "closing_gross_debt_to_ebitda",
    "closing_net_debt_to_ebitda",
    "ebit_to_modelled_interest_cover",
)
_BALANCE_SHEET_FIELDS = (
    "year",
    "period_label",
    "total_assets",
    "total_liabilities",
    "closing_equity",
    "total_liabilities_and_equity",
    "balance_check",
    "status",
)


def _scenario_view(result: dict[str, Any]) -> dict[str, Any]:
    balance_sheet = result["balance_sheet_projection"]
    return {
        "income_statement": [
            {key: projection[key] for key in (
                "year", "period_label", "revenue", "ebitda", "depreciation_amortisation",
                "ebit", "interest_expense", "profit_before_tax", "estimated_cash_tax",
                "net_profit_after_tax",
            )}
            for projection in result["projections"]
        ],
        "cash_flow": [
            {key: projection[key] for key in _CASH_FLOW_FIELDS}
            for projection in result["projections"]
        ],
        "balance_sheet": {
            "available": balance_sheet["available"],
            "status": balance_sheet["status"],
            "projections": [
                {key: projection[key] for key in _BALANCE_SHEET_FIELDS}
                for projection in balance_sheet["projections"]
            ],
        },
        "alerts": result["alerts"],
    }


def _sample_payload(choices: PublicSampleChoices | None = None) -> tuple[dict[str, Any], dict[str, str]]:
    selected = choices.model_dump() if choices else dict(_DEFAULT_CHOICES)
    payload = deepcopy(_PAYLOAD)
    assumptions = payload["assumptions"]
    assumptions["revenue_growth_pct"] = {"slower": -5, "steady": 5, "faster": 12}[selected["growth"]]
    assumptions["ebitda_margin_pct"] += {"lower": -2, "current": 0, "higher": 2}[selected["margin"]]
    assumptions["capex_pct"] = {"lower": 0, "standard": 3, "higher": 8}[selected["investment"]]
    return payload, selected


@lru_cache(maxsize=81)
def public_sample_workbook(growth: str, margin: str, investment: str, timing: str | None = None) -> bytes:
    """Export one of the 27 predefined fictional cases without storing user data."""
    from financial_scenario_workbook import build_financial_scenario_workbook

    choices = PublicSampleChoices(growth=growth, margin=margin, investment=investment)
    payload, _ = _sample_payload(choices)
    if timing is not None:
        payload["monthly_cash_timing_schedule"] = public_sample_timing_schedule(timing)
    return build_financial_scenario_workbook(payload)


def build_public_sample_scenario(choices: PublicSampleChoices | None = None) -> dict[str, Any]:
    """Return a fictional demonstration generated by the actual scenario engine.

    Choices select only predefined assumptions. There is no company lookup,
    persistence, authentication requirement or external service dependency.
    """
    payload, selected = _sample_payload(choices)
    assumptions = payload["assumptions"]
    result = build_financial_cash_flow_scenario(payload)
    downside = result["downside_sensitivity"]
    return {
        "fictional": True,
        "exploration": {"selected": selected, "options": _EXPLORATION_OPTIONS},
        "currency": "NZD",
        "source_period": _PAYLOAD["base"]["pnl_period"],
        "balance_sheet_period": _PAYLOAD["base"]["balance_sheet_period"],
        "opening_figures": {
            "revenue": _PAYLOAD["base"]["revenue"],
            "ebitda": _PAYLOAD["base"]["ebitda"],
            "cash": _PAYLOAD["base"]["cash"],
            "debt": _PAYLOAD["base"]["debt"],
            "operating_working_capital": _PAYLOAD["base"]["operating_working_capital"],
            "total_assets": _PAYLOAD["base"]["total_assets"],
            "total_liabilities": _PAYLOAD["base"]["total_liabilities"],
            "equity": _PAYLOAD["base"]["equity"],
        },
        "base_assumptions": {
            "revenue_growth_pct": assumptions["revenue_growth_pct"],
            "ebitda_margin_pct": round(assumptions["ebitda_margin_pct"], 4),
            "depreciation_pct": round(_PAYLOAD["assumptions"]["depreciation_pct"], 4),
            "cash_tax_rate_pct": _PAYLOAD["assumptions"]["cash_tax_rate_pct"],
            "capex_pct": assumptions["capex_pct"],
            "operating_working_capital_pct": round(
                _PAYLOAD["assumptions"]["operating_working_capital_pct"], 4
            ),
            "operating_current_assets_pct": round(
                _PAYLOAD["assumptions"]["operating_current_assets_pct"], 4
            ),
            "operating_current_liabilities_pct": round(
                _PAYLOAD["assumptions"]["operating_current_liabilities_pct"], 4
            ),
            "interest_rate_pct": _PAYLOAD["assumptions"]["interest_rate_pct"],
            "annual_principal_repayment": _PAYLOAD["assumptions"]["annual_principal_repayment"],
            "annual_owner_distributions": _PAYLOAD["assumptions"]["annual_owner_distributions"],
        },
        "downside_changes": downside["changes"],
        "model_limitations": result["warnings"],
        "scenarios": {
            "base": _scenario_view(result),
            "downside": _scenario_view(downside["result"]),
        },
    }
