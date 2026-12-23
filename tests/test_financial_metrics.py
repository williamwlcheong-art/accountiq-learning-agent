import pytest

from financial_metrics import build_balance_sheet_cash_flow_model, derive_ebitda_values
from rule_extractor import rule_based_extract


@pytest.mark.parametrize("investing_document, expected", [(1, 65000), (2, None)])
def test_operating_plus_investing_requires_a_common_statement(investing_document, expected):
    rows = [
        {"statement": "cf", "row_key": "operating_cashflow", "period": "FY2025",
         "value": 100000, "currency": "NZD", "document_id": 1, "filename": "annual.pdf"},
        {"statement": "cf", "row_key": "investing_cashflow", "period": "FY2025",
         "value": -35000, "currency": "NZD", "document_id": investing_document,
         "filename": "annual.pdf" if investing_document == 1 else "management.pdf"},
    ]
    model = build_balance_sheet_cash_flow_model(rows)
    metric = next(item for item in model["metrics"] if item["key"] == "operating_plus_investing_cash_flow")
    assert metric["values"]["FY2025"] == expected
    if expected is None:
        assert metric["statuses"]["FY2025"] == "source_conflict"
        assert any("different or unconfirmed source files" in warning for warning in model["warnings"])


def _rows(**values):
    return [{"statement": "pnl", "canonical_key": key, "values": {"FY2026": value}} for key, value in values.items()]


@pytest.mark.parametrize("reverse", [False, True])
def test_conflicting_duplicate_earnings_lines_cannot_choose_ebitda_by_order(reverse):
    rows = _rows(ebit=100, depreciation=20) + _rows(ebit=200)
    warnings = []
    assert derive_ebitda_values(list(reversed(rows)) if reverse else rows, warnings=warnings) == {}
    assert any("duplicate source lines disagree for ebit" in warning for warning in warnings)


def test_conflicting_bridge_lines_do_not_remove_unambiguous_reported_ebitda():
    rows = _rows(ebitda=120, pbt=100) + _rows(pbt=90)
    warnings = []
    assert derive_ebitda_values(rows, warnings=warnings) == {"FY2026": 120}
    assert any("reported EBITDA was retained" in warning for warning in warnings)


def test_conflicting_reported_ebitda_is_withheld_even_with_an_ebit_bridge():
    rows = _rows(ebitda=120, ebit=100, depreciation=20) + _rows(ebitda=130)
    warnings = []
    assert derive_ebitda_values(rows, warnings=warnings) == {}
    assert any("duplicate source lines disagree for ebitda" in warning for warning in warnings)


@pytest.mark.parametrize("difference", ["document", "currency", "unknown_source"])
def test_equal_earnings_amounts_with_conflicting_provenance_are_order_independent(difference):
    from itertools import permutations

    def line(key, amount, document, currency="NZD"):
        return {
            "statement": "pnl", "canonical_key": key, "values": {"FY2026": amount},
            "document_id": document, "currency": currency,
        }

    duplicate = line("ebit", 100, 2)
    if difference == "currency":
        duplicate.update(document_id=1, currency="USD")
    elif difference == "unknown_source":
        duplicate["document_id"] = None
    rows = [line("ebit", 100, 1), duplicate, line("depreciation", 20, 1)]
    for ordered in permutations(rows):
        warnings = []
        assert derive_ebitda_values(list(ordered), warnings=warnings) == {}
        assert any("source files and currencies" in warning for warning in warnings)


def test_identical_reported_ebitda_with_different_currencies_is_withheld():
    rows = _rows(ebitda=120) + _rows(ebitda=120)
    rows[0]["currency"], rows[1]["currency"] = "NZD", "USD"
    assert derive_ebitda_values(rows) == {}


def test_same_document_duplicate_earnings_lines_remain_usable():
    rows = _rows(ebit=100, depreciation=20) + _rows(ebit=100)
    for row in rows:
        row.update(document_id=1, filename="accounts.pdf", currency="NZD")
    assert derive_ebitda_values(rows) == {"FY2026": 120}


