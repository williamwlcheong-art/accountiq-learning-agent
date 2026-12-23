import os
import stat

import pytest

from scripts.verify_accounts_to_reports import (
    assert_market_report_basis,
    assert_report_table_expectations,
    apply_source_confirmations,
    assert_financial_tieouts,
    assert_private_beta_selection,
    assert_report_expectations,
    assert_source_review_expectations,
    assert_scenario_source_bindings,
    _private_output_permissions,
)


@pytest.mark.parametrize("report_type,section", [
    ("valuation_advisory", "market_position"),
    ("bank_credit_paper", "industry_and_competitive_landscape"),
])
def test_market_report_basis_checks_vintage_trade_and_delivery(report_type, section):
    snapshot = {
        "snapshot_id": "test-vintage-r2", "as_of_date": "2026-12-21",
        "next_review_date": "2027-01-22",
        "macro_indicators": [{"id": "goods_trade_balance", "label": "Trade",
                              "value": -1234.5, "unit": "NZD million", "period": "November 2026"}],
    }
    content = {section: {
        "market_snapshot": {key: snapshot[key] for key in ("snapshot_id", "as_of_date", "next_review_date")},
        "table": {"rows": [["Trade", "-1,234.5 NZD million", "November 2026", "Context"]]},
    }}
    delivered = "test-vintage-\nr2 Trade -1,234.5 NZD million November 2026"
    assert assert_market_report_basis(content, report_type, snapshot, delivered)["trade_value"] == -1234.5
    with pytest.raises(RuntimeError, match="identifier missing"):
        assert_market_report_basis(content, report_type, snapshot, "older-vintage")
    with pytest.raises(RuntimeError, match="trade observation missing"):
        assert_market_report_basis(content, report_type, snapshot, delivered.replace("-1,234.5", "-1,200.0"))
    content[section]["market_snapshot"]["snapshot_id"] = "older-vintage"
    with pytest.raises(RuntimeError, match="snapshot mismatch"):
        assert_market_report_basis(content, report_type, snapshot)
    content[section]["market_snapshot"]["snapshot_id"] = snapshot["snapshot_id"]
    content[section]["table"]["rows"][0][2] = "October 2026"
    with pytest.raises(RuntimeError, match="trade observation"):
        assert_market_report_basis(content, report_type, snapshot)


def test_scenario_source_bindings_require_unique_finite_matching_rows():
    row = {"statement": "bs", "row_key": "cash", "period": "FY2026", "value": 80}
    term = {key: row[key] for key in ("statement", "row_key", "period")}
    case = {"financial_scenario": {"base": {"cash": 80}}, "scenario_source_bindings": {"cash": [term]}}
    assert_scenario_source_bindings({"rows": [row]}, case)
    for rows in ([], [row, row], [{**row, "value": 81}], [{**row, "value": float("nan")}]):
        with pytest.raises(RuntimeError, match="Scenario source binding"):
            assert_scenario_source_bindings({"rows": rows}, case)


def test_scenario_delivery_checks_require_headings_and_pdf_cells():
    case = {"financial_scenario": {}, "expected_scenario_pdf_text": ["Closing cash and bank NZD 100"]}
    headings = "Three-year indicative cash-flow scenario Selected balance-sheet scenario"
    assert_report_expectations(case, "valuation_advisory", headings, "report HTML")
    with pytest.raises(RuntimeError, match="Closing cash and bank"):
        assert_report_expectations(case, "valuation_advisory", headings, "report PDF")
    assert_report_expectations(case, "valuation_advisory", headings + " Closing cash and bank NZD 100", "report PDF")


@pytest.mark.parametrize("artifact", ["report HTML", "report PDF"])
def test_reverse_stress_delivery_is_required_only_when_requested(artifact):
    headings = "Three-year indicative cash-flow scenario Selected balance-sheet scenario"
    case = {"financial_scenario": {"include_reverse_stress": True}}
    with pytest.raises(RuntimeError, match="Cash reserve reverse stress"):
        assert_report_expectations(case, "bank_credit_paper", headings, artifact)
    assert_report_expectations(case, "bank_credit_paper", headings + " Cash reserve reverse stress", artifact)
    case["financial_scenario"]["include_reverse_stress"] = False
    assert_report_expectations(case, "bank_credit_paper", headings, artifact)


