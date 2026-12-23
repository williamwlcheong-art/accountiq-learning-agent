"""Keep the marketing sample PDFs aligned with audited current report output."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

import pdfplumber


ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "web" / "public"


def _read_pdf(path: Path) -> tuple[list[str], str]:
    assert path.is_file(), f"Missing customer-facing sample: {path}"
    with pdfplumber.open(path) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
    return pages, "\n".join(pages)


def _load_verified_credit_sample_generator():
    path = ROOT / "scripts" / "generate_verified_public_credit_sample.py"
    spec = importlib.util.spec_from_file_location("verified_public_credit_sample", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_verified_credit_sample_disclosure_rewrites_real_customer_language():
    generator = _load_verified_credit_sample_generator()
    sample = generator._public_demo_content(
        {
            "executive_summary": {
                "narrative": "Preliminary draft - information outstanding. Answers are management representations. Uploaded financials support the screen."
            },
            "transaction_summary": {"narrative": "## Transaction context supplied"},
            "facilities_requested": {"narrative": "Facility structure supplied; supplied facility assumptions."},
            "financial_performance_forecast": {"narrative": "The uploaded trading history supports the result."},
            "coverage_and_sensitivity": {"narrative": "Uses uploaded EBITDA."},
            "balance_sheet_debt_capacity": {"narrative": "Uses uploaded accounts."},
            "industry_and_competitive_landscape": {
                "narrative": "General context.",
                "market_snapshot": {"snapshot_id": "nz-market-intelligence-test", "as_of_date": "2026-12-15"},
            },
            "recommendation": {
                "narrative": "We recommend treating this as a screening-only credit paper until the conditions precedent are cleared. On the uploaded financials and supplied facility assumptions, the requested facility of $10 is pending. The lender should proceed only if evidence supports it."
            },
            "disclaimer": "This is not financial advice.",
            "financial_scenario_appendix": {
                "narrative": "Editable management scenario submitted for this report.",
                "table": {"headers": ["Starting figure or assumption", "Value submitted"], "rows": []},
                "limitations_table": {"headers": ["Use and model limitations"], "rows": [["Editable, management-entered scenario"]]},
            },
        }
    )
    all_text = json.dumps(sample)

    assert "PUBLIC FICTIONAL SAMPLE" in sample["executive_summary"]["narrative"]
    assert "Preliminary draft" not in all_text
    assert "Answers are management representations." not in all_text
    assert "Uploaded financials" not in all_text
    assert "uploaded trading history" not in all_text
    assert "fictional sample facility assumptions" in sample["recommendation"]["narrative"].lower()
    assert "not a recommendation concerning a real borrower" in sample["recommendation"]["narrative"]
    assert "In a real engagement, a lender would need to confirm" in sample["recommendation"]["narrative"]
    assert sample["financial_scenario_appendix"]["table"]["headers"][1] == "Fictional sample value"
    assert "nz-market-intelligence-test" in sample["industry_and_competitive_landscape"]["narrative"]
    assert "15 December 2026" in sample["industry_and_competitive_landscape"]["narrative"]


def test_public_valuation_sample_matches_the_reviewed_fictional_pilot_artifact():
    public = PUBLIC / "pilot-synthetic-sample-2026-12-07-r1.pdf"
    docs = ROOT / "docs" / "pilot" / "pilot-synthetic-sample-2026-12-07-r1.pdf"
    sample = json.loads((ROOT / "web" / "lib" / "sample-report.json").read_text(encoding="utf-8"))["valuation"]
    reading_guide = (ROOT / "docs" / "pilot" / "SAMPLE-READING-GUIDE.md").read_text(encoding="utf-8")
    pages, text = _read_pdf(public)

    assert len(pages) == 41
    assert all("SYNTHETIC SAMPLE" in page for page in pages)
    assert "VALUATION DATE 28 November 2026" in text
    assert "Reporting currency limitation:" in text
    assert "Financial period limitation: Reporting currency limitation:" not in text
    assert "Source identity limitation:" not in text
    assert "$739,932" in text
    assert "UNRELEASED OPERATOR PREVIEW" not in text
    assert "Mid-case forecast cash-flow schedule" in text
    assert "$1,576,800" in text
    assert "Optional downside sensitivity" in text
    assert "Scenario limitations and warnings" in text
    assert "Balance-check difference" in text and "$0" in text
    assert "1576800.0" not in text
    for row in sample["financialHistory"]:
        for key in ("revenue", "ebitda", "netProfitAfterTax"):
            assert f"${row[key]:,}" in text
            assert f"${row[key]:,}" in reading_guide
    for method in ("enterpriseValue", "equityValueAfterMarketability"):
        for amount in sample[method].values():
            assert f"${amount:,}" in text
    assert "$1,320,000" not in reading_guide
    assert "$160,000" not in reading_guide
    assert "$79,920" not in reading_guide
    assert hashlib.sha256(public.read_bytes()).digest() == hashlib.sha256(docs.read_bytes()).digest()


def test_public_credit_sample_has_current_model_labels_and_reconciled_cash_flow():
    public = PUBLIC / "bank-credit-synthetic-sample-2026-12-07-r1.pdf"
    docs = ROOT / "docs" / "pilot" / "bank-credit-synthetic-sample-2026-12-07-r1.pdf"
    pages, text = _read_pdf(public)
    sample = json.loads((ROOT / "web" / "lib" / "sample-report.json").read_text(encoding="utf-8"))["credit"]
    reading_guide = (ROOT / "docs" / "pilot" / "SAMPLE-READING-GUIDE.md").read_text(encoding="utf-8")

    assert len(pages) == 26
    assert all("SYNTHETIC SAMPLE" in page for page in pages)
    with pdfplumber.open(public) as pdf:
        cover = pdf.pages[0]
        assert max(char["x1"] for char in cover.chars) <= cover.width
        assert "EBITDA interest cover" in cover.extract_text()
        assert "coverage proxy" in cover.extract_text()
        assert "NTOA" in cover.extract_text()
    assert "DEMO DATA" not in text
    assert "PREPARED DATE 7 December 2026" in text
    assert "Reporting currency limitation:" in text
    assert "Financial period limitation: Reporting currency limitation:" not in text
    assert "Source identity limitation:" not in text
    assert re.search(r"\bICR\b", text) is None
    assert "2.95x" in text
    assert "$140,000" in text and "$60,000" in text
    assert "($94,000)" in text and "$4,000" in text and "Reconciled" in text
    assert "Three-year indicative cash-flow scenario" in text
    assert "Selected balance-sheet scenario" in text
    assert "Scenario limitations and warnings" in text
    assert hashlib.sha256(public.read_bytes()).digest() == hashlib.sha256(docs.read_bytes()).digest()
    assert "gross screening debt ceiling before existing obligations" in text.lower()
    assert "supportable debt" not in text.lower()
    assert "additional borrowing headroom is not established" in text.lower()
    assert "credit approval" in text.lower() and "bank commitment" in text.lower()
    assert "UNRELEASED OPERATOR PREVIEW" not in text
    assert "gross screening debt ceiling" in reading_guide.lower()
    assert "not additional borrowing capacity" in reading_guide.lower()
    assert "supportable amount" not in reading_guide.lower()
    for key in ("requestedFacility", "grossScreeningDebtCeiling", "grossDebt", "cash", "netDebt", "borrowingBaseProxy"):
        assert f"${sample[key]:,}" in text
    cash_flow = sample["cashFlow"]
    for key in ("operating", "netMovement"):
        assert f"${cash_flow[key]:,}" in text
    for key in ("investing", "financing"):
        assert f"(${abs(cash_flow[key]):,})" in text
    assert f"${cash_flow['exchangeRateEffect']:,}" in text
    assert f"{cash_flow['operatingCashFlowToNetProfit']:.2f}x" in text


def test_december_7_revision_2_samples_remain_immutable():
    manifest = json.loads(
        (ROOT / "docs" / "pilot" / "VERIFICATION-RESULTS-2026-12-07-sample-parity-r2.json")
        .read_text(encoding="utf-8")
    )

    for item in manifest["versioned_artifacts"]:
        public = ROOT / item["public_path"]
        archive = ROOT / item["archive_copy"]
        pages, text = _read_pdf(public)

        assert len(pages) == item["pages"]
        assert all("SYNTHETIC SAMPLE" in page for page in pages)
        assert manifest["scenario"]["net_cash_ratio_label"] in text
        assert "Balance-check difference NZD 0 NZD 0 NZD 0" in text
        assert "UNRELEASED OPERATOR PREVIEW" not in text
        assert re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text) is None
        assert hashlib.sha256(public.read_bytes()).hexdigest() == item["sha256"]
        assert hashlib.sha256(public.read_bytes()).digest() == hashlib.sha256(archive.read_bytes()).digest()

    valuation = ROOT / manifest["versioned_artifacts"][0]["public_path"]
    _, valuation_text = _read_pdf(valuation)
    assert "VALUATION DATE 28 November 2026" in valuation_text
    assert manifest["market_snapshot_id"] == "nz-market-intelligence-2026-q4-2026-12-07"

    credit = ROOT / manifest["versioned_artifacts"][1]["public_path"]
    _, credit_text = _read_pdf(credit)
    assert "PREPARED DATE 7 December 2026" in credit_text
    assert "gross screening debt ceiling before existing obligations" in credit_text.lower()


def test_december_8_revision_1_samples_remain_unchanged():
    manifest = json.loads(
        (ROOT / "docs" / "pilot" / "VERIFICATION-RESULTS-2026-12-08-sample-parity-r1.json")
        .read_text(encoding="utf-8")
    )
    index = json.loads((ROOT / "sector_reports" / "quarterly" / "index.json").read_text(encoding="utf-8"))
    reading_guide = (ROOT / "docs" / "pilot" / "SAMPLE-READING-GUIDE.md").read_text(encoding="utf-8")

    assert manifest["status"] == "passed"
    assert manifest["market_snapshot_id"] == "nz-market-intelligence-2026-q4-2026-12-08-r2"
    assert any(item["file"] == "2026-q4-2026-12-15.json" for item in index["snapshots"])
    assert any(
        item["file"] == "2026-q4-2026-12-09-r5.json"
        and item["snapshot_id"] == "nz-market-intelligence-2026-q4-2026-12-09-r5"
        for item in index["snapshots"]
    )
    assert any(
        item["file"] == "2026-q4-2026-12-08-r3.json"
        and item["snapshot_id"] == "nz-market-intelligence-2026-q4-2026-12-08-r3"
        for item in index["snapshots"]
    )
    assert len(manifest["versioned_artifacts"]) == 2
    for item in manifest["versioned_artifacts"]:
        public = ROOT / item["public_path"]
        archive = ROOT / item["archive_copy"]
        pages, text = _read_pdf(public)
        normalized_text = " ".join(text.split())

        assert len(pages) == item["pages"]
        assert all("SYNTHETIC SAMPLE" in page for page in pages)
        assert "BFD aggregate sales (all covered industries)" in text
        assert "September 2026 quarter" in text
        assert "NZ$214bn" in normalized_text and "up 8.3%" in normalized_text
        assert "UNRELEASED OPERATOR PREVIEW" not in text
        assert re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text) is None
        assert hashlib.sha256(public.read_bytes()).hexdigest() == item["sha256"]
        assert hashlib.sha256(public.read_bytes()).digest() == hashlib.sha256(archive.read_bytes()).digest()

    valuation = ROOT / manifest["versioned_artifacts"][0]["public_path"]
    _, valuation_text = _read_pdf(valuation)
    assert "VALUATION DATE 8 December 2026" in valuation_text
    assert "market-intelligence snapshot" in reading_guide
    assert "nz-market-intelligence-2026-q4-2026-12-15" in reading_guide
    assert "negative = net cash" in " ".join(reading_guide.split())

    credit = ROOT / manifest["versioned_artifacts"][1]["public_path"]
    _, credit_text = _read_pdf(credit)
    assert "PREPARED DATE 8 December 2026" in credit_text
    assert "gross screening debt ceiling before existing obligations" in credit_text.lower()


def test_current_december_8_revision_2_samples_fix_scenario_readability_and_preserve_archive_copies():
    manifest = json.loads(
        (ROOT / "docs" / "pilot" / "VERIFICATION-RESULTS-2026-12-08-sample-parity-r2.json")
        .read_text(encoding="utf-8")
    )
    index = json.loads((ROOT / "sector_reports" / "quarterly" / "index.json").read_text(encoding="utf-8"))

    assert manifest["status"] == "passed"
    assert manifest["market_snapshot_id"] == "nz-market-intelligence-2026-q4-2026-12-08-r2"
    assert any(item["file"] == "2026-q4-2026-12-15.json" for item in index["snapshots"])
    assert any(
        item["file"] == "2026-q4-2026-12-09-r5.json"
        and item["snapshot_id"] == "nz-market-intelligence-2026-q4-2026-12-09-r5"
        for item in index["snapshots"]
    )
    assert any(
        item["file"] == "2026-q4-2026-12-08-r3.json"
        and item["snapshot_id"] == "nz-market-intelligence-2026-q4-2026-12-08-r3"
        for item in index["snapshots"]
    )
    assert len(manifest["versioned_artifacts"]) == 2
    for item in manifest["versioned_artifacts"]:
        public = ROOT / item["public_path"]
        archive = ROOT / item["archive_copy"]
        pages, text = _read_pdf(public)
        assert len(pages) == item["pages"]
        assert all("SYNTHETIC SAMPLE" in page for page in pages)
        assert "UNRELEASED OPERATOR PREVIEW" not in text
        assert re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text) is None
        assert hashlib.sha256(public.read_bytes()).hexdigest() == item["sha256"]
        assert hashlib.sha256(public.read_bytes()).digest() == hashlib.sha256(archive.read_bytes()).digest()

    valuation = ROOT / manifest["versioned_artifacts"][0]["public_path"]
    _, valuation_text = _read_pdf(valuation)
    assert "VALUATION DATE 8 December 2026" in valuation_text
    assert valuation_text.count("not a complete set of prospective financial statements") == 1
    assert "This editable scenario is an indicative internal model" not in valuation_text
    assert "within review tolerance" in valuation_text
    assert "Balance-check difference" in valuation_text
    assert "Year ending 31 March 2027 Closing interest-bearing debt NZD 120,000" in valuation_text

    credit = ROOT / manifest["versioned_artifacts"][1]["public_path"]
    _, credit_text = _read_pdf(credit)
    assert "PREPARED DATE 8 December 2026" in credit_text
    assert credit_text.count("not a complete set of prospective financial statements") == 1
    assert "This editable scenario is an indicative internal model" not in credit_text
    assert "within review tolerance" in credit_text


def test_december_9_fictional_valuation_sample_remains_an_audited_archive():
    manifest = json.loads(
        (ROOT / "docs" / "pilot" / "VERIFICATION-RESULTS-2026-12-09-sample-disclosure-r1.json")
        .read_text(encoding="utf-8")
    )
    sample_manifest = manifest["public_valuation_sample"]
    public = ROOT / sample_manifest["path"]
    archive = ROOT / sample_manifest["archive_path"]
    reading_guide = (ROOT / "docs" / "pilot" / "SAMPLE-READING-GUIDE.md").read_text(encoding="utf-8")
    pages, text = _read_pdf(public)
    normalised_text = " ".join(text.split())

    assert manifest["status"] == "passed"
    assert len(pages) == sample_manifest["pages"] == 41
    assert all("SYNTHETIC SAMPLE" in page for page in pages)
    assert "VALUATION DATE 9 December 2026" in pages[0]
    assert "DEMO DATA - NOT FOR RELIANCE" in pages[0]
    assert "CONFIDENTIAL -" not in pages[0]
    assert "No customer records or engagement are represented." in normalised_text
    assert "Fictional sample answers" in normalised_text
    assert "not actual management-confirmed private inputs" in normalised_text
    assert "AccountIQ valuation team" not in text
    assert "secure accountiq workspace" not in text.lower()
    assert "within review tolerance" in text
    assert "Balance-check difference NZD 3,000" in text
    assert "Balance-check tolerance NZD 4,038" in text
    assert "Fictional scenario inputs are used for demonstration" in normalised_text
    assert hashlib.sha256(public.read_bytes()).hexdigest() == sample_manifest["sha256"]
    assert hashlib.sha256(text.encode()).hexdigest() == sample_manifest["extracted_report_text_sha256"]
    assert hashlib.sha256(public.read_bytes()).digest() == hashlib.sha256(archive.read_bytes()).digest()

    regeneration = manifest["regeneration_check"]
    assert regeneration["extracted_report_text_sha256"] == sample_manifest["extracted_report_text_sha256"]
    assert regeneration["status"].startswith("passed")
    assert "nz-market-intelligence-2026-q4-2026-12-15" in reading_guide

    assert hashlib.sha256(public.read_bytes()).digest() == hashlib.sha256(archive.read_bytes()).digest()


def test_current_december_15_samples_are_fresh_audited_and_versioned():
    manifest = json.loads(
        (ROOT / "docs" / "pilot" / "VERIFICATION-RESULTS-2026-12-15-sample-parity-r2.json")
        .read_text(encoding="utf-8")
    )
    sample = json.loads((ROOT / "web" / "lib" / "sample-report.json").read_text(encoding="utf-8"))
    guide = (ROOT / "docs" / "pilot" / "SAMPLE-READING-GUIDE.md").read_text(encoding="utf-8")
    index = json.loads((ROOT / "sector_reports" / "quarterly" / "index.json").read_text(encoding="utf-8"))

    assert manifest["status"] == "passed"
    assert manifest["market_snapshot_id"] == "nz-market-intelligence-2026-q4-2026-12-15"
    assert any(item["file"] == "2026-q4-2026-12-15.json" for item in index["snapshots"])
    assert len(manifest["versioned_artifacts"]) == 2
    for item in manifest["versioned_artifacts"]:
        public = ROOT / item["public_path"]
        archive = ROOT / item["archive_copy"]
        pages, text = _read_pdf(public)

        assert len(pages) == item["pages"]
        assert all("SYNTHETIC SAMPLE" in page for page in pages)
        assert all("DEMO DATA - NOT FOR RELIANCE" in page for page in pages)
        assert "nz-market-intelligence-2026-q4-2026-12-15" in text
        assert "PRELIMINARY DRAFT" not in text.upper()
        assert "CONFIDENTIAL" not in text.upper()
        assert "UNRELEASED OPERATOR PREVIEW" not in text
        assert re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text) is None
        assert hashlib.sha256(public.read_bytes()).hexdigest() == item["sha256"]
        assert hashlib.sha256(public.read_bytes()).digest() == hashlib.sha256(archive.read_bytes()).digest()

    valuation = next(item for item in manifest["versioned_artifacts"] if item["report_type"] == "valuation")
    _, valuation_text = _read_pdf(ROOT / valuation["public_path"])
    assert valuation["pages"] == 41
    assert "VALUATION DATE 15 December 2026" in valuation_text
    assert "$739,932" in valuation_text
    normalized_valuation_text = " ".join(valuation_text.split())
    assert "RBNZ raised the OCR by 25 basis points to 3.0% on 9 December" in normalized_valuation_text
    assert "22,501" in valuation_text
    assert "BFD aggregate sales (all covered industries)" in valuation_text
    assert "Snapshot reference: nz-market-intelligence-2026-q4-2026-12-15" in valuation_text
    assert sample["valuation"]["valuationDate"] == "15 December 2026"
    assert sample["valuation"]["marketSnapshotId"] == manifest["market_snapshot_id"]

    credit = next(item for item in manifest["versioned_artifacts"] if item["report_type"] == "credit")
    _, credit_text = _read_pdf(ROOT / credit["public_path"])
    assert credit["pages"] == 29
    assert "PREPARED DATE 15 December 2026" in credit_text
    assert "PUBLIC FICTIONAL SAMPLE" in credit_text
    assert "Fictional accounts" in credit_text and "Sample facility" in credit_text
    assert "not a recommendation concerning a real borrower" in credit_text
    assert "gross screening debt ceiling" in credit_text.lower()
    assert "PREPARED DATE 15 December 2026" in credit_text
    assert sample["credit"]["preparedDate"] == "15 December 2026"
    assert sample["credit"]["marketSnapshotId"] == manifest["market_snapshot_id"]
    assert "the 15 December 2026 fictional source-to-report replay" in " ".join(guide.split())
    assert "September GDP and November trade releases were still scheduled" in " ".join(guide.split())

    for path in (
        ROOT / "web" / "components" / "marketing" / "marketing-home.tsx",
        ROOT / "web" / "app" / "pilot" / "page.tsx",
        ROOT / "web" / "app" / "sample-guide" / "page.tsx",
    ):
        assert "pilot-synthetic-sample-2026-12-15-r1.pdf" in path.read_text(encoding="utf-8")
    assert "bank-credit-synthetic-sample-2026-12-15-r2.pdf" in (
        ROOT / "web" / "components" / "marketing" / "marketing-home.tsx"
    ).read_text(encoding="utf-8")
    assert "bank-credit-synthetic-sample-2026-12-15-r2.pdf" in (
        ROOT / "web" / "app" / "sample-guide" / "page.tsx"
    ).read_text(encoding="utf-8")

    first_revision = json.loads(
        (ROOT / "docs" / "pilot" / "VERIFICATION-RESULTS-2026-12-15-sample-parity-r1.json")
        .read_text(encoding="utf-8")
    )
    archived_credit = next(item for item in first_revision["versioned_artifacts"] if item["report_type"] == "credit")
    archived_public = ROOT / archived_credit["public_path"]
    archived_copy = ROOT / archived_credit["archive_copy"]
    assert hashlib.sha256(archived_public.read_bytes()).hexdigest() == archived_credit["sha256"]
    assert hashlib.sha256(archived_public.read_bytes()).digest() == hashlib.sha256(archived_copy.read_bytes()).digest()


def test_december_7_revision_1_samples_remain_immutable():
    manifest = json.loads(
        (ROOT / "docs" / "pilot" / "VERIFICATION-RESULTS-2026-12-07-sample-parity-r1.json")
        .read_text(encoding="utf-8")
    )
    for item in manifest["artifacts"]:
        public = ROOT / item["public_path"]
        archive = ROOT / item["archive_copy"]
        expected = item["sha256"]
        assert hashlib.sha256(public.read_bytes()).hexdigest() == expected
        assert hashlib.sha256(archive.read_bytes()).hexdigest() == expected


def test_prior_december_5_versioned_samples_are_immutable():
    manifest = json.loads(
        (ROOT / "docs" / "pilot" / "VERIFICATION-RESULTS-2026-12-05-sample-parity-r1.json")
        .read_text(encoding="utf-8")
    )
    for item in manifest["versioned_artifacts"]:
        public = ROOT / item["path"]
        archive = ROOT / item["archive_copy"]
        expected = item["sha256"]
        assert hashlib.sha256(public.read_bytes()).hexdigest() == expected
        assert hashlib.sha256(archive.read_bytes()).hexdigest() == expected


def test_prior_unversioned_samples_remain_available_as_historical_artifacts():
    valuation_public = PUBLIC / "pilot-synthetic-sample.pdf"
    valuation_docs = ROOT / "docs" / "pilot" / "pilot-synthetic-sample.pdf"
    credit_public = PUBLIC / "bank-credit-synthetic-sample.pdf"

    valuation_pages, _ = _read_pdf(valuation_public)
    credit_pages, _ = _read_pdf(credit_public)
    assert len(valuation_pages) == 37
    assert len(credit_pages) == 22
    assert hashlib.sha256(valuation_public.read_bytes()).digest() == hashlib.sha256(valuation_docs.read_bytes()).digest()
