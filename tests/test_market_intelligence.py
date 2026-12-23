import hashlib
import json
import shutil
import sys
from pathlib import Path

import pdfplumber
import pytest
from openpyxl import Workbook

from scripts.audit_market_trade import audit_trade


BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from main import _e2e_report_content, _render_report_sections_html, _validate_generated_report_content
from market_intelligence import (
    apply_market_intelligence_to_report_content,
    enrich_research_brief_with_market_intelligence,
    load_current_market_intelligence,
    market_intelligence_prompt_payload,
)
from report_prompts import SECTION_SCHEMAS
from report_rendering import write_report_pdf
from sector_library import load_sector_library, match_sector_report


def test_trade_workbook_audit_checks_annual_columns_and_hash(tmp_path):
    workbook_path = tmp_path / "trade.xlsx"
    workbook = Workbook()
    workbook.active.title = "Table 1.02"
    workbook.active.append(["2026", "Nov", "P", 10, 13, -3, 20, 25, -5, 100, 130, -30])
    workbook.save(workbook_path)
    snapshot = {
        "source_audit": {"trade_workbook_audit": {
            "sheet": "Table 1.02", "sha256": hashlib.sha256(workbook_path.read_bytes()).hexdigest()
        }},
        "charts": [{"id": "merchandise_trade", "series": [
            {"name": name, "values": [{"period": "Nov 26", "value": value}]}
            for name, value in (("Goods exports (fob)", 10), ("Goods imports (cif)", 13),
                                ("Goods trade balance (exports fob less imports cif)", -3))
        ]}],
        "macro_indicators": [{"id": "goods_trade_balance", "value": -3}],
        "sector_scale": {"import_distribution": {"secondary_context": {
            "annual_exports_nzd_b": .1, "value_nzd_b": .13, "annual_balance_nzd_b": -.03
        }}},
    }
    snapshot_path = tmp_path / "snapshot.json"
    snapshot_path.write_text(json.dumps(snapshot))
    assert audit_trade(snapshot_path, workbook_path)["annual_observations"] == 3
    snapshot["sector_scale"]["import_distribution"]["secondary_context"]["value_nzd_b"] = .1
    snapshot_path.write_text(json.dumps(snapshot))
    with pytest.raises(ValueError, match="Annual exports"):
        audit_trade(snapshot_path, workbook_path)
    workbook_path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA-256"):
        audit_trade(snapshot_path, workbook_path)


def test_current_quarterly_snapshot_has_macro_sources_and_every_sector():
    index, snapshot = load_current_market_intelligence()
    sector_index, _reports = load_sector_library()

    current = next(
        item for item in index["snapshots"]
        if item["file"] == index["current_snapshot"]
    )
    assert snapshot["snapshot_id"] == current["snapshot_id"]
    assert snapshot["as_of_date"] == current["as_of_date"]
    assert len(snapshot["macro_indicators"]) >= 6
    assert {"cpi", "ocr", "gdp_qoq", "net_migration", "population", "unemployment"} <= {
        item["id"] for item in snapshot["macro_indicators"]
    }
    assert {item["sector_id"] for item in sector_index["sectors"]} == set(snapshot["sector_scale"])
    assert len(snapshot["sources"]) >= 8
    assert {chart["id"] for chart in snapshot["charts"]} >= {
        "inflation_and_ocr", "gdp_growth", "net_migration", "unemployment"
    }
    assert all(
        len(series["values"]) >= 8
        for chart in snapshot["charts"]
        for series in chart["series"]
    )


def test_private_sector_scale_is_not_described_as_market_capitalisation():
    _index, snapshot = load_current_market_intelligence()
    for sector_id, measure in snapshot["sector_scale"].items():
        if measure["measure_kind"] != "sector_turnover_proxy":
            continue
        assert measure["rolling_four_quarter_nzd_m"] > 0, sector_id
        assert measure["series_reference"].startswith("BDCQ."), sector_id
        assert "market cap" not in str(measure).lower(), sector_id
        assert len(measure["series"]) == 9, sector_id


