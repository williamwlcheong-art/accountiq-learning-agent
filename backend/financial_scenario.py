"""Deterministic three-year cash-flow and selected balance-sheet scenario model.

This is an interactive, owner-entered planning model. It is deliberately kept
separate from report compilation so a scenario cannot silently become a
valuation or lender forecast.
"""
from __future__ import annotations

from calendar import monthrange
from decimal import Decimal, ROUND_HALF_UP, localcontext
import math
from typing import Any

from monthly_cash_timing import (
    normalise_monthly_cash_timing, normalise_monthly_financing_timing,
    calculate_monthly_cash_timing, fiscal_month_labels,
)

from financial_reconciliation import (
    financial_period_end_date,
    is_explicit_annual_period,
    is_explicit_interim_period,
    normalise_financial_period,
)


def _forecast_period_label(pnl_period: str, year: int) -> str:
    """Name a projected period from an explicit annual source cutoff when known."""
    if not is_explicit_annual_period(pnl_period):
        return f"Forecast year {year}"
    source_end = financial_period_end_date(pnl_period)
    if source_end is None:
        return f"Forecast year {year}"

    forecast_year = source_end.year + year
    source_month_end = monthrange(source_end.year, source_end.month)[1]
    forecast_month_end = monthrange(forecast_year, source_end.month)[1]
    forecast_day = (forecast_month_end if source_end.day == source_month_end
                    else min(source_end.day, forecast_month_end))
    return f"Year ending {forecast_day} {source_end.strftime('%B')} {forecast_year}"


def _period_alignment_warnings(base: dict[str, Any]) -> list[str]:
    pnl_period = str(base.get("pnl_period") or "").strip()
    balance_sheet_period = str(base.get("balance_sheet_period") or "").strip()

    if pnl_period and is_explicit_interim_period({"period_label": pnl_period}):
        raise ValueError(
            f"The P&L period '{pnl_period}' is interim. This scenario uses annual figures; "
            "select a full-year P&L instead."
        )

    pnl_end = financial_period_end_date(pnl_period)
    balance_sheet_date = financial_period_end_date(balance_sheet_period)
    if pnl_end and balance_sheet_date and pnl_end != balance_sheet_date:
        raise ValueError(
            "The P&L period ends on "
            f"{pnl_end.day} {pnl_end.strftime('%B %Y')}, but the opening balance sheet is dated "
            f"{balance_sheet_date.day} {balance_sheet_date.strftime('%B %Y')}. "
            "Use balances from the same reporting date."
        )

    pnl_year = normalise_financial_period(pnl_period) if pnl_period else ""
    balance_sheet_year = (
        normalise_financial_period(balance_sheet_period) if balance_sheet_period else ""
    )
    if (pnl_year.startswith("FY") and balance_sheet_year.startswith("FY")
            and pnl_year != balance_sheet_year):
        raise ValueError(
            f"The P&L period ({pnl_year}) and opening balance sheet ({balance_sheet_year}) "
            "do not identify the same financial year. Use matching periods."
        )

    warnings: list[str] = []
    if not pnl_period:
        warnings.append(
            "The P&L period is not stated. Confirm that the revenue and EBITDA inputs cover a full financial year."
        )
    elif not is_explicit_annual_period(pnl_period):
        warnings.append(
            "The P&L period label does not confirm a full financial year. Check the source before using this annual scenario."
        )
    if not pnl_end or not balance_sheet_date:
        warnings.append(
            "The exact P&L period-end and opening balance-sheet date could not be matched automatically. "
            "Check that they refer to the same reporting date before relying on these projections."
        )
    return warnings


def _number(source: dict[str, Any], key: str, label: str) -> float:
    value = source.get(key)
    if isinstance(value, bool) or value in (None, ""):
        raise ValueError(f"Enter {label} to run the scenario.")
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{label} must be a number.") from None
    if not math.isfinite(number):
        raise ValueError(f"{label} must be a finite number.")
    return number


def _optional_number(source: dict[str, Any], key: str, label: str) -> float | None:
    value = source.get(key)
    if value in (None, ""):
        return None
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a number.")
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{label} must be a number.") from None
    if not math.isfinite(number):
        raise ValueError(f"{label} must be a finite number.")
    return number


def _bounded(number: float, label: str, minimum: float, maximum: float) -> float:
    if number < minimum or number > maximum:
        raise ValueError(f"{label} must be between {minimum:g} and {maximum:g}.")
    return number


_OPERATING_SCHEDULE_FIELDS = {
    "revenue_growth_pct": ("annual revenue growth", -100, 200),
    "ebitda_margin_pct": ("EBITDA margin", -200, 200),
    "capex_pct": ("capital expenditure as a percentage of revenue", 0, 200),
}


def _operating_schedule(payload: dict[str, Any], assumptions: dict[str, Any]) -> list[dict[str, float]]:
    schedule = payload.get("operating_schedule")
    if schedule is None:
        return [{key: _bounded(_number(assumptions, key, label), label, low, high) / 100
                 for key, (label, low, high) in _OPERATING_SCHEDULE_FIELDS.items()} for _ in range(3)]
    if set(assumptions) & set(_OPERATING_SCHEDULE_FIELDS):
        raise ValueError("Use either recurring growth, margin and capital expenditure or an operating schedule, not both.")
    if not isinstance(schedule, list) or len(schedule) != 3:
        raise ValueError("The operating schedule must contain exactly three forecast years.")
    result = []
    for year, entry in enumerate(schedule, 1):
        if not isinstance(entry, dict) or set(entry) != set(_OPERATING_SCHEDULE_FIELDS):
            raise ValueError(f"Forecast year {year} must include revenue growth, EBITDA margin and capital expenditure.")
        result.append({key: _bounded(_number(entry, key, f"year {year} {label}"),
                                     f"Year {year} {label}", low, high) / 100
                       for key, (label, low, high) in _OPERATING_SCHEDULE_FIELDS.items()})
    return result


def _tax_interest_schedule(payload: dict[str, Any], assumptions: dict[str, Any]) -> list[tuple[float, float]]:
    keys = ("cash_tax_rate_pct", "interest_rate_pct")
    schedule = payload.get("tax_interest_schedule")
    if schedule is None:
        entries = [assumptions] * 3
    else:
        if set(assumptions) & set(keys):
            raise ValueError("Use either recurring tax and interest rates or a yearly tax and interest schedule, not both.")
        if not isinstance(schedule, list) or len(schedule) != 3 or any(
            not isinstance(entry, dict) or set(entry) != set(keys) for entry in schedule
        ):
            raise ValueError("The tax and interest schedule must contain both rates for each of three years.")
        entries = schedule
    return [tuple(_bounded(_number(entry, key, label), label, 0, 100) / 100
                  for key, label in zip(keys, ("Cash tax rate", "Annual interest rate"))) for entry in entries]


