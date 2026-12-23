"""Independently check credit screening against reviewed source EBITDA."""
from __future__ import annotations

import math
import re


def audit_credit_report(content: dict, answers: dict, ebitda: float) -> dict:
    """Audit displayed coverage and repayment schedules for supported facility profiles."""
    def number(cell):
        match = re.fullmatch(r"\$?([\d,]+(?:\.\d+)?)(x|%|m)?", str(cell).strip())
        if not match:
            raise ValueError(f"Unsupported credit audit cell: {cell!r}")
        return float(match.group(1).replace(",", "")) * (1_000_000 if match.group(2) == "m" else 1)

    def close(actual, expected, tolerance, label):
        if not math.isfinite(actual) or not math.isfinite(expected) or abs(actual - expected) > tolerance:
            raise ValueError(f"{label}: report {actual} differs from independently calculated {expected}")

    def table(section, key="table"):
        return content[section][key]["rows"]

    def row_for(rows, label):
        matches = [row for row in rows if row[0] == label]
        if len(matches) != 1:
            raise ValueError(f"Expected one credit report row for {label}")
        return matches[0]

    term = float(answers["proposed_term_years"])
    profile = answers.get("repayment_profile")
    if not math.isfinite(term) or not 0.25 <= term <= 30 or profile not in {
        "principal_and_interest", "interest_only", "interest_only_then_amortising",
    }:
        raise ValueError("A supported credit repayment profile and term are required")
    interest_only_years = 0
    if profile == "interest_only_then_amortising":
        io = float(answers["interest_only_period_years"])
        if not term.is_integer() or not io.is_integer() or not 0 < io < term:
            raise ValueError("Staged credit requires a shorter whole-year interest-only period")
        interest_only_years = int(io)
    amount = float(answers["amount_requested"])
    rate = float(answers["conservative_funding_cost_pct"]) / 100
    if not all(math.isfinite(v) and v > 0 for v in (amount, rate, ebitda)):
        raise ValueError("Positive finite facility, funding rate and source EBITDA are required")
    amortising_years = 0 if profile == "interest_only" else term - interest_only_years
    principal = amount / amortising_years if amortising_years else 0.0
    interest = amount * rate
    first_year_service = interest * min(term, 1) + (
        principal * min(term, 1) if not interest_only_years else 0
    )
    facilities = table("facilities_requested")
    for label, expected in (
        ("Amount requested", amount), ("Annual interest", interest),
        ("Annual principal", principal), ("Annual debt service", interest + principal),
        ("Year 1 debt service", first_year_service),
    ):
        close(number(row_for(facilities, label)[1]), expected, 0.51, label)

    coverage = table("coverage_and_sensitivity")
    if interest_only_years:
        row = row_for(coverage, "Year 1 interest-only period")
        close(number(row[1]), ebitda, 500.01, "Interest-only EBITDA")
        close(number(row[3]), interest, 0.51, "Interest-only interest")
        close(number(row[4]), 0, 0.51, "Interest-only principal")
        close(number(row[5]), ebitda / interest, 0.0051, "Interest-only coverage")
        close(number(row[6]), ebitda / interest, 0.0051, "Interest-only interest cover")
    labels = (
        ("First amortising year — base case", "First amortising year — rate stress +1.50%",
         "First amortising year — EBITDA downside -10%", "First amortising year — EBITDA downside -20%")
        if interest_only_years else ("Base case", "Rate stress +1.50%", "EBITDA downside -10%", "EBITDA downside -20%")
    )
    for label, stressed_earnings, stressed_rate in (
        (labels[0], ebitda, rate), (labels[1], ebitda, rate + 0.015),
        (labels[2], ebitda - abs(ebitda) * 0.10, rate),
        (labels[3], ebitda - abs(ebitda) * 0.20, rate),
    ):
        row = row_for(coverage, label)
        cash_interest = amount * stressed_rate
        close(number(row[1]), stressed_earnings, 500.01, label + " EBITDA in millions")
        close(number(row[2]), stressed_rate * 100, 0.0051, label + " rate")
        close(number(row[3]), cash_interest, 0.51, label + " interest")
        close(number(row[4]), principal, 0.51, label + " principal")
        close(number(row[5]), stressed_earnings / (cash_interest + principal), 0.0051, label + " coverage")
        close(number(row[6]), stressed_earnings / cash_interest, 0.0051, label + " interest cover")

    schedule = table("coverage_and_sensitivity", "amortisation_profile_table")
    scheduled_years = math.ceil(term)
    if len(schedule) != scheduled_years + (1 if profile == "interest_only" else 0):
        raise ValueError("Credit amortisation schedule does not cover the full term")
    opening = amount
    for year in range(1, scheduled_years + 1):
        row = row_for(schedule, f"Year {year}")
        paid = min(principal, opening) if year > interest_only_years else 0.0
        period_fraction = min(1.0, term - (year - 1))
        for cell, expected, tolerance in zip(row[1:6], (
            opening, paid, opening * rate * period_fraction, opening - paid, opening / ebitda,
        ), (0.51, 0.51, 0.51, 0.51, 0.0051), strict=True):
            close(number(cell), expected, tolerance, f"Year {year} schedule")
        opening = max(0.0, opening - paid)
    if profile == "interest_only":
        balloon = row_for(schedule, "At maturity — balloon principal due")
        close(number(balloon[1]), amount, 0.51, "Balloon opening debt")
        close(number(balloon[2]), amount, 0.51, "Balloon repayment")
    close(opening, 0 if profile != "interest_only" else amount, 0.01, "Maturity balance")

    limits = table("balance_sheet_debt_capacity", "debt_capacity_table")
    for label, expected in (
        ("Leverage limit", ebitda * float(answers.get("maximum_senior_leverage") or 2.5)),
        ("EBITDA interest-cover limit", ebitda / (float(answers.get("minimum_interest_cover") or 3) * rate)),
        ("EBITDA debt-service proxy limit", ebitda / (float(answers.get("minimum_dscr") or 1.4) * (rate + (1 / amortising_years if amortising_years else 0)))),
    ):
        close(number(row_for(limits, label)[1]), expected, 0.51, label)
    return {"source_ebitda": ebitda, "annual_interest": interest, "annual_principal": principal,
            "coverage_cases_checked": 4 + bool(interest_only_years), "schedule_years_checked": scheduled_years,
            "balloon_checked": profile == "interest_only", "capacity_limits_checked": 3}
