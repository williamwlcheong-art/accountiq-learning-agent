"""Build a deterministic, opt-in report appendix from owner-entered scenario inputs."""
from __future__ import annotations

import math
import re
from typing import Any

from financial_scenario import build_financial_cash_flow_scenario
from monthly_cash_timing import summarize_monthly_cash_timing


_BASE_KEYS = {
    "revenue", "ebitda", "cash", "debt", "operating_working_capital",
    "total_assets", "total_liabilities", "equity", "fixed_assets",
    "operating_current_assets", "operating_current_liabilities", "currency",
    "pnl_period", "balance_sheet_period",
    "customer_funds_present",
}
_ASSUMPTION_KEYS = {
    "revenue_growth_pct", "ebitda_margin_pct", "depreciation_pct",
    "cash_tax_rate_pct", "capex_pct", "operating_working_capital_pct",
    "interest_rate_pct", "annual_principal_repayment", "annual_owner_distributions",
    "annual_new_borrowing", "annual_owner_capital_contributions",
    "operating_current_assets_pct", "operating_current_liabilities_pct",
}
_DOWNSIDE_KEYS = {
    "revenue_growth_reduction_pp", "ebitda_margin_reduction_pp",
    "interest_rate_increase_pp",
}
_OPERATING_SCHEDULE_KEYS = {"revenue_growth_pct", "ebitda_margin_pct", "capex_pct"}
_REPORT_DUPLICATE_SCENARIO_LIMITATION = (
    "This editable scenario is an indicative internal model, not a complete set of prospective financial statements, valuation, covenant test or credit approval."
)

CREDIT_SCENARIO_COVERAGE_NOTE = (
    "Illustrative cash-flow coverage uses the attached user-entered scenario. Cash available "
    "deducts cash tax, changes in operating working capital and capital expenditure from EBITDA. "
    "Modelled debt service includes interest and principal actually modelled. Confirm which existing "
    "debts and whether the requested facility are included before comparing this coverage with "
    "the facility screen. Confirm the scenario currency and source periods against the uploaded accounts. "
    "Owner contributions and new borrowing are excluded from cash available. "
    "Debt scope is user-reported and has not been independently verified. "
    "The scenario has not been verified as a lender covenant calculation. "
    "Where supplied, monthly figures use illustrative allocations of annual cash flows. "
    "Month-end balances can conceal within-month needs and do not include additional funding costs. "
    "See the scenario appendix for assumptions, funding, source periods and limitations."
)

_CREDIT_SCOPE_CHOICES = {
    "requested_facility": {"included", "excluded", "unsure"},
    "existing_debt": {"all", "partial", "none", "unsure"},
}


def normalise_credit_scenario_scope(value: object) -> dict[str, str]:
    """Validate the user's description of debt scope without treating it as verified."""
    if not isinstance(value, dict) or set(value) - {*_CREDIT_SCOPE_CHOICES, "reference"}:
        raise ValueError("Credit scenario scope contains unsupported fields.")
    scope = {}
    for key, choices in _CREDIT_SCOPE_CHOICES.items():
        choice = value.get(key, "unsure")
        if not isinstance(choice, str) or choice not in choices:
            raise ValueError("Select a supported credit scenario debt scope.")
        scope[key] = choice
    reference = value.get("reference", "")
    if not isinstance(reference, str) or len(reference.strip()) > 240:
        raise ValueError("The credit scenario scope reference must be 240 characters or fewer.")
    scope["reference"] = reference.strip()
    return scope


def build_credit_scenario_scope_table(value: object = None) -> dict[str, Any]:
    scope = normalise_credit_scenario_scope(value if value is not None else {})
    facility_labels = {"included": "Included", "excluded": "Excluded", "unsure": "Not confirmed"}
    debt_labels = {"all": "All included", "partial": "Some included", "none": "None included", "unsure": "Not confirmed"}
    return _table(["Debt scope", "User-reported status"], [
        ["Requested facility", facility_labels[scope["requested_facility"]]],
        ["Existing debt", debt_labels[scope["existing_debt"]]],
        ["Supporting reference", scope["reference"] or "Not supplied"],
    ])