def test_sector_turnover_rollups_reconcile_to_chart_series():
    _index, snapshot = load_current_market_intelligence()
    for sector_id, measure in snapshot["sector_scale"].items():
        if measure["measure_kind"] == "structural_scale":
            measure = measure["broad_comparator"]
        values = [item["value"] for item in measure["series"]]
        latest_four_quarters = sum(values[-4:])
        prior_four_quarters = sum(values[-8:-4])
        assert round(latest_four_quarters, 3) == measure["rolling_four_quarter_nzd_m"], sector_id
        if "prior_four_quarter_nzd_m" in measure:
            assert round(prior_four_quarters, 3) == measure["prior_four_quarter_nzd_m"], sector_id
        assert round((latest_four_quarters / prior_four_quarters - 1) * 100, 1) == measure["annual_change_pct"], sector_id


def test_ece_uses_structural_scale_and_labels_broad_comparator_low_fit():
    _index, snapshot = load_current_market_intelligence()
    ece = snapshot["sector_scale"]["early_childhood_education_and_care"]

    assert ece["measure_kind"] == "structural_scale"
    assert {item["label"] for item in ece["metrics"]} >= {
        "Licensed services",
        "Children attending during census week",
        "Teaching staff",
    }
    metric_values = {item["label"]: item["value"] for item in ece["metrics"]}
    assert metric_values["Licensed services"] == 4_390
    assert metric_values["Children attending during census week"] == 193_033
    assert metric_values["Teaching staff"] == 33_712
    assert metric_values["Education-and-care occupancy"] == 82
    assert ece["published_date"] == "2025-12"
    assert ece["data_checked_date"] == "2026-12-16"
    assert ece["source_url"] == (
        "https://www.educationcounts.govt.nz/publications/ECE/annual-early-childhood-education-census/"
        "annual-ece-census-2025-fact-sheets"
    )
    assert ece["broad_comparator"]["boundary_fit"] == "low"
    assert "Do not present" in ece["broad_comparator"]["note"]