def test_compiled_table_tieouts_reject_missing_changed_or_duplicate_rows():
    content = {"financial_performance": {"table": {"rows": [["Revenue", "$10", "$20"]]}}}
    expected = {"financial_performance": {"Revenue": ["$10", "$20"]}}
    assert_report_table_expectations(content, expected)
    for rows in ([], [["Revenue", "$10", "$21"]], [["Revenue", "$10", "$20"]] * 2):
        with pytest.raises(RuntimeError, match="Report table tie-out failed"):
            assert_report_table_expectations({"financial_performance": {"table": {"rows": rows}}}, expected)


def test_verifier_output_permissions_are_private_even_under_permissive_umask(tmp_path):
    previous_umask = os.umask(0o022)
    try:
        with _private_output_permissions():
            output = tmp_path / "sensitive-verification"
            output.mkdir(mode=0o700)
            artifact = output / "report.json"
            artifact.write_text("synthetic sensitive data")
    finally:
        os.umask(previous_umask)

    assert stat.S_IMODE(output.stat().st_mode) == 0o700
    assert stat.S_IMODE(artifact.stat().st_mode) == 0o600


def test_real_account_verifier_handles_html_entities_and_pdf_table_text_order():
    case = {
        "expected_report_text": {
            "valuation_advisory": ["Trucking"],
        },
        "expected_html_text": {
            "valuation_advisory": ["A reviewer selected the published industry 'Trucking'."],
        },
        "expected_pdf_text": {
            "valuation_advisory": ["A reviewer selected", "broad proxy"],
        },
    }

    assert_report_expectations(
        case,
        "valuation_advisory",
        "<p>The valuation uses Trucking.</p>",
        "report content",
    )
    assert_report_expectations(
        case,
        "valuation_advisory",
        "<p>A reviewer selected the published industry &#x27;Trucking&#x27;. "
        "The valuation uses Trucking.</p>",
        "report HTML",
    )
    # PDF text extraction may interleave adjacent columns within a row, even
    # when the full sentence is visibly intact in the rendered table.
    assert_report_expectations(
        case,
        "valuation_advisory",
        "Trucking | A reviewer selected | supporting source | broad proxy",
        "report PDF",
    )


def test_real_account_verifier_rejects_forbidden_report_claims():
    case = {
        "forbidden_report_text": {
            "bank_credit_paper": ["appears supportable on the available screening calculations"],
        },
    }

    with pytest.raises(RuntimeError, match="contains forbidden bank_credit_paper text"):
        assert_report_expectations(
            case,
            "bank_credit_paper",
            "The facility appears supportable on the available screening calculations.",
            "report content",
        )


def test_account_replay_ties_source_period_page_currency_and_unit():
    row = {
        "statement": "pnl",
        "row_key": "revenue",
        "period": "FY2026",
        "period_label": "For the year ended 30 June 2026",
        "source_filename": "annual-report.pdf",
        "source_page": 33,
        "raw_label": "Revenue",
        "currency": "NZD",
        "value": 212_964_000,
    }
    assert_financial_tieouts({"rows": [row]}, [{
        "statement": "pnl",
        "row_key": "revenue",
        "period": "FY2026",
        "period_label": "For the year ended 30 June 2026",
        "source_filename": "annual-report.pdf",
        "source_page": 33,
        "raw_label": "Revenue",
        "currency": "NZD",
        "value": 212_964_000,
    }])
    assert_source_review_expectations(
        [{"filename": "annual-report.pdf", "currency": "NZD", "unit": "thousands"}],
        [{"filename": "annual-report.pdf", "currency": "NZD", "unit": "thousands"}],
    )