def test_opening_balance_snapshot_stays_separate_and_before_year_end_in_history_model():
    model = build_balance_sheet_cash_flow_model([
        {
            "statement": "bs",
            "canonical_key": "cash_and_bank",
            "values": {
                "2025": 32_055,
                "2024": 28_825,
                "ASAT:2024-01-01": 24_670,
            },
            "period_labels": {
                "2025": "As at 31 December 2025",
                "2024": "As at 31 December 2024",
                "ASAT:2024-01-01": "As at 1 January 2024",
            },
            "currency": "NZD",
        },
        {
            "statement": "bs",
            "canonical_key": "total_current_assets",
            "values": {"2025": 96_938, "2024": 95_515},
            "period_labels": {
                "2025": "As at 31 December 2025",
                "2024": "As at 31 December 2024",
            },
            "currency": "NZD",
        },
        {
            "statement": "bs",
            "canonical_key": "total_current_liab",
            "values": {"2025": 70_221, "2024": 69_202},
            "period_labels": {
                "2025": "As at 31 December 2025",
                "2024": "As at 31 December 2024",
            },
            "currency": "NZD",
        },
        {
            "statement": "pnl",
            "canonical_key": "ebitda",
            "values": {"2025": 51_689, "2024": 46_549},
            "period_labels": {
                "2025": "For the year ended 31 December 2025",
                "2024": "For the year ended 31 December 2024",
            },
            "currency": "NZD",
        },
        {
            "statement": "cf",
            "canonical_key": "operating_cashflow",
            "values": {"2025": 39_492, "2024": 35_887},
            "period_labels": {
                "2025": "For the year ended 31 December 2025",
                "2024": "For the year ended 31 December 2024",
            },
            "currency": "NZD",
        },
    ])

    cash = next(metric for metric in model["metrics"] if metric["key"] == "cash")
    assert model["periods"] == ["ASAT:2024-01-01", "FY2024", "FY2025"]
    assert model["period_labels"]["ASAT:2024-01-01"] == "As at 1 January 2024"
    assert cash["values"] == {
        "ASAT:2024-01-01": 24670.0,
        "FY2024": 28825.0,
        "FY2025": 32055.0,
    }


def test_pre_tax_bridge_adds_depreciation_and_net_interest_without_double_counting_tax():
    result = derive_ebitda_values(_rows(pbt=150000, net_profit=108000, tax=-42000, depreciation=-30000, interest_expense=-12000, interest_income=2000))
    assert result["FY2026"] == 190000


def test_net_profit_bridge_includes_tax_and_retains_loss_sign():
    assert derive_ebitda_values(_rows(net_profit=-50000, tax=0, interest_expense=0, depreciation=-10000))["FY2026"] == -40000
    assert derive_ebitda_values(_rows(net_profit=72000, tax=-28000, interest_expense=0, depreciation=-10000))["FY2026"] == 110000
    assert derive_ebitda_values(_rows(net_profit=100000, tax=-20000, total_taxation_adjustments=-30000, interest_expense=0, depreciation=-10000))["FY2026"] == 140000


def test_net_profit_bridge_stays_unavailable_when_tax_input_is_missing():
    result = derive_ebitda_values(
        _rows(net_profit=100000, depreciation=-10000, interest_expense=-5000)
    )
    assert result == {}


def test_net_profit_bridge_subtracts_an_explicit_tax_benefit_from_pre_tax_profit():
    from ingestion import _normalize_signs

    parsed = rule_based_extract(["""Statement of Financial Performance
    NZD, whole dollars
    Year ended 31 March 2026
    Revenue 1000
    Income tax benefit 10
    Net profit after tax 110
    Depreciation 10
    Interest expense 0
    """])

    result = derive_ebitda_values(_normalize_signs(parsed["rows"]))

    # NP includes the $10 tax benefit: PBT is $100 and EBITDA is $110.
    assert result == {"2026": 110.0}


def test_positive_explicit_tax_expense_stays_an_expense_after_normalisation():
    from ingestion import _normalize_signs

    parsed = rule_based_extract(["""Statement of Financial Performance
    NZD, whole dollars
    Year ended 31 March 2026
    Revenue 300000
    Income tax expense 20000
    Net profit after tax 80000
    Depreciation 10000
    Interest expense 0
    """])

    assert derive_ebitda_values(_normalize_signs(parsed["rows"])) == {"2026": 110000.0}