def test_latest_snapshot_refreshes_available_sources_and_marks_upcoming_releases():
    index, snapshot = load_current_market_intelligence()
    indicators = {item["id"]: item for item in snapshot["macro_indicators"]}
    availability = {item["source_id"]: item for item in snapshot["data_availability"]}

    assert indicators["unemployment"]["value"] == 5.7
    assert indicators["unemployment"]["period"] == "September 2026 quarter"
    assert indicators["unemployment"]["published_date"] == "2026-11-04"
    assert indicators["ocr"]["value"] == 3.0
    assert indicators["ocr"]["period"] == "9 December 2026"
    assert indicators["ocr"]["published_date"] == "2026-12-09"
    assert indicators["ocr"]["source_url"].endswith("ocr-increased-by-25-basis-points-to-3-percent")
    assert indicators["population"]["value"] == 5_372_400
    assert indicators["population"]["period"] == "30 September 2026"
    assert indicators["population"]["published_date"] == "2026-11-17"
    assert snapshot["snapshot_id"] == "nz-market-intelligence-2026-q4-2026-12-21-r2"
    assert snapshot["as_of_date"] == "2026-12-21"
    assert snapshot["next_review_date"] == "2027-01-22"
    assert "November monthly trade" in snapshot["refresh_note"]
    assert "annual trade context" in snapshot["refresh_note"]
    assert snapshot["source_audit"]["checked_date"] == "2026-12-21"
    assert snapshot["source_audit"]["bfd_observations_matched"] == 63
    assert snapshot["source_audit"]["bfd_periods"][-1] == "September 2026"
    assert snapshot["source_audit"]["manufacturing_reconciliation_difference_nzd_m"] == 2
    assert snapshot["source_audit"]["numeric_changes_from_previous_snapshot"] is True
    assert snapshot["source_audit"]["independent_bfd_verification"]["sector_chart_observations_matched"] == 72
    assert snapshot["prior_snapshot_id"] == "nz-market-intelligence-2026-q4-2026-12-21"
    assert snapshot["source_audit"]["migration_series_audit"]["observations_matched"] == 13
    assert snapshot["source_audit"]["migration_series_audit"]["previous_release_revision"]["prior_release_value_people"] == 22_611
    assert snapshot["source_audit"]["migration_series_audit"]["previous_release_revision"]["october_release_revised_value_people"] == 20_767
    assert "September 2026" in snapshot["economy_summary"]["narrative"]
    assert "BFD sales" in snapshot["economy_summary"]["valuation_implications"]
    assert "BFD sales" in snapshot["economy_summary"]["credit_implications"]
    assert len(snapshot["economy_summary"]["narrative"].split()) <= 140
    assert "NZ$214bn" not in snapshot["economy_summary"]["valuation_implications"]
    assert "8.3%" not in snapshot["economy_summary"]["credit_implications"]
    assert "inter-industry sales" in snapshot["economy_summary"]["valuation_implications"]
    assert "actual margins, prices" in snapshot["economy_summary"]["credit_implications"]
    assert indicators["net_migration"]["value"] == 22_501
    assert indicators["net_migration"]["period"] == "Year ended October 2026"
    assert indicators["net_migration"]["published_date"] == "2026-12-10"
    assert indicators["net_migration"]["source_series_identifier"].startswith("ITM.SEMANE")
    assert indicators["net_migration"]["source_url"].endswith("international-migration-october-2026/")
    assert availability["stats_nz_migration"]["status"] == "latest_release_available"
    assert availability["stats_nz_migration"]["retained_period"] == "Year ended October 2026 (provisional)"
    assert availability["stats_nz_migration"]["next_expected_release"] == "2027-01-22"
    assert availability["stats_nz_population"]["next_expected_release"] == "2027-02-17"
    assert "Population measures 2025" in availability["stats_nz_population"]["warning"]
    assert indicators["gdp_qoq"]["value"] == 0.3
    assert indicators["gdp_qoq"]["period"] == "September 2026 quarter"
    assert indicators["gdp_qoq"]["published_date"] == "2026-12-17"
    assert availability["stats_nz_gdp"]["next_expected_release"] == "2027-03-18"
    assert "June growth was revised to 0.0%" in availability["stats_nz_gdp"]["warning"]
    assert availability["stats_nz_trade"]["next_expected_release"] == "2027-01-29"
    assert "published 18 December 2026" in availability["stats_nz_trade"]["warning"]
    assert availability["rbnz_ocr"]["status"] == "latest_release_available"
    assert availability["rbnz_ocr"]["retained_period"] == "9 December 2026"
    assert availability["rbnz_ocr"]["next_expected_release"] == "2027-02-10"
    assert "increases are likely" in availability["rbnz_ocr"]["warning"].lower()
    assert availability["stats_nz_admin_population_2025"]["status"] == "context_only_not_official"
    assert "not official statistics" in availability["stats_nz_admin_population_2025"]["warning"]
    assert "stats_nz_admin_population_2025" in indicators["population"]["context_source_ids"]
    assert availability["stats_nz_bfd"]["retained_period"] == "September 2026 quarter"
    assert availability["stats_nz_bfd"]["next_expected_release"] == "2027-03-11"
    assert "STALE-PERIOD NOTE" not in availability["stats_nz_bfd"]["warning"]
    assert availability["stats_nz_trade"]["retained_period"] == "November 2026 (provisional)"
    assert availability["stats_nz_trade"]["next_expected_release"] == "2027-01-29"
    assert availability["education_counts_ece"]["retained_period"].startswith("2025 ECE census week")
    assert availability["education_counts_ece"]["related_source_id"] == "education_counts_ece_prior_participation"
    assert "not provider structure" in availability["education_counts_ece"]["warning"]
    assert availability["education_counts_ece"]["structural_collection_status_period"] == "22–28 June 2026"
    ece_warning = availability["education_counts_ece"]["warning"]
    assert "2026 structural factsheets" in ece_warning and "not listed" in ece_warning
    assert indicators["bfd_all_industries_sales"]["value"] == 214
    assert indicators["bfd_all_industries_sales"]["annual_change_pct"] == 8.3
    assert snapshot["sector_scale"]["logistics"]["series"][-1] == {"period": "Sep 26", "value": 11871}
    assert snapshot["sector_scale"]["early_childhood_education_and_care"]["broad_comparator"]["latest_quarter_nzd_m"] == 1085
    assert snapshot["sector_scale"]["import_distribution"]["secondary_context"]["value_nzd_b"] == pytest.approx(95.281312115)
    assert snapshot["sector_scale"]["import_distribution"]["secondary_context"]["annual_balance_nzd_b"] == pytest.approx(-8.560694662)
    assert snapshot["source_audit"]["trade_workbook_audit"]["monthly_chart_observations_matched"] == 39
    assert any(item["file"] == "2026-q4-2026-10-26.json" for item in index["snapshots"])