def normalise_financial_scenario_payload(value: object) -> dict[str, Any]:
    """Allowlist model inputs and reject client-supplied results or oversized labels."""
    if not isinstance(value, dict) or set(value) - {"base", "assumptions", "downside_sensitivity", "funding_schedule", "operating_schedule", "repayment_schedule", "working_capital_schedule", "tax_interest_schedule", "depreciation_schedule", "credit_scope", "monthly_cash_timing_schedule", "monthly_financing_timing_schedule", "minimum_cash_reserve", "include_reverse_stress"}:
        raise ValueError("Scenario calculation_payload must contain only base, assumptions and supported schedules or downside_sensitivity.")
    base = value.get("base")
    assumptions = value.get("assumptions")
    if not isinstance(base, dict) or not isinstance(assumptions, dict):
        raise ValueError("Enter starting figures and scenario assumptions.")
    if set(base) - _BASE_KEYS or set(assumptions) - _ASSUMPTION_KEYS:
        raise ValueError("Scenario inputs contain an unsupported field. Recalculate the scenario and try again.")

    clean_base = dict(base)
    for key in ("pnl_period", "balance_sheet_period"):
        raw = clean_base.get(key)
        if raw is not None:
            if not isinstance(raw, str) or len(raw.strip()) > 120:
                raise ValueError(f"{key.replace('_', ' ').title()} must be 120 characters or fewer.")
            clean_base[key] = raw.strip()
    raw_currency = clean_base.get("currency")
    if raw_currency is not None:
        if not isinstance(raw_currency, str) or len(raw_currency.strip()) > 12:
            raise ValueError("Scenario currency must be a short currency code.")
        clean_base["currency"] = raw_currency.strip().upper()

    clean_assumptions = dict(assumptions)
    # Show omitted funding and distribution assumptions explicitly as zero.
    for key in ("annual_owner_distributions", "annual_new_borrowing", "annual_owner_capital_contributions"):
        clean_assumptions.setdefault(key, 0)
    clean: dict[str, Any] = {"base": clean_base, "assumptions": clean_assumptions}
    if "include_reverse_stress" in value:
        if type(value["include_reverse_stress"]) is not bool:
            raise ValueError("Reverse stress inclusion must be true or false.")
        if value["include_reverse_stress"]:
            if value.get("minimum_cash_reserve") is None:
                raise ValueError("Enter a minimum cash reserve to include reverse stress.")
            clean["include_reverse_stress"] = True
    if "minimum_cash_reserve" in value:
        clean["minimum_cash_reserve"] = value["minimum_cash_reserve"]
    if "monthly_cash_timing_schedule" in value:
        from monthly_cash_timing import normalise_monthly_cash_timing
        clean["monthly_cash_timing_schedule"] = normalise_monthly_cash_timing(value["monthly_cash_timing_schedule"])
    if "monthly_financing_timing_schedule" in value:
        from monthly_cash_timing import normalise_monthly_financing_timing
        if "monthly_cash_timing_schedule" not in clean:
            raise ValueError("Monthly financing timing requires a monthly cash timing schedule.")
        clean["monthly_financing_timing_schedule"] = normalise_monthly_financing_timing(value["monthly_financing_timing_schedule"])
    if "credit_scope" in value:
        clean["credit_scope"] = normalise_credit_scenario_scope(value["credit_scope"])
    if "funding_schedule" in value:
        clean["funding_schedule"] = value["funding_schedule"]
    if "operating_schedule" in value:
        if value["operating_schedule"] is None:
            raise ValueError("The operating schedule must contain exactly three forecast years.")
        clean["operating_schedule"] = value["operating_schedule"]
    if "repayment_schedule" in value:
        if value["repayment_schedule"] is None:
            raise ValueError("The repayment schedule must contain exactly three forecast years.")
        clean["repayment_schedule"] = value["repayment_schedule"]
    if "working_capital_schedule" in value:
        if value["working_capital_schedule"] is None:
            raise ValueError("The working-capital schedule must contain exactly three forecast years.")
        clean["working_capital_schedule"] = value["working_capital_schedule"]
    if "tax_interest_schedule" in value:
        if value["tax_interest_schedule"] is None:
            raise ValueError("The tax and interest schedule must contain exactly three forecast years.")
        clean["tax_interest_schedule"] = value["tax_interest_schedule"]
    if "depreciation_schedule" in value:
        if value["depreciation_schedule"] is None:
            raise ValueError("The depreciation schedule must contain exactly three forecast years.")
        clean["depreciation_schedule"] = value["depreciation_schedule"]
    if "downside_sensitivity" in value:
        downside = value["downside_sensitivity"]
        if not isinstance(downside, dict) or set(downside) - _DOWNSIDE_KEYS:
            raise ValueError("Downside sensitivity contains an unsupported field.")
        clean["downside_sensitivity"] = dict(downside)
    # Recalculate during submission validation. This rejects invalid periods,
    # non-finite values and unsupported numeric ranges before any report is queued.
    build_financial_cash_flow_scenario(clean)
    return clean


def _amount(value: object, currency: str | None) -> str:
    if value is None:
        return "Not available"
    number = float(value)
    if not math.isfinite(number):
        return "Not available"
    rendered = f"{abs(number):,.0f}"
    if number < 0:
        rendered = f"({rendered})"
    return f"{currency} {rendered}" if currency else f"{rendered} (currency not identified)"


def _reserve_amount(value: float | None, currency: str | None) -> str:
    if value is None:
        return "Not available"
    rendered = f"{abs(value):,.2f}"
    if value < 0:
        rendered = f"({rendered})"
    return f"{currency} {rendered}" if currency else f"{rendered} (currency not identified)"


def _ratio(value: object) -> str:
    if value is None:
        return "N/M"
    number = float(value)
    return f"{number:.2f}x" if math.isfinite(number) else "N/M"


def _balance_check_amount(value: object, currency: str | None) -> str:
    if value is None:
        return "Not available"
    number = float(value)
    if not math.isfinite(number):
        return "Not available"
    precision = 2 if round(number, 2) != round(number) else 0
    rendered = f"{abs(number):,.{precision}f}"
    if number < 0:
        rendered = f"({rendered})"
    return f"{currency} {rendered}" if currency else f"{rendered} (currency not identified)"


