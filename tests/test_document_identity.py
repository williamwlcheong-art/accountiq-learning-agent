"""Statement entity checks require confirmation when names differ."""
from document_identity import (
    detect_document_entity_name,
    document_identity_review,
    normalise_entity_name,
)


def test_first_page_entity_detection_stops_at_visible_legal_name():
    pages = [
        "FICTIONAL WORKSHOP LIMITED — SYNTHETIC TEST\n"
        "NZ dollars | Year ended 31 March 2026\n"
        "Statement of Profit and Loss\nRevenue 1,440,000"
    ]

    assert detect_document_entity_name(pages) == "FICTIONAL WORKSHOP LIMITED"


def test_single_word_legal_entity_is_detected_and_matched():
    pages = [
        "- ia a noisy scanned cover\n"
        "COMVITA LIMITED\n"
        "ANNUAL REPORT 2026"
    ]

    assert detect_document_entity_name(pages) == "COMVITA LIMITED"
    review = document_identity_review(
        document_id=11,
        filename="comvita-annual-report.pdf",
        company_id=4,
        business_name="Comvita Limited",
        parsed={"source_pages": pages},
    )
    assert review["status"] == "matched"
    assert review["detected_entity_name"] == "COMVITA LIMITED"


def test_entity_name_is_detected_beside_the_first_financial_statement_heading():
    cover = "GREAT BUSINESSES\nANNUAL REPORT\nFOR THE YEAR ENDED 31 MARCH 2026"
    auditor_report = (
        "INDEPENDENT AUDITOR'S REPORT\n"
        "To the Shareholders of Turners Automotive Group Limited\n"
        "We audited the consolidated financial statements."
    )
    statement = (
        "TURNERS AUTOMOTIVE GROUP ANNUAL REPORT 2026\n"
        "CONSOLIDATED STATEMENT OF COMPREHENSIVE INCOME\n"
        "for the year ended 31 March 2026\n"
        "Turners Automotive Group Limited\n"
        "Consolidated statement of comprehensive income for the year ended 31 March 2026"
    )
    pages = [cover] + [f"Annual report section {i}" for i in range(38)]
    pages += [auditor_report] + [f"Annual report section {i}" for i in range(4)] + [statement]

    assert len(pages) == 45
    review = document_identity_review(
        document_id=12,
        filename="turners-annual-report.pdf",
        company_id=5,
        business_name="Turners Automotive Group Limited",
        parsed={"source_pages": pages},
    )

    assert review["detected_entity_name"] == "Turners Automotive Group Limited"
    assert review["source_page"] == 45
    assert review["status"] == "matched"


def test_auditor_and_notes_entity_mentions_do_not_match_without_statement_heading():
    pages = [
        "Annual report cover without a legal suffix",
        "INDEPENDENT AUDITOR'S REPORT\n"
        "To the Shareholders of Turners Automotive Group Limited\n"
        "We audited the consolidated financial statements.",
        "Notes to the financial statements\n"
        "The Group includes Subsidiary Services Limited.",
    ]

    review = document_identity_review(
        document_id=13,
        filename="annual-report.pdf",
        company_id=5,
        business_name="Turners Automotive Group Limited",
        parsed={"source_pages": pages},
    )

    assert review["detected_entity_name"] is None
    assert review["source_page"] is None
    assert review["status"] == "not_detected"


def test_entity_name_comparison_ignores_case_punctuation_and_common_suffixes():
    assert normalise_entity_name("Fictional Workshop Ltd.") == normalise_entity_name(
        "FICTIONAL WORKSHOP LIMITED"
    )


def test_mismatched_source_name_requires_confirmation():
    review = document_identity_review(
        document_id=10,
        filename="accounts.pdf",
        company_id=3,
        business_name="Harbour Panel Repairs Limited",
        parsed={"source_pages": ["Fictional Workshop Limited\nStatement of Profit and Loss"]},
    )

    assert review["status"] == "needs_confirmation"
    assert review["detected_entity_name"] == "Fictional Workshop Limited"


def test_unverifiable_entity_name_does_not_guess_or_block():
    review = document_identity_review(
        document_id=10,
        filename="accounts.pdf",
        company_id=3,
        business_name="Harbour Panel Repairs Limited",
        parsed={"source_pages": ["Statement of Profit and Loss\nRevenue 100000"]},
    )

    assert review["status"] == "not_detected"
    assert review["detected_entity_name"] is None


def test_narrative_and_auditor_sentences_do_not_become_legal_names():
    pages = [
        "Annual report\nHowever, growth in interest income was limited.",
        "Report on the audit of the financial statements\n"
        "Consolidated Statement of Comprehensive Income\n"
        "We have audited the financial statements of Fictional Payroll Limited.\n"
        "of Fictional Payroll Limited as at 31 March 2025",
    ]
    assert detect_document_entity_name(pages) is None
    assert detect_document_entity_name(["Fictional Payroll Limited\nAnnual Report"]) == "Fictional Payroll Limited"


def test_identity_confirmation_is_bound_to_current_company_and_source_names():
    parsed = {
        "source_pages": ["Fictional Workshop Limited\nStatement of Financial Position"],
        "document_identity_confirmation": {
            "company_id": 3,
            "business_name": "Harbour Panel Repairs Ltd",
            "source_entity_name": "Fictional Workshop Limited",
            "relationship": "group_or_consolidated_accounts",
        },
    }

    confirmed = document_identity_review(
        document_id=10,
        filename="accounts.pdf",
        company_id=3,
        business_name="Harbour Panel Repairs Limited",
        parsed=parsed,
    )
    stale_company = document_identity_review(
        document_id=10,
        filename="accounts.pdf",
        company_id=3,
        business_name="Harbour Collision Repairs Limited",
        parsed=parsed,
    )

    assert confirmed["status"] == "needs_confirmation"
    assert confirmed["relationship"] is None
    assert stale_company["status"] == "needs_confirmation"

    parsed["document_identity_confirmation"]["relationship"] = "same_business_other_name"
    confirmed_same_business = document_identity_review(
        document_id=10,
        filename="accounts.pdf",
        company_id=3,
        business_name="Harbour Panel Repairs Limited",
        parsed=parsed,
    )
    assert confirmed_same_business["status"] == "confirmed"
    assert confirmed_same_business["relationship"] == "same_business_other_name"
