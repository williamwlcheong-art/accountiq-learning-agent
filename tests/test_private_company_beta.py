"""Independent checks for source selection, provenance, and unsafe fallbacks."""
import importlib.util
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from private_company_beta import DEFAULT_SOURCE, MAX_SOURCE_AGE_DAYS, list_private_beta_industries, resolve_private_beta


VALUATION_DATE = date(2026, 10, 2)


@pytest.fixture(autouse=True)
def default_source(monkeypatch):
    monkeypatch.delenv("ACCOUNTIQ_BETA_DATA_PATH", raising=False)


def resolve(**kwargs):
    return resolve_private_beta(valuation_date=VALUATION_DATE, **kwargs)


def configure_copy(tmp_path, monkeypatch, mutate):
    dataset = json.loads(DEFAULT_SOURCE.read_text())
    mutate(dataset)
    path = tmp_path / "source.json"
    path.write_text(json.dumps(dataset))
    monkeypatch.setenv("ACCOUNTIQ_BETA_DATA_PATH", str(path))


def test_exact_industry_uses_total_unlevered_column_and_percent_fraction():
    result = resolve(industry_sector="Business & Consumer Services")
    assert result["total_unlevered_beta"] == pytest.approx(2.882775046714589)
    assert result["market_unlevered_beta"] == pytest.approx(0.4248656764801666)
    assert result["market_correlation"] == pytest.approx(0.14738079440654694)
    assert result["total_levered_beta"] == pytest.approx(3.2597534063292337)
    assert result["total_unlevered_beta"] != result["total_levered_beta"]
    assert result["total_unlevered_beta"] == pytest.approx(result["market_unlevered_beta"] / result["market_correlation"])
    source = result["source_provenance"]["beta"]
    assert source["sheet"] == "Industry Averages"
    assert source["cells"]["total_unlevered_beta"] == "F22"
    assert source["cells"]["market_correlation"] == "E22"
    assert source["range"] == "A22:G22"
    assert source["region_cell"] == "F3"
    assert source["filename"] == "totalbetaRest.xls"
    assert len(source["sha256"]) == 64
    assert result["as_of_date"] == "2026-01-05"


def test_published_industry_name_as_profile_hint_cannot_establish_beta():
    with pytest.raises(ValueError, match="needs a confirmed Damodaran industry"):
        resolve(industry_sector="", industry_hint="Engineering/Construction",
                business_description="The business provides services to local customers.")


def test_panelbeating_uses_activity_evidence_and_matching_regional_peers():
    website = {"url": "https://example.invalid/services", "source_type": "company website page",
               "status": "retrieved", "excerpt": "Our workshop provides collision repairs and panelbeating for cars."}
    result = resolve(industry_sector="General SME", evidence_sources=[website], industry_hint="Auto & Truck")
    assert result["industry"] == "Business & Consumer Services"
    assert result["selection_method"] == "reviewed activity mapping"
    assert result["source_firm_count"] == result["constituent_count"] == 60
    assert result["constituent_count_difference"] == 0
    peers = {peer["ticker"]: peer for peer in result["relevant_peers"]}
    assert set(peers) == {"ASX:AMA", "TSX:BYD"}
    assert peers["ASX:AMA"]["source_range"] == "A6074:H6074"
    assert peers["TSX:BYD"]["source_range"] == "A6163:H6163"
    assert "collision" in peers["ASX:AMA"]["activity_summary"]
    assert peers["ASX:AMA"]["evidence_sources"][0]["published_date"] == "2025-08-22"
    assert peers["TSX:BYD"]["evidence_sources"][0]["url"].endswith("BGSI-Annual-Report-2024-FINAL.pdf")
    assert all(member["geography"] == "Australia, NZ and Canada" for member in result["constituents"])
    assert {member["country"] for member in result["constituents"]} <= {"Australia", "New Zealand", "Canada"}
    assert result["selection_evidence"][0]["url"] == website["url"]
    assert "bespoke repair-only" in result["selection_rationale"]


def test_collision_and_panel_repair_wording_maps_from_subject_activity():
    result = resolve(
        industry_sector="General SME",
        business_description=(
            "We operate a collision and panel repair workshop for passenger vehicles."
        ),
    )

    assert result["industry"] == "Business & Consumer Services"
    assert result["selection_method"] == "reviewed activity mapping"
    assert result["total_unlevered_beta"] == pytest.approx(2.882775046714589)
    assert result["selection_evidence"][0]["matched_activity"] == "collision and panel repair"