def test_new_quarterly_snapshot_preserves_the_previous_snapshot_immutably():
    project_root = Path(__file__).resolve().parent.parent
    prior_path = project_root / "sector_reports/quarterly/2026-q4-2026-12-05.json"
    prior_hash = hashlib.sha256(prior_path.read_bytes()).hexdigest()

    assert prior_hash == "2b850e42785f9cbe138f36d4266bbe3ddbb32c0c7c60f1156b0aaddb49876bf6"
    previous_path = project_root / "sector_reports/quarterly/2026-q4-2026-12-07.json"
    previous_hash = hashlib.sha256(previous_path.read_bytes()).hexdigest()
    assert previous_hash == "9d45a8bf24b4f34b33f668f0aea0652e95480972331fc0094f8f5839ecd9f647"
    previous_revision = project_root / "sector_reports/quarterly/2026-q4-2026-12-08.json"
    previous_revision_hash = hashlib.sha256(previous_revision.read_bytes()).hexdigest()
    assert previous_revision_hash == "12bc43387a3595b65786bbde8a5d02f7c74d000af339a28eaf325d9b8f27501c"
    previous_revision_2 = project_root / "sector_reports/quarterly/2026-q4-2026-12-08-r2.json"
    previous_revision_2_hash = hashlib.sha256(previous_revision_2.read_bytes()).hexdigest()
    assert previous_revision_2_hash == "3485a30c4cbab7025e10ca845a9f5f274fc2fd8fa3ca4a3e486a142ecb5e3aed"
    previous_revision_3 = project_root / "sector_reports/quarterly/2026-q4-2026-12-08-r3.json"
    previous_revision_3_hash = hashlib.sha256(previous_revision_3.read_bytes()).hexdigest()
    assert previous_revision_3_hash == "92b00e7bbec372c79350400701b31bb11571ee10779ac0eb7f9e63a95aeda127"
    previous_r1 = project_root / "sector_reports/quarterly/2026-q4-2026-12-09.json"
    previous_r1_hash = hashlib.sha256(previous_r1.read_bytes()).hexdigest()
    assert previous_r1_hash == "aa26520d982e57a0f20c522b78619d5686b6187fe57ff482761c10a7de916d79"
    previous_r2 = project_root / "sector_reports/quarterly/2026-q4-2026-12-09-r2.json"
    previous_r2_hash = hashlib.sha256(previous_r2.read_bytes()).hexdigest()
    assert previous_r2_hash == "8c3b371a4efe637f691cd2fb16f47d50915b5000a6e246a3da4d0812ca54b720"
    previous_r3 = project_root / "sector_reports/quarterly/2026-q4-2026-12-09-r3.json"
    previous_r3_hash = hashlib.sha256(previous_r3.read_bytes()).hexdigest()
    assert previous_r3_hash == "2de7ca9e56a41a0ceecdb749b076fcd1f0c979fe317f857dd1528288ad168282"
    previous_r4 = project_root / "sector_reports/quarterly/2026-q4-2026-12-09-r4.json"
    previous_r4_hash = hashlib.sha256(previous_r4.read_bytes()).hexdigest()
    assert previous_r4_hash == "f4af16d7b9b629559da0bb9f79478b9efdb4ce6370882aeea2f349613023b205"
    index, snapshot = load_current_market_intelligence()
    previous_snapshot = project_root / "sector_reports/quarterly/2026-q4-2026-12-14.json"
    previous_snapshot_hash = hashlib.sha256(previous_snapshot.read_bytes()).hexdigest()
    assert previous_snapshot_hash == "46841b4a856b41e294cdb552f0e40bde6c69167757d82e06d8bdf90e28a874d3"
    previous_r5 = project_root / "sector_reports/quarterly/2026-q4-2026-12-09-r5.json"
    previous_r5_hash = hashlib.sha256(previous_r5.read_bytes()).hexdigest()
    assert previous_r5_hash == "e419cbc01d455cf3fb544d37fe74f075d87a8cfea9b587c8910ef5a1fd3533d2"
    previous_december_15 = project_root / "sector_reports/quarterly/2026-q4-2026-12-15.json"
    assert hashlib.sha256(previous_december_15.read_bytes()).hexdigest() == "267a7436488f420c22ff4b18b8d8ffbeeb04630084cf7cb881617c37f1bf3585"
    previous_december_17 = project_root / "sector_reports/quarterly/2026-q4-2026-12-17.json"
    assert hashlib.sha256(previous_december_17.read_bytes()).hexdigest() == "6920c7898187c7f1f734307b12b0ced4952310f3ca4a14ed82d10756956b577d"
    previous_r3_snapshot = project_root / "sector_reports/quarterly/2026-q4-2026-12-17-r3.json"
    assert hashlib.sha256(previous_r3_snapshot.read_bytes()).hexdigest() == "34ef0e065378ca3f3a4f4cd1942c51a5536b29e030db420ce3c5b1259a984bcf"
    assert index["current_snapshot"] == "2026-q4-2026-12-21-r2.json"
    assert snapshot["prior_snapshot_id"] == "nz-market-intelligence-2026-q4-2026-12-21"
    assert snapshot["source_audit"]["numeric_changes_from_previous_snapshot"] is True
    assert hashlib.sha256(previous_r2.read_bytes()).hexdigest() == previous_r2_hash
    assert hashlib.sha256(previous_r3.read_bytes()).hexdigest() == previous_r3_hash
    assert hashlib.sha256(previous_r4.read_bytes()).hexdigest() == previous_r4_hash
    assert hashlib.sha256(previous_r5.read_bytes()).hexdigest() == previous_r5_hash