def test_normalised_generic_positive_tax_does_not_become_an_assumed_expense():
    from ingestion import _normalize_signs

    parsed = rule_based_extract(["""Statement of Financial Performance
    NZD, whole dollars
    Year ended 31 March 2026
    Revenue 300000
    Tax 10000
    Net profit after tax 110000
    Depreciation 10000
    Interest expense 0
    """])

    assert derive_ebitda_values(_normalize_signs(parsed["rows"])) == {}


def test_grouped_earnings_bridge_uses_source_tax_direction_and_withholds_ambiguous_labels():
    grouped = [
        {"statement": "pnl", "canonical_key": "net_profit", "values": {"FY2026": 110},
         "source_labels": {"FY2026": "Net profit after tax"}},
        {"statement": "pnl", "canonical_key": "tax", "values": {"FY2026": 10},
         "source_labels": {"FY2026": "Income tax benefit"}},
        {"statement": "pnl", "canonical_key": "interest_expense", "values": {"FY2026": 0}},
        {"statement": "pnl", "canonical_key": "depreciation", "values": {"FY2026": 10}},
    ]

    assert derive_ebitda_values(grouped) == {"FY2026": 110.0}

    grouped[1]["source_labels"]["FY2026"] = "Tax"
    assert derive_ebitda_values(grouped) == {}

    grouped[1]["source_labels"]["FY2026"] = "Income tax expense / benefit"
    assert derive_ebitda_values(grouped) == {}


def test_pre_tax_profit_bridge_stays_unavailable_when_finance_cost_is_missing():
    result = derive_ebitda_values(
        _rows(pbt=100000, depreciation=-10000)
    )
    assert result == {}


def test_compilation_account_interest_labels_complete_the_period_specific_ebitda_bridge():
    parsed = rule_based_extract(["""Statement of Financial Performance
    NOTES 2025 % 2024 %
    Interest Received 10 0% 83 0%
    Depreciation 119,481 2% 129,080 2%
    Interest - IRD 19 0% 12 0%
    Net Profit (Loss) Before Taxation 288,028 5% 355,671 6%
    """])

    assert derive_ebitda_values(parsed["rows"]) == {
        "2025": 407_518.0,
        "2024": 484_680.0,
    }


def test_operating_profit_bridge_stays_unavailable_when_depreciation_is_missing():
    assert derive_ebitda_values(_rows(ebit=100000)) == {}


@pytest.mark.parametrize("reported_ebitda", [None, 90_000])
def test_historical_model_explains_withheld_ebitda_bridge_for_different_year_ends(
    reported_ebitda,
):
    march = "Year ended 31 March 2025"
    june = "Year ended 30 June 2025"
    rows = [
        {"statement": "pnl", "row_key": "pbt", "period": "FY2025", "period_label": march, "value": 100_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "interest_expense", "period": "FY2025", "period_label": march, "value": 10_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "depreciation", "period": "FY2025", "period_label": june, "value": -20_000, "currency": "NZD"},
    ]
    if reported_ebitda is not None:
        rows.append({
            "statement": "pnl", "row_key": "ebitda", "period": "FY2025",
            "period_label": march, "value": reported_ebitda, "currency": "NZD",
        })

    model = build_balance_sheet_cash_flow_model(rows)

    warning = next(
        message for message in model["warnings"]
        if "PBT bridge was withheld" in message or "not calculated from the PBT bridge" in message
    )
    assert march in warning
    assert june in warning
    assert ("reported EBITDA was retained" in warning) is (reported_ebitda is not None)


def test_stated_zero_and_negative_ebitda_are_not_replaced_or_made_positive():
    for reported in [0, -50000]:
        assert derive_ebitda_values(_rows(ebitda=reported, net_profit=5000, depreciation=1000))["FY2026"] == reported


def test_ebitda_bridge_accepts_flat_reconciled_rows():
    rows = [
        {"statement": "pnl", "row_key": "pbt", "period": "FY25", "value": 150_000},
        {"statement": "pnl", "row_key": "interest_expense", "period": "FY25", "value": -12_000},
        {"statement": "pnl", "row_key": "depreciation", "period": "FY25", "value": -30_000},
    ]

    assert derive_ebitda_values(rows) == {"FY25": 192_000.0}