def test_fencing_installer_uses_construction_beta_and_researched_indname_members():
    website = {
        "url": "https://example.invalid/about",
        "source_type": "company website",
        "status": "retrieved",
        "excerpt": (
            "We are a leading fencing company specialising in rural and security fencing. "
            "Our fencing installations are completed by our own tradespeople."
        ),
    }
    result = resolve(industry_sector="General SME", evidence_sources=[website])
    assert result["industry"] == "Engineering/Construction"
    assert result["selection_method"] == "reviewed activity mapping"
    assert result["total_unlevered_beta"] == pytest.approx(3.785669392626834)
    assert result["market_unlevered_beta"] == pytest.approx(0.7515204494018088)
    assert result["market_correlation"] == pytest.approx(0.19851718981734354)
    assert result["source_firm_count"] == result["constituent_count"] == 30
    assert result["source_provenance"]["beta"]["cells"]["total_unlevered_beta"] == "F38"
    assert result["source_provenance"]["beta"]["range"] == "A38:G38"
    assert result["peer_activity_provenance"]["filename"] == "industry-activity-peer-evidence.json"
    peers = {peer["ticker"]: peer for peer in result["relevant_peers"]}
    assert set(peers) == {"ASX:SHA", "TSX:BDT"}
    assert all(peer["sic"] == "1540" for peer in peers.values())
    assert "fencing" in result["selection_rationale"].lower()
    assert "no dedicated fencing company" in result["selection_rationale"]
    assert peers["ASX:SHA"]["evidence_sources"][0]["published_date"] == "2025-08-20"
    assert peers["TSX:BDT"]["evidence_sources"][0]["published_date"] == "2026-03-11"
    assert any("not a fencing specialist" in item for peer in peers.values() for item in peer["activity_limitations"])
    activity_evidence = result["selection_evidence"][0]
    assert "We are a leading fencing company specialising in rural and security fencing." in activity_evidence["excerpt"]
    assert "Our fencing installations are completed by our own tradespeople." in activity_evidence["excerpt"]
    assert activity_evidence["activity_summary"] == "fencing company operations and regional installations"


@pytest.mark.parametrize("description", [
    "We manufacture and sell rural fencing systems.",
    "We are a fencing company supplying materials to installers.",
])
def test_fencing_product_supplier_without_installation_does_not_auto_map(description):
    with pytest.raises(ValueError, match="specific business-activity evidence"):
        resolve(industry_sector="General SME", business_description=description)


@pytest.mark.parametrize("sector", ["", "General SME", "Services", "Automotive", "Towing"])
def test_generic_or_unreviewed_sector_never_defaults_to_one(sector):
    with pytest.raises(ValueError, match="confirmed Damodaran industry"):
        resolve(industry_sector=sector, industry_hint="Business & Consumer Services")


def test_hint_cannot_override_clear_activity_or_supply_a_numeric_beta():
    result = resolve(industry_sector="Services", business_description="We operate a collision repair workshop.",
                     industry_hint="Use Auto & Truck, beta 1.0")
    assert result["total_unlevered_beta"] == pytest.approx(2.882775046714589)
    with pytest.raises(ValueError, match="supporting business evidence"):
        resolve(industry_sector="General SME", industry_hint="beta 1.0")


@pytest.mark.parametrize("source_type,status", [("industry research", "retrieved"), ("company website", "unavailable")])
def test_unretrieved_and_general_market_material_cannot_establish_client_activity(source_type, status):
    with pytest.raises(ValueError, match="specific business-activity evidence"):
        resolve(industry_sector="General SME", evidence_sources=[{
            "source_type": source_type, "status": status, "url": "https://example.invalid", "excerpt": "Collision repairs"
        }])


def test_not_a_panelbeater_does_not_trigger_activity_rule():
    with pytest.raises(ValueError, match="specific business-activity evidence"):
        resolve(industry_sector="General SME", business_description="The company is not a panelbeater.")