def _table(headers: list[str], rows: list[list[str]]) -> dict[str, Any]:
    return {"headers": headers, "rows": rows}


def _projection_table(
    result: dict[str, Any],
    keys: list[tuple[str, str, str]],
    currency: str | None,
) -> dict[str, Any]:
    projections = result["projections"]
    headers = ["Measure", *[str(item.get("period_label") or f"Forecast year {item['year']}") for item in projections]]
    rows = []
    for key, label, kind in keys:
        formatter = (_ratio if kind == "ratio" else
                     (lambda value: _balance_check_amount(value, currency))
                     if key in {"closing_cash", "closing_cash_shortfall"} else
                     lambda value: _amount(value, currency))
        rows.append([label, *[formatter(item.get(key)) for item in projections]])
    return _table(headers, rows)


def _operating_cash_bridge_table(result: dict[str, Any], currency: str | None) -> dict[str, Any]:
    projections = result["projections"]
    rows = []
    measures = [
        ("Indicative profit after tax", lambda p: p["net_profit_after_tax"]),
        ("Add depreciation and amortisation", lambda p: p["depreciation_amortisation"]),
        ("Add interest classified in financing", lambda p: p["interest_expense"]),
        ("Cash effect of operating working-capital change", lambda p: -p["change_in_operating_working_capital"]),
        ("Difference at displayed precision", lambda p: round(p["cash_flow_from_operations"] - math.fsum((
            p["net_profit_after_tax"], p["depreciation_amortisation"], p["interest_expense"],
            -p["change_in_operating_working_capital"],
        )), 2)),
        ("Net cash from operating activities", lambda p: p["cash_flow_from_operations"]),
    ]
    for label, amount in measures:
        rows.append([label, *[_balance_check_amount(amount(p), currency) for p in projections]])
    return _table(["Measure", *[str(p.get("period_label") or f"Forecast year {p['year']}") for p in projections]], rows)


def _downside_cash_difference_table(base: dict, downside: dict, currency: str | None) -> dict | None:
    """Reconcile displayed downside-minus-base cash movements by matching year."""
    left, right = base["projections"], downside["projections"]
    if not left or len(left) != len(right):
        return None
    measures = ("opening_cash", "cash_flow_from_operations", "cash_flow_from_investing",
                "cash_flow_from_financing", "closing_cash")
    columns = []
    seen = set()
    for first in left:
        matches = [item for item in right if item["year"] == first["year"]]
        if first["year"] in seen or len(matches) != 1 or first.get("period_label") != matches[0].get("period_label"):
            return None
        seen.add(first["year"])
        amounts = []
        for projection in (first, matches[0]):
            values = [projection.get(key) for key in measures]
            if any(type(value) not in (int, float) or not math.isfinite(value)
                   or abs(value) > 5_000_000_000_000 for value in values):
                return None
            cents = [round(value * 100) for value in values]
            if abs(cents[4] - sum(cents[:4])) > 3:
                return None
            amounts.append(cents)
        delta = [b - a for a, b in zip(*amounts)]
        columns.append([*delta[:4], delta[4] - sum(delta[:4]), delta[4]])
    labels = ("Opening cash difference", "Operating cash-flow difference", "Investing cash-flow difference",
              "Financing cash-flow difference", "Displayed rounding difference", "Closing cash difference")
    return _table(["Downside less base", *[str(p.get("period_label") or f"Forecast year {p['year']}") for p in left]],
                  [[label, *[_reserve_amount(column[index] / 100, currency) for column in columns]]
                   for index, label in enumerate(labels)])