def test_ebitda_bridge_uses_aligned_supporting_cash_flow_reconciliation_d_and_a():
    rows = [
        {"statement": "pnl", "row_key": "ebit", "period": "FY2025",
         "period_label": "Year ended 31 March 2025", "value": 100_000, "currency": "NZD"},
        {"statement": "cf", "row_key": "depreciation_addback", "period": "FY2025",
         "period_label": "2025", "value": 12_000, "currency": "NZD",
         "raw_label": "Depreciation; Amortisation"},
    ]
    warnings = []

    assert derive_ebitda_values(rows, warnings=warnings) == {"FY2025": 112_000.0}
    assert any("supporting cash-flow reconciliation" in warning for warning in warnings)
    assert any("not reported as a P&L subtotal" in warning for warning in warnings)


@pytest.mark.parametrize(
    ("currency", "source_period"),
    [
        ("USD", "Year ended 31 March 2025"),
        ("NZD", "Year ended 30 June 2025"),
    ],
)
def test_ebitda_bridge_withholds_cash_flow_note_d_and_a_for_currency_or_period_mismatch(
    currency, source_period,
):
    rows = [
        {"statement": "pnl", "row_key": "ebit", "period": "FY2025",
         "period_label": "Year ended 31 March 2025", "value": 100_000, "currency": "NZD"},
        {"statement": "cf", "row_key": "depreciation_addback", "period": "FY2025",
         "period_label": source_period, "value": 12_000, "currency": currency},
    ]

    assert derive_ebitda_values(rows) == {}


def test_ebitda_bridge_prefers_p_and_l_depreciation_over_supporting_note():
    rows = [
        {"statement": "pnl", "row_key": "ebit", "period": "FY2025",
         "period_label": "Year ended 31 March 2025", "value": 100_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "depreciation", "period": "FY2025",
         "period_label": "Year ended 31 March 2025", "value": -8_000, "currency": "NZD"},
        {"statement": "cf", "row_key": "depreciation_addback", "period": "FY2025",
         "period_label": "2025", "value": 12_000, "currency": "NZD"},
    ]

    assert derive_ebitda_values(rows) == {"FY2025": 108_000.0}


def test_ebitda_bridge_withholds_calculation_when_profit_before_tax_aliases_conflict():
    rows = [
        {"statement": "pnl", "row_key": "pbt", "period": "FY25", "value": 150_000, "currency": "NZD", "period_label": "Year ended 31 March 2025"},
        {"statement": "pnl", "row_key": "profit_before_tax", "period": "FY25", "value": 50_000, "currency": "NZD", "period_label": "Year ended 31 March 2025"},
        {"statement": "pnl", "row_key": "interest_expense", "period": "FY25", "value": -12_000, "currency": "NZD", "period_label": "Year ended 31 March 2025"},
        {"statement": "pnl", "row_key": "depreciation", "period": "FY25", "value": -30_000, "currency": "NZD", "period_label": "Year ended 31 March 2025"},
    ]
    warnings = []

    assert derive_ebitda_values(rows, warnings=warnings) == {}
    assert any("profit before tax captions conflict (values)" in warning for warning in warnings)


def test_ebitda_bridge_withholds_calculation_when_ebit_aliases_conflict():
    rows = [
        {"statement": "pnl", "row_key": "ebit", "period": "FY25", "value": 150_000, "currency": "NZD", "period_label": "Year ended 31 March 2025"},
        {"statement": "pnl", "row_key": "operating_profit", "period": "FY25", "value": 50_000, "currency": "NZD", "period_label": "Year ended 31 March 2025"},
        {"statement": "pnl", "row_key": "depreciation", "period": "FY25", "value": -30_000, "currency": "NZD", "period_label": "Year ended 31 March 2025"},
    ]
    warnings = []

    assert derive_ebitda_values(rows, warnings=warnings) == {}
    assert any("operating profit / EBIT captions conflict (values)" in warning for warning in warnings)


def test_ebitda_bridge_rejects_mixed_currency_components_and_interest_income():
    rows = [
        {"statement": "pnl", "row_key": "pbt", "period": "FY25", "value": 150_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "interest_expense", "period": "FY25", "value": -12_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "depreciation", "period": "FY25", "value": -30_000, "currency": "USD"},
    ]
    assert derive_ebitda_values(rows) == {}

    rows[2]["currency"] = "NZD"
    rows.append({
        "statement": "pnl", "row_key": "interest_income", "period": "FY25", "value": 2_000, "currency": "USD"
    })
    assert derive_ebitda_values(rows) == {}

    rows[-1]["currency"] = "NZD"
    assert derive_ebitda_values(rows) == {"FY25": 190_000.0}