def test_current_gdp_chart_matches_revised_september_release():
    _index, snapshot = load_current_market_intelligence()
    chart = next(chart for chart in snapshot["charts"] if chart["id"] == "gdp_growth")
    assert [(point["period"], point["value"]) for point in chart["series"][0]["values"]] == [
        ("Dec 24", 0.1), ("Mar 25", 0.9), ("Jun 25", -0.9), ("Sep 25", 1.0),
        ("Dec 25", 0.5), ("Mar 26", 0.8), ("Jun 26", 0.0), ("Sep 26", 0.3),
    ]
    audit = snapshot["source_audit"]["gdp_chart_verification"]
    assert audit["observations_matched"] == 8
    assert audit["published_date"] == "2026-12-17"
    prior = Path(__file__).resolve().parent.parent / "sector_reports/quarterly/2026-q4-2026-12-17-r2.json"
    assert hashlib.sha256(prior.read_bytes()).hexdigest() == "e4605a403001c3bf56ea6b8c05d4a8c6cd1790de652ebebc5e336ff7bd9e68a9"


def test_running_loader_picks_up_a_changed_snapshot_index(tmp_path, monkeypatch):
    source_dir = Path(__file__).resolve().parent.parent / "sector_reports" / "quarterly"
    index = json.loads((source_dir / "index.json").read_text(encoding="utf-8"))
    for filename in ("2026-q4-2026-12-15.json", "2026-q4-2026-12-16.json"):
        shutil.copyfile(source_dir / filename, tmp_path / filename)
    monkeypatch.setenv("ACCOUNTIQ_MARKET_INTELLIGENCE_DIR", str(tmp_path))
    index["current_snapshot"] = "2026-q4-2026-12-15.json"
    (tmp_path / "index.json").write_text(json.dumps(index), encoding="utf-8")
    assert load_current_market_intelligence()[1]["snapshot_id"].endswith("2026-12-15")

    index["current_snapshot"] = "2026-q4-2026-12-16.json"
    (tmp_path / "index.json").write_text(json.dumps(index), encoding="utf-8")
    assert load_current_market_intelligence()[1]["snapshot_id"].endswith("2026-12-16")


def test_current_snapshot_includes_official_wage_cost_indicator_and_history():
    _index, snapshot = load_current_market_intelligence()
    indicators = {item["id"]: item for item in snapshot["macro_indicators"]}
    wage = indicators["wage_growth_lci"]

    assert wage["value"] == 2.1
    assert wage["period"] == "September 2026 quarter"
    assert wage["published_date"] == "2026-11-04"
    assert wage["source_id"] == "stats_nz_labour"
    chart = next(item for item in snapshot["charts"] if item["id"] == "inflation_and_ocr")
    wage_series = next(
        item for item in chart["series"]
        if item["name"] == "Annual wage inflation (LCI, all sectors)"
    )
    assert len(wage_series["values"]) == 9
    assert wage_series["values"][-1] == {"period": "Sep 26", "value": 2.1}
    assert wage_series["source_series_identifier"].startswith("Stats NZ Labour Cost Index")


