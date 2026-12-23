import pytest

from financial_metrics import build_balance_sheet_cash_flow_model
from historical_movements import historical_movements


def metric(key="cash", before=100, after=125, currencies=("NZD", "NZD"), statuses=("available", "available")):
    return {"key": key, "label": key, "kind": "amount", "values": {"a": before, "b": after},
            "currencies": dict(zip(("a", "b"), currencies)), "statuses": dict(zip(("a", "b"), statuses))}


LABELS = {"a": "Year ended 31 March 2024", "b": "Year ended 31 March 2025"}


def source_labels(labels):
    return {key: {period: {label} for period, label in labels.items()}
            for key in ("cash", "net_debt", "gross_debt", "operating_cash_flow")}


def test_annual_movement_preserves_sign_and_withholds_undefined_percentages():
    result = historical_movements(["b", "a"], LABELS, [metric(), metric("net_debt", -10, 5),
                                 metric("operating_cash_flow", 100, -20), metric("gross_debt", 0, 10)], source_labels(LABELS))
    assert result["status"] == "available"
    assert result["previous_label"] == LABELS["a"]
    assert [(row["change"], row["change_pct"]) for row in result["rows"]] == [
        (25, 25), (15, None), (-120, None), (10, None)]


@pytest.mark.parametrize("labels", [
    {"a": "FY2024", "b": "FY2025"},
    {"a": "As at 31 March 2023", "b": "As at 31 March 2025"},
    {"a": "As at 30 March 2024", "b": "As at 31 March 2025"},
    {"a": "Year ended 31 March 2024", "b": "Six months ended 31 March 2025"},
])
def test_cash_flow_requires_adjacent_dated_annual_periods(labels):
    assert historical_movements(["a", "b"], labels, [metric("operating_cash_flow")], source_labels(labels))["rows"] == []


@pytest.mark.parametrize("item", [metric(currencies=("NZD", "USD")), metric(currencies=(None, None)),
                                 metric(statuses=("available", "source_conflict")), metric(after=None)])
def test_unchecked_or_different_currency_values_are_not_compared(item):
    assert historical_movements(["a", "b"], LABELS, [item], source_labels(LABELS))["status"] == "not_comparable"


def test_dated_balance_snapshots_and_leap_month_end():
    labels = {"a": "As at 28 February 2023", "b": "As at 29 February 2024"}
    result = historical_movements(["a", "b"], labels, [metric(), metric("operating_cash_flow")], source_labels(labels))
    assert [row["key"] for row in result["rows"]] == ["cash"]


def test_annual_balance_labels_do_not_override_interim_cash_flow():
    sources = source_labels(LABELS)
    sources["operating_cash_flow"]["b"] = {"Six months ended 31 March 2025"}
    result = historical_movements(["a", "b"], LABELS, [metric(), metric("operating_cash_flow")], sources)
    assert [row["key"] for row in result["rows"]] == ["cash"]


def income_rows():
    return [
        {"statement": "pnl", "row_key": key, "period": f"FY{year}",
         "period_label": f"Year ended 31 March {year}", "value": value,
         "currency": "NZD", "document_id": 1}
        for key, values in (("revenue", (100, 120)), ("ebitda", (-10, 5)))
        for year, value in zip((2024, 2025), values)
    ]


def test_reported_income_movements_use_annual_source_values():
    result = build_balance_sheet_cash_flow_model(income_rows())["annual_movements"]
    rows = {row["key"]: row for row in result["rows"]}
    assert rows["revenue"]["change_pct"] == 20
    assert rows["reported_ebitda"]["change"] == 15
    assert rows["reported_ebitda"]["change_pct"] is None


