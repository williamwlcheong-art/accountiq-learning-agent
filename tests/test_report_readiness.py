from report_readiness import assess_credit_financial_readiness, credit_readiness_message, report_follow_up_items


def test_credit_readiness_requires_pnl_and_balance_sheet():
    readiness = assess_credit_financial_readiness(
        [{"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000}]
    )

    assert readiness["ready"] is False
    assert "EBITDA or profit" in readiness["issues"]
    assert "a balance sheet" in readiness["issues"]
    assert readiness["follow_up_items"]


def test_credit_readiness_requires_a_matching_annual_revenue_and_earnings_period():
    rows = [
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1000},
        {"statement": "pnl", "row_key": "net_profit", "period": "FY2024", "value": 100},
        {"statement": "bs", "row_key": "cash", "period": "FY2025", "value": 80},
    ]
    readiness = assess_credit_financial_readiness(rows)
    assert not readiness["ready"]
    assert "same-period revenue and earnings" in readiness["issues"]
    assert "matching annual period" in credit_readiness_message(readiness["issues"])
    rows.append({"statement": "pnl", "row_key": "net_profit", "period": "FY2025", "value": 120})
    assert assess_credit_financial_readiness(rows)["ready"]


def test_credit_readiness_rejects_non_nzd_and_mixed_currency_packs():
    base_rows = [
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 180_000},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 80_000},
    ]
    non_nzd = [{**row, "currency": "USD"} for row in base_rows]
    mixed = [{**row, "currency": "NZD"} for row in base_rows]
    mixed[-1]["currency"] = "AUD"

    assert "one NZD reporting currency" in assess_credit_financial_readiness(non_nzd)["issues"]
    mixed_readiness = assess_credit_financial_readiness(mixed)
    assert mixed_readiness["ready"] is False
    assert "one consistent reporting currency" in mixed_readiness["issues"]


def test_credit_readiness_is_ready_but_keeps_lender_follow_ups_visible():
    readiness = assess_credit_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2024", "value": 900_000},
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 180_000},
            {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 80_000},
            {"statement": "bs", "row_key": "long_term_debt", "period": "FY2025", "value": 250_000},
        ]
    )

    assert readiness["ready"] is True
    assert any(item["label"] == "Debt schedule, payout letters and lender statements" for item in readiness["follow_up_items"])
    assert any(item["label"] == "A more recent balance sheet" for item in readiness["follow_up_items"])
    assert any("working-capital and NTOA analysis" in warning for warning in readiness["warnings"])
    assert any("fixed-asset line" in warning for warning in readiness["warnings"])


def test_combined_trade_captions_support_balance_sheet_readiness_but_not_working_capital():
    readiness = assess_credit_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000, "currency": "NZD"},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 180_000, "currency": "NZD"},
            {"statement": "bs", "row_key": "trade_and_other_receivables", "period": "FY2025", "value": 250_000, "currency": "NZD"},
            {"statement": "bs", "row_key": "trade_and_other_payables", "period": "FY2025", "value": 100_000, "currency": "NZD"},
        ]
    )

    assert readiness["ready"] is True
    assert any("combined trade-and-other receivables/payables" in warning.lower() for warning in readiness["warnings"])
    assert any("working-capital and NTOA analysis will be limited" in warning for warning in readiness["warnings"])


def test_credit_readiness_recognises_unclassified_debt_and_warns_when_maturity_is_unsplit():
    readiness = assess_credit_financial_readiness([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 180_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 80_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "debt_maturity_unspecified", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 250_000, "currency": "NZD"},
    ])

    assert readiness["ready"] is True
    assert not any("No borrowings were extracted" in warning for warning in readiness["warnings"])
    assert any("balance-sheet presentation does not state current and non-current maturities" in warning for warning in readiness["warnings"])


def test_credit_readiness_warns_when_aggregate_debt_has_no_current_non_current_principal_split():
    readiness = assess_credit_financial_readiness([
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 180_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 80_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "total_debt", "period": "FY2025", "value": 250_000, "currency": "NZD"},
    ])

    assert readiness["ready"] is True
    assert any(
        "aggregate interest-bearing debt was extracted for FY2025" in warning
        and "both current and non-current principal amounts were not established" in warning
        for warning in readiness["warnings"]
    )


def test_credit_readiness_recognises_current_and_non_current_borrowings_aliases():
    for debt_key in ("current_borrowings", "non_current_borrowings"):
        readiness = assess_credit_financial_readiness([
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000, "currency": "NZD"},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 180_000, "currency": "NZD"},
            {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 80_000, "currency": "NZD"},
            {"statement": "bs", "row_key": debt_key, "period": "FY2025", "value": 250_000, "currency": "NZD"},
        ])

        assert readiness["ready"] is True
        assert not any("No borrowings were extracted" in warning for warning in readiness["warnings"])