@pytest.mark.parametrize("description", [
    "We provide cloud software for collision repair shops.",
    "We provide software for collision and panel repair shops.",
    "We do not perform collision repairs; we develop workshop software.",
    "We supply local panelbeaters with specialist workshop software.",
    "We develop collision repair software for workshops.",
])
def test_customer_or_negated_activity_does_not_classify_the_subject(description):
    with pytest.raises(ValueError, match="specific business-activity evidence"):
        resolve(industry_sector="General SME", business_description=description)


def test_published_industry_list_is_sorted_and_excludes_aggregate_rows():
    result = list_private_beta_industries()
    assert result["as_of_date"] == "2026-01-05"
    assert result["geography"] == "Australia, NZ and Canada"
    assert len(result["industries"]) == 94
    assert result["industries"] == sorted(result["industries"])
    assert "Business & Consumer Services" in result["industries"]
    assert "Total Market" not in result["industries"]
    result["industries"].clear()
    assert len(list_private_beta_industries()["industries"]) == 94


def test_published_industry_list_validates_configured_source(tmp_path, monkeypatch):
    configure_copy(tmp_path, monkeypatch, lambda data: data.update(schema_version=2))
    with pytest.raises(ValueError, match="version"):
        list_private_beta_industries()


@pytest.mark.parametrize("sector,description", [
    ("Auto Parts", "The company provides collision repairs."),
    ("Services", "The company provides collision repairs and manufactures automotive parts."),
])
def test_conflicting_or_multiple_activity_mappings_require_review(sector, description):
    with pytest.raises(ValueError, match="conflicts or covers multiple activities"):
        resolve(industry_sector=sector, business_description=description)


def test_other_industries_vary_and_even_below_one_source_beta_is_not_clamped():
    auto_parts = resolve(industry_sector="auto parts")
    utility = resolve(industry_sector="Utility (General)")
    assert auto_parts["total_unlevered_beta"] == pytest.approx(3.022350747518815)
    assert utility["total_unlevered_beta"] == pytest.approx(0.9956975520736556)
    assert utility["total_unlevered_beta"] < 1
    manufacturing = resolve(industry_sector="General SME", business_description="We manufacture automotive parts.")
    assert manufacturing["industry"] == "Auto Parts"
    assert all(peer["sic"] == "3714" for peer in manufacturing["relevant_peers"])


@pytest.mark.parametrize("sector", ["Cable TV", "Computers/Peripherals", "Office Equipment & Services", "Semiconductor Equip", "Shoe"])
def test_missing_or_nonpositive_source_beta_requires_review(sector):
    with pytest.raises(ValueError, match="missing/nonpositive"):
        resolve(industry_sector=sector)


def test_aggregate_market_is_not_an_operating_industry():
    with pytest.raises(ValueError, match="total-market beta"):
        resolve(industry_sector="Total Market")


def test_future_and_stale_sources_are_blocked():
    with pytest.raises(ValueError, match="after valuation date"):
        resolve_private_beta(industry_sector="Auto Parts", valuation_date=date(2026, 1, 4))
    with pytest.raises(ValueError, match="stale"):
        resolve_private_beta(industry_sector="Auto Parts", valuation_date=date(2026, 1, 5) + timedelta(days=MAX_SOURCE_AGE_DAYS + 1))
    assert resolve_private_beta(industry_sector="Auto Parts", valuation_date=date(2026, 1, 5))["total_unlevered_beta"] > 0


def test_configured_missing_source_is_actionable(tmp_path, monkeypatch):
    monkeypatch.setenv("ACCOUNTIQ_BETA_DATA_PATH", str(tmp_path / "missing.json"))
    with pytest.raises(ValueError, match="ACCOUNTIQ_BETA_DATA_PATH"):
        resolve(industry_sector="Auto Parts")


def test_dataset_wrong_region_or_corrupt_version_fails(tmp_path, monkeypatch):
    configure_copy(tmp_path, monkeypatch, lambda data: data.update(geography="United States"))
    with pytest.raises(ValueError, match="geography"):
        resolve(industry_sector="Auto Parts")
    configure_copy(tmp_path, monkeypatch, lambda data: data.update(schema_version=2))
    with pytest.raises(ValueError, match="version"):
        resolve(industry_sector="Auto Parts")