def test_migration_chart_uses_revised_official_rolling_values_without_gaps():
    _index, snapshot = load_current_market_intelligence()
    indicator = next(item for item in snapshot["macro_indicators"] if item["id"] == "net_migration")
    chart = next(item for item in snapshot["charts"] if item["id"] == "net_migration")
    series = chart["series"][0]
    values = {item["period"]: item["value"] for item in series["values"]}

    assert indicator["value"] == 22_501
    assert indicator["period"] == "Year ended October 2026"
    assert indicator["published_date"] == "2026-12-10"
    assert indicator["source_url"].endswith("international-migration-october-2026/")
    assert series["source_series_identifier"].startswith("ITM.SEMANE")
    assert series["published_date"] == "2026-12-10"
    assert [item["period"] for item in series["values"][-3:]] == ["Aug 26", "Sep 26", "Oct 26"]
    assert [values[period] for period in ("Aug 26", "Sep 26", "Oct 26")] == [19_154, 20_767, 22_501]
    assert len(series["values"]) == 13


def test_trade_indicator_and_historical_chart_reconcile_to_official_table_values():
    _index, snapshot = load_current_market_intelligence()
    indicator = next(item for item in snapshot["macro_indicators"] if item["id"] == "goods_trade_balance")
    chart = next(item for item in snapshot["charts"] if item["id"] == "merchandise_trade")
    series = {item["name"]: item for item in chart["series"]}
    exports = {item["period"]: item["value"] for item in series["Goods exports (fob)"]["values"]}
    imports = {item["period"]: item["value"] for item in series["Goods imports (cif)"]["values"]}
    balances = {item["period"]: item["value"] for item in series["Goods trade balance (exports fob less imports cif)"]["values"]}

    assert indicator["value"] == -1_341.327357
    assert indicator["source_series_identifier"].startswith("Table 1.02")
    assert indicator["period"] == "November 2026"
    assert indicator["published_date"] == "2026-12-18"
    assert series["Goods exports (fob)"]["source_series_identifier"].startswith("EXPM.SCT99F")
    assert series["Goods imports (cif)"]["source_series_identifier"].startswith("IMPM.SCT99C")
    assert len(exports) == len(imports) == len(balances) == 13
    assert exports["Nov 26"] == 7_361.423648
    assert imports["Nov 26"] == 8_702.751005
    assert balances["Nov 26"] == indicator["value"]
    assert balances["Oct 26"] == -2_839.858980
    assert balances["Sep 26"] == -2_102.580154
    assert all(
        abs(exports[period] - imports[period] - balances[period]) <= 0.0000011
        for period in balances
    )


def test_current_snapshot_keeps_source_period_publication_unit_and_series_metadata():
    _index, snapshot = load_current_market_intelligence()
    sources = {item["id"]: item for item in snapshot["sources"]}

    for source_id, source in sources.items():
        assert source.get("published_date"), source_id
        assert source.get("period"), source_id
        assert source.get("unit"), source_id
        assert source.get("url", "").startswith("https://"), source_id
        assert source.get("series_identifier") or source.get("series_identifiers"), source_id

    assert sources["education_counts_ece"]["published_date"] == "2025-12"
    assert sources["education_counts_ece"]["publication_date_precision"] == "month"
    prior_participation = sources["education_counts_ece_prior_participation"]
    assert prior_participation["published_date"] == "2026-11"
    assert prior_participation["period"] == "Year ended September 2026; rolling-year prior participation measure"
    assert prior_participation["publication_date_precision"] == "month"
    assert sources["rbnz_ocr_history"]["published_date"] == "2026-12-09"
    assert sources["stats_nz_admin_population_2025"]["published_date"] == "2026-12-09"
    assert sources["stats_nz_admin_population_2025"]["period"].endswith("latest measure 30 June 2025")

    for indicator in snapshot["macro_indicators"]:
        source = sources[indicator["source_id"]]
        assert indicator["source_url"] == source["url"]
        assert indicator["published_date"] == source["published_date"]
        assert indicator["source_series_identifier"]

    for sector_id, measure in snapshot["sector_scale"].items():
        assert measure.get("source_url"), sector_id
        assert measure.get("published_date"), sector_id
        assert measure.get("source_period"), sector_id
        assert measure.get("unit"), sector_id
        assert measure.get("series_identifier"), sector_id

    chart_series = [series for chart in snapshot["charts"] for series in chart["series"]]
    assert all(series.get("source_url") and series.get("source_id") for series in chart_series)
    assert all(series.get("published_date") and series.get("source_series_identifier") for series in chart_series)
    assert next(
        series for series in snapshot["charts"][0]["series"]
        if series["name"] == "OCR at quarter end and latest decision"
    )["source_id"] == "rbnz_ocr_history"
    ocr_series = next(
        series for series in snapshot["charts"][0]["series"]
        if series["name"] == "OCR at quarter end and latest decision"
    )
    assert ocr_series["values"][-1] == {"period": "9 Dec 26", "value": 3.0}