def build_credit_scenario_coverage_table(result: dict[str, Any]) -> dict[str, Any]:
    """Summarise server-calculated cash coverage without attributing it to a facility."""
    currency = result.get("currency")
    projections = result["projections"]
    headers = ["Modelled measure", *[
        str(item.get("period_label") or f"Forecast year {item['year']}") for item in projections
    ]]
    cases = [("Base", result)]
    downside = result.get("downside_sensitivity")
    if isinstance(downside, dict) and isinstance(downside.get("result"), dict):
        cases.append(("Downside", downside["result"]))
    rows = []
    for label, case in cases:
        items = case["projections"]
        for key, title in (
            ("cash_available_for_debt_service", "Cash available for debt service"),
            ("interest", "Modelled interest"),
            ("principal_repayment", "Modelled principal"),
            ("modelled_debt_service", "Modelled debt service"),
            ("cash_available_to_debt_service_coverage", "Cash available / modelled debt service"),
            ("closing_cash", "Closing cash"),
            ("closing_cash_shortfall", "Year-end cash shortfall"),
        ):
            if key == "cash_available_to_debt_service_coverage":
                values = [_ratio(item.get(key)) for item in items]
            else:
                values = [_amount(item.get(key), currency) for item in items]
            rows.append([f"{label} · {title}", *values])
        timings = {item["year"]: item for item in case.get("monthly_cash_timing", [])}
        available = [timings.get(item["year"], {}).get("status") == "available" for item in items]

        def month_label(item, month):
            labels = item.get("cash_timing_month_labels")
            return (f"Month {month} · {labels[month - 1]}" if labels else f"Month {month}") if month else "None"

        rows.append([f"{label} · Lowest month-end cash", *[
            _amount(timings[item["year"]]["lowest_cash"], currency) if ready else "Not available"
            for item, ready in zip(items, available)
        ]])
        rows.append([f"{label} · Lowest cash month", *[
            month_label(item, timings[item["year"]]["lowest_month"]) if ready else "Not available"
            for item, ready in zip(items, available)
        ]])
        rows.append([f"{label} · Month-end cash shortfall", *[
            _amount(timings[item["year"]]["cash_needed_to_avoid_shortfall"], currency) if ready else "Not available"
            for item, ready in zip(items, available)
        ]])
        rows.append([f"{label} · First month-end cash shortfall", *[
            month_label(item, timings[item["year"]]["first_shortfall_month"]) if ready else "Not available"
            for item, ready in zip(items, available)
        ]])
        reserve_years = (case.get("cash_reserve") or {}).get("years")
        if reserve_years:
            rows.append([f"{label} · Lowest month-end reserve headroom", *[
                _amount(year["lowest_month_end_headroom"], currency) if ready else "Not available"
                for year, ready in zip(reserve_years, available)
            ]])
            rows.append([f"{label} · First month-end below reserve", *[
                month_label(item, year["first_month_below_reserve"]) if ready else "Not available"
                for item, year, ready in zip(items, reserve_years, available)
            ]])
        alerts = case.get("alerts") or []
        for key, title in (
            ("debt_service_shortfall", "Debt-service shortfall"),
            ("negative_closing_cash", "Closing cash shortfall"),
            ("principal_repayment_capped", "Requested principal capped"),
        ):
            flagged = {item.get("year") for item in alerts if item.get("key") == key}
            rows.append([f"{label} · {title}", *["Flagged" if item["year"] in flagged else "No flag" for item in items]])
    return _table(headers, rows)


