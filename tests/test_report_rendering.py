"""Tests for professional PDF rendering helpers."""
from __future__ import annotations

import sys
from pathlib import Path

import pdfplumber
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.units import mm


BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from report_rendering import (
    _report_table,
    _right_aligned_pdf_columns,
    _running_header_label,
    _styles,
    dcf_value_build_visual,
    equity_bridge_visual,
    executive_valuation_highlights,
    financial_trend_visual,
    implied_multiple_reconciliation,
    market_chart_legend_label,
    normalised_ebitda_bridge_visual,
    report_display_date,
    report_generation_date,
    report_reference_code,
    sensitivity_spread_visual,
    split_historical_cash_flow_display_tables,
    valuation_method_selection,
    valuation_reader_guidance,
    valuation_range_visual,
    valuation_basis_of_preparation,
    wacc_build_visual,
    write_report_pdf,
)
from financial_scenario_report import build_financial_scenario_report_appendix


def test_report_reference_code_is_professional_and_stable():
    assert report_reference_code(42, "valuation_advisory") == "AIQ-VAL-000042"
    assert report_reference_code(42, "bank_credit_paper") == "AIQ-REP-000042"


def test_reader_guidance_does_not_treat_missing_comparables_as_market_support():
    sections = {"comparable_evidence": {"narrative": "No independent comparable-transaction evidence was retrieved.",
        "table": {"headers": ["Evidence", "Use", "Source"], "rows": [["No comparable transaction evidence retrieved",
        "The EV/EBITDA range is a documented model convention only; it is not independently corroborated market evidence.",
        "https://example.com"]]}}}
    for key in ("comparable_evidence", "market_position"):
        _, rows = valuation_reader_guidance(sections, key)
        support = next(row[1] for row in rows if row[0] in {"Market multiple support", "Benchmark evidence"})
        assert support.startswith("No specific")
        assert next(row[1] for row in rows if row[0] == "Comparability caveat").startswith("Limitations")
    assert report_reference_code("not numeric", "valuation_advisory") == "AIQ-VAL-000000"


def test_report_display_date_uses_formal_report_date_format():
    assert report_display_date("2026-07-04 09:15:00") == "4 July 2026"
    assert report_display_date("2026-07-04T09:15:00Z") == "4 July 2026"
    assert report_display_date("") == "Prepared date"
    assert report_display_date("Valuation date to confirm") == "Valuation date to confirm"


def test_market_chart_legend_labels_are_short_and_complete():
    assert market_chart_legend_label("OCR at quarter end and latest decision") == "OCR"
    assert market_chart_legend_label("Annual wage inflation (LCI, all sectors)") == "Wage inflation (LCI)"
    assert market_chart_legend_label("Goods trade balance (exports fob less imports cif)") == "Trade balance"


def test_report_generation_date_converts_utc_timestamp_to_new_zealand_date():
    assert report_generation_date("2026-10-15 15:04:00") == "16 October 2026"
    assert report_generation_date("2026-10-15T15:04:00+00:00") == "16 October 2026"
    assert report_generation_date("2026-10-16") == "16 October 2026"


def test_financial_performance_hides_repeated_unavailable_range_endpoints():
    sections = {
        "financial_performance": {
            "table": {
                "headers": ["Metric", "FY25", "FY26"],
                "rows": [["Other operating expenses", "Not available", "Not available"]],
            }
        }
    }

    _, rows = valuation_reader_guidance(sections, "financial_performance")

    assert (
        "Other operating expenses",
        "Not available",
        "Residual or other material overheads shown so EBITDA is easier to trace.",
    ) in rows
    assert all("Not available to Not available" not in value for _, value, _ in rows)


def test_pdf_table_alignment_keeps_source_evidence_columns_left_aligned():
    headers = ["Evidence / transaction", "Date", "Metric or multiple", "Relevance and limitations", "Source"]
    rows = [
        [
            "Comparable company valuation",
            "2026",
            "5.0x EBITDA",
            "Broad sector benchmark; not directly comparable.",
            "https://example.com/source",
        ]
    ]

    assert _right_aligned_pdf_columns(headers, rows, len(headers)) == set()


def test_pdf_table_alignment_right_aligns_financial_measure_columns():
    headers = ["Indicative valuation", "High", "Mid", "Low"]
    rows = [
        ["Enterprise value", "$2,831,000", "$2,314,000", "$1,898,000"],
        ["Less: net debt", "$65,000", "$65,000", "$65,000"],
    ]

    assert _right_aligned_pdf_columns(headers, rows, len(headers)) == {1, 2, 3}


def test_pdf_table_alignment_keeps_rationale_text_left_but_amounts_right():
    headers = ["Label", "Amount ($)", "Rationale"]
    rows = [["Owner salary", "$50,000", "Above market salary adjustment"]]

    assert _right_aligned_pdf_columns(headers, rows, len(headers)) == {1}


def test_pdf_renders_the_optional_financial_scenario_appendix(tmp_path):
    appendix = build_financial_scenario_report_appendix({
        "base": {
            "revenue": 1_000_000, "ebitda": 200_000, "cash": 100_000,
            "debt": 300_000, "operating_working_capital": 100_000, "equity": -200_000,
            "currency": "NZD", "pnl_period": "Year ended 31 March 2025",
            "balance_sheet_period": "As at 31 March 2025",
        },
        "assumptions": {
            "revenue_growth_pct": 10, "ebitda_margin_pct": 20,
            "depreciation_pct": 5, "cash_tax_rate_pct": 28,
            "capex_pct": 3, "operating_working_capital_pct": 10,
            "interest_rate_pct": 10, "annual_principal_repayment": 90_000,
        },
        "downside_sensitivity": {"revenue_growth_reduction_pp": 5,
                                 "ebitda_margin_reduction_pp": 5, "interest_rate_increase_pp": 5},
        "minimum_cash_reserve": 250_000.25,
    })
    from main import _render_report_sections_html

    for report_type, label in (("valuation_advisory", "Valuation Advisory"), ("bank_credit_paper", "Bank Credit Paper")):
        output = tmp_path / f"{report_type}-scenario-appendix.pdf"
        write_report_pdf(
            output,
            company_name="Scenario Example Limited",
            report_label=label,
            report_type=report_type,
            intake_answers={},
            sections={"financial_scenario_appendix": appendix},
            section_order=["financial_scenario_appendix"],
            section_titles={"financial_scenario_appendix": "Management Financial Scenario (Illustrative)"},
            report_id=1,
            generated_at="2026-11-29",
        )
        with pdfplumber.open(output) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        assert "Management Financial Scenario (Illustrative)" in text
        assert "NZD 1,100,000" in text
        assert "Opening interest-bearing debt" in text
        assert "Base case" in text and "profit to operating cash" in text
        assert "Add interest classified in financing" in text
        assert "Why closing cash differs" in text
        assert "Opening cash difference" in text and "Closing cash difference" in text
        assert "not audited or independently verified" in text
        assert "Downside scenario alert:" in text
        assert "below modelled interest and principal" in " ".join(text.split())
        assert "indicative closing equity is negative" in " ".join(text.split())
        assert "Operating cash reserve headroom" in " ".join(text.split())
        assert "NZD 250,000.25" in text
        assert "Year-end gap" in text
        assert "First year-end below target" in " ".join(text.split())
        html = _render_report_sections_html(
            {"financial_scenario_appendix": appendix}, ["financial_scenario_appendix"], report_type
        )
        assert "Downside scenario alert:" in html
        assert "Base case · profit to operating cash" in html
        assert "Downside · profit to operating cash" in html
        assert "Why closing cash differs" in html
        assert "Opening cash difference" in html and "Closing cash difference" in html
        assert "below modelled interest and principal" in html
        assert "indicative closing equity is negative" in html
        assert "Operating cash reserve headroom" in html
        assert "NZD 250,000.25" in html
        assert "Base · First year-end below target" in html
        assert "Downside · First year-end below target" in html


def test_report_table_applies_right_aligned_paragraph_styles_to_financial_columns():
    table = _report_table(
        {
            "headers": ["Adjustment", "Amount ($)", "Rationale"],
            "rows": [["Owner salary", "$50,000", "Above market salary adjustment"]],
        },
        available_width=500,
        styles=_styles(),
    )

    assert table is not None
    assert table._cellvalues[0][1].style.alignment == TA_RIGHT
    assert table._cellvalues[1][1].style.alignment == TA_RIGHT
    assert table._cellvalues[0][2].style.alignment == TA_LEFT
    assert table._cellvalues[1][2].style.alignment == TA_LEFT


def test_report_table_reserves_width_for_full_dollar_values_in_credit_trend_tables():
    trend = _report_table(
        {
            "headers": ["Period", "Revenue", "EBITDA", "Net profit", "EBITDA margin"],
            "rows": [["FY2026", "$450,171,000", "$94,914,000", "$38,172,000", "21.1%"]],
        },
        available_width=500,
        styles=_styles(),
    )
    cash_flow = _report_table(
        {
            "headers": ["Source period", "Operating CF", "Investing CF", "Financing CF", "Net change"],
            "rows": [["FY2026", "($74,981,000)", "($38,521,000)", "$111,706,000", "($1,796,000)"]],
        },
        available_width=500,
        styles=_styles(),
    )

    assert trend is not None
    assert cash_flow is not None
    assert trend._argW == [110, 97.5, 97.5, 97.5, 97.5]
    assert cash_flow._argW == [110, 97.5, 97.5, 97.5, 97.5]


def test_credit_debt_capacity_table_gives_gross_screening_limit_header_room_to_wrap():
    table = _report_table(
        {
            "headers": ["Constraint", "Gross screening limit", "Basis", "Binding", "Caveat"],
            "rows": [["EBITDA debt-service proxy limit", "$1,495,352", "1.40x illustrative coverage threshold", "Yes", "Uses proposed-facility EBITDA coverage as a screening proxy."]],
        },
        available_width=500,
        styles=_styles(),
    )

    assert table is not None
    assert table._argW == [100, 110, 90, 55, 145]


def test_downside_sensitivity_table_gives_measure_labels_more_room_than_numeric_columns():
    table = _report_table(
        {
            "headers": ["Forecast period", "Measure", "Base case", "Downside case"],
            "rows": [["Year ending 31 March 2027", "Closing interest-bearing debt", "NZD 120,000", "NZD 120,000"]],
        },
        available_width=500,
        styles=_styles(),
    )

    assert table is not None
    assert table._argW == [125, 160, 107.5, 107.5]


def test_running_header_label_includes_report_and_company_context():
    label = _running_header_label("Acme Holdings Limited", "Indicative Valuation Report")

    assert label == "Indicative Valuation Report | Acme Holdings Limited"


def test_net_cash_bridge_is_retained_in_cover_and_executive_highlights():
    from main import (
        _render_cover_valuation_snapshot_html,
        _render_dcf_value_build_visual_html,
        _render_equity_bridge_visual_html,
    )
    from report_rendering import _cover_valuation_snapshot, executive_valuation_highlights
    from report_quality import _cover_snapshot_row_value_issues, _html_cover_snapshot_text
    sections = {"executive_summary": {"table": {"headers": ["Output", "High", "Mid", "Low"], "rows": [
        ["Enterprise value", "$300,000", "$250,000", "$200,000"],
        ["Add: net cash", "$40,000", "$40,000", "$40,000"],
        ["Marketability discount", "$0", "$0", "$0"],
        ["Indicative equity value after marketability discount", "$340,000", "$290,000", "$240,000"],
    ]}}}
    html = _render_cover_valuation_snapshot_html(sections)
    assert "Add: net cash" in html and html.count("$40,000") == 3
    assert _cover_snapshot_row_value_issues(_html_cover_snapshot_text(html)) == []
    assert ("Add: net cash", ["$40,000"] * 3) in _cover_valuation_snapshot(sections)[1]
    assert any(label == "Net cash adjustment" and value == "$40,000" for label, value, _ in executive_valuation_highlights(sections))

    bridge_sections = {
        "balance_sheet_summary": {"table": {"headers": ["Balance sheet item", "Value"], "rows": [
            ["Cash and bank", "$80,000"], ["Interest-bearing debt", "$50,000"],
            ["Add: net cash", "$30,000"], ["Midpoint enterprise value", "$900,000"],
            ["Midpoint equity value before marketability discount", "$930,000"],
            ["Marketability discount", "$93,000"],
            ["Midpoint equity value after marketability discount", "$837,000"],
        ]}},
    }
    equity_html = _render_equity_bridge_visual_html(bridge_sections)
    assert "<strong>Add net cash</strong>" in equity_html
    assert '<span class="equity-bridge-operator">+</span>' in equity_html

    dcf_sections = {"dcf_analysis": {
        "table": {"headers": ["DCF item", "High", "Mid", "Low"], "rows": [
            ["Enterprise value", "$1,000,000", "$900,000", "$800,000"],
            ["Add: net cash", "$30,000", "$30,000", "$30,000"],
            ["Add: surplus assets", "$0", "$0", "$0"],
            ["Equity value before marketability discount", "$1,030,000", "$930,000", "$830,000"],
            ["Marketability discount amount", "$103,000", "$93,000", "$83,000"],
            ["Indicated equity value after marketability discount", "$927,000", "$837,000", "$747,000"],
        ]},
        "cash_flow_schedule": {"headers": ["Mid-case forecast", "Year 1", "Year 2"], "rows": [
            ["Discounted free cash flow", "$400,000", "$300,000"],
        ]},
    }}
    dcf_html = _render_dcf_value_build_visual_html(dcf_sections)
    assert "<strong>Add net cash</strong>" in dcf_html
    assert '<span class="dcf-value-build-operator">+</span>' in dcf_html


def test_running_header_label_truncates_long_company_names():
    label = _running_header_label(
        "Very Long Trading Company Name With Multiple Business Units And Regional Branches Limited",
        "Indicative Valuation Report",
        max_chars=48,
    )

    assert len(label) == 48
    assert label.endswith("...")