def test_prompt_payload_and_research_brief_keep_periods_boundaries_and_sources():
    match = match_sector_report("Towing and recovery", "Vehicle towing and roadside recovery")
    assert match is not None

    payload = market_intelligence_prompt_payload(match, "bank_credit_paper")
    assert payload["matched_sector_scale"]["boundary_label"] == "Transport, Postal and Warehousing"
    assert payload["macro_indicators"][0]["period"] == "September 2026 quarter"
    assert "never market capitalisation" in payload["writing_instruction"]
    assert not any(
        item["source_id"] == "stats_nz_bfd" and "STALE-PERIOD NOTE" in item["warning"]
        for item in payload["data_availability"]
    )
    assert payload["matched_sector_scale"]["latest_period"] == "September 2026 quarter"
    assert "never call retained data current" in payload["writing_instruction"]

    brief = enrich_research_brief_with_market_intelligence(
        {"sources": [], "limitations": []},
        match,
        "bank_credit_paper",
    )
    assert brief["market_intelligence"]["snapshot"]["next_review_date"] == "2027-01-22"
    assert any("rbnz.govt.nz" in url for url in brief["sources"])
    market_sources = [
        source for source in brief["evidence_sources"]
        if source["source_type"] == "official quarterly market intelligence"
    ]
    assert market_sources
    _index, snapshot = load_current_market_intelligence()
    checked_dates = {source["url"]: source.get("checked_date") or snapshot["as_of_date"]
                     for source in snapshot["sources"]}
    assert all(source["retrieved_at"] == checked_dates[source["url"]] for source in market_sources)


def test_market_content_adds_tables_and_chart_ready_series_to_both_reports():
    match = match_sector_report("Construction", "Commercial construction contractor")
    assert match is not None

    for report_type, section_key in (
        ("valuation_advisory", "market_position"),
        ("bank_credit_paper", "industry_and_competitive_landscape"),
    ):
        content = _e2e_report_content(report_type)
        enriched = apply_market_intelligence_to_report_content(content, match, report_type)
        section = enriched[section_key]

        assert section["table"]["headers"][0] == "Indicator"
        assert len(section["table"]["rows"]) == 9
        ocr_row = next(row for row in section["table"]["rows"] if row[0] == "Official Cash Rate")
        assert ocr_row[1:3] == ["3.0%", "9 December 2026"]
        assert section["sector_scale_table"]["rows"][0][0] == "Four-quarter nominal sales proxy"
        availability = section["market_data_availability_table"]
        assert availability is None
        assert any("increased the OCR by 25 basis points" in row[2] for row in section["market_sources_table"]["rows"])
        assert any("Admin data-based statistics: Population measures 2025" in row[0] for row in section["market_sources_table"]["rows"])
        assert any("stats.govt.nz" in row[-1] for row in section["market_sources_table"]["rows"])
        assert any("Past monetary policy decisions" in row[0] for row in section["market_sources_table"]["rows"])
        assert len(section["market_charts"]) == 6
        assert section["market_snapshot"]["snapshot_id"] == load_current_market_intelligence()[1]["snapshot_id"]
        assert section["market_snapshot"]["snapshot_id"] in section["narrative"]
        assert "Next review 2027-01-22" in section["narrative"]
        _validate_generated_report_content(enriched, report_type)