def test_ebitda_bridge_does_not_combine_different_source_periods_with_same_fiscal_year():
    rows = [
        {"statement": "pnl", "row_key": "pbt", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 150_000},
        {"statement": "pnl", "row_key": "interest_expense", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": -12_000},
        {"statement": "pnl", "row_key": "depreciation", "period": "FY2025", "period_label": "Quarter ended 31 March 2025", "value": -30_000},
    ]

    assert derive_ebitda_values(rows) == {}


def test_balance_sheet_cash_flow_model_calculates_period_matched_metrics():
    rows = [
        {"statement": "bs", "row_key": "total_current_assets", "period": "FY25", "value": 200_000},
        {"statement": "bs", "row_key": "total_current_liab", "period": "FY25", "value": 100_000},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY25", "value": 20_000},
        {"statement": "bs", "row_key": "short_term_debt", "period": "FY25", "value": 30_000},
        {"statement": "bs", "row_key": "long_term_debt", "period": "FY25", "value": 90_000},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY25", "value": 50_000},
        {"statement": "cf", "row_key": "operating_cashflow", "period": "FY25", "value": 60_000},
        {"statement": "cf", "row_key": "investing_cashflow", "period": "FY25", "value": -10_000},
    ]

    model = build_balance_sheet_cash_flow_model(rows)
    metrics = {item["key"]: item for item in model["metrics"]}

    assert model["periods"] == ["FY2025"]
    assert metrics["working_capital"]["values"]["FY2025"] == 100_000
    assert metrics["cash_ratio"]["values"]["FY2025"] == 0.2
    assert metrics["gross_debt"]["values"]["FY2025"] == 120_000
    assert metrics["net_debt"]["values"]["FY2025"] == 100_000
    assert metrics["net_debt"]["currencies"]["FY2025"] is None
    assert metrics["gross_debt_to_ebitda"]["values"]["FY2025"] == 2.4
    assert metrics["net_debt_to_ebitda"]["values"]["FY2025"] == 2.0
    assert metrics["operating_plus_investing_cash_flow"]["values"]["FY2025"] == 50_000
    assert metrics["operating_cash_flow_to_ebitda"]["values"]["FY2025"] == 1.2


def test_balance_sheet_cash_flow_model_withholds_conflicting_balance_sheet_aliases():
    rows = [
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 80_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "cash", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 20_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "total_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 150_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "borrowings", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 95_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 50_000, "currency": "NZD"},
    ]

    model = build_balance_sheet_cash_flow_model(rows)
    metrics = {item["key"]: item for item in model["metrics"]}

    for key in ("cash", "gross_debt", "net_debt", "gross_debt_to_ebitda", "net_debt_to_ebitda"):
        assert metrics[key]["values"]["FY2025"] is None
        assert metrics[key]["statuses"]["FY2025"] == "source_conflict"
    assert any("cash" in warning.lower() and "aliases" in warning.lower() for warning in model["warnings"])
    assert any("debt" in warning.lower() and "aliases" in warning.lower() for warning in model["warnings"])


@pytest.mark.parametrize("reverse", [False, True])
def test_historical_metrics_withhold_conflicting_same_key_lines(reverse):
    rows = [
        {"statement": "bs", "row_key": "cash", "period": "FY2025", "value": 80},
        {"statement": "bs", "row_key": "cash", "period": "2025", "value": 20},
        {"statement": "bs", "row_key": "total_debt", "period": "FY2025", "value": 100},
        {"statement": "cf", "row_key": "operating_cashflow", "period": "FY2025", "value": 50},
        {"statement": "cf", "row_key": "operating_cashflow", "period": "2025", "value": 90},
        {"statement": "cf", "row_key": "investing_cashflow", "period": "FY2025", "value": -10},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 40},
    ]
    model = build_balance_sheet_cash_flow_model(list(reversed(rows)) if reverse else rows)
    metrics = {item["key"]: item for item in model["metrics"]}
    for key in ("cash", "net_debt", "net_debt_to_ebitda", "operating_cash_flow",
                "operating_plus_investing_cash_flow", "operating_cash_flow_to_ebitda"):
        assert metrics[key]["values"]["FY2025"] is None
        assert metrics[key]["statuses"]["FY2025"] == "source_conflict"
    assert metrics["gross_debt"]["values"]["FY2025"] == 100
    assert any("duplicate operating_cashflow" in warning for warning in model["warnings"])