def test_running_header_label_uses_page_width_before_truncating_company_name():
    from reportlab.pdfbase.pdfmetrics import stringWidth

    report_label = "Evidence-Mode Indicative Valuation Report | SYNTHETIC SAMPLE"
    company_name = "Fictional Workshop Ltd"
    complete_label = f"{report_label} | {company_name}"

    label = _running_header_label(
        company_name,
        report_label,
        max_width=500,
    )

    assert label == complete_label
    narrow_label = _running_header_label(
        "Very Long Trading Company Name With Multiple Business Units And Regional Branches Limited",
        "Indicative Valuation Report",
        max_width=220,
    )
    assert narrow_label.endswith("...")
    assert stringWidth(narrow_label, "Helvetica", 6.5) <= 220


def test_short_adjacent_sections_share_pages_in_valuation_and_credit_reports(tmp_path):
    cases = [
        (
            "valuation_advisory",
            "Indicative Valuation Report",
            ["introduction", "executive_summary"],
            {"introduction": "Introduction", "executive_summary": "Executive Summary"},
        ),
        (
            "bank_credit_paper",
            "Bank Credit Paper",
            ["executive_summary", "transaction_summary"],
            {"executive_summary": "Executive Summary", "transaction_summary": "Transaction Summary"},
        ),
    ]

    for report_id, (report_type, label, order, titles) in enumerate(cases, start=1):
        sections = {
            key: {"narrative": "A concise section paragraph with the information needed by the reader."}
            for key in order
        }
        output = tmp_path / f"compact-{report_type}.pdf"
        write_report_pdf(
            output,
            company_name="Compact Report Limited",
            report_label=label,
            report_type=report_type,
            valuation_purpose="Understand what the business may be worth" if report_type == "valuation_advisory" else "",
            intake_answers={},
            sections=sections,
            section_order=order,
            section_titles=titles,
            report_id=report_id,
            generated_at="2026-10-15 09:00:00",
            demo_mode=True,
        )

        with pdfplumber.open(output) as pdf:
            page_text = [page.extract_text() or "" for page in pdf.pages]
        expected_headings = [f"{i:02d} {titles[key]}" for i, key in enumerate(order, start=1)]
        assert any(all(heading in text for heading in expected_headings) for text in page_text)


def test_executive_valuation_highlights_use_computed_summary_table():
    sections = {
        "executive_summary": {
            "table": {
                "headers": ["Indicative valuation", "High", "Mid", "Low"],
                "rows": [
                    ["Enterprise value before marketability discount", "$2,831,000", "$2,314,000", "$1,898,000"],
                    ["Less: net debt", "$65,000", "$65,000", "$65,000"],
                    ["Equity value before marketability discount", "$2,766,000", "$2,249,000", "$1,833,000"],
                    ["Marketability discount", "$326,388", "$265,382", "$216,294"],
                    ["Indicative equity value after marketability discount", "$2,439,612", "$1,983,618", "$1,616,706"],
                ],
            },
        },
    }

    highlights = executive_valuation_highlights(sections)
    range_title, range_rows = valuation_range_visual(sections)

    assert (
        "Enterprise value range",
        "$1,898,000 - $2,831,000",
        "Primary DCF operating-business value before the equity marketability adjustment.",
    ) in highlights
    assert (
        "Midpoint enterprise value",
        "$2,314,000",
        "Central indication before the net debt and surplus asset bridge.",
    ) in highlights
    assert (
        "Midpoint equity value",
        "$1,983,618",
        "Central shareholder-value indication after debt, cash, surplus assets and marketability adjustment.",
    ) in highlights
    assert (
        "Net debt adjustment",
        "$65,000",
        "Bridge item applied consistently across the valuation scenarios.",
    ) in highlights
    assert range_title == "Valuation range visual"
    assert range_rows[0]["label"] == "Enterprise value"
    assert range_rows[0]["low_label"] == "$1,898,000"
    assert range_rows[0]["mid_label"] == "$2,314,000"
    assert range_rows[0]["high_label"] == "$2,831,000"
    assert range_rows[0]["low_value"] == 1898000
    assert range_rows[0]["mid_value"] == 2314000
    assert range_rows[0]["high_value"] == 2831000
    assert range_rows[1]["label"] == "Equity after marketability discount"
    assert range_rows[1]["low_label"] == "$1,616,706"
    assert range_rows[1]["mid_label"] == "$1,983,618"
    assert range_rows[1]["high_label"] == "$2,439,612"


def test_financial_trend_visual_uses_computed_financial_performance_table():
    sections = {
        "financial_performance": {
            "table": {
                "headers": ["Year ending March", "FY23 Actual", "FY24 Actual", "FY25 Actual", "FY26 Forecast"],
                "rows": [
                    ["Revenue", "$980,000", "$1,110,000", "$1,250,000", "$1,350,000"],
                    ["Gross profit", "$588,000", "$682,600", "$787,500", "$850,500"],
                    ["EBITDA", "$165,000", "$205,000", "$240,000", "$259,000"],
                    ["EBITDA margin", "16.8%", "18.5%", "19.2%", "19.2%"],
                ],
            },
        }
    }

    title, rows = financial_trend_visual(sections)

    assert title == "Financial trend visual"
    assert rows[0]["period"] == "FY23 Actual"
    assert rows[0]["revenue_label"] == "$980,000"
    assert rows[0]["revenue_value"] == 980000
    assert rows[0]["ebitda_label"] == "$165,000"
    assert rows[0]["ebitda_value"] == 165000
    assert rows[0]["margin_label"] == "16.8%"
    assert rows[-1]["period"] == "FY26 Forecast"
    assert rows[-1]["revenue_label"] == "$1,350,000"
    assert rows[-1]["ebitda_label"] == "$259,000"


def test_sensitivity_spread_visual_uses_computed_sensitivity_matrix():
    sections = {
        "sensitivity_and_risks": {
            "table": {
                "headers": [
                    "Growth assumption / indicated equity value",
                    "High valuation / 9.9% WACC",
                    "Mid valuation / 11.5% WACC",
                    "Low valuation / 13.4% WACC",
                ],
                "rows": [
                    ["6.0%", "$2,621,000", "$2,147,000", "$1,765,000"],
                    ["8.0% - base", "$2,831,000", "$2,314,000", "$1,898,000"],
                    ["10.0%", "$3,054,000", "$2,492,000", "$2,040,000"],
                ],
            },
        },
    }

    title, rows = sensitivity_spread_visual(sections)

    assert title == "Sensitivity spread visual"
    assert rows[0]["label"] == "Indicated equity value sensitivity after marketability discount"
    assert rows[0]["low_label"] == "$1,765,000"
    assert rows[0]["mid_label"] == "$2,314,000"
    assert rows[0]["high_label"] == "$3,054,000"
    assert rows[0]["low_value"] == 1765000
    assert rows[0]["mid_value"] == 2314000
    assert rows[0]["high_value"] == 3054000
    assert "6.0% to 10.0%" in rows[0]["note"]


def test_equity_bridge_visual_uses_computed_balance_sheet_bridge():
    sections = {
        "balance_sheet_summary": {
            "table": {
                "headers": ["Balance sheet item", "Value"],
                "rows": [
                    ["Cash and bank", "$95,000"],
                    ["Interest-bearing debt", "$160,000"],
                    ["Net debt", "$65,000"],
                    ["Surplus assets", "$0"],
                    ["Midpoint enterprise value", "$2,314,000"],
                    ["Less: net debt", "($65,000)"],
                    ["Midpoint equity value before marketability discount", "$2,249,000"],
                    ["Marketability discount", "$265,382"],
                    ["Midpoint equity value after marketability discount", "$1,983,618"],
                ],
            },
        },
    }

    title, row = equity_bridge_visual(sections)

    assert title == "Enterprise-to-equity visual"
    assert row["enterprise_label"] == "$2,314,000"
    assert row["net_debt_label"] == "($65,000)"
    assert row["surplus_label"] == "$0"
    assert row["equity_before_label"] == "$2,249,000"
    assert row["marketability_discount_label"] == "$265,382"
    assert row["equity_label"] == "$1,983,618"
    assert row["enterprise_value"] == 2314000
    assert row["net_debt_value"] == -65000
    assert row["bridge_label"] == "Less net debt"
    assert row["bridge_operator"] == "-"
    assert row["bridge_amount_label"] == "$65,000"
    assert row["equity_value"] == 1983618
    assert row["equity_before_value"] == 2249000
    assert "enterprise-to-equity bridge" in row["note"]


def test_normalised_ebitda_bridge_visual_uses_confirmed_adjustments():
    sections = {
        "normalisations_schedule": {
            "table": {
                "headers": ["Adjustment", "Amount", "Rationale"],
                "rows": [
                    ["Owner remuneration above market", "$35,000", "Replace with an arm's-length management cost"],
                    ["One-off legal costs", "$12,000", "Non-recurring legal expenditure"],
                    ["Normalised FY25 EBITDA", "$287,000", "Reported EBITDA plus confirmed adjustments"],
                ],
            }
        }
    }

    visual = normalised_ebitda_bridge_visual(sections)

    assert visual is not None
    title, row = visual
    assert title == "Normalised EBITDA bridge"
    assert row["uploaded_ebitda_label"] == "$240,000"
    assert row["net_adjustment_label"] == "$47,000"
    assert row["normalised_ebitda_label"] == "$287,000"
    assert row["adjustment_count_label"] == "2 adjustments"
    assert "uploaded operating earnings" in row["note"]
    assert "uploaded accounts" in row["note"]
    assert "confirmed adjustment rows" in row["note"]
    assert "earnings-adjustment review" in row["note"]
    assert "same normalised EBITDA is carried into DCF and multiples" in row["note"]


def test_dcf_value_build_visual_uses_computed_dcf_and_cash_flow_schedule():
    sections = {
        "dcf_analysis": {
            "table": {
                "headers": ["DCF item", "High valuation", "Mid valuation", "Low valuation"],
                "rows": [
                    ["Enterprise value", "$3,209,000", "$2,624,000", "$2,152,000"],
                    ["Less: net debt", "($65,000)", "($65,000)", "($65,000)"],
                    ["Add: surplus assets", "$0", "$0", "$0"],
                    ["Equity value before marketability discount", "$3,144,000", "$2,559,000", "$2,087,000"],
                    ["Marketability discount rate", "11.8%", "11.8%", "11.8%"],
                    ["Marketability discount amount", "$370,992", "$301,962", "$246,266"],
                    ["Indicated equity value after marketability discount", "$2,773,008", "$2,257,038", "$1,840,734"],
                ],
            },
            "cash_flow_schedule": {
                "headers": ["Mid-case forecast", "Year 1", "Year 2", "Year 3", "Year 4", "Year 5"],
                "rows": [
                    ["Discounted free cash flow", "$178,234", "$172,639", "$167,220", "$161,971", "$156,887"],
                ],
            },
        },
    }

    title, row = dcf_value_build_visual(sections)

    assert title == "DCF value build visual"
    assert row["explicit_fcff_label"] == "$836,951"
    assert row["terminal_value_label"] == "$1,787,049"
    assert row["enterprise_value_label"] == "$2,624,000"
    assert row["net_debt_label"] == "($65,000)"
    assert row["equity_before_label"] == "$2,559,000"
    assert row["marketability_discount_label"] == "$301,962"
    assert row["equity_after_label"] == "$2,257,038"
    assert row["explicit_fcff_value"] == 836951
    assert row["terminal_value"] == 1787049
    assert "discounted cash flows building enterprise value" in row["note"]


def test_dcf_value_build_visual_retains_net_cash_addition():
    sections = {
        "dcf_analysis": {
            "table": {
                "headers": ["DCF item", "High", "Mid", "Low"],
                "rows": [
                    ["Enterprise value", "$1,000,000", "$900,000", "$800,000"],
                    ["Add: net cash", "$30,000", "$30,000", "$30,000"],
                    ["Add: surplus assets", "$0", "$0", "$0"],
                    ["Equity value before marketability discount", "$1,030,000", "$930,000", "$830,000"],
                    ["Marketability discount amount", "$103,000", "$93,000", "$83,000"],
                    ["Indicated equity value after marketability discount", "$927,000", "$837,000", "$747,000"],
                ],
            },
            "cash_flow_schedule": {
                "headers": ["Mid-case forecast", "Year 1", "Year 2"],
                "rows": [["Discounted free cash flow", "$400,000", "$300,000"]],
            },
        },
    }

    title, row = dcf_value_build_visual(sections)

    assert title == "DCF value build visual"
    assert row["net_debt_label"] == "$30,000"
    assert row["bridge_label"] == "Add net cash"
    assert row["bridge_operator"] == "+"
    assert row["bridge_amount_label"] == "$30,000"
    assert row["equity_before_label"] == "$930,000"


def test_equity_bridge_visual_retains_net_cash_addition():
    sections = {
        "balance_sheet_summary": {
            "table": {
                "headers": ["Balance sheet item", "Value"],
                "rows": [
                    ["Cash and bank", "$80,000"],
                    ["Interest-bearing debt", "$50,000"],
                    ["Add: net cash", "$30,000"],
                    ["Midpoint enterprise value", "$900,000"],
                    ["Midpoint equity value before marketability discount", "$930,000"],
                    ["Marketability discount", "$93,000"],
                    ["Midpoint equity value after marketability discount", "$837,000"],
                ],
            },
        },
    }

    title, row = equity_bridge_visual(sections)

    assert title == "Enterprise-to-equity visual"
    assert row["net_debt_label"] == "$30,000"
    assert row["bridge_label"] == "Add net cash"
    assert row["bridge_operator"] == "+"
    assert row["bridge_amount_label"] == "$30,000"
    assert "Cash exceeds interest-bearing debt" in row["bridge_note"]


