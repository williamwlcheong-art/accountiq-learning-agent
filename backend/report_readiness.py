"""Report-specific financial readiness checks used by the self-serve wizard."""

from __future__ import annotations

from financial_reconciliation import (
    annual_pnl_confirmation_periods,
    assess_reporting_currency,
    is_ambiguous_date_only_period,
    is_confirmed_annual_pnl_period,
    is_explicit_interim_period,
)


_REVENUE_KEYS = {
    "revenue",
    "sales",
    "net_sales",
    "turnover",
}
_EARNINGS_KEYS = {
    "ebitda",
    "ebit",
    "operating_profit",
    "net_profit",
    "profit_after_tax",
}
_CASH_KEYS = {
    "cash",
    "cash_and_bank",
    "cash_and_equivalents",
}
_DEBT_KEYS = {
    "borrowings",
    "bank_debt",
    "total_debt",
    "debt_maturity_unspecified",
    "short_term_debt",
    "current_borrowings",
    "long_term_debt",
    "non_current_borrowings",
    "current_debt",
    "non_current_debt",
}
_BALANCE_SHEET_EVIDENCE_KEYS = {
    "cash",
    "cash_and_bank",
    "cash_and_equivalents",
    "trade_debtors",
    "trade_and_other_receivables",
    "accounts_receivable",
    "debtors",
    "inventory",
    "stock",
    "fixed_assets_net",
    "fixed_assets",
    "property_plant_equipment",
    "trade_creditors",
    "trade_and_other_payables",
    "accounts_payable",
    "creditors",
    "short_term_debt",
    "current_borrowings",
    "long_term_debt",
    "non_current_borrowings",
    "borrowings",
    "total_debt",
    "debt_maturity_unspecified",
    "total_current_assets",
    "current_assets",
    "total_current_liab",
    "total_current_liabilities",
    "total_assets",
    "total_liabilities",
    "shareholders_equity",
    "net_assets",
}
_WORKING_CAPITAL_KEYS = {
    "trade_debtors",
    "accounts_receivable",
    "debtors",
    "inventory",
    "stock",
    "trade_creditors",
    "accounts_payable",
    "creditors",
}
_FIXED_ASSET_KEYS = {
    "fixed_assets_net",
    "fixed_assets",
    "property_plant_equipment",
}


def _periods_for_keys(
    rows: list[dict],
    statement: str,
    keys: set[str],
    *,
    exclude_interim: bool = False,
    confirmed_annual_pnl_periods: object = None,
) -> set[str]:
    periods: set[str] = set()
    for row in rows:
        if str(row.get("statement") or "").lower() != statement:
            continue
        if exclude_interim and is_explicit_interim_period(row):
            continue
        if (
            exclude_interim
            and is_ambiguous_date_only_period(row)
            and not is_confirmed_annual_pnl_period(row, confirmed_annual_pnl_periods)
        ):
            continue
        key = str(row.get("row_key") or row.get("canonical_key") or "").lower()
        if key not in keys:
            continue
        if "value" in row and row.get("value") in (None, ""):
            continue
        period = str(row.get("period") or "").strip()
        if period:
            periods.add(period)
    return periods