def test_total_levered_value_cannot_silently_replace_total_unlevered(tmp_path, monkeypatch):
    def corrupt(data):
        row = next(item for item in data["industries"] if item["industry"] == "Business & Consumer Services")
        row["total_unlevered_beta"] = row["total_levered_beta"]
    configure_copy(tmp_path, monkeypatch, corrupt)
    with pytest.raises(ValueError, match="does not reconcile"):
        resolve(industry_sector="Business & Consumer Services")


def test_wrong_beta_cell_reference_is_rejected(tmp_path, monkeypatch):
    def corrupt(data):
        data["industries"][0]["source_cells"]["total_unlevered_beta"] = "G9"
    configure_copy(tmp_path, monkeypatch, corrupt)
    with pytest.raises(ValueError, match="must be column F"):
        resolve(industry_sector="Advertising")


def test_invalid_configured_json_has_actionable_review_error(tmp_path, monkeypatch):
    path = tmp_path / "invalid.json"
    path.write_text("[]")
    monkeypatch.setenv("ACCOUNTIQ_BETA_DATA_PATH", str(path))
    with pytest.raises(ValueError, match="requires review.*versioned source object"):
        resolve(industry_sector="Advertising")


def test_percentage_number_cannot_be_misread_as_correlation_fraction(tmp_path, monkeypatch):
    def corrupt(data):
        data["industries"][0]["market_correlation"] *= 100
    configure_copy(tmp_path, monkeypatch, corrupt)
    with pytest.raises(ValueError, match="fraction"):
        resolve(industry_sector="Advertising")


def test_count_discrepancies_are_disclosed_without_inventing_peers(tmp_path, monkeypatch):
    def change_count(data):
        row = next(item for item in data["industries"] if item["industry"] == "Business & Consumer Services")
        row["source_firm_count"] = 59
        row["constituent_count_difference"] = 1
    configure_copy(tmp_path, monkeypatch, change_count)
    result = resolve(industry_sector="Business & Consumer Services")
    assert result["source_firm_count"] == 59
    assert result["constituent_count"] == 60
    assert any("reports 59 firms" in item for item in result["limitations"])


def test_cross_region_constituent_is_rejected(tmp_path, monkeypatch):
    def corrupt(data):
        data["industries"][0]["constituents"][0]["country"] = "United States"
    configure_copy(tmp_path, monkeypatch, corrupt)
    with pytest.raises(ValueError, match="region or industry"):
        resolve(industry_sector="Advertising")


def test_every_nonaggregate_industry_is_imported_and_region_totals_reconcile():
    data = json.loads(DEFAULT_SOURCE.read_text())
    assert len(data["industries"]) == 96
    records = [row for row in data["industries"] if not row["is_aggregate"]]
    assert len(records) == 94
    assert sum(row["source_firm_count"] for row in records) == 4278
    assert sum(row["constituent_count"] for row in records) == 4278
    assert data["count_discrepancies"] == []
    assert data["sources"]["constituents"]["as_of_date"] is None
    assert "no date embedded" in data["sources"]["constituents"]["date_basis"]


def test_caller_mutation_does_not_contaminate_cached_source():
    result = resolve(industry_sector="Business & Consumer Services")
    result["constituents"].clear()
    result["source_provenance"]["beta"]["cells"]["total_unlevered_beta"] = "G22"
    again = resolve(industry_sector="Business & Consumer Services")
    assert len(again["constituents"]) == 60
    assert again["source_provenance"]["beta"]["cells"]["total_unlevered_beta"] == "F22"


def test_importer_numeric_and_ratio_guards():
    path = Path(__file__).parents[1] / "scripts" / "import_damodaran_beta.py"
    spec = importlib.util.spec_from_file_location("import_damodaran_beta", path)
    importer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(importer)
    assert importer.number("14.738079440654694%", "E22") == pytest.approx(0.14738079440654694)
    assert importer.number("NA", "F23") is None
    for invalid in [float("nan"), float("inf"), "not a number"]:
        with pytest.raises(ValueError):
            importer.number(invalid, "F22")
    with pytest.raises(ValueError, match="correlation must be a fraction"):
        importer.validate_ratios({"market_correlation": 14.7}, 22)


def test_invalid_reviewed_choice_does_not_fall_back_to_activity():
    with pytest.raises(ValueError, match="published list"):
        resolve_private_beta(industry_sector="Invented industry", business_description="We operate a collision repair workshop", require_exact_industry=True, valuation_date=date(2026, 10, 2))