def test_balance_sheet_guidance_explains_net_cash_as_an_addition():
    sections = {
        "balance_sheet_summary": {
            "table": {
                "headers": ["Balance sheet item", "Value"],
                "rows": [
                    ["Cash and bank", "$80,000"],
                    ["Interest-bearing debt", "$50,000"],
                    ["Add: net cash", "$30,000"],
                    ["Midpoint enterprise value", "$900,000"],
                    ["Midpoint equity value before marketability discount", "$930,000"],
                    ["Marketability discount", "$93,000"],
                    ["Midpoint equity value after marketability discount", "$837,000"],
                ],
            },
        },
    }

    title, rows = valuation_reader_guidance(sections, "balance_sheet_summary")

    assert title == "Enterprise-to-equity bridge"
    assert (
        "Net cash bridge",
        "$30,000",
        "Cash exceeds interest-bearing debt by this amount, increasing the value attributable to shareholders.",
    ) in rows


def test_wacc_build_visual_uses_computed_wacc_inputs_without_owner_assumptions():
    sections = {
        "wacc_assumptions": {
            "table": {
                "headers": ["Component", "High valuation", "Mid valuation", "Low valuation"],
                "rows": [
                    ["Risk-free rate", "4.4%", "4.4%", "4.4%"],
                    ["Equity risk premium", "5.6%", "5.9%", "6.2%"],
                    ["Industry total beta", "1.05", "1.20", "1.35"],
                    ["WACC", "9.9%", "11.5%", "13.4%"],
                    ["Marketability discount rate", "11.8%", "11.8%", "11.8%"],
                ],
            },
        },
    }

    title, row = wacc_build_visual(sections)

    assert title == "Discount rate build visual"
    assert row["risk_free_label"] == "4.4%"
    assert row["erp_label"] == "5.9%"
    assert row["beta_label"] == "1.20"
    assert row["beta_adjusted_premium_label"] == "7.1%"
    assert row["wacc_label"] == "11.5%"
    assert row["illiquidity_label"] == "11.8%"
    assert row["risk_free_value"] == 4.4
    assert round(row["beta_adjusted_premium_value"], 1) == 7.1
    assert row["wacc_value"] == 11.5
    assert "documented inputs" in row["note"]
    assert "1.20 total beta" in row["premium_note"]


def test_implied_multiple_reconciliation_compares_dcf_and_market_multiples():
    sections = {
        "multiples_crosscheck": {
            "table": {
                "headers": ["Input", "Low", "Mid", "High"],
                "rows": [
                    ["EV/EBITDA multiple", "5.0x", "6.0x", "7.0x"],
                    ["Normalised EBITDA", "$287,000", "$287,000", "$287,000"],
                    ["Indicated enterprise value", "$1,435,000", "$1,722,000", "$2,009,000"],
                ],
            }
        },
        "valuation_summary": {
            "table": {
                "headers": ["Method / scenario", "Input", "Enterprise value", "Equity value before marketability discount", "Marketability discount", "Indicated equity value"],
                "rows": [
                    ["DCF - high valuation", "9.9% WACC", "$3,209,000", "$3,144,000", "$370,992", "$2,773,008"],
                    ["DCF - midpoint", "11.5% WACC", "$2,624,000", "$2,559,000", "$301,962", "$2,257,038"],
                    ["DCF - low valuation", "13.4% WACC", "$2,152,000", "$2,087,000", "$246,266", "$1,840,734"],
                ],
            }
        },
    }

    visual = implied_multiple_reconciliation(sections)

    assert visual is not None
    title, row = visual
    assert title == "Implied multiple reconciliation"
    assert row["normalised_ebitda_label"] == "$287,000"
    assert row["market_range_label"] == "5.0x - 7.0x"
    assert row["dcf_range_label"] == "7.5x - 11.2x"
    assert row["dcf_mid_label"] == "9.1x"
    assert row["midpoint_gap_label"] == "3.1x above cross-check midpoint"


def test_valuation_method_selection_explains_adopted_and_rejected_approaches():
    sections = {
        "valuation_summary": {
            "table": {
                "headers": ["Method / scenario", "Input", "Enterprise value", "Equity value before marketability discount", "Marketability discount", "Indicated equity value"],
                "rows": [
                    ["DCF - high valuation", "9.9% WACC", "$3,209,000", "$3,144,000", "$370,992", "$2,773,008"],
                    ["DCF - midpoint", "11.5% WACC", "$2,624,000", "$2,559,000", "$301,962", "$2,257,038"],
                    ["DCF - low valuation", "13.4% WACC", "$2,152,000", "$2,087,000", "$246,266", "$1,840,734"],
                ],
            }
        },
        "multiples_crosscheck": {
            "table": {
                "headers": ["Input", "Low", "Mid", "High"],
                "rows": [
                    ["EV/EBITDA multiple", "5.0x", "6.0x", "7.0x"],
                    ["Normalised EBITDA", "$287,000", "$287,000", "$287,000"],
                ],
            }
        },
        "balance_sheet_summary": {
            "table": {
                "headers": ["Balance sheet item", "Value"],
                "rows": [
                    ["Midpoint enterprise value", "$2,314,000"],
                    ["Less: net debt", "($65,000)"],
                    ["Midpoint equity value before marketability discount", "$2,249,000"],
                    ["Marketability discount", "$265,382"],
                    ["Midpoint equity value after marketability discount", "$1,983,618"],
                ],
            }
        },
    }

    visual = valuation_method_selection(sections)

    assert visual is not None
    title, rows = visual
    assert title == "Valuation approach selection"
    assert rows[0]["approach"] == "Income approach - DCF"
    assert rows[0]["role"] == "Adopted as primary"
    assert rows[0]["report_treatment"] == "Primary enterprise-value range before the marketability adjustment: $2,152,000 - $3,209,000."
    assert rows[1]["approach"] == "Market approach - EV/EBITDA"
    assert rows[1]["role"] == "Reasonableness cross-check"
    assert "participant-specific context" in rows[1]["rationale"]
    assert "buyer context" not in rows[1]["rationale"]
    assert rows[1]["report_treatment"] == "Selected EV/EBITDA cross-check range: 5.0x - 7.0x."
    assert rows[2]["approach"] == "Asset approach / net assets"
    assert rows[2]["role"] == "Not primary"
    assert "midpoint equity value is $1,983,618" in rows[2]["report_treatment"]