def assess_credit_financial_readiness(
    rows: list[dict],
    confirmed_annual_pnl_periods: object = None,
) -> dict:
    """Describe whether the extracted statements can support a credit paper.

    The paper can include lender assumptions and conditions precedent, but it
    should not be queued when the upload has no usable P&L or balance sheet.
    The follow-up list is deliberately practical: these are the documents a
    lender would normally request to move from screening to committee.
    """
    revenue_periods = _periods_for_keys(
        rows, "pnl", _REVENUE_KEYS, exclude_interim=True,
        confirmed_annual_pnl_periods=confirmed_annual_pnl_periods,
    )
    earnings_periods = _periods_for_keys(
        rows, "pnl", _EARNINGS_KEYS, exclude_interim=True,
        confirmed_annual_pnl_periods=confirmed_annual_pnl_periods,
    )
    interim_pnl_rows = [
        row for row in rows
        if str(row.get("statement") or "").lower() == "pnl"
        and is_explicit_interim_period(row)
    ]
    ambiguous_pnl_rows = [
        row for row in rows
        if str(row.get("statement") or "").lower() == "pnl"
        and is_ambiguous_date_only_period(row)
    ]
    unconfirmed_ambiguous_pnl_rows = [
        row for row in ambiguous_pnl_rows
        if not is_confirmed_annual_pnl_period(row, confirmed_annual_pnl_periods)
    ]
    balance_sheet_periods = {
        str(row.get("period") or "").strip()
        for row in rows
        if str(row.get("statement") or "").lower() == "bs"
        and str(row.get("period") or "").strip()
    }
    usable_balance_sheet_periods = _periods_for_keys(
        rows,
        "bs",
        _BALANCE_SHEET_EVIDENCE_KEYS,
    )
    cash_periods = _periods_for_keys(rows, "bs", _CASH_KEYS)
    debt_periods = _periods_for_keys(rows, "bs", _DEBT_KEYS)
    working_capital_periods = _periods_for_keys(rows, "bs", _WORKING_CAPITAL_KEYS)
    fixed_asset_periods = _periods_for_keys(rows, "bs", _FIXED_ASSET_KEYS)

    issues: list[str] = []
    warnings: list[str] = []
    currency_review = assess_reporting_currency(rows)
    issues.extend(currency_review["issues"])
    if not revenue_periods:
        issues.append("revenue")
    if not earnings_periods:
        issues.append("EBITDA or profit")
    if revenue_periods and earnings_periods and not revenue_periods & earnings_periods:
        issues.append("same-period revenue and earnings")
    if interim_pnl_rows and (not revenue_periods or not earnings_periods):
        issues.append("annual P&L basis")
    if unconfirmed_ambiguous_pnl_rows:
        issues.append("annual P&L period confirmation")
    if not usable_balance_sheet_periods:
        if balance_sheet_periods:
            issues.append("usable balance-sheet lines")
        else:
            issues.append("a balance sheet")
    if not cash_periods:
        warnings.append("No cash balance was extracted; liquidity analysis will be limited.")
    if not debt_periods:
        warnings.append("No borrowings were extracted; existing-debt and leverage analysis will be limited.")
    else:
        debt_rows_by_period: dict[str, set[str]] = {}
        for row in rows:
            if str(row.get("statement") or "").lower() != "bs":
                continue
            period = str(row.get("period") or "").strip()
            key = str(row.get("row_key") or "").lower()
            debt_rows_by_period.setdefault(period, set()).add(key)
        unsplit_debt_periods = [
            period for period, keys in debt_rows_by_period.items()
            if "debt_maturity_unspecified" in keys
        ]
        if unsplit_debt_periods:
            warnings.append(
                "Debt components with unstated maturity were extracted for " + ", ".join(sorted(unsplit_debt_periods))
                + "; the balance-sheet presentation does not state current and non-current maturities. "
                "Confirm the borrowings notes, debt schedule and repayment profile before assessing refinance risk or repayment capacity."
            )
        current_debt_keys = {"short_term_debt", "current_debt", "current_borrowings"}
        non_current_debt_keys = {
            "long_term_debt", "non_current_debt", "noncurrent_debt",
            "non_current_borrowings",
        }
        total_debt_keys = {"total_debt", "borrowings", "bank_debt"}
        aggregate_debt_without_full_split_periods = [
            period
            for period, keys in debt_rows_by_period.items()
            if keys & total_debt_keys
            and not (keys & current_debt_keys and keys & non_current_debt_keys)
        ]
        if aggregate_debt_without_full_split_periods:
            warnings.append(
                "Reported aggregate interest-bearing debt was extracted for "
                + ", ".join(sorted(aggregate_debt_without_full_split_periods))
                + "; both current and non-current principal amounts were not established. "
                "Review the borrowings notes and a current lender debt schedule before assessing refinance risk or repayment capacity."
            )
    if not working_capital_periods:
        warnings.append(
            "No separable trade receivables, inventory or trade payables were extracted; working-capital and NTOA analysis will be limited."
        )
    combined_caption_periods = sorted({
        str(row.get("period") or "").strip()
        for row in rows
        if str(row.get("statement") or "").lower() == "bs"
        and str(row.get("row_key") or row.get("canonical_key") or "").lower()
        in {"trade_and_other_receivables", "trade_and_other_payables"}
        and str(row.get("period") or "").strip()
    })
    if combined_caption_periods:
        warnings.append(
            "Combined trade-and-other receivables/payables were extracted for "
            + ", ".join(combined_caption_periods)
            + "; they remain separate from pure trade AR/AP and are excluded from working-capital, NTOA and borrowing-base calculations until a breakdown is confirmed."
        )
    if not fixed_asset_periods:
        warnings.append(
            "No fixed-asset line was extracted; asset-security analysis will rely on supplied collateral evidence."
        )
    if len(revenue_periods) == 1 or len(earnings_periods) == 1:
        warnings.append("Only one P&L period was extracted; trend and downside analysis will be limited.")
    if interim_pnl_rows:
        interim_labels = sorted({
            str(row.get("period_label") or row.get("period") or "Unspecified period")
            for row in interim_pnl_rows
        })
        warnings.append(
            "Explicit interim P&L periods ("
            + "; ".join(interim_labels)
            + ") are not annualized and are excluded from annual trend and debt-service analysis. "
            "Provide annual P&L statements to support a credit assessment."
        )
    if ambiguous_pnl_rows:
        if unconfirmed_ambiguous_pnl_rows:
            ambiguous_labels = sorted({
                str(row.get("period_label") or row.get("period") or "Unspecified date")
                for row in unconfirmed_ambiguous_pnl_rows
            })
            warnings.append(
                "Date-only P&L periods ("
                + "; ".join(ambiguous_labels)
                + ") are excluded from annual credit calculations until confirmed as full-year figures."
            )
        else:
            confirmed_labels = sorted({
                str(row.get("period_label") or row.get("period") or "Unspecified date")
                for row in ambiguous_pnl_rows
            })
            warnings.append(
                "Owner-confirmed full-year P&L periods ("
                + "; ".join(confirmed_labels)
                + ") use date-only source labels; coverage duration is not independently verified by the statement label."
            )

    follow_up_items = [
        {
            "label": "Current management accounts",
            "impact": "Tests trading since the last annual accounts and gives the lender a current earnings run-rate.",
        },
        {
            "label": "Debt schedule, payout letters and lender statements",
            "impact": "Confirms existing debt, refinance need, pricing, maturities and security priority.",
        },
        {
            "label": "Security schedule and current valuation evidence",
            "impact": "Supports collateral value, ownership, lien priority and the requested LVR.",
        },
        {
            "label": "AR, AP and stock ageing where relevant",
            "impact": "Tests working-capital quality, cash conversion and borrowing-base eligibility.",
        },
        {
            "label": "Borrower, ownership and guarantor details",
            "impact": "Confirms the legal borrower perimeter, support and parties granting security.",
        },
    ]

    if len(balance_sheet_periods) == 1:
        follow_up_items.insert(
            1,
            {
                "label": "A more recent balance sheet",
                "impact": "Improves the debt, cash, net tangible asset and liquidity view at the proposed facility date.",
            },
        )

    return {
        "ready": not issues,
        "issues": issues,
        "warnings": warnings,
        "currency_review": currency_review,
        "revenue_periods": sorted(revenue_periods),
        "earnings_periods": sorted(earnings_periods),
        "balance_sheet_periods": sorted(balance_sheet_periods),
        "follow_up_items": follow_up_items,
        "annual_pnl_confirmation_periods": annual_pnl_confirmation_periods(rows),
    }