def test_historical_leverage_does_not_use_conflicting_normalized_ebitda():
    model = build_balance_sheet_cash_flow_model([
        {"statement": "bs", "row_key": "total_debt", "period": "FY2025", "value": 100},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "value": 20},
        {"statement": "pnl", "row_key": "ebitda", "period": "2025", "value": 40},
    ])
    metrics = {item["key"]: item for item in model["metrics"]}
    assert metrics["gross_debt_to_ebitda"]["values"]["FY2025"] is None
    assert any("duplicate ebitda" in warning for warning in model["warnings"])


def test_historical_leverage_withholds_conflicting_normalized_cash_flow_addbacks():
    model = build_balance_sheet_cash_flow_model([
        {"statement": "bs", "row_key": "total_debt", "period": "FY2025", "value": 100},
        {"statement": "pnl", "row_key": "ebit", "period": "FY2025", "value": 20},
        {"statement": "cf", "row_key": "depreciation_addback", "period": "FY2025", "value": 10},
        {"statement": "cf", "row_key": "depreciation_addback", "period": "2025", "value": 30},
    ])
    metrics = {item["key"]: item for item in model["metrics"]}
    assert metrics["gross_debt_to_ebitda"]["values"]["FY2025"] is None
    assert any("duplicate depreciation_addback" in warning for warning in model["warnings"])


def test_balance_sheet_cash_flow_model_keeps_matching_balance_sheet_aliases():
    rows = [
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 80_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "cash", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 80_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "total_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 150_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "borrowings", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 150_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 50_000, "currency": "NZD"},
    ]

    model = build_balance_sheet_cash_flow_model(rows)
    metrics = {item["key"]: item for item in model["metrics"]}

    assert metrics["cash"]["values"]["FY2025"] == 80_000
    assert metrics["gross_debt"]["values"]["FY2025"] == 150_000
    assert metrics["net_debt"]["values"]["FY2025"] == 70_000
    assert not any("aliases" in warning.lower() for warning in model["warnings"])


def test_balance_sheet_cash_flow_model_withholds_debt_metrics_when_total_differs_from_components():
    rows = [
        {"statement": "bs", "row_key": "total_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 120_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "short_term_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": -30_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "long_term_debt", "period": "FY2025", "period_label": "As at 31 March 2025", "value": -100_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": "As at 31 March 2025", "value": 10_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": "Year ended 31 March 2025", "value": 50_000, "currency": "NZD"},
    ]

    model = build_balance_sheet_cash_flow_model(rows)
    metrics = {item["key"]: item for item in model["metrics"]}

    for key in ("gross_debt", "net_debt", "gross_debt_to_ebitda", "net_debt_to_ebitda"):
        assert metrics[key]["values"]["FY2025"] is None
        assert metrics[key]["statuses"]["FY2025"] == "source_conflict"
    assert metrics["cash"]["values"]["FY2025"] == 10_000
    assert any("reported total debt and current/non-current debt components differ" in warning.lower()
               for warning in model["warnings"])


def test_balance_sheet_cash_flow_model_does_not_fill_missing_lines_or_cross_periods():
    rows = [
        {"statement": "bs", "row_key": "total_current_assets", "period": "FY25", "value": 100_000},
        {"statement": "bs", "row_key": "short_term_debt", "period": "FY25", "value": 30_000},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY25", "value": 5_000},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY24", "value": 50_000},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY25", "value": 0},
        {"statement": "cf", "row_key": "operating_cashflow", "period": "FY25", "value": 10_000},
    ]

    model = build_balance_sheet_cash_flow_model(rows)
    metrics = {item["key"]: item for item in model["metrics"]}

    assert metrics["gross_debt"]["values"]["FY2025"] is None
    assert metrics["net_debt"]["values"]["FY2025"] is None
    assert metrics["operating_cash_flow_to_ebitda"]["values"]["FY2025"] is None
    assert metrics["operating_cash_flow_to_ebitda"]["statuses"]["FY2025"] == "not_meaningful"
    assert metrics["working_capital"]["values"]["FY2025"] is None