@pytest.mark.parametrize(
    ("review", "expected", "message"),
    [
        (
            {"rows": [{"statement": "pnl", "row_key": "revenue", "period": "FY2026", "value": 212964000, "source_page": None}]},
            [{"statement": "pnl", "row_key": "revenue", "period": "FY2026", "value": 212964000, "source_page": 33}],
            "source_page expected 33",
        ),
        (
            {"rows": [{"statement": "pnl", "row_key": "revenue", "period": "FY2026", "value": 212964000}]},
            [{"statement": "pnl", "row_key": "revenue", "period": "FY2026", "value": 212964000, "period_label": "Year ended 30 June 2026"}],
            "period_label expected",
        ),
    ],
)
def test_account_replay_rejects_missing_source_provenance(review, expected, message):
    with pytest.raises(RuntimeError, match=message):
        assert_financial_tieouts(review, expected)


def test_account_replay_rejects_wrong_source_unit():
    with pytest.raises(RuntimeError, match="unit expected 'thousands'"):
        assert_source_review_expectations(
            [{"filename": "annual-report.pdf", "currency": "NZD", "unit": "whole"}],
            [{"filename": "annual-report.pdf", "currency": "NZD", "unit": "thousands"}],
        )


def test_real_account_verifier_checks_private_beta_source_and_business_mapping():
    case = {
        "verify_beta_selection": True,
        "expected_private_beta": {
            "industry": "Business & Consumer Services",
            "dataset_id": "damodaran-2026-rest",
            "as_of_date": "2026-01-05",
            "geography": "Australia, NZ and Canada",
            "activity_phrase": "Vehicle Panelbeater and Paint",
        },
    }
    research = {
        "private_beta": {
            "industry": "Business & Consumer Services",
            "dataset_id": "damodaran-2026-rest",
            "as_of_date": "2026-01-05",
            "geography": "Australia, NZ and Canada",
            "total_unlevered_beta": 2.0,
            "market_unlevered_beta": 0.8,
            "market_correlation": 0.4,
            "source_provenance": {
                "beta": {
                    "filename": "totalbetaRest.xls",
                    "sha256": "a" * 64,
                    "sheet": "Industry Averages",
                    "as_of_date": "2026-01-05",
                },
            },
            "selection_evidence": [
                {"excerpt": "Nature of business: Vehicle Panelbeater and Paint."},
            ],
        },
    }

    assert_private_beta_selection(case, research)

    research["private_beta"]["market_correlation"] = 0.5
    with pytest.raises(RuntimeError, match="does not reconcile"):
        assert_private_beta_selection(case, research)


def test_source_verifier_applies_only_explicit_confirmations_and_records_them():
    class Client:
        def __init__(self):
            self.calls = []
            self.lines = {
                "filename": "statement.pdf",
                "currency": None,
                "currency_confirmation_allowed": True,
                "unit": None,
                "unit_confirmation_allowed": True,
            }

        def post(self, path, json):
            self.calls.append((path, json))
            key = "currency" if path.endswith("currency-confirmation") else "unit"
            self.lines[key] = json[key]
            return {"ok": True}

        def get(self, path):
            return self.lines

    client = Client()
    confirmed = apply_source_confirmations(
        client,
        17,
        client.lines.copy(),
        {"currency": "NZD", "unit": "whole"},
        lambda value: value,
    )

    assert client.calls == [
        ("/wizard/document/17/currency-confirmation", {"currency": "NZD"}),
        ("/wizard/document/17/unit-confirmation", {"unit": "whole"}),
    ]
    assert confirmed["currency"] == "NZD"
    assert confirmed["unit"] == "whole"


def test_source_verifier_rejects_confirmation_without_source_review_permission():
    lines = {
        "filename": "statement.pdf",
        "currency": None,
        "currency_confirmation_allowed": True,
        "unit": None,
        "unit_confirmation_allowed": False,
    }

    with pytest.raises(RuntimeError, match="Source review cannot confirm unit"):
        apply_source_confirmations(
            object(), 17, lines, {"unit": "whole"}, lambda value: value
        )


def test_source_verifier_never_overrides_explicitly_identified_units():
    with pytest.raises(RuntimeError, match="conflicts with identified unit"):
        apply_source_confirmations(
            object(),
            17,
            {
                "filename": "statement.pdf",
                "currency": "NZD",
                "unit": "thousands",
                "unit_confirmation_allowed": False,
            },
            {"unit": "whole"},
            lambda value: value,
        )