def build_financial_cash_flow_scenario(payload: object) -> dict[str, Any]:
    """Build a three-year income, cash-flow and selected balance-sheet scenario.

    Amounts are whole currency units. Percentages are entered as percentage
    points (for example, 8.5 means 8.5%). Missing opening balance-sheet totals
    are never filled with zero; the cash-flow and income projections remain
    available while the selected balance-sheet roll-forward is withheld.
    """
    if not isinstance(payload, dict):
        raise ValueError("Scenario inputs must be an object.")
    base = payload.get("base")
    assumptions = payload.get("assumptions")
    if not isinstance(base, dict) or not isinstance(assumptions, dict):
        raise ValueError("Enter the starting figures and scenario assumptions.")
    customer_funds_present = base.get("customer_funds_present", False)
    if type(customer_funds_present) is not bool:
        raise ValueError("Customer-funds review status must be true or false.")
    period_warnings = _period_alignment_warnings(base)
    pnl_period = str(base.get("pnl_period") or "").strip()
    source_end = financial_period_end_date(pnl_period) if is_explicit_annual_period(pnl_period) else None

    revenue = _number(base, "revenue", "base annual revenue")
    ebitda = _number(base, "ebitda", "base annual EBITDA")
    opening_cash = _number(base, "cash", "opening cash and bank")
    opening_debt = _number(base, "debt", "opening interest-bearing debt")
    operating_working_capital = _number(
        base, "operating_working_capital", "opening operating working capital"
    )
    opening_total_assets = _optional_number(base, "total_assets", "opening total assets")
    opening_total_liabilities = _optional_number(
        base, "total_liabilities", "opening total liabilities"
    )
    opening_equity = _optional_number(base, "equity", "opening shareholders' equity")
    opening_fixed_assets = _optional_number(
        base, "fixed_assets", "opening net fixed assets"
    )
    opening_operating_current_assets = _optional_number(
        base, "operating_current_assets", "opening operating current assets excluding cash"
    )
    opening_operating_current_liabilities = _optional_number(
        base, "operating_current_liabilities", "opening operating current liabilities"
    )
    if revenue <= 0:
        raise ValueError("Base annual revenue must be greater than zero.")
    if opening_cash < 0:
        raise ValueError("Opening cash cannot be negative; record any overdraft as debt.")
    if opening_debt < 0:
        raise ValueError("Opening interest-bearing debt cannot be negative.")

    operating_by_year = _operating_schedule(payload, assumptions)
    depreciation_schedule = payload.get("depreciation_schedule")
    if depreciation_schedule is None:
        depreciation_entries = [assumptions] * 3
    else:
        if "depreciation_pct" in assumptions:
            raise ValueError("Use either recurring depreciation or a yearly depreciation schedule, not both.")
        if not isinstance(depreciation_schedule, list) or len(depreciation_schedule) != 3 or any(
            not isinstance(entry, dict) or set(entry) != {"depreciation_pct"} for entry in depreciation_schedule
        ):
            raise ValueError("The depreciation schedule must contain a rate for each of three forecast years.")
        depreciation_entries = depreciation_schedule
    depreciation_by_year = [
        _bounded(_number(entry, "depreciation_pct", "depreciation and amortisation as a percentage of revenue"),
                 "Depreciation and amortisation as a percentage of revenue", 0, 200) / 100
        for entry in depreciation_entries
    ]
    tax_interest_by_year = _tax_interest_schedule(payload, assumptions)
    working_capital_schedule = payload.get("working_capital_schedule")
    if working_capital_schedule is None:
        working_capital_rate = _bounded(
            _number(assumptions, "operating_working_capital_pct", "operating working capital as a percentage of revenue"),
            "Operating working capital as a percentage of revenue", -200, 200,
        ) / 100
        working_capital_by_year = None
    else:
        if set(assumptions) & {"operating_working_capital_pct", "operating_current_assets_pct", "operating_current_liabilities_pct"}:
            raise ValueError("Use either recurring working-capital ratios or a gross working-capital schedule, not both.")
        if not isinstance(working_capital_schedule, list) or len(working_capital_schedule) != 3:
            raise ValueError("The working-capital schedule must contain exactly three forecast years.")
        working_capital_by_year = []
        for year, entry in enumerate(working_capital_schedule, 1):
            keys = {"operating_current_assets_pct", "operating_current_liabilities_pct"}
            if not isinstance(entry, dict) or set(entry) != keys:
                raise ValueError(f"Forecast year {year} must include operating current assets and liabilities as percentages of revenue.")
            working_capital_by_year.append(tuple(
                _bounded(_number(entry, key, f"year {year} {label}"), f"Year {year} {label}", 0, 200) / 100
                for key, label in (("operating_current_assets_pct", "operating current assets / revenue"),
                                   ("operating_current_liabilities_pct", "operating current liabilities / revenue"))
            ))
        working_capital_rate = 0.0
    operating_current_assets_rate_input = _optional_number(
        assumptions,
        "operating_current_assets_pct",
        "operating current assets as a percentage of revenue",
    )
    operating_current_liabilities_rate_input = _optional_number(
        assumptions,
        "operating_current_liabilities_pct",
        "operating current liabilities as a percentage of revenue",
    )
    operating_current_assets_rate = (
        _bounded(
            operating_current_assets_rate_input,
            "Operating current assets as a percentage of revenue",
            0,
            200,
        ) / 100
        if operating_current_assets_rate_input is not None else None
    )
    operating_current_liabilities_rate = (
        _bounded(
            operating_current_liabilities_rate_input,
            "Operating current liabilities as a percentage of revenue",
            0,
            200,
        ) / 100
        if operating_current_liabilities_rate_input is not None else None
    )
    repayment_schedule = payload.get("repayment_schedule")
    principal_repayment = _number(
        {"annual_principal_repayment": assumptions.get("annual_principal_repayment", 0)}
        if repayment_schedule is not None else assumptions,
        "annual_principal_repayment", "annual principal repayment"
    )
    if principal_repayment < 0:
        raise ValueError("Annual principal repayment cannot be negative.")
    annual_owner_distributions = _number(
        {"annual_owner_distributions": assumptions.get("annual_owner_distributions", 0)},
        "annual_owner_distributions",
        "annual owner distributions or dividends",
    )
    if annual_owner_distributions < 0:
        raise ValueError("Annual owner distributions or dividends cannot be negative.")
    if repayment_schedule is None:
        repayments_by_year = [(principal_repayment, annual_owner_distributions)] * 3
    else:
        if principal_repayment or annual_owner_distributions:
            raise ValueError("Use either annual repayments and distributions or a year-by-year repayment schedule, not both.")
        if not isinstance(repayment_schedule, list) or len(repayment_schedule) != 3:
            raise ValueError("The repayment schedule must contain exactly three forecast years.")
        repayments_by_year = []
        for year, entry in enumerate(repayment_schedule, 1):
            if not isinstance(entry, dict) or set(entry) != {"principal_repayment", "owner_distributions"}:
                raise ValueError(f"Forecast year {year} must include principal repayment and owner distributions.")
            principal = _number(entry, "principal_repayment", f"year {year} principal repayment")
            distribution = _number(entry, "owner_distributions", f"year {year} owner distributions")
            if principal < 0 or distribution < 0:
                raise ValueError(f"Forecast year {year} repayments and distributions cannot be negative.")
            repayments_by_year.append((principal, distribution))
    annual_new_borrowing = _number(
        {"annual_new_borrowing": assumptions.get("annual_new_borrowing", 0)},
        "annual_new_borrowing", "annual new borrowing",
    )
    annual_owner_contributions = _number(
        {"annual_owner_capital_contributions": assumptions.get("annual_owner_capital_contributions", 0)},
        "annual_owner_capital_contributions", "annual owner capital contributions",
    )
    if annual_new_borrowing < 0 or annual_owner_contributions < 0:
        raise ValueError("Annual new borrowing and owner capital contributions cannot be negative.")
    funding_schedule = payload.get("funding_schedule")
    if funding_schedule is None:
        funding_by_year = [(annual_new_borrowing, annual_owner_contributions)] * 3
    else:
        if annual_new_borrowing or annual_owner_contributions:
            raise ValueError("Use either annual funding amounts or a year-by-year funding schedule, not both.")
        if not isinstance(funding_schedule, list) or len(funding_schedule) != 3:
            raise ValueError("The funding schedule must contain exactly three forecast years.")
        funding_by_year = []
        for year, entry in enumerate(funding_schedule, 1):
            if not isinstance(entry, dict) or set(entry) != {"new_borrowing", "owner_capital_contributions"}:
                raise ValueError(f"Forecast year {year} must include new borrowing and owner capital contributions.")
            borrowing = _number(entry, "new_borrowing", f"year {year} new borrowing")
            contribution = _number(entry, "owner_capital_contributions", f"year {year} owner capital contributions")
            if borrowing < 0 or contribution < 0:
                raise ValueError(f"Forecast year {year} funding amounts cannot be negative.")
            funding_by_year.append((borrowing, contribution))

    balance_inputs = {
        "total_assets": opening_total_assets,
        "total_liabilities": opening_total_liabilities,
        "equity": opening_equity,
        "fixed_assets": opening_fixed_assets,
    }
    missing_balance_inputs = [key for key, value in balance_inputs.items() if value is None]
    balance_sheet_status = "ready"
    opening_balance_difference: float | None = None
    opening_balance_tolerance: float | None = None
    opening_balance_warning: str | None = None
    opening_working_capital_difference: float | None = None
    opening_working_capital_warning: str | None = None
    if missing_balance_inputs:
        balance_sheet_status = "incomplete_opening_balance_sheet"
    else:
        # Liabilities can be presented as signed credit balances. The identity
        # uses their magnitude; asset and equity signs remain visible.
        opening_total_liabilities = abs(float(opening_total_liabilities))
        if opening_total_assets <= 0 or opening_fixed_assets < 0:
            balance_sheet_status = "invalid_opening_balance_sheet"
        else:
            opening_balance_difference = (
                opening_total_assets - opening_total_liabilities - float(opening_equity)
            )
            if not math.isfinite(opening_balance_difference):
                balance_sheet_status = "opening_balance_sheet_outside_numeric_range"
                opening_balance_difference = None
                opening_balance_tolerance = None
            else:
                opening_balance_tolerance = max(1.0, opening_total_assets * 0.005)
            if balance_sheet_status == "opening_balance_sheet_outside_numeric_range":
                pass
            elif abs(opening_balance_difference) > opening_balance_tolerance:
                balance_sheet_status = "unbalanced_opening_balance_sheet"
            else:
                if round(opening_balance_difference, 2) != 0:
                    opening_balance_warning = (
                        f"The opening balance sheet differs by {opening_balance_difference:+,.2f} in source-currency units, "
                        f"within its 0.5% review tolerance of {opening_balance_tolerance:,.2f}. Forecast balance-check "
                        "differences carry this residual; check the source totals and rounding before relying on the roll-forward."
                    )
                if opening_operating_current_assets is None or opening_operating_current_liabilities is None:
                    balance_sheet_status = "incomplete_opening_operating_working_capital_components"
                    if opening_operating_current_assets is None:
                        missing_balance_inputs.append("operating_current_assets")
                    if opening_operating_current_liabilities is None:
                        missing_balance_inputs.append("operating_current_liabilities")
                elif opening_operating_current_assets < 0 or opening_operating_current_liabilities < 0:
                    balance_sheet_status = "invalid_opening_operating_working_capital_components"
                elif abs(
                    opening_operating_current_assets
                    - opening_operating_current_liabilities
                    - operating_working_capital
                ) > opening_balance_tolerance:
                    balance_sheet_status = "inconsistent_opening_operating_working_capital_components"
                elif (
                    round(opening_total_assets - opening_cash - opening_operating_current_assets - opening_fixed_assets, 2) < 0
                    or round(opening_total_liabilities - opening_operating_current_liabilities - opening_debt, 2) < 0
                ):
                    balance_sheet_status = "inconsistent_opening_balance_sheet_components"
                elif working_capital_by_year is None and (operating_current_assets_rate is None or operating_current_liabilities_rate is None):
                    balance_sheet_status = "incomplete_projected_operating_working_capital_components"
                    if operating_current_assets_rate is None:
                        missing_balance_inputs.append("operating_current_assets_pct")
                    if operating_current_liabilities_rate is None:
                        missing_balance_inputs.append("operating_current_liabilities_pct")

    if balance_sheet_status == "ready":
        # The cash-flow model starts from the entered net balance while the
        # balance sheet rolls forward the gross components. Disclose any
        # accepted difference so the forecast identity remains traceable.
        assert opening_operating_current_assets is not None
        assert opening_operating_current_liabilities is not None
        opening_working_capital_difference = (
            opening_operating_current_assets - opening_operating_current_liabilities
            - operating_working_capital
        )
        if round(opening_working_capital_difference, 2) != 0:
            opening_working_capital_warning = (
                "Opening operating current assets less operating current liabilities differ from "
                f"the entered net working capital by {opening_working_capital_difference:+,.2f} "
                "in source-currency units, within the review tolerance. The forecast balance "
                "check carries the opposite difference because cash flow uses the entered net "
                "balance. Reconcile the opening components before relying on the projection."
            )

    # Distinct gross components cannot leave a negative unmodelled balance.
    # Keep the residual explicit so the selected schedule can be reconciled.
    other_assets = other_liabilities = None
    if balance_sheet_status == "ready":
        other_assets = max(0.0, float(opening_total_assets) - opening_cash
                           - float(opening_operating_current_assets) - float(opening_fixed_assets))
        other_liabilities = max(0.0, float(opening_total_liabilities)
                                - float(opening_operating_current_liabilities) - opening_debt)

    # If the source working-capital lines were not available, the user-entered
    # opening amount remains mandatory and is the only opening balance used.
    # The percentage assumption is applied to each forecast year.
    projections: list[dict[str, float | int | None]] = []
    balance_sheet_projections: list[dict[str, float | int | str]] = []
    alerts: list[dict[str, int | str]] = []
    cash_rounding_applied = False
    unfunded_cash_seen = False
    previous_revenue = revenue
    previous_working_capital = operating_working_capital
    cash = opening_cash
    debt = opening_debt
    balance_assets = opening_total_assets
    balance_liabilities = opening_total_liabilities
    balance_equity = opening_equity
    equity_for_alerts = opening_equity
    net_fixed_assets = opening_fixed_assets
    previous_operating_current_assets = opening_operating_current_assets
    previous_operating_current_liabilities = opening_operating_current_liabilities
    balance_sheet_issue: str | None = None
    for year in range(1, 4):
        tax_rate, interest_rate = tax_interest_by_year[year - 1]
        new_borrowing, owner_contributions = funding_by_year[year - 1]
        principal_repayment, annual_owner_distributions = repayments_by_year[year - 1]
        operating = operating_by_year[year - 1]
        revenue_growth = operating["revenue_growth_pct"]
        ebitda_margin = operating["ebitda_margin_pct"]
        capex_rate = operating["capex_pct"]
        forecast_period_label = _forecast_period_label(pnl_period, year)
        projected_revenue = previous_revenue * (1 + revenue_growth)
        projected_ebitda = projected_revenue * ebitda_margin
        depreciation = projected_revenue * depreciation_by_year[year - 1]
        ebit = projected_ebitda - depreciation
        # Repayments apply to opening debt. New drawings are available for
        # repayment from the following year, avoiding an assumed same-year
        # draw and repayment with no interest under the average-balance rule.
        principal_paid = min(debt, principal_repayment)
        if principal_repayment > debt:
            currency = str(base.get("currency") or "").strip().upper() or "currency units"
            alerts.append({
                "year": year, "key": "principal_repayment_capped",
                "message": f"{forecast_period_label}: requested principal repayment exceeds opening debt. "
                           f"Requested {currency} {principal_repayment:,.2f}, modelled {currency} {principal_paid:,.2f}. "
                           "Only opening debt is repaid; new borrowing can be repaid from the following year.",
            })
        closing_debt = debt + new_borrowing - principal_paid
        average_debt = (debt + closing_debt) / 2
        interest = average_debt * interest_rate
        cash_tax = max(ebit - interest, 0.0) * tax_rate
        profit_before_tax = ebit - interest
        net_profit_after_tax = profit_before_tax - cash_tax
        if equity_for_alerts is not None:
            closing_equity_for_alerts = (
                equity_for_alerts + net_profit_after_tax + owner_contributions - annual_owner_distributions
            )
            if math.isfinite(closing_equity_for_alerts):
                equity_for_alerts = closing_equity_for_alerts
                if equity_for_alerts < -0.005:
                    currency = str(base.get("currency") or "").strip().upper() or "currency units"
                    alerts.append({
                        "year": year, "key": "negative_equity",
                        "message": f"{forecast_period_label}: indicative closing equity is negative "
                                   f"({currency} {abs(equity_for_alerts):,.2f} deficit). "
                                   "Review losses, distributions and capital support. This does not determine legal solvency.",
                    })
            else:
                # The balance-sheet projection has its own numeric-range checks.
                equity_for_alerts = None
        assets_rate, liabilities_rate = (
            working_capital_by_year[year - 1] if working_capital_by_year is not None
            else (operating_current_assets_rate, operating_current_liabilities_rate)
        )
        projected_working_capital = (
            projected_revenue * assets_rate - projected_revenue * liabilities_rate
            if working_capital_by_year is not None else projected_revenue * working_capital_rate
        )
        change_working_capital = projected_working_capital - previous_working_capital
        projected_operating_current_assets = (
            projected_revenue * assets_rate if assets_rate is not None else None
        )
        projected_operating_current_liabilities = (
            projected_revenue * liabilities_rate if liabilities_rate is not None else None
        )
        # For this forecast convention, tax is operating cash flow and cash
        # interest is financing cash flow. This keeps the classification
        # explicit and the cash roll-forward tied to the income statement.
        cash_flow_from_operations = projected_ebitda - cash_tax - change_working_capital
        capital_expenditure = projected_revenue * capex_rate
        cash_flow_from_investing = -capital_expenditure
        cash_flow_from_financing = (
            new_borrowing + owner_contributions
            - interest - principal_paid - annual_owner_distributions
        )
        operating_cash_after_interest = cash_flow_from_operations - interest
        cash_available_for_debt_service = (
            projected_ebitda - cash_tax - change_working_capital - capital_expenditure
        )
        debt_service = interest + principal_paid
        net_cash_movement = (
            cash_flow_from_operations
            + cash_flow_from_investing
            + cash_flow_from_financing
        )
        closing_cash = cash + net_cash_movement
        # A sub-half-cent residual displays as zero at the model's two-decimal
        # precision. Do not classify it as an unfunded overdraft or carry it
        # into subsequent years. Keep larger shortfalls visible.
        if abs(closing_cash) < 0.005:
            cash_rounding_applied = cash_rounding_applied or closing_cash != 0
            closing_cash = 0.0
        unfunded_cash_seen = unfunded_cash_seen or closing_cash < 0
        # A negative cash position represents an unmodelled funding gap.
        # Do not treat it as debt, even if later funding restores cash.
        closing_net_debt = None if unfunded_cash_seen else closing_debt - closing_cash
        coverage = (
            cash_available_for_debt_service / debt_service
            if debt_service > 0 else None
        )
        gross_debt_to_ebitda = (
            closing_debt / projected_ebitda if projected_ebitda > 0 else None
        )
        net_debt_to_ebitda = (
            closing_net_debt / projected_ebitda if closing_net_debt is not None and projected_ebitda > 0 else None
        )
        ebit_to_interest_cover = ebit / interest if interest > 0 else None
        calculated_values = (
            projected_revenue, projected_ebitda, depreciation, cash_tax,
            profit_before_tax, net_profit_after_tax, change_working_capital,
            cash_flow_from_operations, cash_flow_from_investing,
            cash_flow_from_financing, operating_cash_after_interest,
            annual_owner_distributions, new_borrowing, owner_contributions, capital_expenditure,
            cash_available_for_debt_service, interest, principal_paid,
            debt_service, net_cash_movement, cash, closing_cash, closing_debt,
        )
        if not all(math.isfinite(value) for value in calculated_values) or (
            any(value is not None and not math.isfinite(value) for value in (
                coverage,
                gross_debt_to_ebitda,
                net_debt_to_ebitda,
                ebit_to_interest_cover,
                closing_net_debt,
            ))
        ):
            raise ValueError("Scenario calculations exceed the supported numeric range.")
        if balance_sheet_status == "ready" and balance_sheet_issue is None and any(
            value is not None and not math.isfinite(value)
            for value in (
                projected_operating_current_assets,
                projected_operating_current_liabilities,
            )
        ):
            balance_sheet_issue = "projected_balance_sheet_outside_numeric_range"
        if coverage is not None and coverage < 1:
            alerts.append({
                "year": year,
                "key": "debt_service_shortfall",
                "message": (
                    f"{forecast_period_label}: cash available for debt service is below modelled interest and principal. "
                    "These entered assumptions do not cover the debt service modelled."
                ),
            })
        if closing_cash < 0:
            currency = str(base.get("currency") or "").strip().upper()
            shortfall_amount = f"{abs(closing_cash):,.2f}"
            shortfall_units = currency if len(currency) == 3 and currency.isalpha() else "currency units"
            alerts.append({
                "year": year,
                "key": "negative_closing_cash",
                "message": (
                    f"{forecast_period_label}: projected closing cash is below zero by {shortfall_units} {shortfall_amount}. "
                    "The scenario has a funding shortfall; "
                    "it does not add new borrowing or owner funding automatically."
                ),
            })
            if balance_sheet_status == "ready" and balance_sheet_issue is None:
                # A negative cash asset can make the accounting identity tie
                # while implicitly financing the deficit with an unmodelled
                # overdraft. Do not present that as a selected balance sheet.
                balance_sheet_issue = "projected_negative_closing_cash"

        if balance_sheet_status == "ready" and balance_sheet_issue is None:
            closing_fixed_assets = net_fixed_assets + capital_expenditure - depreciation
            # Only absorb sub-cent arithmetic noise. A material negative asset
            # balance must not be clamped to zero under the identity tolerance.
            fixed_asset_tolerance = 0.005
            if not math.isfinite(closing_fixed_assets):
                balance_sheet_issue = "projected_balance_sheet_outside_numeric_range"
            elif closing_fixed_assets < -fixed_asset_tolerance:
                balance_sheet_issue = "projected_fixed_assets_below_zero"
            else:
                closing_fixed_assets = max(0.0, closing_fixed_assets)
                assert projected_operating_current_assets is not None
                assert projected_operating_current_liabilities is not None
                assert previous_operating_current_assets is not None
                assert previous_operating_current_liabilities is not None
                change_operating_current_assets = (
                    projected_operating_current_assets - previous_operating_current_assets
                )
                change_operating_current_liabilities = (
                    projected_operating_current_liabilities - previous_operating_current_liabilities
                )
                balance_tolerance = max(1.0, abs(float(balance_assets)) * 0.005)
                gross_net_difference = (
                    projected_operating_current_assets - projected_operating_current_liabilities
                    - projected_working_capital
                )
                # The balance-sheet review tolerance accommodates source rounding.
                # It must not allow two different forecast assumptions to drive
                # cash flow and the gross working-capital balances.
                arithmetic_tolerance = max(0.005, 4 * math.ulp(max(
                    abs(projected_operating_current_assets), abs(projected_operating_current_liabilities),
                    abs(projected_working_capital),
                )))
                if abs(gross_net_difference) > arithmetic_tolerance or abs(
                    change_operating_current_assets
                    - change_operating_current_liabilities
                    - change_working_capital
                ) > balance_tolerance:
                    balance_sheet_issue = "inconsistent_projected_operating_working_capital_components"
                else:
                    closing_total_assets = (
                        float(balance_assets)
                        + (closing_cash - cash)
                        + change_operating_current_assets
                        + (closing_fixed_assets - net_fixed_assets)
                    )
                    closing_total_liabilities = (
                        float(balance_liabilities)
                        + change_operating_current_liabilities
                        + new_borrowing
                        - principal_paid
                    )
                    closing_equity = (
                        float(balance_equity)
                        + net_profit_after_tax
                        + owner_contributions
                        - annual_owner_distributions
                    )
                    total_liabilities_and_equity = closing_total_liabilities + closing_equity
                    balance_check = closing_total_assets - total_liabilities_and_equity
                    balance_tolerance = max(1.0, abs(closing_total_assets) * 0.005)
                    if not all(math.isfinite(value) for value in (
                        closing_total_assets,
                        closing_total_liabilities,
                        closing_equity,
                        total_liabilities_and_equity,
                        balance_check,
                        balance_tolerance,
                    )):
                        balance_sheet_issue = "projected_balance_sheet_outside_numeric_range"
                    elif abs(balance_check) > balance_tolerance:
                        balance_sheet_issue = "projected_balance_sheet_does_not_balance"
                    else:
                        balance_sheet_projections.append({
                            "year": year,
                            "period_label": forecast_period_label,
                            "closing_cash": round(closing_cash, 2),
                            "closing_operating_current_assets": round(projected_operating_current_assets, 2),
                            "closing_operating_current_liabilities": round(projected_operating_current_liabilities, 2),
                            "closing_operating_working_capital": round(projected_working_capital, 2),
                            "closing_fixed_assets": round(closing_fixed_assets, 2),
                            "other_assets_held_constant": round(float(other_assets), 2),
                            "other_liabilities_held_constant": round(float(other_liabilities), 2),
                            "gross_interest_bearing_debt": round(closing_debt, 2),
                            "total_assets": round(closing_total_assets, 2),
                            "total_liabilities": round(closing_total_liabilities, 2),
                            "opening_equity": round(float(balance_equity), 2),
                            "net_profit_after_tax": round(net_profit_after_tax, 2),
                            "owner_capital_contributions": round(owner_contributions, 2),
                            "owner_distributions": round(annual_owner_distributions, 2),
                            "closing_equity": round(closing_equity, 2),
                            "total_liabilities_and_equity": round(total_liabilities_and_equity, 2),
                            "balance_check": round(balance_check, 2),
                            "balance_tolerance": round(balance_tolerance, 2),
                            "status": "balanced" if round(balance_check, 2) == 0 else "within_review_tolerance",
                        })
                        balance_assets = closing_total_assets
                        balance_liabilities = closing_total_liabilities
                        balance_equity = closing_equity
                        net_fixed_assets = closing_fixed_assets
                        previous_operating_current_assets = projected_operating_current_assets
                        previous_operating_current_liabilities = projected_operating_current_liabilities

        projections.append({
            "year": year,
            "period_label": forecast_period_label,
            "cash_timing_month_labels": fiscal_month_labels(source_end, year),
            "revenue": round(projected_revenue, 2),
            "ebitda": round(projected_ebitda, 2),
            "ebit": round(ebit, 2),
            "depreciation_amortisation": round(depreciation, 2),
            "interest_expense": round(interest, 2),
            "profit_before_tax": round(profit_before_tax, 2),
            "estimated_cash_tax": round(cash_tax, 2),
            "net_profit_after_tax": round(net_profit_after_tax, 2),
            "change_in_operating_working_capital": round(change_working_capital, 2),
            "closing_operating_working_capital": round(projected_working_capital, 2),
            "closing_operating_current_assets": (
                round(projected_operating_current_assets, 2) if projected_operating_current_assets is not None and math.isfinite(projected_operating_current_assets) else None
            ),
            "closing_operating_current_liabilities": (
                round(projected_operating_current_liabilities, 2) if projected_operating_current_liabilities is not None and math.isfinite(projected_operating_current_liabilities) else None
            ),
            "cash_flow_before_capex": round(operating_cash_after_interest, 2),
            "cash_flow_from_operations": round(cash_flow_from_operations, 2),
            "cash_flow_from_investing": round(cash_flow_from_investing, 2),
            "cash_flow_from_financing": round(cash_flow_from_financing, 2),
            "capital_expenditure": round(capital_expenditure, 2),
            "cash_available_for_debt_service": round(cash_available_for_debt_service, 2),
            "interest": round(interest, 2),
            "principal_repayment": round(principal_paid, 2),
            "new_borrowing": round(new_borrowing, 2),
            "owner_capital_contributions": round(owner_contributions, 2),
            "owner_distributions": round(annual_owner_distributions, 2),
            "modelled_debt_service": round(debt_service, 2),
            "net_cash_movement": round(net_cash_movement, 2),
            "opening_cash": round(cash, 2),
            "closing_cash": round(closing_cash, 2),
            "closing_cash_shortfall": round(max(0.0, -closing_cash), 2),
            "opening_interest_bearing_debt": round(debt, 2),
            "closing_interest_bearing_debt": round(closing_debt, 2),
            "net_debt": round(closing_net_debt, 2) if closing_net_debt is not None else None,
            "closing_gross_debt_to_ebitda": (
                round(gross_debt_to_ebitda, 4) if gross_debt_to_ebitda is not None else None
            ),
            "closing_net_debt_to_ebitda": (
                round(net_debt_to_ebitda, 4) if net_debt_to_ebitda is not None else None
            ),
            "ebit_to_modelled_interest_cover": (
                round(ebit_to_interest_cover, 4) if ebit_to_interest_cover is not None else None
            ),
            "cash_available_to_debt_service_coverage": round(coverage, 4) if coverage is not None else None,
        })
        previous_revenue = projected_revenue
        previous_working_capital = projected_working_capital
        cash = closing_cash
        debt = closing_debt

    result = {
        "equity_review_version": 1,
        "currency": str(base.get("currency") or "").strip().upper() or None,
        "pnl_period": str(base.get("pnl_period") or "").strip() or None,
        "balance_sheet_period": str(base.get("balance_sheet_period") or "").strip() or None,
        "projections": projections,
        "balance_sheet_projection": {
            "available": (
                balance_sheet_status == "ready"
                and balance_sheet_issue is None
                and len(balance_sheet_projections) == 3
            ),
            "status": (
                balance_sheet_issue
                or balance_sheet_status
            ),
            "missing_inputs": missing_balance_inputs,
            "opening_balance_difference": (
                round(opening_balance_difference, 2)
                if opening_balance_difference is not None else None
            ),
            "opening_balance_tolerance": (
                round(opening_balance_tolerance, 2)
                if opening_balance_tolerance is not None else None
            ),
            "opening_working_capital_difference": (
                round(opening_working_capital_difference, 2)
                if opening_working_capital_difference is not None else None
            ),
            "projections": (
                balance_sheet_projections
                if balance_sheet_status == "ready" and balance_sheet_issue is None
                and len(balance_sheet_projections) == 3
                else []
            ),
        },
        "alerts": alerts,
        "warnings": period_warnings + ([opening_balance_warning] if opening_balance_warning else [])
        + ([opening_working_capital_warning] if opening_working_capital_warning else []) + [
            *(["Customer funds were identified in the starting statements. Confirm that opening cash and operating working capital exclude segregated funds. The selected balance-sheet model holds other assets and liabilities constant, and customer-funds movements are not forecast."]
              if customer_funds_present else []),
            "This editable scenario is an indicative internal model, not a complete set of prospective financial statements, valuation, covenant test or credit approval.",
            *(["Closing cash residuals below 0.005 currency units are treated as zero at the model's display precision. Cash-flow movements retain their calculated values."]
              if cash_rounding_applied else []),
            "Taxes are estimated on positive EBIT after modelled interest; tax losses, timing, credits and owner-specific tax treatment are not modelled.",
            ("Revenue growth, EBITDA margin and capital expenditure follow the entered three-year operating schedule. "
             if payload.get("operating_schedule") is not None else
             "Revenue growth, EBITDA margin and capital expenditure repeat annually. ")
            + ("Gross operating current-asset and current-liability ratios follow the entered three-year schedule. Net operating working capital is their difference. "
               if working_capital_schedule is not None else
               "Net working capital and gross operating current-asset and current-liability ratios repeat annually. ")
            + ("Tax and interest rates follow the entered three-year schedule. "
               if payload.get("tax_interest_schedule") is not None else "Tax and interest rates repeat annually. ")
            + ("Depreciation and amortisation follow the entered three-year schedule. "
               if depreciation_schedule is not None else "Depreciation repeats annually. ")
            + ("Principal repayments and owner distributions follow the entered three-year schedule. "
               if repayment_schedule is not None else "Principal repayments and owner distributions repeat annually. ")
            + "Other non-cash asset and liability balances are held constant in the selected balance-sheet roll-forward.",
            *(
                [
                    "The selected balance-sheet roll-forward adds forecast capital expenditure to net fixed assets and deducts all modelled depreciation and amortisation. It does not split property, plant and equipment depreciation from right-of-use asset depreciation or intangible amortisation; confirm the opening asset base and D&A mix before relying on this schedule."
                ] if len(balance_sheet_projections) == 3 else []
            ),
            "Interest paid is classified as a financing cash flow and income tax as operating in this scenario. Confirm the classification required by the entity's applicable accounting policy before external use.",
            ("New borrowing and owner capital contributions follow the entered three-year funding schedule. "
             if funding_schedule is not None else
             "Entered new borrowing and owner capital contributions are received each year. ")
            + "Interest uses average opening and closing debt; principal repayments are capped at opening debt. New borrowing can be repaid from the following year. Owner capital contributions increase equity and are financing cash inflows.",
            "The model does not automatically fund shortfalls or forecast acquisitions, asset disposals, impairments, or detailed current/non-current balance-sheet classifications.",
            "Year-end cash shortfall is the amount below zero at each forecast closing date after entered funding. It does not measure intra-year liquidity needs or the cost of additional finance.",
            *(["Net debt and net debt / EBITDA are withheld from the first unfunded cash shortfall onward. Later funding does not resolve an earlier shortfall."] if unfunded_cash_seen else []),
            *(
                [
                    "The selected balance-sheet roll-forward is unavailable because opening total assets, total liabilities, equity and net fixed assets were not all supplied from the matching balance-sheet date. Cash-flow and income projections are still available."
                ] if balance_sheet_status == "incomplete_opening_balance_sheet" else []
            ),
            *(
                [
                    "The selected balance-sheet roll-forward is withheld because the opening balance-sheet check exceeds the supported numeric range. Income and cash-flow projections remain available; check the opening totals and equity sign."
                ] if balance_sheet_status == "opening_balance_sheet_outside_numeric_range" else []
            ),
            *(
                [
                    "The selected balance-sheet roll-forward is withheld because the supplied opening balance sheet does not balance within the 0.5% review tolerance. Check the source totals and equity sign."
                ] if balance_sheet_status == "unbalanced_opening_balance_sheet" else []
            ),
            *(
                [
                    "The selected balance-sheet roll-forward is unavailable because opening total assets must be greater than zero and net fixed assets cannot be negative. Check the opening totals."
                ] if balance_sheet_status == "invalid_opening_balance_sheet" else []
            ),
            *(
                [
                    "The selected balance-sheet roll-forward is withheld because opening cash, operating current assets and net fixed assets together exceed total assets, or interest-bearing debt and operating current liabilities together exceed total liabilities. These categories must be distinct. Check source periods, signs and overlapping balances."
                ] if balance_sheet_status == "inconsistent_opening_balance_sheet_components" else []
            ),
            *(
                [
                    "The selected balance-sheet roll-forward is unavailable until opening operating current assets excluding cash and operating current liabilities are supplied. A net working-capital balance alone cannot determine gross projected assets and liabilities."
                ] if balance_sheet_status == "incomplete_opening_operating_working_capital_components" else []
            ),
            *(
                [
                    "The selected balance-sheet roll-forward is unavailable because opening operating current assets less operating current liabilities does not agree with the entered net operating working capital within the 0.5% review tolerance. Check the classifications and signs."
                ] if balance_sheet_status == "inconsistent_opening_operating_working_capital_components" else []
            ),
            *(
                [
                    "The selected balance-sheet roll-forward is unavailable because opening operating current assets and liabilities cannot be negative. Check the source balances and signs."
                ] if balance_sheet_status == "invalid_opening_operating_working_capital_components" else []
            ),
            *(
                [
                    "The selected balance-sheet roll-forward is unavailable until operating current assets and operating current liabilities are each forecast as a percentage of revenue. Income and cash-flow projections still use the net working-capital assumption."
                ] if balance_sheet_status == "incomplete_projected_operating_working_capital_components" else []
            ),
            *(
                [
                    "The selected balance-sheet roll-forward is withheld because separately projected operating current assets and liabilities do not reconcile to the net working-capital change used in cash flow. Align the gross and net assumptions and rerun."
                ] if balance_sheet_issue == "inconsistent_projected_operating_working_capital_components" else []
            ),
            *(
                [
                    "The selected balance-sheet roll-forward is withheld because the modelled fixed-asset balance becomes negative. Review depreciation, capex, and opening balances."
                ] if balance_sheet_issue == "projected_fixed_assets_below_zero" else []
            ),
            *(
                [
                    "The selected balance-sheet roll-forward is withheld because projected closing cash falls below zero after entered funding. The scenario does not model an overdraft or automatically add new borrowing. The cash-flow shortfall remains visible; review the funding assumptions before using a balance-sheet projection."
                ] if balance_sheet_issue == "projected_negative_closing_cash" else []
            ),
            *(
                [
                    "The selected balance-sheet roll-forward is withheld because projected balance-sheet values exceed the supported numeric range. Income and cash-flow projections remain available; check the statement scale and forecast assumptions."
                ] if balance_sheet_issue == "projected_balance_sheet_outside_numeric_range" else []
            ),
            *(
                [
                    "The selected balance-sheet roll-forward is withheld because the projected balance sheet fails its identity check. Review the gross working-capital assumptions and opening balances."
                ] if balance_sheet_issue == "projected_balance_sheet_does_not_balance" else []
            ),
        ],
    }

    timing_schedule = payload.get("monthly_cash_timing_schedule")
    financing_timing = payload.get("monthly_financing_timing_schedule")
    if financing_timing is not None:
        if timing_schedule is None:
            raise ValueError("Monthly financing timing requires a monthly cash timing schedule.")
        financing_timing = normalise_monthly_financing_timing(financing_timing)
    if timing_schedule is not None:
        timing_schedule = normalise_monthly_cash_timing(timing_schedule)
        result["monthly_cash_timing"] = calculate_monthly_cash_timing(result["projections"], timing_schedule, financing_timing)

    reserve = payload.get("minimum_cash_reserve")
    if reserve is not None:
        reserve = _number(payload, "minimum_cash_reserve", "minimum cash reserve")
        if reserve < 0:
            raise ValueError("Minimum cash reserve cannot be negative.")
        # Cash timing is measured in cents. Use the same half-up target as
        # spreadsheet ROUND, including when a fractional cent was entered.
        entered_reserve = Decimal(str(reserve))
        with localcontext() as context:
            context.prec = 330
            reserve = float(entered_reserve.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        if entered_reserve != Decimal(str(reserve)):
            result["warnings"].append("The minimum cash reserve was rounded to the nearest cent for headroom and breach calculations.")
        years = []
        timings = result.get("monthly_cash_timing")
        for index, projection in enumerate(result["projections"]):
            closing = projection["closing_cash"]
            monthly = timings[index] if timings else None
            lowest = monthly["lowest_cash"] if monthly and monthly["status"] == "available" else None
            annual_headroom = closing - reserve
            monthly_headroom = lowest - reserve if lowest is not None else None
            if not math.isfinite(annual_headroom) or (monthly_headroom is not None and not math.isfinite(monthly_headroom)):
                raise ValueError("Minimum cash reserve results exceed the supported numeric range.")
            years.append({
                "year": projection["year"], "year_end_headroom": round(annual_headroom, 2),
                "year_end_reserve_gap": round(max(0, -annual_headroom), 2),
                "lowest_month_end_headroom": round(monthly_headroom, 2) if monthly_headroom is not None else None,
                "lowest_month_end_reserve_gap": round(max(0, -monthly_headroom), 2) if monthly_headroom is not None else None,
                "lowest_month": monthly["lowest_month"] if lowest is not None else None,
                "first_month_below_reserve": next((
                    month["month"] for month in monthly["months"]
                    if Decimal(str(month["closing"])) < Decimal(str(reserve))
                ), None) if lowest is not None else None,
            })
        result["cash_reserve"] = {"minimum_cash_reserve": reserve, "years": years}

    sensitivity = payload.get("downside_sensitivity")
    if sensitivity is None:
        return result
    if not isinstance(sensitivity, dict):
        raise ValueError("Downside sensitivity changes must be an object.")

    revenue_reduction = _bounded(
        _number(sensitivity, "revenue_growth_reduction_pp", "revenue growth reduction"),
        "Revenue growth reduction", 0, 300,
    )
    margin_reduction = _bounded(
        _number(sensitivity, "ebitda_margin_reduction_pp", "EBITDA margin reduction"),
        "EBITDA margin reduction", 0, 400,
    )
    interest_increase = _bounded(
        _number(sensitivity, "interest_rate_increase_pp", "interest rate increase"),
        "Interest rate increase", 0, 100,
    )

    rate_schedule = payload.get("tax_interest_schedule")
    base_interest_rates = [
        _number(entry, "interest_rate_pct", "annual interest rate")
        for entry in (rate_schedule if rate_schedule is not None else [assumptions] * 3)
    ]
    downside_operating = [{
        "revenue_growth_pct": _number(item, "revenue_growth_pct", "annual revenue growth") - revenue_reduction,
        "ebitda_margin_pct": _number(item, "ebitda_margin_pct", "EBITDA margin") - margin_reduction,
        "capex_pct": _number(item, "capex_pct", "capital expenditure as a percentage of revenue"),
    } for item in (payload.get("operating_schedule") or [assumptions] * 3)]
    downside_interest_rates = [rate + interest_increase for rate in base_interest_rates]
    if any(item["revenue_growth_pct"] < -100 for item in downside_operating):
        raise ValueError(
            "The downside change would take annual revenue growth below -100%. Reduce the entered change."
        )
    if any(item["ebitda_margin_pct"] < -200 for item in downside_operating):
        raise ValueError(
            "The downside EBITDA-margin change would take the margin below -200%. Reduce the entered change."
        )
    if any(rate > 100 for rate in downside_interest_rates):
        raise ValueError(
            "The downside interest-rate change would take the rate above 100%. Reduce the entered change."
        )

    downside_assumptions = dict(assumptions)
    if rate_schedule is None:
        downside_assumptions["interest_rate_pct"] = downside_interest_rates[0]
    if payload.get("operating_schedule") is None:
        downside_assumptions.update(downside_operating[0])
    result["downside_sensitivity"] = {
        "changes": {
            "revenue_growth_percentage_points": -revenue_reduction,
            "ebitda_margin_percentage_points": -margin_reduction,
            "interest_rate_percentage_points": interest_increase,
        },
        "result": build_financial_cash_flow_scenario({
            "base": base,
            "assumptions": downside_assumptions,
            **({"minimum_cash_reserve": reserve} if reserve is not None else {}),
            **({"monthly_cash_timing_schedule": timing_schedule} if timing_schedule is not None else {}),
            **({"monthly_financing_timing_schedule": financing_timing} if financing_timing is not None else {}),
            **({"tax_interest_schedule": [
                {**entry, "interest_rate_pct": rate}
                for entry, rate in zip(rate_schedule, downside_interest_rates)
            ]} if rate_schedule is not None else {}),
            **({"operating_schedule": downside_operating} if payload.get("operating_schedule") is not None else {}),
            **({"depreciation_schedule": depreciation_schedule} if depreciation_schedule is not None else {}),
            **({"funding_schedule": funding_schedule} if funding_schedule is not None else {}),
            **({"repayment_schedule": repayment_schedule} if repayment_schedule is not None else {}),
            **({"working_capital_schedule": working_capital_schedule} if working_capital_schedule is not None else {}),
        }),
    }
    return result