def test_valuation_reader_guidance_explains_trading_normalisations_wacc_dcf_multiples_sources_and_equity_bridge():
    sections = {
        "financial_performance": {
            "table": {
                "headers": ["Year ending March", "FY23 Actual", "FY24 Actual", "FY25 Actual", "FY26 Forecast"],
                "rows": [
                    ["Revenue", "$980,000", "$1,110,000", "$1,250,000", "$1,350,000"],
                    ["Less: direct costs / cost of sales", "($392,000)", "($427,400)", "($462,500)", "($499,500)"],
                    ["Gross profit", "$588,000", "$682,600", "$787,500", "$850,500"],
                    ["Less: operating expenses before EBITDA", "($423,000)", "($477,600)", "($547,500)", "($591,500)"],
                    ["Key expense breakdown - wages and salaries", "($240,000)", "($272,000)", "($310,000)", "($335,000)"],
                    ["Key expense breakdown - rent and occupancy", "($84,000)", "($90,000)", "($96,000)", "($102,000)"],
                    ["Key expense breakdown - other operating expenses", "($54,000)", "($63,000)", "($81,500)", "($89,500)"],
                    ["EBITDA", "$165,000", "$205,000", "$240,000", "$259,000"],
                    ["EBITDA margin", "16.8%", "18.5%", "19.2%", "19.2%"],
                ],
            },
        },
        "financial_ratio_analysis": {
            "table": {
                "headers": ["Ratio", "FY23 Actual", "FY24 Actual", "FY25 Actual", "FY26 Forecast"],
                "rows": [
                    ["Revenue growth", "Not available", "13.3%", "12.6%", "8.0%"],
                    ["Gross margin", "60.0%", "61.5%", "63.0%", "63.0%"],
                    ["EBITDA margin", "16.8%", "18.5%", "19.2%", "19.2%"],
                    ["Net profit margin", "10.7%", "11.5%", "12.0%", "12.1%"],
                ],
            },
        },
        "normalisations_schedule": {
            "table": {
                "headers": ["Adjustment", "Amount", "Rationale"],
                "rows": [
                    ["Owner remuneration above market", "$35,000", "Replace with an arm's-length management cost"],
                    ["One-off legal costs", "$12,000", "Non-recurring legal expenditure"],
                    ["Normalised FY25 EBITDA", "$287,000", "Reported EBITDA plus confirmed adjustments"],
                ],
            },
        },
        "valuation_assumptions": {
            "table": {
                "headers": ["Assumption / input", "Value used", "Primary source", "Why it matters"],
                "rows": [
                    [
                        "Normalised EBITDA",
                        "$287,000",
                        "Uploaded financial statements plus management-confirmed earnings adjustments",
                        "Sets the maintainable earnings base for DCF and multiples cross-checks.",
                    ],
                    [
                        "Revenue and earnings growth",
                        "8.0%",
                        "Management outlook: modest growth",
                        "Sets the explicit forecast growth assumption.",
                    ],
                    [
                        "Terminal growth",
                        "2.5%",
                        "Public research: New Zealand inflation input",
                        "Supports the terminal value assumption.",
                    ],
                    [
                        "WACC scenarios: high / mid / low valuation",
                        "9.9% / 11.5% / 13.4%",
                        "Public research: RBNZ risk-free rate and Damodaran ERP/beta",
                        "Discounts the forecast cash flows.",
                    ],
                    [
                        "Explicit forecast period",
                        "5 years",
                        "AccountIQ valuation model convention",
                        "Keeps the forecast horizon consistent across reports.",
                    ],
                    [
                        "Owner or key-person dependency",
                        "Responsibility is shared across leadership and team",
                        "Management-confirmed private input",
                        "Informs specific risk commentary.",
                    ],
                    [
                        "Largest-customer concentration",
                        "10% to 25%",
                        "Management-confirmed private input",
                        "Highlights concentration risk that is not usually visible online.",
                    ],
                    [
                        "Revenue predictability",
                        "A mix of recurring and one-off revenue",
                        "Management-confirmed private input",
                        "Distinguishes contracted revenue from transactional or project income.",
                    ],
                    [
                        "Revenue outlook",
                        "Modest growth",
                        "Management-confirmed private input",
                        "Documents the short-term outlook used to support the growth assumption.",
                    ],
                ],
            },
        },
        "wacc_assumptions": {
            "table": {
                "headers": ["Component", "High valuation", "Mid valuation", "Low valuation"],
                "rows": [
                    ["WACC", "9.9%", "11.5%", "13.4%"],
                    ["Marketability discount rate", "11.8%", "11.8%", "11.8%"],
                ],
            },
        },
        "dcf_analysis": {
            "table": {
                "headers": ["DCF item", "High valuation", "Mid valuation", "Low valuation"],
                "rows": [
                    ["Enterprise value", "$3,209,000", "$2,624,000", "$2,152,000"],
                    ["Indicated equity value after marketability discount", "$2,773,008", "$2,257,038", "$1,840,734"],
                ],
            },
            "cash_flow_schedule": {
                "headers": ["Mid-case forecast", "Year 1", "Year 2", "Year 3", "Year 4", "Year 5"],
                "rows": [
                    ["Revenue", "$1,350,000", "$1,458,000", "$1,574,640", "$1,700,611", "$1,836,660"],
                    ["Free cash flow to firm", "$198,731", "$214,630", "$231,800", "$250,344", "$270,372"],
                ],
            },
        },
        "valuation_summary": {
            "table": {
                "headers": ["Method / scenario", "Input", "Enterprise value", "Equity value before marketability discount", "Marketability discount", "Indicated equity value"],
                "rows": [
                    ["DCF - high valuation", "9.9% WACC", "$3,209,000", "$3,144,000", "$370,992", "$2,773,008"],
                    ["DCF - midpoint", "11.5% WACC", "$2,624,000", "$2,559,000", "$301,962", "$2,257,038"],
                    ["DCF - low valuation", "13.4% WACC", "$2,152,000", "$2,087,000", "$246,266", "$1,840,734"],
                    ["Multiples - low", "5.0x EBITDA", "$1,435,000", "$1,370,000", "$161,660", "$1,208,340"],
                    ["Multiples - midpoint", "6.0x EBITDA", "$1,722,000", "$1,657,000", "$195,526", "$1,461,474"],
                    ["Multiples - high", "7.0x EBITDA", "$2,009,000", "$1,944,000", "$229,392", "$1,714,608"],
                ],
            },
        },
        "sensitivity_and_risks": {
            "table": {
                "headers": [
                    "Growth assumption / indicated equity value",
                    "High valuation / 9.9% WACC",
                    "Mid valuation / 11.5% WACC",
                    "Low valuation / 13.4% WACC",
                ],
                "rows": [
                    ["6.0%", "$2,563,580", "$2,089,580", "$1,707,580"],
                    ["8.0% - base", "$2,773,580", "$2,256,580", "$1,840,580"],
                    ["10.0%", "$2,996,580", "$2,434,580", "$1,982,580"],
                ],
            },
            "specific_risk_factors": {
                "headers": ["Specific risk factor", "Management input", "Valuation relevance", "Report treatment"],
                "rows": [
                    ["Owner or key-person transition", "Shared", "Transition risk", "Confirm handover depth"],
                    ["Customer concentration", "10% to 25%", "Retention risk", "Review top customers"],
                    ["Revenue predictability", "Mixed", "Cash-flow certainty", "Review recurring revenue"],
                    ["Revenue outlook and pipeline", "Modest growth", "Forecast support", "Confirm pipeline"],
                    ["Other private context", "Key contract renewal", "Private risk", "Reflect in diligence"],
                ],
            },
        },
        "comparable_evidence": {
            "table": {
                "headers": ["Evidence", "Date", "Metric / multiple", "Relevance and limitation", "Source"],
                "rows": [
                    [
                        "Business services sector dataset",
                        "Current dataset",
                        "EV/EBITDA benchmark",
                        "Broad listed-company evidence; larger and more liquid than the subject",
                        "Damodaran Online - https://pages.stern.nyu.edu/~adamodar/New_Home_Page/data.html",
                    ],
                    [
                        "NZ private-company valuation context",
                        "Valuation date",
                        "Risk-free and inflation inputs",
                        "Supports discount-rate inputs, not a transaction multiple",
                        "Reserve Bank of New Zealand - https://www.rbnz.govt.nz/statistics/series/exchange-and-interest-rates",
                    ],
                    [
                        "Subject company public profile",
                        "Valuation date",
                        "Operating and market context",
                        "Public profile information retained for company-fact corroboration",
                        "NZ Companies Office - https://companies-register.companiesoffice.govt.nz/",
                    ],
                ],
            },
        },
        "multiples_crosscheck": {
            "table": {
                "headers": ["Input", "Low", "Mid", "High"],
                "rows": [
                    ["EV/EBITDA multiple", "5.0x", "6.0x", "7.0x"],
                    ["Normalised EBITDA", "$287,000", "$287,000", "$287,000"],
                    ["Indicated enterprise value", "$1,435,000", "$1,722,000", "$2,009,000"],
                ],
            },
        },
        "sources": {
            "table": {
                "headers": ["Source", "URL", "Supports / used for"],
                "rows": [
                    [
                        "Reserve Bank of New Zealand",
                        "https://www.rbnz.govt.nz/statistics",
                        "Risk-free-rate and discount-rate context",
                    ],
                    [
                        "RBNZ inflation",
                        "https://www.rbnz.govt.nz/inflation",
                        "Long-term inflation and terminal-growth context",
                    ],
                    [
                        "Companies Office",
                        "https://companies-register.companiesoffice.govt.nz",
                        "Company public-profile corroboration",
                    ],
                ],
            },
        },
        "balance_sheet_summary": {
            "table": {
                "headers": ["Balance sheet item", "Value"],
                "rows": [
                    ["Total current assets", "$370,000"],
                    ["Accounts receivable / trade debtors", "$210,000"],
                    ["Inventory / stock", "$65,000"],
                    ["Fixed assets (net)", "$185,000"],
                    ["Accounts payable / trade creditors", "$155,000"],
                    ["Current debt / borrowings", "$60,000"],
                    ["Total current liabilities", "$260,000"],
                    ["Non-current debt / borrowings", "$100,000"],
                    ["Total assets", "$850,000"],
                    ["Total liabilities", "$420,000"],
                    ["Shareholders' equity / net assets", "$430,000"],
                    ["Net tangible operating assets (NTOA)", "$260,000"],
                    ["Midpoint enterprise value", "$2,314,000"],
                    ["Less: net debt", "($65,000)"],
                    ["Equity value before marketability discount", "$2,249,000"],
                    ["Marketability discount", "$265,382"],
                    ["Midpoint equity value after marketability discount", "$1,983,618"],
                ],
            },
        },
        "disclaimer": (
            "## Indicative purpose and reliance\n"
            "This report is indicative only and has been prepared solely for the stated valuation "
            "purpose. It does not constitute financial advice and should not be relied upon as a "
            "substitute for independent professional, legal, tax or accounting advice. No responsibility "
            "is accepted to any third party who obtains or relies on this report.\n\n"
            "## Information and valuation date\n"
            "The analysis relies on management-supplied information, extracted financial records and "
            "identified public sources. Those inputs have not been independently audited."
        ),
    }

    trading_title, trading_rows = valuation_reader_guidance(sections, "financial_performance")
    overview_title, overview_rows = valuation_reader_guidance(sections, "business_overview")
    market_title, market_rows = valuation_reader_guidance(sections, "market_position")
    methodology_title, methodology_rows = valuation_reader_guidance(sections, "valuation_methodology")
    ratio_title, ratio_rows = valuation_reader_guidance(sections, "financial_ratio_analysis")
    normalisations_title, normalisations_rows = valuation_reader_guidance(sections, "normalisations_schedule")
    assumptions_title, assumptions_rows = valuation_reader_guidance(sections, "valuation_assumptions")
    wacc_title, wacc_rows = valuation_reader_guidance(sections, "wacc_assumptions")
    dcf_title, dcf_rows = valuation_reader_guidance(sections, "dcf_analysis")
    valuation_summary_title, valuation_summary_rows = valuation_reader_guidance(sections, "valuation_summary")
    sensitivity_title, sensitivity_rows = valuation_reader_guidance(sections, "sensitivity_and_risks")
    multiples_title, multiples_rows = valuation_reader_guidance(sections, "multiples_crosscheck")
    comparable_title, comparable_rows = valuation_reader_guidance(sections, "comparable_evidence")
    sources_title, sources_rows = valuation_reader_guidance(sections, "sources")
    bridge_title, bridge_rows = valuation_reader_guidance(sections, "balance_sheet_summary")
    disclaimer_title, disclaimer_rows = valuation_reader_guidance(sections, "disclaimer")

    assert trading_title == "Trading performance at a glance"
    assert (
        "Revenue bridge",
        "$980,000 to $1,350,000",
        "Top-line progression across the historical and forecast period shown in the report.",
    ) in trading_rows
    assert (
        "Direct-cost bridge",
        "($392,000) to ($499,500)",
        "Shows the cost-of-sales deduction used to move from revenue to gross profit.",
    ) in trading_rows
    assert (
        "Gross profit bridge",
        "$588,000 to $850,500",
        "Shows the trading margin available before overheads and other operating expenses.",
    ) in trading_rows
    assert (
        "Operating expense bridge",
        "($423,000) to ($591,500)",
        "Shows the overhead deduction used to reconcile gross profit to EBITDA.",
    ) in trading_rows
    assert (
        "Wages and salaries",
        "($240,000) to ($335,000)",
        "Shows the people-cost line from the source accounts; it may sit in direct costs or overheads.",
    ) in trading_rows
    assert (
        "Rent and occupancy",
        "($84,000) to ($102,000)",
        "Highlights the main premises or occupancy cost inside operating expenses.",
    ) in trading_rows
    assert (
        "Other operating expenses",
        "($54,000) to ($89,500)",
        "Residual or other material overheads shown so EBITDA is easier to trace.",
    ) in trading_rows
    assert (
        "EBITDA bridge",
        "$165,000 to $259,000",
        "Operating earnings progression before the normalisation schedule is applied.",
    ) in trading_rows
    assert (
        "Latest actual EBITDA",
        "$240,000",
        "Latest actual earnings reference point before forecast and valuation adjustments.",
    ) in trading_rows
    assert overview_title == "Business context at a glance"
    assert (
        "Owner or key-person dependency",
        "Responsibility is shared across leadership and team",
        "Management-supplied context used to frame transition and key-person risk.",
    ) in overview_rows
    assert (
        "Customer concentration",
        "10% to 25%",
        "Management-supplied context highlighting whether revenue is exposed to large customers.",
    ) in overview_rows
    assert (
        "Revenue predictability",
        "A mix of recurring and one-off revenue",
        "Management-supplied context distinguishing recurring, mixed and project-based revenue.",
    ) in overview_rows
    assert (
        "Revenue outlook",
        "Modest growth",
        "Management-supplied context used to support or derive the short-term growth assumption.",
    ) in overview_rows
    assert market_title == "Market context at a glance"
    assert (
        "Public sources retained",
        "6",
        "Source URLs are retained for market, profile and benchmark context.",
    ) in market_rows
    assert (
        "Benchmark evidence",
        "Public evidence supports sector or EV/EBITDA context",
        "Explains whether public evidence supports market or EV/EBITDA context.",
    ) in market_rows
    assert (
        "Public profile support",
        "Public sources support the company profile or operating context",
        "Explains whether public sources support company-profile or operating-context statements.",
    ) in market_rows
    assert (
        "Comparability caveat",
        "Limitations explain the evidence is contextual, not direct pricing",
        "Explains that public evidence is used for context and cross-checking, not a direct price.",
    ) in market_rows
    assert methodology_title == "Methodology at a glance"
    assert (
        "Primary valuation method",
        "Discounted cash flow",
        "Forecast free cash flows are the primary valuation basis.",
    ) in methodology_rows
    assert (
        "Discount-rate range",
        "9.9% - 13.4%",
        "High, midpoint and low discount-rate scenarios create the valuation range.",
    ) in methodology_rows
    assert (
        "Selected multiple cross-check",
        "5.0x - 7.0x EV/EBITDA",
        "The selected EV/EBITDA range is used as a reasonableness check; its evidence basis is stated in the report.",
    ) in methodology_rows
    assert (
        "Equity bridge",
        "$1,983,618",
        "Enterprise value is bridged to shareholder value using debt, cash and surplus assets.",
    ) in methodology_rows
    assert ratio_title == "Margin and growth at a glance"
    assert (
        "Latest revenue growth",
        "8.0%",
        "Latest growth rate shown in the uploaded-financials trend table.",
    ) in ratio_rows
    assert (
        "Gross margin bridge",
        "60.0% to 63.0%",
        "Shows whether direct-cost efficiency is improving, stable or weakening.",
    ) in ratio_rows
    assert (
        "EBITDA margin bridge",
        "16.8% to 19.2%",
        "Summarises operating leverage before valuation adjustments.",
    ) in ratio_rows
    assert normalisations_title == "Normalisation impact at a glance"
    assert (
        "Confirmed adjustments",
        "2",
        "Management-reviewed normalisation items included in the maintainable earnings bridge.",
    ) in normalisations_rows
    assert (
        "Net EBITDA adjustment",
        "$47,000",
        "Net add-back or deduction applied before the valuation earnings base.",
    ) in normalisations_rows
    assert (
        "Largest adjustment",
        "Owner remuneration above market - $35,000",
        "Largest individual normalisation item for adviser or management review.",
    ) in normalisations_rows
    assert (
        "Normalised EBITDA",
        "$287,000",
        "Maintainable earnings base used in the valuation analysis.",
    ) in normalisations_rows
    assert assumptions_title == "Assumption basis at a glance"
    assert (
        "Maintainable earnings base",
        "$287,000",
        "Normalised EBITDA used as the valuation earnings base.",
    ) in assumptions_rows
    assert (
        "Growth assumption",
        "8.0%",
        "Forecast growth assumption disclosed with its source.",
    ) in assumptions_rows
    assert (
        "Public research inputs",
        "2",
        "Assumptions supported by public market, inflation or discount-rate evidence.",
    ) in assumptions_rows
    assert (
        "Management-confirmed inputs",
        "5",
        "Management-supplied private inputs used for business-specific assumptions.",
    ) in assumptions_rows
    assert (
        "Technical model inputs",
        "1",
        "Valuation-model conventions disclosed with the assumption basis.",
    ) in assumptions_rows
    assert wacc_title == "How the discount rate drives the range"
    assert (
        "High valuation discount rate",
        "9.9%",
        "A lower discount rate means forecast cash flows are discounted less heavily, producing the upper valuation case.",
    ) in wacc_rows
    assert (
        "Marketability discount rate",
        "11.8%",
        "Private-company marketability discount shown explicitly rather than hidden in the conclusion.",
    ) in wacc_rows
    assert dcf_title == "DCF forecast bridge at a glance"
    assert (
        "DCF enterprise value range",
        "$2,152,000 - $3,209,000",
        "Operating-business value before debt, cash and the equity marketability adjustment.",
    ) in dcf_rows
    assert (
        "Revenue forecast bridge",
        "$1,350,000 to $1,836,660",
        "Mid-case revenue progression across the explicit five-year forecast period.",
    ) in dcf_rows
    assert (
        "Free cash flow bridge",
        "$198,731 to $270,372",
        "Mid-case free cash flow to firm after tax, capex and working-capital reinvestment.",
    ) in dcf_rows
    assert valuation_summary_title == "Valuation range at a glance"
    assert (
        "Primary DCF range",
        "$2,152,000 - $3,209,000",
        "Primary DCF enterprise-value range before the equity marketability adjustment.",
    ) in valuation_summary_rows
    assert (
        "Midpoint equity value",
        "$2,257,038",
        "Central shareholder-value indication after the net-debt bridge and marketability discount.",
    ) in valuation_summary_rows
    assert (
        "Selected multiple cross-check range",
        "$1,208,340 - $1,714,608",
        "The selected range provides an independent reasonableness check, not the selected conclusion.",
    ) in valuation_summary_rows
    assert (
        "DCF vs multiple midpoint",
        "$902,000 above",
        "Shows where the primary DCF midpoint sits relative to the selected multiple cross-check midpoint.",
    ) in valuation_summary_rows
    assert sensitivity_title == "Sensitivity takeaway at a glance"
    assert (
        "Base sensitivity case",
        "$2,256,580",
        "Midpoint case using the base growth assumption and mid WACC scenario.",
    ) in sensitivity_rows
    assert (
        "Quantified equity span",
        "$1,707,580 - $2,996,580",
        "Full indicated equity-value span after the marketability discount across WACC and growth cases.",
    ) in sensitivity_rows
    assert (
        "Growth cases tested",
        "6.0% to 10.0%",
        "Growth sensitivity range tested without asking management for extra valuation inputs.",
    ) in sensitivity_rows
    assert (
        "Specific risk factors",
        "5",
        "Qualitative risk factors carried into the report from the short management intake.",
    ) in sensitivity_rows
    assert comparable_title == "Comparable evidence at a glance"
    assert (
        "Evidence rows",
        "3",
        "Public benchmark and context rows retained in the comparable evidence appendix.",
    ) in comparable_rows
    assert (
        "Source URLs retained",
        "3",
        "Every evidence row should retain a URL so the reader can check the source trail.",
    ) in comparable_rows
    assert (
        "Market multiple support",
        "Market evidence supports the EV/EBITDA cross-check",
        "Explains whether researched public evidence supports the EV/EBITDA cross-check range.",
    ) in comparable_rows
    assert (
        "Comparability caveat",
        "Limitations explained as a reasonableness check",
        "Explains that public evidence is used for context and cross-checking, not as a direct private-company price.",
    ) in comparable_rows
    assert multiples_title == "How the selected multiple cross-check is used"
    assert (
        "Selected EV/EBITDA cross-check range",
        "5.0x - 7.0x",
        "The basis for this selected multiple range is described in this section.",
    ) in multiples_rows
    assert (
        "Implied enterprise value range",
        "$1,435,000 - $2,009,000",
        "Reasonableness range used to cross-check, not replace, the primary DCF conclusion.",
    ) in multiples_rows
    assert sources_title == "Source trail at a glance"
    assert (
        "Public URLs retained",
        "3",
        "Source links are retained so a reader can inspect the public evidence trail.",
    ) in sources_rows
    assert (
        "Discount-rate support",
        "Public sources retained for WACC inputs",
        "Explains whether public evidence supports the risk-free-rate, equity-risk-premium or beta inputs.",
    ) in sources_rows
    assert (
        "Terminal-growth support",
        "Inflation source retained for terminal growth",
        "Explains whether public evidence supports inflation or long-term growth assumptions.",
    ) in sources_rows
    assert (
        "Business context support",
        "Public profile sources retained for business context",
        "Explains whether public sources support company-profile or market-context statements.",
    ) in sources_rows
    assert disclaimer_title == "Reliance at a glance"
    assert (
        "Intended use",
        "Stated purpose only",
        "Reliance is limited to the valuation purpose stated in the report.",
    ) in disclaimer_rows
    assert (
        "Advice status",
        "Not advice",
        "The report is not a substitute for independent professional advice.",
    ) in disclaimer_rows
    assert (
        "Verification status",
        "Not audited",
        "The scope is an indicative valuation pack, not an audit or assurance engagement.",
    ) in disclaimer_rows
    assert (
        "Third-party reliance",
        "No responsibility accepted",
        "Third parties should not rely on the report without their own advice and diligence.",
    ) in disclaimer_rows
    assert bridge_title == "Enterprise-to-equity bridge"
    assert (
        "Operating asset detail",
        "$210,000 receivables, $65,000 stock and $185,000 fixed assets",
        "Shows the main operating asset items supporting the NTOA position.",
    ) in bridge_rows
    assert (
        "Operating liability detail",
        "$155,000",
        "Shows the main operating payable deducted in the NTOA position.",
    ) in bridge_rows
    assert (
        "Debt detail",
        "$60,000 current debt and $100,000 non-current debt",
        "Shows classified debt separately from operating assets and liabilities; amounts may include lease liabilities where source captions are grouped.",
    ) in bridge_rows
    assert (
        "NTOA position",
        "$260,000",
        "Net tangible operating assets before cash, interest-bearing debt and surplus assets.",
    ) in bridge_rows
    assert (
        "Net debt bridge",
        "($65,000)",
        "Interest-bearing debt exceeds available cash by this amount, reducing the value attributable to shareholders.",
    ) in bridge_rows
    assert (
        "Midpoint equity value",
        "$1,983,618",
        "Central shareholder-value indication after the bridge and marketability discount.",
    ) in bridge_rows