def test_balance_sheet_cash_flow_model_withholds_cross_currency_calculations():
    rows = [
        {"statement": "bs", "row_key": "total_current_assets", "period": "FY25", "value": 200_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "total_current_liab", "period": "FY25", "value": 100_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY25", "value": 20_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "short_term_debt", "period": "FY25", "value": 30_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "long_term_debt", "period": "FY25", "value": 90_000, "currency": "USD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY25", "value": 50_000, "currency": "USD"},
        {"statement": "cf", "row_key": "operating_cashflow", "period": "FY25", "value": 60_000, "currency": "NZD"},
        {"statement": "cf", "row_key": "investing_cashflow", "period": "FY25", "value": -10_000, "currency": "USD"},
    ]

    model = build_balance_sheet_cash_flow_model(rows)
    metrics = {item["key"]: item for item in model["metrics"]}

    assert metrics["working_capital"]["values"]["FY2025"] == 100_000
    assert metrics["cash"]["currencies"]["FY2025"] == "NZD"
    assert metrics["gross_debt"]["values"]["FY2025"] is None
    assert metrics["gross_debt"]["statuses"]["FY2025"] == "currency_mismatch"
    assert metrics["net_debt"]["values"]["FY2025"] is None
    assert metrics["operating_plus_investing_cash_flow"]["values"]["FY2025"] is None
    assert metrics["operating_plus_investing_cash_flow"]["statuses"]["FY2025"] == "currency_mismatch"
    assert metrics["operating_cash_flow_to_ebitda"]["statuses"]["FY2025"] == "currency_mismatch"
    assert any(
        "Interest-bearing debt was not calculated because the source currencies differ (NZD, USD)"
        in warning for warning in model["warnings"]
    )
    assert any(
        "Operating + investing cash flow was not calculated because the source currencies differ (NZD, USD)"
        in warning for warning in model["warnings"]
    )


def test_balance_sheet_cash_flow_model_explains_unidentified_currency_inputs():
    rows = [
        {"statement": "bs", "row_key": "total_current_assets", "period": "FY25", "value": 200_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "total_current_liab", "period": "FY25", "value": 100_000, "currency": None},
    ]

    model = build_balance_sheet_cash_flow_model(rows)
    working_capital = next(
        metric for metric in model["metrics"] if metric["key"] == "working_capital"
    )

    assert working_capital["values"]["FY2025"] is None
    assert working_capital["statuses"]["FY2025"] == "currency_unidentified"
    assert any(
        "Net working capital was not calculated because the currency is not identified for every input"
        in warning for warning in model["warnings"]
    )


def test_balance_sheet_cash_flow_model_infers_currency_for_derived_ebitda_row():
    annual = "Year ended 31 March 2025"
    year_end = "As at 31 March 2025"
    rows = [
        {"statement": "pnl", "row_key": "revenue", "period": "FY2025", "period_label": annual, "value": 300_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": annual, "value": 50_000, "currency": None},
        {"statement": "bs", "row_key": "total_debt", "period": "FY2025", "period_label": year_end, "value": 120_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": year_end, "value": 20_000, "currency": "NZD"},
        {"statement": "cf", "row_key": "operating_cashflow", "period": "FY2025", "period_label": annual, "value": 30_000, "currency": "NZD"},
    ]

    metrics = {
        item["key"]: item
        for item in build_balance_sheet_cash_flow_model(rows)["metrics"]
    }

    assert metrics["gross_debt_to_ebitda"]["values"]["FY2025"] == 2.4
    assert metrics["net_debt_to_ebitda"]["values"]["FY2025"] == 2.0
    assert metrics["operating_cash_flow_to_ebitda"]["values"]["FY2025"] == 0.6


def test_balance_sheet_cash_flow_model_reads_currency_by_period_from_grouped_rows():
    rows = [
        {"statement": "bs", "canonical_key": "total_current_assets", "values": {"FY25": 200_000}, "currencies": {"FY25": "NZD"}},
        {"statement": "bs", "canonical_key": "total_current_liab", "values": {"FY25": 100_000}, "currencies": {"FY25": "USD"}},
    ]
    model = build_balance_sheet_cash_flow_model(rows)
    metrics = {item["key"]: item for item in model["metrics"]}
    assert metrics["working_capital"]["values"]["FY2025"] is None


def test_cash_flow_model_withholds_quarterly_cash_flow_to_annual_ebitda_ratio():
    quarter = "Quarter ended 31 March 2025"
    annual = "Year ended 31 March 2025"
    model = build_balance_sheet_cash_flow_model([
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": annual, "value": 200_000, "currency": "NZD"},
        {"statement": "cf", "row_key": "operating_cashflow", "period": "FY2025", "period_label": quarter, "value": 100_000, "currency": "NZD"},
        {"statement": "cf", "row_key": "investing_cashflow", "period": "FY2025", "period_label": quarter, "value": -35_000, "currency": "NZD"},
    ])
    metrics = {item["key"]: item for item in model["metrics"]}

    assert metrics["operating_cash_flow"]["values"]["FY2025"] == 100_000
    assert metrics["operating_plus_investing_cash_flow"]["values"]["FY2025"] == 65_000
    assert metrics["operating_cash_flow_to_ebitda"]["values"]["FY2025"] is None
    assert metrics["operating_cash_flow_to_ebitda"]["statuses"]["FY2025"] == "period_mismatch"
    assert model["period_labels"]["FY2025"] == "FY2025 (mixed source periods)"
    assert any("Operating cash flow / EBITDA was not calculated" in warning for warning in model["warnings"])


def test_balance_sheet_leverage_uses_same_statement_end_date_as_annual_ebitda():
    balance_sheet_date = "As at 31 December 2025"
    income_statement_date = "Year ended 31 March 2025"
    model = build_balance_sheet_cash_flow_model([
        {"statement": "bs", "row_key": "total_debt", "period": "FY2025", "period_label": balance_sheet_date, "value": 100_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "period_label": balance_sheet_date, "value": 20_000, "currency": "NZD"},
        {"statement": "pnl", "row_key": "ebitda", "period": "FY2025", "period_label": income_statement_date, "value": 200_000, "currency": "NZD"},
    ])
    metrics = {item["key"]: item for item in model["metrics"]}

    assert metrics["gross_debt"]["values"]["FY2025"] == 100_000
    assert metrics["net_debt"]["values"]["FY2025"] == 80_000
    assert metrics["gross_debt_to_ebitda"]["values"]["FY2025"] is None
    assert metrics["gross_debt_to_ebitda"]["statuses"]["FY2025"] == "period_mismatch"
    assert metrics["net_debt_to_ebitda"]["values"]["FY2025"] is None


def test_unclassified_debt_component_adds_to_separately_stated_current_debt():
    model = build_balance_sheet_cash_flow_model([
        {"statement": "bs", "row_key": "cash_and_bank", "period": "FY2025", "value": 80_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "short_term_debt", "period": "FY2025", "value": 100_000, "currency": "NZD"},
        {"statement": "bs", "row_key": "debt_maturity_unspecified", "period": "FY2025", "value": 0, "currency": "NZD"},
    ])
    metrics = {item["key"]: item for item in model["metrics"]}

    assert metrics["gross_debt"]["values"]["FY2025"] == 100_000
    assert metrics["net_debt"]["values"]["FY2025"] == 20_000


def test_financial_model_unpacks_compatible_extractor_mixed_period_label():
    model = build_balance_sheet_cash_flow_model([
        {
            "statement": "pnl",
            "canonical_key": "ebitda",
            "values": {"FY2025": 1_000_000},
            "period_labels": {
                "FY2025": "Mixed source periods: 2025; For the year ended 31 March 2025"
            },
        }
    ])

    assert model["period_labels"]["FY2025"] == "For the year ended 31 March 2025"


def test_pbt_ebitda_bridge_is_withheld_for_separate_finance_income_or_gain():
    for adjustment in ("finance_income", "other_finance_gain_loss"):
        rows = [
            {"statement": "pnl", "canonical_key": "pbt", "period": "FY2025", "value": 100_000},
            {"statement": "pnl", "canonical_key": "interest_expense", "period": "FY2025", "value": -10_000},
            {"statement": "pnl", "canonical_key": "depreciation", "period": "FY2025", "value": 5_000},
            {"statement": "pnl", "canonical_key": adjustment, "period": "FY2025", "value": 2_000},
        ]
        warnings = []

        assert derive_ebitda_values(rows, warnings=warnings) == {}
        assert any("separate" in warning.lower() for warning in warnings)