def build_financial_scenario_report_appendix(payload: object) -> dict[str, Any]:
    """Recalculate a scenario and return report-renderer-safe strings and tables."""
    clean = normalise_financial_scenario_payload(payload)
    result = build_financial_cash_flow_scenario(clean)
    base = clean["base"]
    assumptions = clean["assumptions"]
    currency = result.get("currency")
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        currency = None

    amount_inputs = [
        ("Base annual revenue", base.get("revenue")),
        ("Base annual EBITDA", base.get("ebitda")),
        ("Opening cash and bank", base.get("cash")),
        ("Opening interest-bearing debt", base.get("debt")),
        ("Opening operating working capital", base.get("operating_working_capital")),
        ("Opening total assets", base.get("total_assets")),
        ("Opening total liabilities", base.get("total_liabilities")),
        ("Opening equity / net assets", base.get("equity")),
        ("Opening net fixed assets", base.get("fixed_assets")),
        ("Opening operating current assets excluding cash", base.get("operating_current_assets")),
        ("Opening operating current liabilities", base.get("operating_current_liabilities")),
    ]
    assumption_rows = [
        ("Annual revenue growth", "revenue_growth_pct", "pct"),
        ("EBITDA margin", "ebitda_margin_pct", "pct"),
        ("Depreciation and amortisation / revenue", "depreciation_pct", "pct"),
        ("Cash tax rate", "cash_tax_rate_pct", "pct"),
        ("Capital expenditure / revenue", "capex_pct", "pct"),
        ("Operating working capital / revenue", "operating_working_capital_pct", "pct"),
        ("Annual interest rate", "interest_rate_pct", "pct"),
        ("Annual principal repayment", "annual_principal_repayment", "amount"),
        ("Annual new borrowing", "annual_new_borrowing", "amount"),
        ("Annual owner capital contributions", "annual_owner_capital_contributions", "amount"),
        ("Annual owner distributions or dividends", "annual_owner_distributions", "amount"),
        ("Operating current assets / revenue", "operating_current_assets_pct", "pct"),
        ("Operating current liabilities / revenue", "operating_current_liabilities_pct", "pct"),
    ]
    basis_rows = [
        ["Reporting currency", currency or "Not identified"],
        ["Base P&L period", str(base.get("pnl_period") or "Not stated; confirm annual basis")],
        ["Opening balance-sheet date", str(base.get("balance_sheet_period") or "Not stated")],
    ]
    basis_rows.extend([
        [label, _amount(value, currency) if value is not None else "Not supplied"]
        for label, value in amount_inputs
    ])
    basis_rows.extend([
        [
            label,
            "Not supplied" if assumptions.get(key) is None
            else f"{float(assumptions[key]):,.2f}%" if kind == "pct"
            else _amount(assumptions[key], currency),
        ]
        for label, key, kind in assumption_rows
        if not (clean.get("funding_schedule") is not None
                and key in {"annual_new_borrowing", "annual_owner_capital_contributions"})
        and not (clean.get("operating_schedule") is not None and key in _OPERATING_SCHEDULE_KEYS)
        and not (clean.get("repayment_schedule") is not None
                 and key in {"annual_principal_repayment", "annual_owner_distributions"})
        and not (clean.get("working_capital_schedule") is not None
                 and key in {"operating_working_capital_pct", "operating_current_assets_pct", "operating_current_liabilities_pct"})
        and not (clean.get("tax_interest_schedule") is not None and key in {"cash_tax_rate_pct", "interest_rate_pct"})
        and not (clean.get("depreciation_schedule") is not None and key == "depreciation_pct")
    ])
    if clean.get("depreciation_schedule") is not None:
        for year, entry in enumerate(clean["depreciation_schedule"], 1):
            basis_rows.append([f"Forecast year {year} depreciation and amortisation / revenue",
                               f"{float(entry['depreciation_pct']):,.2f}%"])
    if clean.get("tax_interest_schedule") is not None:
        for year, rates in enumerate(clean["tax_interest_schedule"], 1):
            basis_rows.extend([
                [f"Forecast year {year} cash tax rate", f"{float(rates['cash_tax_rate_pct']):,.2f}%"],
                [f"Forecast year {year} interest rate", f"{float(rates['interest_rate_pct']):,.2f}%"],
            ])
    if clean.get("operating_schedule") is not None:
        for year, operating in enumerate(clean["operating_schedule"], 1):
            basis_rows.extend([
                [f"Forecast year {year} revenue growth", f"{float(operating['revenue_growth_pct']):,.2f}%"],
                [f"Forecast year {year} EBITDA margin", f"{float(operating['ebitda_margin_pct']):,.2f}%"],
                [f"Forecast year {year} capital expenditure / revenue", f"{float(operating['capex_pct']):,.2f}%"],
            ])
    if clean.get("funding_schedule") is not None:
        for year, funding in enumerate(clean["funding_schedule"], 1):
            basis_rows.extend([
                [f"Forecast year {year} new borrowing", _amount(funding["new_borrowing"], currency)],
                [f"Forecast year {year} owner capital contributions", _amount(funding["owner_capital_contributions"], currency)],
            ])
    if clean.get("repayment_schedule") is not None:
        for year, repayment in enumerate(clean["repayment_schedule"], 1):
            basis_rows.extend([
                [f"Forecast year {year} requested principal repayment", _amount(repayment["principal_repayment"], currency)],
                [f"Forecast year {year} owner distributions or dividends", _amount(repayment["owner_distributions"], currency)],
            ])
    if clean.get("working_capital_schedule") is not None:
        for year, working_capital in enumerate(clean["working_capital_schedule"], 1):
            basis_rows.extend([
                [f"Forecast year {year} operating current assets / revenue", f"{float(working_capital['operating_current_assets_pct']):,.2f}%"],
                [f"Forecast year {year} operating current liabilities / revenue", f"{float(working_capital['operating_current_liabilities_pct']):,.2f}%"],
            ])
    if "downside_sensitivity" in clean:
        changes = clean["downside_sensitivity"]
        basis_rows.extend([
            ["Downside revenue-growth reduction", f"{float(changes['revenue_growth_reduction_pp']):,.2f} percentage points"],
            ["Downside EBITDA-margin reduction", f"{float(changes['ebitda_margin_reduction_pp']):,.2f} percentage points"],
            ["Downside interest-rate increase", f"{float(changes['interest_rate_increase_pp']):,.2f} percentage points"],
        ])

    income_table = _projection_table(result, [
        ("revenue", "Revenue", "amount"),
        ("ebitda", "EBITDA", "amount"),
        ("depreciation_amortisation", "Depreciation and amortisation", "amount"),
        ("ebit", "EBIT", "amount"),
        ("interest_expense", "Interest expense", "amount"),
        ("profit_before_tax", "Profit before tax", "amount"),
        ("estimated_cash_tax", "Estimated cash tax", "amount"),
        ("net_profit_after_tax", "Indicative net profit after tax", "amount"),
    ], currency)
    cash_flow_table = _projection_table(result, [
        ("cash_flow_from_operations", "Net cash from operating activities", "amount"),
        ("cash_flow_from_investing", "Net cash from investing activities", "amount"),
        ("cash_flow_from_financing", "Net cash from financing activities", "amount"),
        ("new_borrowing", "New borrowing received", "amount"),
        ("owner_capital_contributions", "Owner capital contributions received", "amount"),
        ("principal_repayment", "Principal repayments paid", "amount"),
        ("owner_distributions", "Owner distributions or dividends paid", "amount"),
        ("change_in_operating_working_capital", "Change in operating working capital", "amount"),
        *([("closing_operating_current_assets", "Closing operating current assets", "amount"),
           ("closing_operating_current_liabilities", "Closing operating current liabilities", "amount")]
          if clean.get("working_capital_schedule") is not None else []),
        ("capital_expenditure", "Capital expenditure", "amount"),
        ("cash_available_for_debt_service", "Cash available for debt service", "amount"),
        ("net_cash_movement", "Net increase / (decrease) in cash", "amount"),
        ("closing_cash", "Closing cash position before additional funding"
         if any(row["key"] == "negative_closing_cash" for row in result["alerts"])
         else "Closing cash and bank", "amount"),
        ("closing_cash_shortfall", "Year-end cash shortfall", "amount"),
    ], currency)
    debt_table = _projection_table(result, [
        ("opening_interest_bearing_debt", "Opening interest-bearing debt", "amount"),
        ("new_borrowing", "New borrowing received", "amount"),
        ("interest", "Interest", "amount"),
        ("principal_repayment", "Principal repayment", "amount"),
        ("modelled_debt_service", "Modelled debt service", "amount"),
        ("closing_interest_bearing_debt", "Closing interest-bearing debt", "amount"),
        ("net_debt", "Net debt / (net cash)", "amount"),
        ("closing_gross_debt_to_ebitda", "Closing gross debt / EBITDA", "ratio"),
        ("closing_net_debt_to_ebitda", "Closing net debt / EBITDA (negative = net cash)", "ratio"),
        ("ebit_to_modelled_interest_cover", "EBIT / modelled interest", "ratio"),
        ("cash_available_to_debt_service_coverage", "Cash available / modelled debt service", "ratio"),
    ], currency)

    balance = result["balance_sheet_projection"]
    if balance.get("available"):
        periods = balance["projections"]
        balance_table = _table(
            ["Selected balance-sheet measure", *[str(item.get("period_label") or f"Forecast year {item['year']}") for item in periods]],
            [
                ["Balance-check status", *[
                    str(item.get("status") or "unavailable").replace("_", " ")
                    for item in periods
                ]],
                *[[label, *[(_balance_check_amount if key in {"balance_check", "balance_tolerance", "other_assets_held_constant", "other_liabilities_held_constant"} else _amount)(item.get(key), currency) for item in periods]] for key, label in [
                    ("closing_cash", "Closing cash and bank"),
                    ("closing_operating_current_assets", "Closing operating current assets excluding cash"),
                    ("closing_operating_current_liabilities", "Closing operating current liabilities"),
                    ("closing_fixed_assets", "Closing net fixed assets"),
                    ("other_assets_held_constant", "Other assets held constant"),
                    ("total_assets", "Total assets"),
                    ("gross_interest_bearing_debt", "Gross interest-bearing debt"),
                    ("other_liabilities_held_constant", "Other liabilities held constant"),
                    ("total_liabilities", "Total liabilities"),
                    ("opening_equity", "Opening equity"),
                    ("net_profit_after_tax", "Indicative net profit after tax"),
                    ("owner_capital_contributions", "Owner capital contributions"),
                    ("owner_distributions", "Owner distributions or dividends"),
                    ("closing_equity", "Closing equity"),
                    ("total_liabilities_and_equity", "Total liabilities and equity"),
                    ("balance_check", "Balance-check difference"),
                    ("balance_tolerance", "Balance-check tolerance"),
                ]],
            ],
        )
    else:
        missing = balance.get("missing_inputs") or []
        balance_table = _table(["Selected balance-sheet status", "Detail"], [
            ["Status", str(balance.get("status") or "unavailable").replace("_", " ")],
            ["Missing opening values or assumptions", ", ".join(map(str, missing)) or "No missing-input list was returned"],
        ])

    extra_tables: dict[str, Any] = {
        "income_scenario_table": income_table,
        "cash_flow_scenario_table": cash_flow_table,
        "operating_cash_bridge_table": _operating_cash_bridge_table(result, currency),
        "debt_service_scenario_table": debt_table,
        "selected_balance_sheet_scenario_table": balance_table,
    }
    if result.get("cash_reserve"):
        cases = [("Base", result)]
        if result.get("downside_sensitivity"):
            cases.append(("Downside", result["downside_sensitivity"]["result"]))
        reserve_rows = []
        reserve_basis_rows = [["Minimum cash reserve", _reserve_amount(result["cash_reserve"]["minimum_cash_reserve"], currency)]]
        for case_name, case in cases:
            reserve_result = case["cash_reserve"]
            years = reserve_result["years"]
            first = next((year for year in years if year["first_month_below_reserve"] is not None), None)
            first_label = (
                "Monthly timing unavailable" if any(year["lowest_month"] is None for year in years)
                else f"Year {first['year']}, month {first['first_month_below_reserve']}" if first
                else "None in modelled month-end balances"
            )
            reserve_basis_rows.append([f"{case_name} · First month below target", first_label])
            first_year = next((year for year in years if year["year_end_headroom"] < 0), None)
            reserve_basis_rows.append([
                f"{case_name} · First year-end below target",
                f"Year {first_year['year']}" if first_year else "None in modelled year-end balances",
            ])
            for year in reserve_result["years"]:
                reserve_rows.append([
                    f"{case_name} · Year {year['year']}",
                    _reserve_amount(year["year_end_headroom"], currency),
                    _reserve_amount(year["year_end_reserve_gap"], currency),
                    _reserve_amount(year["lowest_month_end_headroom"], currency),
                ])
        extra_tables["cash_reserve_basis_table"] = _table(
            ["Planning assumption", "Value"],
            reserve_basis_rows,
        )
        extra_tables["cash_reserve_table"] = _table(
            ["Case / year", "Year-end headroom", "Year-end gap", "Lowest month-end headroom"], reserve_rows)
    limitations = [
        "This is an editable, management-entered scenario, not audited or independently verified. AccountIQ recalculated the submitted inputs for this appendix.",
        "The profit-to-cash bridge classifies interest in financing and deducts increases in operating working capital. The difference reconciles displayed amounts to two decimals. Review any difference greater than 0.03 currency units.",
        "The scenario is not a complete set of prospective financial statements, a valuation conclusion, a covenant test or a credit approval. It does not change the report's historical accounts or valuation and credit conclusions.",
        *[
            str(item)
            for item in result.get("warnings", [])
            if str(item) != _REPORT_DUPLICATE_SCENARIO_LIMITATION
        ],
    ]
    if result.get("cash_reserve"):
        limitations.append("Cash reserve headroom is cash less the entered minimum. A gap is the amount below that minimum. Monthly headroom requires an available monthly timing schedule. The reserve does not change funding or cash flows.")
    for item in result.get("alerts", []):
        limitations.append("Base scenario alert: " + str(item.get("message", "")))

    if result.get("downside_sensitivity"):
        downside = result["downside_sensitivity"]["result"]
        extra_tables["downside_operating_cash_bridge_table"] = _operating_cash_bridge_table(downside, currency)
        cash_difference = _downside_cash_difference_table(result, downside, currency)
        if cash_difference:
            extra_tables["downside_cash_difference_table"] = cash_difference
            limitations.append("Cash differences are downside less base. Opening cash includes prior-year differences. "
                               "Operating, investing and financing differences explain the change to closing cash.")
        else:
            limitations.append("The downside cash comparison is unavailable because matching cash roll-forwards could not be checked.")
        for item in downside.get("alerts", []):
            limitations.append("Downside scenario alert: " + str(item.get("message", "")))
        comparison_rows = []
        for base_projection, downside_projection in zip(result["projections"], downside["projections"]):
            period = str(base_projection.get("period_label") or f"Forecast year {base_projection['year']}")
            for key, label, kind in [
                ("revenue", "Revenue", "amount"),
                ("ebitda", "EBITDA", "amount"),
                ("closing_cash", "Closing cash position", "amount"),
                ("closing_interest_bearing_debt", "Closing interest-bearing debt", "amount"),
                ("cash_available_for_debt_service", "Cash available for debt service", "amount"),
                ("cash_available_to_debt_service_coverage", "Cash available / modelled debt service", "ratio"),
            ]:
                formatter = _ratio if kind == "ratio" else lambda value: _amount(value, currency)
                comparison_rows.append([
                    period,
                    label,
                    formatter(base_projection.get(key)),
                    formatter(downside_projection.get(key)),
                ])
        extra_tables["downside_sensitivity_scenario_table"] = _table(
            ["Forecast period", "Measure", "Base case", "Downside case"], comparison_rows
        )

    if "monthly_cash_timing_schedule" in clean:
        schedule_rows = []
        for year, entry in enumerate(clean["monthly_cash_timing_schedule"], 1):
            labels = result["projections"][year - 1].get("cash_timing_month_labels")
            for month in range(12):
                month_label = f"Month {month + 1}" + (f" · {labels[month]}" if labels else "")
                schedule_rows.append([f"Year {year}", month_label, *[
                    ("By component" if key == "financing" and "monthly_financing_timing_schedule" in clean
                     else f"{entry[key][month] / 100:.2f}%") for key in ("operations", "investing", "financing")
                ]])
        extra_tables["monthly_cash_allocation_table"] = _table(
            ["Forecast year", "Month", "Operating", "Investing", "Financing"], schedule_rows)
        if "monthly_financing_timing_schedule" in clean:
            from monthly_cash_timing import FINANCING_COMPONENTS
            component_rows = [
                [f"Year {year}", f"Month {month + 1}", *[
                    f"{entry[key][month] / 100:.2f}%" for key in FINANCING_COMPONENTS
                ]]
                for year, entry in enumerate(clean["monthly_financing_timing_schedule"], 1)
                for month in range(12)
            ]
            extra_tables["monthly_financing_allocation_table"] = _table(
                ["Year", "Month", "Borrowing", "Owner capital", "Interest", "Principal", "Distributions"], component_rows)
        timing_rows = []
        funding_rows = []
        cases = [("Base", result)]
        if result.get("downside_sensitivity"):
            cases.append(("Downside", result["downside_sensitivity"]["result"]))
        for label, case in cases:
            summary = summarize_monthly_cash_timing(case["monthly_cash_timing"])
            projections_by_year = {projection["year"]: projection for projection in case["projections"]}

            def summary_month(year, month):
                projection = projections_by_year[year]
                labels = projection.get("cash_timing_month_labels")
                return f"Year {year} · Month {month}" + (f" · {labels[month - 1]}" if labels else "")

            if summary["status"] == "available":
                funding_rows.append([
                    label, _balance_check_amount(summary["lowest_cash"], currency),
                    summary_month(summary["lowest_year"], summary["lowest_month"]),
                    summary_month(summary["first_shortfall_year"], summary["first_shortfall_month"])
                    if summary["first_shortfall_month"] else "None",
                    _balance_check_amount(summary["cash_needed"], currency),
                ])
            else:
                funding_rows.append([label, "Unavailable", "Unavailable", "Unavailable", "Unavailable"])
            for timing, projection in zip(case["monthly_cash_timing"], case["projections"]):
                available = timing["status"] == "available"
                labels = projection.get("cash_timing_month_labels")
                def month_label(month):
                    return f"Month {month}" + (f" · {labels[month - 1]}" if labels else "")
                timing_rows.append([
                    label, str(projection.get("period_label") or f"Year {projection['year']}"),
                    _balance_check_amount(timing.get("lowest_cash"), currency) if available else "Unavailable",
                    month_label(timing["lowest_month"]) if available else "Unavailable",
                    (month_label(timing["first_shortfall_month"]) if timing["first_shortfall_month"] else "None") if available else "Unavailable",
                    _balance_check_amount(timing["cash_needed_to_avoid_shortfall"], currency) if available else "Unavailable",
                    _balance_check_amount(projection["closing_cash"], currency),
                ])
        extra_tables["monthly_cash_timing_table"] = _table(
            ["Case", "Forecast period", "Lowest month-end cash", "Month", "First shortfall", "Cash needed", "Year-end cash"], timing_rows)
        extra_tables["monthly_funding_summary_table"] = _table(
            ["Case", "Lowest month-end cash", "Lowest month", "First shortfall", "Three-year cash needed"], funding_rows)
        limitations.append("Monthly timing uses user-entered allocations shared across cases. " + (
            "Financing is allocated by component. " if "monthly_financing_timing_schedule" in clean else
            "Net financing allocations can conceal offsetting borrowing and repayments across months. "
        ) + "Operating and investing activities use net amounts. Cash needed lifts the lowest month-end balance to zero if available throughout the year. Timing does not recalculate interest, borrowing or the balance sheet. Month-end balances can conceal within-month needs.")

    if clean.get("include_reverse_stress"):
        from scenario_reverse_stress import reverse_stress_cash_reserve

        stress = reverse_stress_cash_reserve({key: value for key, value in clean.items()
                                             if key not in {"include_reverse_stress", "credit_scope"}})
        status = {"baseline_below_reserve": "Base case already below reserve", "breach_found": "Breach found",
                  "no_breach_in_range": "No breach in tested range", "unavailable": "Unavailable"}
        def location(year, month):
            if year is None:
                return "Not applicable" if stress["status"] == "no_breach_in_range" else "Unavailable"
            projection = result["projections"][year - 1]
            label = projection["period_label"]
            months = projection.get("cash_timing_month_labels")
            return label + (f" · Month {month}" + (f" · {months[month - 1]}" if months else "") if month else "")
        def points(value):
            return f"{value:.2f} percentage points" if value is not None else "Not applicable"
        extra_tables["cash_reserve_reverse_stress_table"] = _table(["Base-case reverse stress", "Result"], [
            ["Status", status[stress["status"]]],
            ["Cash observation basis", "Month-end" if stress["frequency"] == "month_end" else "Year-end"],
            ["Minimum cash reserve", _reserve_amount(stress["minimum_cash_reserve"], currency)],
            ["First breaching EBITDA margin reduction", points(stress["margin_reduction_pp"])],
            ["Maximum tested reduction", points(stress["maximum_tested_reduction_pp"])],
            ["Lowest cash at tested level", _reserve_amount(stress["lowest_cash"], currency)],
            ["Lowest cash period", location(stress["lowest_year"], stress["lowest_month"])],
            ["First breach period", location(stress["first_breach_year"], stress["first_breach_month"])],
        ])
        limitations.append("Reverse stress reduces EBITDA margin uniformly in the base case in 0.01 percentage-point steps. "
                           "A breach means cash is strictly below the reserve. Other assumptions stay unchanged. "
                           "Month-end balances can conceal within-month funding needs. This is a modelled threshold.")

    return {
        "narrative": "The following appendix reproduces an editable management scenario submitted for this report and recalculated by AccountIQ. All starting figures and assumptions are shown first. Forecasts are illustrative; read the limitations and any unavailable balance-sheet status before use.",
        "table": _table(["Starting figure or assumption", "Value submitted"], basis_rows),
        **extra_tables,
        "limitations_table": _table(["Use and model limitations"], [[item] for item in limitations]),
    }


def validate_financial_scenario_report_appendix(value: object) -> bool:
    if not isinstance(value, dict) or not isinstance(value.get("narrative"), str):
        return False
    table_keys = [key for key in value if key.endswith("_table") or key == "table"]
    if not {"table", "income_scenario_table", "cash_flow_scenario_table", "debt_service_scenario_table", "selected_balance_sheet_scenario_table", "limitations_table"}.issubset(table_keys):
        return False
    for key in table_keys:
        table = value.get(key)
        if not isinstance(table, dict):
            return False
        headers, rows = table.get("headers"), table.get("rows")
        if not isinstance(headers, list) or not headers or not all(isinstance(item, str) and item for item in headers):
            return False
        if not isinstance(rows, list) or not rows or not all(
            isinstance(row, list) and len(row) == len(headers) and all(isinstance(cell, str) for cell in row)
            for row in rows
        ):
            return False
    return True