def test_valuation_basis_of_preparation_documents_private_inputs_and_model_basis():
    basis = valuation_basis_of_preparation(
        demo_mode=False,
        valuation_purpose="Prepare for a sale or transaction",
        generated_at="2026-10-15 15:04:00",
        intake_answers={
            "valuation_purpose": "sale_or_transaction",
            "owner_dependency": "shared",
            "customer_concentration": "10_to_25",
            "revenue_quality": "mixed",
            "revenue_outlook": "not_sure",
        },
    )
    report_letter = basis["report_letter"]
    report_letter_text = " ".join(
        " ".join(row) for row in report_letter["table"]["rows"]
    )
    scope_text = " ".join(" ".join(row) for row in basis["scope_table"]["rows"])
    management_rows_text = " ".join(" ".join(row) for row in basis["management_input_table"]["rows"])
    rows_text = " ".join(" ".join(row) for row in basis["table"]["rows"])

    assert report_letter["title"] == "Report letter"
    assert "indicative valuation report draft" in report_letter["narrative"]
    assert "operator review before release" in report_letter["narrative"]
    assert "professional valuation report pack" not in report_letter["narrative"]
    assert "Prepared for The business reviewed" in report_letter_text
    assert "Prepared by AccountIQ" in report_letter_text
    assert "Preparer role Indicative report preparation and evidence synthesis" in report_letter_text
    assert "Organisation AccountIQ" in report_letter_text
    assert "Engagement delivery channel to be agreed" in report_letter_text
    assert "does not represent a verified hosted service" in report_letter_text
    assert "Secure AccountIQ workspace" not in report_letter_text
    assert "Report type Indicative Valuation Report" in report_letter_text
    assert "Purpose and reliance Prepare for a sale or transaction" in report_letter_text
    assert "Information relied upon Uploaded financial statements, management-provided private responses" in report_letter_text
    assert "Important limitation This is an indicative valuation report only and is not an audit or assurance engagement" in report_letter_text
    assert basis["management_input_table"]["headers"] == [
        "Management input",
        "Basis",
        "How it informs the report",
    ]
    assert "Technical assumptions such as discount rate" in basis["narrative"]
    assert "derived and disclosed rather than selected by management" in basis["narrative"]
    assert "requiring broad technical valuation inputs from the owner" not in basis["narrative"]
    assert "long expert questionnaire" not in basis["narrative"]
    assert "AccountIQ valuation calculations" in basis["narrative"]
    assert "model-computed" not in basis["narrative"]
    assert "Python-computed" not in basis["narrative"]
    assert "Valuation purpose Prepare for a sale or transaction" in scope_text
    assert "Valuation date 16 October 2026" in scope_text
    assert "Indicative fair-market value" in scope_text
    assert "Information basis" in scope_text
    assert "uploaded financial statements" in scope_text.casefold()
    assert "earnings-adjustment review" in scope_text
    assert "public-source research" in scope_text
    assert "Scope exclusions" in scope_text
    assert "audit, assurance engagement, legal advice, tax advice" in scope_text
    assert "Five management-provided private responses" in rows_text
    assert "Management input - Valuation purpose" not in rows_text
    assert management_rows_text.count("Management response") == 5
    information_basis = next(
        value for label, value in basis["scope_table"]["rows"] if label == "Information basis"
    )
    assert "not independently verified by this report" in information_basis.casefold()
    assert "Management input - Valuation purpose" in management_rows_text
    assert "Prepare for a sale or transaction" in management_rows_text
    assert "Management input - Owner or key-person dependency" in management_rows_text
    assert "Responsibility is shared across leadership and team" in management_rows_text
    assert "Management input - Largest-customer concentration" in management_rows_text
    assert "10% to 25%" in management_rows_text
    assert "Management input - Revenue predictability" in management_rows_text
    assert "A mix of recurring and one-off revenue" in management_rows_text
    assert "Management input - Revenue outlook" in management_rows_text
    assert "No specific forecast provided; growth derived from uploaded financial history" in management_rows_text
    assert "when no specific forecast is supplied" in management_rows_text
    assert "Earnings-adjustment review" in rows_text
    assert "Optional public-source hints" in rows_text
    assert "not required from management" in rows_text
    assert "AccountIQ calculates the DCF valuation" in rows_text
    assert "discount-rate scenarios" in rows_text
    assert "Derived technical assumptions" in rows_text
    assert "Discount rate, terminal growth and forecast horizon" in rows_text
    assert "rather than selected by management" in rows_text
    assert "Questions intentionally not asked" in rows_text
    assert "not asked to choose the forecast horizon, WACC, terminal growth or discount-rate scenarios" in rows_text
    assert "Public research and source trail" in rows_text
    assert "Research hints provided" not in rows_text


def test_valuation_basis_of_preparation_summarises_optional_research_hints():
    basis = valuation_basis_of_preparation(
        demo_mode=False,
        intake_answers={
            "company_website": "https://example.co.nz",
            "company_location": "Auckland, New Zealand",
            "public_source_urls": [
                "https://example.co.nz/about",
                "https://companies-register.companiesoffice.govt.nz/example",
                "https://www.linkedin.com/company/example",
                "https://example.co.nz/news",
            ],
            "private_context": "A key contract renews next year.",
        },
    )
    rows_text = " ".join(" ".join(row) for row in basis["table"]["rows"])

    assert "Research hints provided" in rows_text
    assert "Website: https://example.co.nz" in rows_text
    assert "Location: Auckland, New Zealand" in rows_text
    assert "Public links: https://example.co.nz/about" in rows_text
    assert "plus 1 more" in rows_text
    assert "Private valuation context: A key contract renews next year." in rows_text


def test_valuation_basis_of_preparation_labels_demo_research():
    basis = valuation_basis_of_preparation(demo_mode=True)
    rows_text = " ".join(" ".join(row) for row in basis["table"]["rows"])

    assert "Simulated public research" in rows_text
    assert "Public research and source trail" not in rows_text


def test_valuation_basis_of_preparation_uses_report_identity_in_letter():
    basis = valuation_basis_of_preparation(
        company_name="Identity Limited",
        report_label="Demo Indicative Valuation Report",
        report_id=77,
        valuation_purpose="Finance or investment discussions",
    )
    report_letter_text = " ".join(
        " ".join(row) for row in basis["report_letter"]["table"]["rows"]
    )

    assert "Prepared for Identity Limited" in report_letter_text
    assert "Report type Demo Indicative Valuation Report" in report_letter_text
    assert "Reference AIQ-VAL-000077" in report_letter_text
    assert "Purpose and reliance Finance or investment discussions" in report_letter_text


def test_pdf_cover_includes_professional_report_brief(tmp_path):
    output_path = tmp_path / "cover-brief.pdf"

    write_report_pdf(
        output_path,
        company_name="Cover Brief Limited",
        report_label="Indicative Valuation Report",
        report_type="valuation_advisory",
        valuation_purpose="Prepare for a sale or transaction",
        sections={
            "introduction": "This report introduces the valuation scope and basis."
        },
        section_order=["introduction"],
        section_titles={"introduction": "Introduction"},
        report_id=42,
        generated_at="2026-07-04 09:15:00",
        intake_answers={"valuation_date": "2026-07-06"},
        demo_mode=False,
    )

    with pdfplumber.open(output_path) as pdf:
        first_page_text = " ".join((pdf.pages[0].extract_text() or "").split())

    assert "PREPARED FOR Cover Brief Limited" in first_page_text
    assert "PREPARED BY AccountIQ" in first_page_text
    assert "REPORT TYPE Indicative Valuation Report" in first_page_text
    assert "REFERENCE AIQ-VAL-000042" in first_page_text
    assert "VALUATION DATE 6 July 2026" in first_page_text
    assert "PURPOSE Prepare for a sale or transaction" in first_page_text
    assert "BASIS OF VALUE Indicative fair-market" in first_page_text
    assert "going-concern" in first_page_text
    assert "RELIANCE Indicative valuation support only" in first_page_text
    assert "REPORT BASIS" in first_page_text
    assert "Uploaded financials" in first_page_text
    assert "Five private inputs" in first_page_text
    assert "Public-source trail" in first_page_text
    assert "AccountIQ model" in first_page_text


def test_bank_credit_pdf_cover_uses_credit_paper_language_not_valuation_language(tmp_path):
    output_path = tmp_path / "bank-credit-cover.pdf"

    write_report_pdf(
        output_path,
        company_name="Credit Borrower Limited",
        report_label="Bank Credit Paper",
        report_type="bank_credit_paper",
        valuation_purpose="",
        sections={
            "executive_summary": {
                "narrative": "The credit paper summarises the requested facility and lender view.",
                "table": {
                    "headers": ["Metric", "Value"],
                    "rows": [["Requested debt", "$1,000,000"]],
                },
            }
        },
        section_order=["executive_summary"],
        section_titles={"executive_summary": "Executive Summary"},
        report_id=55,
        generated_at="2026-10-15 15:04:00",
        demo_mode=True,
    )

    with pdfplumber.open(output_path) as pdf:
        cover_page = pdf.pages[0]
        first_page_text = " ".join((cover_page.extract_text() or "").split())
        cover_words = cover_page.extract_words()

    assert "REPORT TYPE Bank Credit Paper" in first_page_text
    assert "REFERENCE AIQ-REP-000055" in first_page_text
    assert "PREPARED DATE 16 October 2026" in first_page_text
    assert "PURPOSE Credit paper / lender screening" in first_page_text
    assert "CREDIT POSTURE Screening-only" in first_page_text
    assert "diligence and bank" in first_page_text
    assert "approval" in first_page_text
    assert "Fictional accounts" in first_page_text
    assert "Sample facility" in first_page_text
    assert "Lender inputs" not in first_page_text
    assert "Credit model" in first_page_text
    assert "EBITDA interest" in first_page_text
    assert "cover; leverage; NTOA" in first_page_text
    assert "Coverage proxy" in first_page_text
    ntoa_note_words = [
        word for word in cover_words
        if word["text"].upper() == "NTOA" and 200 <= word["top"] <= 260
    ]
    assert ntoa_note_words
    assert max(word["x1"] for word in ntoa_note_words) <= cover_page.width - 18 * mm + 1
    assert max(char["x1"] for char in cover_page.chars) <= cover_page.width
    assert "VALUATION DATE" not in first_page_text
    assert "BASIS OF VALUE" not in first_page_text
    assert "DCF, WACC, multiples" not in first_page_text