def test_year_only_income_comparative_can_share_a_dated_balance_sheet_schedule():
    rows = income_rows()
    rows[0]["period_label"] = "2024"
    rows.extend({"statement": "bs", "row_key": "cash_and_bank", "period": f"FY{year}",
                 "period_label": f"As at 31 March {year}", "value": 100, "currency": "NZD", "document_id": 2}
                for year in (2024, 2025))
    result = build_balance_sheet_cash_flow_model(rows)["annual_movements"]
    assert result["basis"] == "reported_year_comparative"
    assert {row["key"] for row in result["rows"]} >= {"revenue", "cash"}
    rows[0]["document_id"] = 3
    result = build_balance_sheet_cash_flow_model(rows)["annual_movements"]
    assert "revenue" not in {row["key"] for row in result["rows"]}


@pytest.mark.parametrize("alteration", ["interim", "currency", "alias", "source", "duplicate"])
def test_income_movements_withhold_conflicting_or_interim_values(alteration):
    rows = income_rows()
    if alteration == "interim":
        rows[1]["period_label"] = "Six months ended 31 March 2025"
    elif alteration == "currency":
        rows[1]["currency"] = "USD"
    elif alteration == "alias":
        rows.append({**rows[1], "row_key": "sales", "value": 121})
    elif alteration == "source":
        rows.append({**rows[1], "row_key": "sales", "document_id": 2})
    else:
        rows.append({**rows[1], "value": 121})
    result = build_balance_sheet_cash_flow_model(rows)["annual_movements"]
    assert "revenue" not in {row["key"] for row in result["rows"]}


def test_checked_model_supplies_movements_from_real_statement_rows():
    rows = [{"statement": "bs", "row_key": "cash_and_bank", "period": f"FY{year}",
             "period_label": f"As at 31 March {year}", "value": value, "currency": "NZD",
             "document_id": 1, "source_filename": "accounts.pdf"}
            for year, value in ((2024, 100), (2025, 125))]
    result = build_balance_sheet_cash_flow_model(rows)["annual_movements"]
    assert result["rows"][0]["key"] == "cash"
    assert result["rows"][0]["change"] == 25


def test_model_checks_each_statement_cutoff_instead_of_borrowing_other_labels():
    rows = []
    for year in (2024, 2025):
        for statement, key, label in (
            ("bs", "cash_and_bank", f"As at 31 March {year}"),
            ("cf", "operating_cashflow", f"Six months ended 31 March {year}"),
            ("pnl", "revenue", f"Year ended 31 March {year}"),
        ):
            rows.append({"statement": statement, "row_key": key, "period": f"FY{year}",
                         "period_label": label, "value": 100 + year, "currency": "NZD", "document_id": 1})
    result = build_balance_sheet_cash_flow_model(rows)["annual_movements"]
    assert not any(row["key"] == "operating_cash_flow" for row in result["rows"])


def test_year_only_comparative_requires_same_document_and_keeps_original_label():
    labels = {"FY2025": "FY2025", "FY2026": "Year ended 31 March 2026"}
    rows = [{"statement": "cf", "row_key": "operating_cashflow", "period": year,
             "period_label": label, "value": value, "currency": "NZD", "document_id": 7}
            for (year, label), value in zip(labels.items(), (100, 120))]
    result = build_balance_sheet_cash_flow_model(rows)["annual_movements"]
    assert result["basis"] == "reported_year_comparative"
    assert result["previous_label"] == "FY2025"
    assert result["rows"][0]["change_pct"] == 20
    rows[0]["document_id"] = 8
    assert build_balance_sheet_cash_flow_model(rows)["annual_movements"]["rows"] == []
    rows[0]["document_id"] = None
    assert build_balance_sheet_cash_flow_model(rows)["annual_movements"]["rows"] == []
    rows[0].update(document_id=7, period_label="Six months ended 31 March 2025")
    assert build_balance_sheet_cash_flow_model(rows)["annual_movements"]["rows"] == []


def test_mixed_source_periods_are_not_treated_as_a_single_cutoff():
    labels = {**LABELS, "b": "Mixed source periods: Year ended 31 March 2025; Six months ended 31 March 2025"}
    assert historical_movements(["a", "b"], labels, [metric()], source_labels(labels))["rows"] == []