def test_ece_report_surfaces_stale_structural_census_and_keeps_bfd_comparator_low_fit():
    match = match_sector_report("Early childhood education", "New Zealand ECE provider")
    content = apply_market_intelligence_to_report_content(
        _e2e_report_content("valuation_advisory"),
        match,
        "valuation_advisory",
    )
    section = content["market_position"]
    freshness = section["market_data_availability_table"]

    assert freshness["headers"] == ["Source", "Retained period and availability note"]
    assert any(
        "Annual ECE Census 2025" in row[0]
        and "2025 ECE census week" in row[1]
        and "STALE-PERIOD NOTE" in row[1]
        for row in freshness["rows"]
    )
    use_boundary = next(
        row for row in section["sector_scale_table"]["rows"] if row[0] == "Use boundary"
    )
    assert "low-fit directional comparator" in use_boundary[2]


def test_report_html_renders_market_graphs_legends_sources_and_tables():
    match = match_sector_report("Manufacturing", "New Zealand manufacturer")
    content = apply_market_intelligence_to_report_content(
        _e2e_report_content("valuation_advisory"),
        match,
        "valuation_advisory",
    )

    rendered = _render_report_sections_html(
        content,
        SECTION_SCHEMAS["valuation_advisory"],
        "valuation_advisory",
    )

    assert rendered.count('class="market-line-chart"') == 6
    assert "Annual CPI inflation, wage inflation, and Official Cash Rate" in rendered
    assert "Seasonally adjusted unemployment rate" in rendered
    assert "Manufacturing quarterly sales" in rendered
    assert "Source: Stats NZ, Reserve Bank of New Zealand" in rendered
    assert "Sector scale and boundary" in rendered
    assert "Market data sources" in rendered
    assert "September 2026" in rendered
    assert "3.0%" in rendered
    assert "9 December 2026" in rendered
    assert "Wage inflation (LCI)" in rendered
    assert 'aria-label="Annual wage inflation (LCI, all sectors)"' in rendered
    assert "OCR at quarter end and latest decision</span>" not in rendered
    assert "Market data periods and stale-period warnings" not in rendered
    assert "STALE-PERIOD NOTE" not in rendered
    assert "2.75% only as the prior published setting" not in rendered
    assert "https://www.stats.govt.nz/" in rendered
    assert "nz-market-intelligence-2026-q4-2026-12-21-r2" in rendered
    assert "Next review 2027-01-22" in rendered


@pytest.mark.parametrize("report_type,section_key", [
    ("valuation_advisory", "market_position"),
    ("bank_credit_paper", "industry_and_competitive_landscape"),
])
def test_report_pdf_renders_market_graphs_sources_and_sector_boundary(tmp_path, report_type, section_key):
    match = match_sector_report("Retail", "New Zealand multi-site retailer")
    content = apply_market_intelligence_to_report_content(
        _e2e_report_content(report_type),
        match,
        report_type,
    )
    market_section = {section_key: content[section_key]}
    output = tmp_path / "market-intelligence.pdf"

    write_report_pdf(
        output,
        company_name="Quarterly Market Example Limited",
        report_label="Market report",
        report_type=report_type,
        sections=market_section,
        section_order=[section_key],
        section_titles={section_key: "Market Position"},
        report_id=27,
        generated_at="2026-07-27",
    )

    with pdfplumber.open(output) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    assert "Annual CPI inflation, wage inflation, and Official Cash Rate" in text
    assert "Seasonally adjusted unemployment rate" in text
    assert "Retail Trade quarterly sales" in text
    assert "Stats NZ Business Financial Data" in text
    assert "Sector scale and boundary" in text
    assert "Wage inflation (LCI)" in text
    assert "OCR at quarter end and latest" not in text
    assert "Four-quarter nominal sales proxy" in text
    assert "Market data sources" in text
    assert "September 2026" in text
    assert "3.0%" in text
    assert "9 December 2026" in text
    assert "nz-market-intelligence-2026-q4-2026-12-21-r2" in text
    assert "Next review 2027-01-22" in text
    assert "Market data periods and stale-period warnings" not in text
    assert "STALE-PERIOD NOTE" not in text
    assert "2.75% only as the prior published setting" not in text