def test_bank_credit_pdf_body_does_not_render_valuation_reader_guidance(tmp_path):
    output_path = tmp_path / "bank-credit-body.pdf"

    write_report_pdf(
        output_path,
        company_name="Credit Borrower Limited",
        report_label="Bank Credit Paper",
        report_type="bank_credit_paper",
        valuation_purpose="",
        sections={
            "executive_summary": {
                "narrative": "The credit paper summarises the requested facility and lender view.",
                "table": {
                    "headers": ["Credit item", "Position", "Underwriting comment"],
                    "rows": [["Requested facility", "$1,000,000", "Indicative lender screen"]],
                },
            },
            "disclaimer": "This credit paper is indicative only and is not a bank approval or commitment.",
        },
        section_order=["executive_summary", "disclaimer"],
        section_titles={
            "executive_summary": "Executive Summary",
            "disclaimer": "Disclaimer",
        },
        report_id=56,
        generated_at="2026-07-04 09:15:00",
        demo_mode=True,
    )

    with pdfplumber.open(output_path) as pdf:
        document_text = " ".join(
            " ".join((page.extract_text() or "").split()) for page in pdf.pages
        )

    assert "ACCOUNTIQ BANK CREDIT PAPER" in document_text
    assert "This credit paper is indicative only" in document_text
    assert "Reliance at a glance" not in document_text
    assert "Valuation conclusion at a glance" not in document_text
    assert "valuation purpose" not in document_text.lower()
    assert "indicative valuation pack" not in document_text.lower()


def test_bank_credit_pdf_renders_historical_cash_flow_analysis(tmp_path):
    output_path = tmp_path / "bank-credit-cash-flow.pdf"

    write_report_pdf(
        output_path,
        company_name="Credit Borrower Limited",
        report_label="Bank Credit Paper",
        report_type="bank_credit_paper",
        valuation_purpose="",
        sections={
            "financial_performance_forecast": {
                "narrative": "Historical cash flows are shown separately from EBITDA-based debt coverage.",
                "table": {"headers": ["Period", "EBITDA"], "rows": [["FY2025", "$240,000"]]},
                "historical_cash_flow_table": {
                    "headers": [
                        "Source period", "Operating cash flow", "Investing cash flow",
                        "Financing cash flow", "Exchange-rate effect on cash", "Net change in cash",
                        "Operating CF / net profit", "Cash-flow check",
                    ],
                    "rows": [[
                        "FY2025", "$143,000", "($45,000)", "($72,250)", "$1,250",
                        "$26,000", "1.18x", "Reconciled",
                    ]],
                },
            }
        },
        section_order=["financial_performance_forecast"],
        section_titles={"financial_performance_forecast": "Financial Performance & Forecast"},
        report_id=57,
        generated_at="2026-10-15 09:00:00",
        demo_mode=True,
    )

    with pdfplumber.open(output_path) as pdf:
        document_text = " ".join(
            " ".join((page.extract_text() or "").split()) for page in pdf.pages
        )

    assert "Historical cash-flow statement analysis" in document_text
    assert "Operating CF" in document_text
    assert "Investing CF" in document_text
    assert "Financing CF" in document_text
    assert "FX effect" in document_text
    assert "Cash-conversion and reconciliation checks" in document_text
    assert "Operating CF / net profit" in document_text
    assert "$143,000" in document_text
    assert "($45,000)" in document_text
    assert "($72,250)" in document_text
    assert "$1,250" in document_text
    assert "Reconciled" in document_text


def test_historical_cash_flow_display_split_preserves_all_values_and_periods():
    source_table = {
        "headers": [
            "Source period", "Operating cash flow", "Investing cash flow",
            "Financing cash flow", "Exchange-rate effect on cash", "Net change in cash",
            "Operating CF / net profit", "Cash-flow check",
        ],
        "rows": [[
            "FY2025", "$143,000", "($45,000)", "($72,250)", "$1,250",
            "$26,000", "1.18x", "Reconciled",
        ]],
    }

    display_tables = split_historical_cash_flow_display_tables(source_table)

    assert [heading for heading, _table in display_tables] == [
        "Historical cash-flow statement analysis",
        "Cash-conversion and reconciliation checks",
    ]
    assert display_tables[0][1]["headers"] == [
        "Source period", "Operating CF", "Investing CF", "Financing CF", "FX effect", "Net change",
    ]
    assert display_tables[0][1]["rows"] == [[
        "FY2025", "$143,000", "($45,000)", "($72,250)", "$1,250", "$26,000",
    ]]
    assert display_tables[1][1]["rows"] == [["FY2025", "1.18x", "Reconciled"]]


def test_compact_historical_cash_flow_display_keeps_source_headers():
    compact_table = {
        "headers": ["Source period", "Operating cash flow", "Cash-flow check"],
        "rows": [["FY2025", "$143,000", "Reconciled"]],
    }

    assert split_historical_cash_flow_display_tables(compact_table) == [
        ("Historical cash-flow statement analysis", compact_table),
    ]


def test_bank_credit_pdf_renders_cash_flow_data_gap_when_no_period_was_extracted(tmp_path):
    from report_prompts import compute_bank_credit_figures

    figures = compute_bank_credit_figures(
        [{"canonical_key": "net_profit", "statement": "pnl", "values": {"2025": 100_000}}],
        {},
    )
    output_path = tmp_path / "bank-credit-cash-flow-unavailable.pdf"
    write_report_pdf(
        output_path,
        company_name="Credit Borrower Limited",
        report_label="Bank Credit Paper",
        report_type="bank_credit_paper",
        valuation_purpose="",
        sections={
            "financial_performance_forecast": {
                "narrative": (
                    "No cash-flow statement periods were extracted from the uploaded financials. "
                    "Historical cash generation and cash conversion cannot be analysed from these uploads."
                ),
                "table": {"headers": ["Period", "EBITDA"], "rows": [["FY2025", "$240,000"]]},
                "historical_cash_flow_table": figures["historical_cash_flow_table"],
            }
        },
        section_order=["financial_performance_forecast"],
        section_titles={"financial_performance_forecast": "Financial Performance & Forecast"},
        report_id=58,
        generated_at="2026-11-07 09:00:00",
        demo_mode=True,
    )

    with pdfplumber.open(output_path) as pdf:
        document_text = " ".join(
            " ".join((page.extract_text() or "").split()) for page in pdf.pages
        )

    assert "Historical cash-flow statement analysis" in document_text
    assert "no cash-flow statement period extracted" in document_text.lower()
    assert "Unavailable" in document_text
    assert "cash conversion cannot be analysed" in document_text.lower()


def test_bank_credit_pdf_renders_historical_dscr_as_unavailable(tmp_path):
    from report_prompts import compute_bank_credit_figures

    figures = compute_bank_credit_figures(
        [
            {"canonical_key": "ebitda", "statement": "pnl", "values": {"FY2025": 200_000}},
            {"canonical_key": "operating_cashflow", "statement": "cf", "values": {"FY2025": 80_000}},
        ],
        {},
    )
    output_path = tmp_path / "bank-credit-historical-dscr-unavailable.pdf"
    write_report_pdf(
        output_path,
        company_name="Credit Borrower Limited",
        report_label="Bank Credit Paper",
        report_type="bank_credit_paper",
        valuation_purpose="",
        sections={
            "coverage_and_sensitivity": {
                "narrative": "The proposed facility is screened separately from historical cash generation.",
                "table": figures["coverage_table"],
                "amortisation_profile_table": figures["amortisation_profile_table"],
                "historical_credit_ratio_table": figures["historical_credit_ratio_table"],
            },
        },
        section_order=["coverage_and_sensitivity"],
        section_titles={"coverage_and_sensitivity": "Coverage Ratios & Sensitivity"},
        report_id=60,
        generated_at="2026-11-28 09:00:00",
        demo_mode=True,
    )

    with pdfplumber.open(output_path) as pdf:
        document_text = " ".join(
            " ".join((page.extract_text() or "").split()) for page in pdf.pages
        )

    assert "Historical DSCR" in document_text
    assert "Not calculated" in document_text
    assert "scheduled historical principal and interest" in document_text
    assert "proposed-facility EBITDA debt-service proxy is a separate" in document_text


def test_bank_credit_pdf_renders_reported_debt_component_mismatch(tmp_path):
    from financial_reconciliation import reconcile_financial_rows
    from report_prompts import compute_bank_credit_figures

    source_date = "As at 31 March 2025"
    source_rows = [
        {
            "document_id": 1,
            "filename": "accounts.pdf",
            "statement": "bs",
            "row_key": key,
            "row_label": key.replace("_", " ").title(),
            "period": "FY2025",
            "source_period": source_date,
            "value": value,
            "currency": "NZD",
            "unit": "whole",
            "confidence": 0.9,
        }
        for key, value in (
            ("total_debt", 120_000),
            ("short_term_debt", 30_000),
            ("long_term_debt", 100_000),
        )
    ]
    financial_rows = [
        {
            "statement": "bs",
            "canonical_key": row["row_key"],
            "values": {"FY2025": row["value"]},
            "period_labels": {"FY2025": source_date},
            "currency": "NZD",
        }
        for row in source_rows
    ]
    figures = compute_bank_credit_figures(
        financial_rows,
        {},
        balance_sheet_review=reconcile_financial_rows(source_rows)["balance_sheet"],
    )
    output_path = tmp_path / "bank-credit-debt-component-mismatch.pdf"
    write_report_pdf(
        output_path,
        company_name="Debt Reconciliation Limited",
        report_label="Bank Credit Paper",
        report_type="bank_credit_paper",
        sections={
            "balance_sheet_debt_capacity": {
                "narrative": (
                    "Reported total debt does not reconcile to the disclosed short-term and "
                    "long-term debt components; confirm debt coverage and classification."
                ),
                "table": figures["balance_sheet_strength_table"],
            }
        },
        section_order=["balance_sheet_debt_capacity"],
        section_titles={"balance_sheet_debt_capacity": "Balance Sheet and Debt Capacity"},
        report_id=59,
        generated_at="2026-11-27 09:00:00",
        demo_mode=True,
    )

    with pdfplumber.open(output_path) as pdf:
        document_text = " ".join(
            " ".join((page.extract_text() or "").split()) for page in pdf.pages
        )

    assert "Reported debt components check" in document_text
    assert "Review variance ($10,000)" in document_text
    assert "confirm debt coverage and classification" in document_text


def test_pdf_body_pages_repeat_report_reference_code(tmp_path):
    output_path = tmp_path / "body-reference.pdf"

    write_report_pdf(
        output_path,
        company_name="Reference Footer Limited",
        report_label="Indicative Valuation Report",
        report_type="valuation_advisory",
        valuation_purpose="Prepare for a sale or transaction",
        sections={
            "introduction": "This report introduces the valuation scope and basis.",
            "executive_summary": "The report summarises the valuation conclusion.",
        },
        section_order=["introduction", "executive_summary"],
        section_titles={
            "introduction": "Introduction",
            "executive_summary": "Executive Summary",
        },
        report_id=42,
        generated_at="2026-07-04 09:15:00",
        demo_mode=False,
    )

    with pdfplumber.open(output_path) as pdf:
        body_text = "\n".join(page.extract_text() or "" for page in pdf.pages[1:])

    assert "AccountIQ | AIQ-VAL-000042" in body_text


def test_pdf_basis_page_includes_optional_research_hints(tmp_path):
    output_path = tmp_path / "research-hints.pdf"

    write_report_pdf(
        output_path,
        company_name="Research Hints Limited",
        report_label="Indicative Valuation Report",
        report_type="valuation_advisory",
        valuation_purpose="Understand what the business may be worth",
        intake_answers={
            "company_website": "https://example.co.nz",
            "company_location": "Auckland, New Zealand",
            "public_source_urls": ["https://www.linkedin.com/company/example"],
            "private_context": "A key contract renews next year.",
        },
        sections={
            "introduction": (
                "## Client and report purpose\n"
                "This report introduces the valuation scope and basis for the reader."
            )
        },
        section_order=["introduction"],
        section_titles={"introduction": "Introduction"},
        report_id=77,
        generated_at="2026-07-04 09:15:00",
    )

    with pdfplumber.open(output_path) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    normalised_text = " ".join(text.split())

    assert "Research hints provided" in normalised_text
    assert "Website: https://example.co.nz" in normalised_text
    assert "Location: Auckland, New Zealand" in normalised_text
    assert "Public links: https://www.linkedin.com/company/example" in normalised_text
    assert "Private valuation context: A key contract renews next year." in normalised_text