def test_credit_readiness_requires_annual_pnl_when_only_interim_results_are_present():
    readiness = assess_credit_financial_readiness(
        [
            {
                "statement": "pnl",
                "row_key": "revenue",
                "period": "FY2025",
                "period_label": "Quarter ended 31 March 2025",
                "value": 250_000,
            },
            {
                "statement": "pnl",
                "row_key": "ebitda",
                "period": "FY2025",
                "period_label": "Quarter ended 31 March 2025",
                "value": 50_000,
            },
            {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 80_000},
            {"statement": "bs", "row_key": "total_assets", "period": "FY2025", "value": 500_000},
        ]
    )

    assert readiness["ready"] is False
    assert "annual P&L basis" in readiness["issues"]
    assert readiness["revenue_periods"] == []
    assert any("not annualized" in warning for warning in readiness["warnings"])


def test_credit_readiness_uses_annual_pnl_and_warns_about_interim_results():
    readiness = assess_credit_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 180_000},
            {
                "statement": "pnl",
                "row_key": "revenue",
                "period": "FY2025",
                "period_label": "Quarter ended 31 March 2025",
                "value": 250_000,
            },
            {
                "statement": "pnl",
                "row_key": "ebitda",
                "period": "FY2025",
                "period_label": "Quarter ended 31 March 2025",
                "value": 45_000,
            },
            {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 80_000},
            {"statement": "bs", "row_key": "total_assets", "period": "FY2025", "value": 500_000},
        ]
    )

    assert readiness["ready"] is True
    assert readiness["revenue_periods"] == ["FY2025"]
    assert any("not annualized" in warning for warning in readiness["warnings"])


def test_credit_readiness_flags_date_only_pnl_period_without_coverage_duration():
    rows = [
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": "31 March 2025", "value": 1_000_000},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "31 March 2025", "value": 180_000},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 80_000},
    ]
    readiness = assess_credit_financial_readiness(rows)

    assert readiness["ready"] is False
    assert "annual P&L period confirmation" in readiness["issues"]
    assert readiness["revenue_periods"] == []
    assert readiness["earnings_periods"] == []
    assert readiness["annual_pnl_confirmation_periods"] == [
        {"period": "FY2025", "label": "31 March 2025"}
    ]
    assert any("excluded from annual credit calculations" in warning for warning in readiness["warnings"])

    confirmed = assess_credit_financial_readiness(
        rows, [{"period": "FY2025", "label": "31 March 2025"}]
    )
    assert confirmed["ready"] is True
    assert confirmed["revenue_periods"] == ["FY2025"]
    assert confirmed["earnings_periods"] == ["FY2025"]
    assert any("not independently verified" in warning for warning in confirmed["warnings"])


def test_credit_readiness_does_not_treat_unclassified_balance_sheet_rows_as_usable():
    readiness = assess_credit_financial_readiness(
        [
            {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "value": 1_000_000},
            {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 180_000},
            {"statement": "bs", "row_key": "unclassified_line", "period": "FY2025", "value": 250_000},
        ]
    )

    assert readiness["ready"] is False
    assert "usable balance-sheet lines" in readiness["issues"]


def test_report_follow_ups_are_separated_by_report_type():
    follow_ups = report_follow_up_items(
        {"revenue_periods": ["FY2025"], "earnings_periods": ["FY2025"]},
        {"follow_up_items": [{"label": "Debt schedule", "impact": "Confirms debt."}]},
    )

    assert follow_ups["valuation_advisory"][0]["label"] == "Additional historical financial statements"
    assert follow_ups["bank_credit_paper"][0]["label"] == "Debt schedule"


def test_valuation_follow_up_calls_out_missing_debt_confirmation():
    follow_ups = report_follow_up_items(
        {
            "revenue_periods": ["FY2024", "FY2025"],
            "earnings_periods": ["FY2024", "FY2025"],
            "requires_debt_confirmation": True,
            "requires_cash_confirmation": True,
        },
        {"follow_up_items": []},
    )

    assert follow_ups["valuation_advisory"][0]["label"] == "Confirm interest-bearing debt at the valuation date"
    assert follow_ups["valuation_advisory"][1]["label"] == "Confirm cash at the valuation date"
    assert "equity value" in follow_ups["valuation_advisory"][0]["impact"]