def report_follow_up_items(valuation_readiness: dict, credit_readiness: dict) -> dict[str, list[dict]]:
    """Return report-specific information prompts without changing hard gates."""
    valuation_items = [
        {
            "label": "The latest 3-4 years of financial statements",
            "impact": "Improves trend analysis and lets the model distinguish a current run-rate from a single-period result.",
        },
        {
            "label": "Evidence for unusual or one-off earnings items",
            "impact": "Supports the separate earnings review and makes maintainable EBITDA easier to defend.",
        },
        {
            "label": "Current debt, cash and surplus-asset details",
            "impact": "Improves the enterprise-value-to-equity-value bridge.",
        },
    ]
    if len(valuation_readiness.get("revenue_periods", [])) <= 1 or len(valuation_readiness.get("earnings_periods", [])) <= 1:
        valuation_items[0]["label"] = "Additional historical financial statements"
    if valuation_readiness.get("requires_debt_confirmation"):
        valuation_items.insert(
            0,
            {
                "label": "Confirm interest-bearing debt at the valuation date",
                "impact": "The equity value depends on subtracting debt from enterprise value. Confirm the balance from the latest accounts or enter $0 if there are no borrowings.",
            },
        )
    if valuation_readiness.get("requires_cash_confirmation"):
        valuation_items.insert(
            1 if valuation_readiness.get("requires_debt_confirmation") else 0,
            {
                "label": "Confirm cash at the valuation date",
                "impact": "Cash is added when bridging enterprise value to equity value. Confirm the latest balance or enter $0 if there is no cash balance.",
            },
        )
    if valuation_readiness.get("requires_maintenance_capex_confirmation"):
        valuation_items.insert(
            0,
            {
                "label": "Supported annual maintenance-capex estimate (required before DCF)",
                "impact": (
                    "No depreciation or amortisation was reported for the selected DCF base period. "
                    "Provide typical annual replacement spending and its supporting reference so the model does not assume zero reinvestment."
                ),
            },
        )
    return {
        "valuation_advisory": valuation_items,
        "bank_credit_paper": credit_readiness.get("follow_up_items", []),
    }


def credit_readiness_message(issues: list[str]) -> str:
    if "one NZD reporting currency" in issues:
        return (
            "AccountIQ prepares credit papers in NZD and does not convert currencies. "
            "Upload statements already translated into NZD before preparing this report."
        )
    if "one consistent reporting currency" in issues:
        return (
            "The selected statements contain different or unidentified currencies. AccountIQ does not convert currencies. "
            "Use a complete statement pack translated into NZD before preparing this report."
        )
    if "annual P&L basis" in issues:
        return (
            "The uploaded P&L contains interim figures only. AccountIQ does not annualize quarterly, monthly or year-to-date results. "
            "Provide a complete annual profit and loss statement before preparing a credit paper."
        )
    if "annual P&L period confirmation" in issues:
        return (
            "The P&L source labels show dates but do not confirm coverage duration. "
            "Confirm each period covers a full financial year, or upload annual statements, before preparing a credit paper."
        )
    if "same-period revenue and earnings" in issues:
        return (
            "Credit analysis needs revenue and earnings for at least one matching annual period. "
            "Select the corresponding figures from the same year's accounts or upload the missing statement."
        )
    missing = ", ".join(issues)
    return (
        "We could not prepare a useful credit paper from the uploaded statements because they do not show "
        f"{missing}. Upload a complete profit and loss plus balance sheet, then try again."
    )