def test_pdf_basis_page_renders_five_answer_management_trail_before_report_body(tmp_path):
    output_path = tmp_path / "basis-management-input-trail.pdf"

    write_report_pdf(
        output_path,
        company_name="Management Trail Limited",
        report_label="Indicative Valuation Report",
        report_type="valuation_advisory",
        valuation_purpose="Prepare for a sale or transaction",
        intake_answers={
            "valuation_purpose": "sale_or_transaction",
            "owner_dependency": "shared",
            "customer_concentration": "10_to_25",
            "revenue_quality": "mixed",
            "revenue_outlook": "not_sure",
        },
        sections={
            "introduction": {
                "narrative": "This report introduces the valuation scope and basis."
            }
        },
        section_order=["introduction"],
        section_titles={"introduction": "Introduction"},
        report_id=44,
        generated_at="2026-07-04 09:15:00",
    )

    with pdfplumber.open(output_path) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    normalised_text = " ".join(text.split())

    report_letter_index = normalised_text.index("Report letter")
    scope_exclusions_index = normalised_text.index("Scope exclusions")
    management_trail_index = normalised_text.index("Management input trail")
    evidence_basis_index = normalised_text.index("Evidence and model basis")
    introduction_index = normalised_text.rindex("01 Introduction")

    assert report_letter_index < scope_exclusions_index < management_trail_index
    assert management_trail_index < evidence_basis_index < introduction_index
    assert "Prepared for Management Trail Limited" in normalised_text
    assert "Prepared by AccountIQ" in normalised_text
    assert "Indicative report preparation and evidence synthesis" in normalised_text
    assert "Engagement delivery channel to be agreed" in normalised_text
    assert "verified hosted service" in normalised_text
    assert "AccountIQ valuation team" not in normalised_text
    assert "Secure AccountIQ workspace" not in normalised_text
    assert "Purpose and reliance Prepare for a sale or transaction" in normalised_text
    assert "Important limitation This is an indicative valuation report only and is not an audit or assurance engagement" in normalised_text
    assert normalised_text.count("Management response") >= 5
    assert "Management responses are representations and are not independently verified by this report" in normalised_text
    assert "Management input - Valuation purpose" in normalised_text
    assert "Management input - Owner or key-person" in normalised_text
    assert "Informs continuity, handover risk, transition risk and specific-risk commentary" in normalised_text
    assert "Management input - Largest-customer" in normalised_text
    assert "10% to 25%" in normalised_text
    assert "Management input - Revenue predictability" in normalised_text
    assert "Management input - Revenue outlook" in normalised_text


def test_pdf_includes_reader_guidance_for_valuation_mechanics(tmp_path):
    output_path = tmp_path / "reader-guidance.pdf"

    write_report_pdf(
        output_path,
        company_name="Reader Guidance Limited",
        report_label="Indicative Valuation Report",
        report_type="valuation_advisory",
        sections={
            "business_overview": {
                "narrative": "The business context combines public research with management-confirmed private inputs.",
            },
            "market_position": {
                "narrative": "Public market evidence is cross-checked against company operating context.",
            },
            "valuation_methodology": {
                "narrative": (
                    "Discounted cash flow is the primary method. Researched EV/EBITDA evidence "
                    "provides an independent reasonableness cross-check."
                ),
            },
            "financial_performance": {
                "narrative": "Revenue and EBITDA have grown over the observed period.",
                "table": {
                    "headers": ["Year ending March", "FY23 Actual", "FY24 Actual", "FY25 Actual", "FY26 Forecast"],
                    "rows": [
                        ["Revenue", "$980,000", "$1,110,000", "$1,250,000", "$1,350,000"],
                        ["Less: direct costs / cost of sales", "($392,000)", "($427,400)", "($462,500)", "($499,500)"],
                        ["Gross profit", "$588,000", "$682,600", "$787,500", "$850,500"],
                        ["Less: operating expenses before EBITDA", "($423,000)", "($477,600)", "($547,500)", "($591,500)"],
                        ["Key expense breakdown - wages and salaries", "($240,000)", "($272,000)", "($310,000)", "($335,000)"],
                        ["Key expense breakdown - rent and occupancy", "($84,000)", "($90,000)", "($96,000)", "($102,000)"],
                        ["Key expense breakdown - other operating expenses", "($54,000)", "($63,000)", "($81,500)", "($89,500)"],
                        ["EBITDA", "$165,000", "$205,000", "$240,000", "$259,000"],
                        ["EBITDA margin", "16.8%", "18.5%", "19.2%", "19.2%"],
                    ],
                },
            },
            "financial_ratio_analysis": {
                "narrative": "Historical ratios show improving scale and operating leverage.",
                "table": {
                    "headers": ["Ratio", "FY23 Actual", "FY24 Actual", "FY25 Actual", "FY26 Forecast"],
                    "rows": [
                        ["Revenue growth", "Not available", "13.3%", "12.6%", "8.0%"],
                        ["Gross margin", "60.0%", "61.5%", "63.0%", "63.0%"],
                        ["EBITDA margin", "16.8%", "18.5%", "19.2%", "19.2%"],
                        ["Net profit margin", "10.7%", "11.5%", "12.0%", "12.1%"],
                    ],
                },
            },
            "normalisations_schedule": {
                "narrative": "Normalisations isolate maintainable operating earnings.",
                "table": {
                    "headers": ["Adjustment", "Amount", "Rationale"],
                    "rows": [
                        ["Owner remuneration above market", "$35,000", "Replace with an arm's-length management cost"],
                        ["One-off legal costs", "$12,000", "Non-recurring legal expenditure"],
                        ["Normalised FY25 EBITDA", "$287,000", "Reported EBITDA plus confirmed adjustments"],
                    ],
                },
            },
            "valuation_assumptions": {
                "narrative": "The source trail distinguishes uploaded, management-confirmed, public and model inputs.",
                "table": {
                    "headers": ["Assumption / input", "Value used", "Primary source", "Why it matters"],
                    "rows": [
                        [
                            "Normalised EBITDA",
                            "$287,000",
                            "Uploaded financial statements plus management-confirmed earnings adjustments",
                            "Sets the maintainable earnings base for DCF and multiples cross-checks.",
                        ],
                        [
                            "Revenue and earnings growth",
                            "8.0%",
                            "Management outlook: modest growth",
                            "Sets the explicit forecast growth assumption.",
                        ],
                        [
                            "Terminal growth",
                            "2.5%",
                            "Public research: New Zealand inflation input",
                            "Supports the terminal value assumption.",
                        ],
                        [
                            "WACC scenarios: high / mid / low valuation",
                            "9.9% / 11.5% / 13.4%",
                            "Public research: RBNZ risk-free rate and Damodaran ERP/beta",
                            "Discounts the forecast cash flows.",
                        ],
                        [
                            "Explicit forecast period",
                            "5 years",
                            "AccountIQ valuation model convention",
                            "Keeps the forecast horizon consistent across reports.",
                        ],
                        [
                            "Owner or key-person dependency",
                            "Responsibility is shared across leadership and team",
                            "Management-confirmed private input",
                            "Informs specific risk commentary.",
                        ],
                        [
                            "Largest-customer concentration",
                            "10% to 25%",
                            "Management-confirmed private input",
                            "Highlights concentration risk that is not usually visible online.",
                        ],
                        [
                            "Revenue predictability",
                            "A mix of recurring and one-off revenue",
                            "Management-confirmed private input",
                            "Distinguishes contracted revenue from transactional or project income.",
                        ],
                        [
                            "Revenue outlook",
                            "Modest growth",
                            "Management-confirmed private input",
                            "Documents the short-term outlook used to support the growth assumption.",
                        ],
                    ],
                },
            },
            "wacc_assumptions": {
                "narrative": "The high valuation uses the lowest WACC; the low valuation uses the highest WACC.",
                "table": {
                    "headers": ["Component", "High valuation", "Mid valuation", "Low valuation"],
                    "rows": [
                        ["WACC", "9.9%", "11.5%", "13.4%"],
                        ["Marketability discount rate", "11.8%", "11.8%", "11.8%"],
                    ],
                },
            },
            "balance_sheet_summary": {
                "narrative": "The bridge converts enterprise value to equity value.",
                "table": {
                    "headers": ["Balance sheet item", "Value"],
                    "rows": [
                        ["Accounts receivable / trade debtors", "$210,000"],
                        ["Inventory / stock", "$65,000"],
                        ["Total current assets", "$370,000"],
                        ["Accounts payable / trade creditors", "$155,000"],
                        ["Current debt / borrowings", "$60,000"],
                        ["Total current liabilities", "$260,000"],
                        ["Non-current debt / borrowings", "$100,000"],
                        ["Total assets", "$850,000"],
                        ["Total liabilities", "$420,000"],
                        ["Shareholders' equity / net assets", "$430,000"],
                        ["Net tangible operating assets (NTOA)", "$260,000"],
                        ["Midpoint enterprise value", "$2,314,000"],
                        ["Less: net debt", "($65,000)"],
                        ["Midpoint equity value before marketability discount", "$2,249,000"],
                        ["Marketability discount", "$265,382"],
                        ["Midpoint equity value after marketability discount", "$1,983,618"],
                    ],
                },
            },
            "multiples_crosscheck": {
                "narrative": "The market range is used as a reasonableness cross-check.",
                "table": {
                    "headers": ["Input", "Low", "Mid", "High"],
                    "rows": [
                        ["EV/EBITDA multiple", "5.0x", "6.0x", "7.0x"],
                        ["Normalised EBITDA", "$287,000", "$287,000", "$287,000"],
                        ["Indicated enterprise value", "$1,435,000", "$1,722,000", "$2,009,000"],
                    ],
                },
            },
            "dcf_analysis": {
                "narrative": "DCF bridge explains the forecast free cash flows.",
                "table": {
                    "headers": ["DCF item", "High valuation", "Mid valuation", "Low valuation"],
                    "rows": [
                        ["Enterprise value", "$3,209,000", "$2,624,000", "$2,152,000"],
                        ["Less: net debt", "($65,000)", "($65,000)", "($65,000)"],
                        ["Add: surplus assets", "$0", "$0", "$0"],
                        ["Equity value before marketability discount", "$3,144,000", "$2,559,000", "$2,087,000"],
                        ["Marketability discount rate", "11.8%", "11.8%", "11.8%"],
                        ["Marketability discount amount", "$370,992", "$301,962", "$246,266"],
                        ["Indicated equity value after marketability discount", "$2,773,008", "$2,257,038", "$1,840,734"],
                    ],
                },
                "cash_flow_schedule": {
                    "headers": ["Mid-case forecast", "Year 1", "Year 2", "Year 3", "Year 4", "Year 5"],
                    "rows": [
                        ["Revenue", "$1,350,000", "$1,458,000", "$1,574,640", "$1,700,611", "$1,836,660"],
                        ["Free cash flow to firm", "$198,731", "$214,630", "$231,800", "$250,344", "$270,372"],
                    ],
                },
            },
            "valuation_summary": {
                "narrative": "The DCF range is cross-checked against researched market multiples.",
                "table": {
                    "headers": ["Method / scenario", "Input", "Enterprise value", "Equity value before marketability discount", "Marketability discount", "Indicated equity value"],
                    "rows": [
                        ["DCF - high valuation", "9.9% WACC", "$3,209,000", "$3,144,000", "$370,992", "$2,773,008"],
                        ["DCF - midpoint", "11.5% WACC", "$2,624,000", "$2,559,000", "$301,962", "$2,257,038"],
                        ["DCF - low valuation", "13.4% WACC", "$2,152,000", "$2,087,000", "$246,266", "$1,840,734"],
                        ["Multiples - low", "5.0x EBITDA", "$1,435,000", "$1,370,000", "$161,660", "$1,208,340"],
                        ["Multiples - midpoint", "6.0x EBITDA", "$1,722,000", "$1,657,000", "$195,526", "$1,461,474"],
                        ["Multiples - high", "7.0x EBITDA", "$2,009,000", "$1,944,000", "$229,392", "$1,714,608"],
                    ],
                },
            },
            "sensitivity_and_risks": {
                "narrative": "Sensitivity and qualitative risk are considered separately.",
                "table": {
                    "headers": [
                        "Growth assumption / indicated equity value",
                        "High valuation / 9.9% WACC",
                        "Mid valuation / 11.5% WACC",
                        "Low valuation / 13.4% WACC",
                    ],
                    "rows": [
                        ["6.0%", "$2,563,580", "$2,089,580", "$1,707,580"],
                        ["8.0% - base", "$2,773,580", "$2,256,580", "$1,840,580"],
                        ["10.0%", "$2,996,580", "$2,434,580", "$1,982,580"],
                    ],
                },
                "specific_risk_factors": {
                    "headers": ["Specific risk factor", "Management input", "Valuation relevance", "Report treatment"],
                    "rows": [
                    ["Owner or key-person transition", "Shared", "Transition risk", "Confirm handover depth"],
                        ["Customer concentration", "10% to 25%", "Retention risk", "Review top customers"],
                        ["Revenue predictability", "Mixed", "Cash-flow certainty", "Review recurring revenue"],
                        ["Revenue outlook and pipeline", "Modest growth", "Forecast support", "Confirm pipeline"],
                        ["Other private context", "Key contract renewal", "Private risk", "Reflect in diligence"],
                    ],
                },
            },
            "comparable_evidence": {
                "narrative": "Comparable public evidence is retained as a reasonableness cross-check.",
                "table": {
                    "headers": ["Evidence", "Date", "Metric / multiple", "Relevance and limitation", "Source"],
                    "rows": [
                        [
                            "Business services sector dataset",
                            "Current dataset",
                            "EV/EBITDA benchmark",
                            "Broad listed-company evidence; larger and more liquid than the subject",
                            "Damodaran Online - https://pages.stern.nyu.edu/~adamodar/New_Home_Page/data.html",
                        ],
                        [
                            "NZ private-company valuation context",
                            "Valuation date",
                            "Risk-free and inflation inputs",
                            "Supports discount-rate inputs, not a transaction multiple",
                            "Reserve Bank of New Zealand - https://www.rbnz.govt.nz/statistics/series/exchange-and-interest-rates",
                        ],
                    [
                        "Subject company public profile",
                        "Valuation date",
                        "Operating and market context",
                        "Public profile information retained for company-fact corroboration",
                        "NZ Companies Office - https://companies-register.companiesoffice.govt.nz/",
                    ],
                    ],
                },
            },
            "sources": {
                "narrative": "Sources support the valuation assumptions.",
                "table": {
                    "headers": ["Source", "URL", "Supports / used for"],
                    "rows": [
                        [
                            "Reserve Bank of New Zealand",
                            "https://www.rbnz.govt.nz/statistics",
                            "Risk-free-rate and discount-rate context",
                        ],
                        [
                            "RBNZ inflation",
                            "https://www.rbnz.govt.nz/inflation",
                            "Long-term inflation and terminal-growth context",
                        ],
                        [
                            "Companies Office",
                            "https://companies-register.companiesoffice.govt.nz",
                            "Company public-profile corroboration",
                        ],
                    ],
                },
            },
            "disclaimer": (
                "## Indicative purpose and reliance\n"
                "This report is indicative only and has been prepared solely for the stated valuation "
                "purpose. It does not constitute financial advice and should not be relied upon as a "
                "substitute for independent professional, legal, tax or accounting advice. No responsibility "
                "is accepted to any third party who obtains or relies on this report.\n\n"
                "## Information and valuation date\n"
                "The analysis relies on management-supplied information, extracted financial records and "
                "identified public sources. Those inputs have not been independently audited."
            ),
        },
        section_order=[
            "business_overview",
            "market_position",
            "valuation_methodology",
            "financial_performance",
            "financial_ratio_analysis",
            "normalisations_schedule",
            "valuation_assumptions",
            "wacc_assumptions",
            "dcf_analysis",
            "valuation_summary",
            "multiples_crosscheck",
            "balance_sheet_summary",
            "sensitivity_and_risks",
            "comparable_evidence",
            "sources",
            "disclaimer",
        ],
        section_titles={
            "business_overview": "Overview",
            "market_position": "Market Position",
            "valuation_methodology": "Valuation Methodology Adopted",
            "financial_performance": "Financial Performance",
            "financial_ratio_analysis": "Historical Ratio Analysis",
            "normalisations_schedule": "Normalisations",
            "valuation_assumptions": "Valuation Approach and Assumptions",
            "wacc_assumptions": "Discount Rate and Cost of Capital",
            "dcf_analysis": "Discounted Cash Flow Analysis",
            "valuation_summary": "Indicative Valuation Summary",
            "multiples_crosscheck": "Multiples Cross-check",
            "balance_sheet_summary": "Balance Sheet Summary",
            "sensitivity_and_risks": "Sensitivity and Specific Risks",
            "comparable_evidence": "Comparable Evidence Appendix",
            "sources": "Sources and References",
            "disclaimer": "Disclaimer",
        },
        report_id=88,
        generated_at="2026-07-04 09:15:00",
    )

    with pdfplumber.open(output_path) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    normalised_text = " ".join(text.split())

    assert "Business context at a glance" in normalised_text
    assert "Owner or key-person dependency Responsibility is shared" in normalised_text
    assert "across leadership and team" in normalised_text
    assert "Customer concentration 10% to 25%" in normalised_text
    assert "Revenue predictability A mix of recurring and" in normalised_text
    assert "one-off revenue" in normalised_text
    assert "Revenue outlook Modest growth" in normalised_text
    assert "Market context at a glance" in normalised_text
    assert "Public sources retained 6" in normalised_text
    assert "Benchmark evidence Public evidence supports" in normalised_text
    assert "sector or EV/EBITDA context" in normalised_text or "sector or EV / EBITDA context" in normalised_text
    assert "Public profile support Public sources support" in normalised_text
    assert "the company profile or operating context" in normalised_text
    assert "Methodology at a glance" in normalised_text
    assert "Valuation approach selection" in normalised_text
    methodology_first_index = normalised_text.index("Valuation Methodology Adopted")
    methodology_index = normalised_text.index(
        "Valuation Methodology Adopted",
        methodology_first_index + 1,
    )
    methodology_panel_index = normalised_text.index("Methodology at a glance", methodology_index)
    method_selection_index = normalised_text.index("Valuation approach selection", methodology_index)
    assert methodology_panel_index < method_selection_index
    assert "Income approach - DCF" in normalised_text
    assert "Adopted as primary" in normalised_text
    assert "Market approach -" in normalised_text
    assert "EV/EBITDA cross-check" in normalised_text
    assert "Asset approach / net assets" in normalised_text
    assert "Primary valuation method Discounted cash flow" in normalised_text
    assert "Discount-rate range 9.9% - 13.4%" in normalised_text
    assert "Selected multiple cross-check 5.0x - 7.0x EV/EBITDA" in normalised_text
    assert "Trading performance at a glance" in normalised_text
    assert "Revenue bridge $980,000 to $1,350,000" in normalised_text
    assert "Direct-cost bridge ($392,000) to ($499,500)" in normalised_text
    assert "Gross profit bridge $588,000 to $850,500" in normalised_text
    assert "Operating expense bridge ($423,000) to ($591,500)" in normalised_text
    assert "EBITDA bridge $165,000 to $259,000" in normalised_text
    assert "Latest actual EBITDA $240,000" in normalised_text
    financial_first_index = normalised_text.index("Financial Performance")
    financial_index = normalised_text.index("Financial Performance", financial_first_index + 1)
    trading_panel_index = normalised_text.index(
        "Trading performance at a glance",
        financial_index,
    )
    financial_table_index = normalised_text.index("Year ending March", financial_index)
    assert trading_panel_index < financial_table_index
    assert "Margin and growth at a glance" in normalised_text
    assert "Latest revenue growth 8.0%" in normalised_text
    assert "Gross margin bridge 60.0% to 63.0%" in normalised_text
    assert "EBITDA margin bridge 16.8% to 19.2%" in normalised_text
    ratio_first_index = normalised_text.index("Historical Ratio Analysis")
    ratio_index = normalised_text.index("Historical Ratio Analysis", ratio_first_index + 1)
    margin_panel_index = normalised_text.index(
        "Margin and growth at a glance",
        ratio_index,
    )
    ratio_table_index = normalised_text.index("Ratio FY23", ratio_index)
    assert margin_panel_index < ratio_table_index
    assert "Normalised EBITDA bridge" in normalised_text
    assert "Uploaded EBITDA basis" in normalised_text
    assert "$240,000" in normalised_text
    assert "Net normalisation" in normalised_text
    assert "$47,000" in normalised_text
    assert "Normalisation impact at a glance" in normalised_text
    assert "Confirmed adjustments 2" in normalised_text
    assert "Net EBITDA adjustment $47,000" in normalised_text
    assert "Normalised EBITDA $287,000" in normalised_text
    normalisations_first_index = normalised_text.index("Normalisations")
    normalisations_index = normalised_text.index("Normalisations", normalisations_first_index + 1)
    normalisation_panel_index = normalised_text.index(
        "Normalisation impact at a glance",
        normalisations_index,
    )
    normalisations_table_index = normalised_text.index("Adjustment Amount Rationale", normalisations_index)
    assert normalisation_panel_index < normalisations_table_index
    assert "Assumption basis at a glance" in normalised_text
    assert "Maintainable earnings base $287,000" in normalised_text
    assert "Growth assumption 8.0%" in normalised_text
    assert "Public research inputs 2" in normalised_text
    assert "Management-confirmed inputs 5" in normalised_text
    assert "Technical model inputs 1" in normalised_text
    assert "How the discount rate drives the range" in normalised_text
    assert "High valuation discount rate 9.9%" in normalised_text
    assert "Marketability discount rate 11.8%" in normalised_text
    wacc_first_index = normalised_text.index("Discount Rate and Cost of Capital")
    wacc_index = normalised_text.index("Discount Rate and Cost of Capital", wacc_first_index + 1)
    wacc_panel_index = normalised_text.index(
        "How the discount rate drives the range",
        wacc_index,
    )
    wacc_table_index = normalised_text.index("Component High valuation", wacc_index)
    assert wacc_panel_index < wacc_table_index
    assert "How the selected multiple cross-check is used" in normalised_text
    assert "selected multiple cross-check is used" in normalised_text.lower()
    assert "5.0x - 7.0x" in normalised_text
    assert "Implied enterprise value range $1,435,000 - $2,009,000" in normalised_text
    assert "Implied multiple reconciliation" in normalised_text
    assert "DCF implied EV/EBITDA range" in normalised_text
    assert "7.5x - 11.2x" in normalised_text
    assert "3.1x above cross-check midpoint" in normalised_text
    multiples_first_index = normalised_text.index("Multiples Cross-check")
    multiples_index = normalised_text.index("Multiples Cross-check", multiples_first_index + 1)
    multiples_panel_index = normalised_text.index(
        "How the selected multiple cross-check is used",
        multiples_index,
    )
    multiples_table_index = normalised_text.index("Input Low Mid High", multiples_index)
    assert multiples_panel_index < multiples_table_index
    assert "DCF forecast bridge at a glance" in normalised_text
    assert "DCF enterprise value range $2,152,000 - $3,209,000" in normalised_text
    assert "Revenue forecast bridge $1,350,000 to $1,836,660" in normalised_text
    assert "Free cash flow bridge $198,731 to $270,372" in normalised_text
    dcf_first_index = normalised_text.index("Discounted Cash Flow Analysis")
    dcf_index = normalised_text.index("Discounted Cash Flow Analysis", dcf_first_index + 1)
    dcf_forecast_panel_index = normalised_text.index("DCF forecast bridge at a glance", dcf_index)
    dcf_table_index = normalised_text.index("DCF item High valuation", dcf_index)
    assert dcf_forecast_panel_index < dcf_table_index
    assert "Valuation range at a glance" in normalised_text
    assert "Primary DCF range $2,152,000 - $3,209,000" in normalised_text
    assert "Selected multiple cross-check range $1,208,340 - $1,714,608" in normalised_text
    assert "DCF vs multiple midpoint $902,000 above" in normalised_text
    valuation_summary_first_index = normalised_text.index("Indicative Valuation Summary")
    valuation_summary_index = normalised_text.index(
        "Indicative Valuation Summary",
        valuation_summary_first_index + 1,
    )
    valuation_range_panel_index = normalised_text.index(
        "Valuation range at a glance",
        valuation_summary_index,
    )
    valuation_summary_table_index = normalised_text.index(
        "Method / scenario",
        valuation_summary_index,
    )
    assert valuation_range_panel_index < valuation_summary_table_index
    assert "Sensitivity takeaway at a glance" in normalised_text
    assert "Base sensitivity case $2,256,580" in normalised_text
    assert "Quantified equity span $1,707,580 - $2,996,580" in normalised_text
    assert "Growth cases tested 6.0% to 10.0%" in normalised_text
    assert "Specific risk factors 5" in normalised_text
    sensitivity_first_index = normalised_text.index("Sensitivity and Specific Risks")
    sensitivity_index = normalised_text.index(
        "Sensitivity and Specific Risks",
        sensitivity_first_index + 1,
    )
    sensitivity_panel_index = normalised_text.index(
        "Sensitivity takeaway at a glance",
        sensitivity_index,
    )
    sensitivity_matrix_index = normalised_text.index(
        "High valuation / 9.9% Mid valuation / 11.5%",
        sensitivity_index,
    )
    assert sensitivity_panel_index < sensitivity_matrix_index
    assert "Comparable evidence at a glance" in normalised_text
    assert "Evidence rows 3" in normalised_text
    assert "Source URLs retained 3" in normalised_text
    assert "Market multiple support Market evidence supports" in normalised_text
    assert "the EV/EBITDA cross-check" in normalised_text
    assert "Comparability caveat Limitations explained as a" in normalised_text
    assert "reasonableness check" in normalised_text
    comparable_first_index = normalised_text.index("Comparable Evidence Appendix")
    comparable_index = normalised_text.index(
        "Comparable Evidence Appendix",
        comparable_first_index + 1,
    )
    comparable_panel_index = normalised_text.index(
        "Comparable evidence at a glance",
        comparable_index,
    )
    comparable_table_index = normalised_text.index("Evidence Date Metric", comparable_index)
    assert comparable_panel_index < comparable_table_index
    assert "Enterprise-to-equity bridge" in normalised_text
    assert "Current balance sheet position $370,000 current assets vs" in normalised_text
    assert "$260,000 current liabilities" in normalised_text
    assert "Total asset and liability base $850,000 total assets vs" in normalised_text
    assert "$420,000 total liabilities" in normalised_text
    assert "Reported net assets $430,000" in normalised_text
    assert "Net debt bridge ($65,000)" in normalised_text
    assert "Midpoint equity value after marketability discount $1,983,618" in normalised_text
    balance_first_index = normalised_text.index("Balance Sheet Summary")
    balance_index = normalised_text.index("Balance Sheet Summary", balance_first_index + 1)
    bridge_panel_index = normalised_text.index("Enterprise-to-equity bridge", balance_index)
    balance_table_index = normalised_text.index("Balance sheet item Value", balance_index)
    assert bridge_panel_index < balance_table_index
    assert "Source trail at a glance" in normalised_text
    assert "Public URLs retained 3" in normalised_text
    assert "Discount-rate support Public sources retained" in normalised_text
    assert "for WACC inputs" in normalised_text
    assert "Terminal-growth support Inflation source retained" in normalised_text
    assert "for terminal growth" in normalised_text
    assert "Business context support Public profile sources" in normalised_text
    assert "retained for business context" in normalised_text
    sources_first_index = normalised_text.index("Sources and References")
    sources_index = normalised_text.index("Sources and References", sources_first_index + 1)
    source_trail_panel_index = normalised_text.index("Source trail at a glance", sources_index)
    sources_table_index = normalised_text.index("Source URL Supports / used for", sources_index)
    assert source_trail_panel_index < sources_table_index
    assert "Reliance at a glance" in normalised_text
    assert "Intended use Stated purpose only" in normalised_text
    assert "Advice status Not advice" in normalised_text
    disclaimer_first_index = normalised_text.index("Disclaimer")
    disclaimer_index = normalised_text.index("Disclaimer", disclaimer_first_index + 1)
    reliance_panel_index = normalised_text.index("Reliance at a glance", disclaimer_index)
    disclaimer_narrative_index = normalised_text.index(
        "Indicative purpose and reliance",
        disclaimer_index,
    )
    assert reliance_panel_index < disclaimer_narrative_index
