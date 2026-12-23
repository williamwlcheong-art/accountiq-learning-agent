"""Render a public fictional credit sample from a passed synthetic pilot run."""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from main import _REPORT_SECTION_TITLES, _report_section_order  # noqa: E402
from report_quality import audit_bank_credit_report_pdf  # noqa: E402
from report_rendering import write_report_pdf  # noqa: E402


def _replace_tree(value: object, old: str, new: str) -> object:
    if isinstance(value, str):
        return value.replace(old, new)
    if isinstance(value, list):
        return [_replace_tree(item, old, new) for item in value]
    if isinstance(value, dict):
        return {key: _replace_tree(item, old, new) for key, item in value.items()}
    return value


def _replace_case_insensitive(value: object, old: str, new: str) -> object:
    if isinstance(value, str):
        return re.sub(re.escape(old), new, value, flags=re.IGNORECASE)
    if isinstance(value, list):
        return [_replace_case_insensitive(item, old, new) for item in value]
    if isinstance(value, dict):
        return {key: _replace_case_insensitive(item, old, new) for key, item in value.items()}
    return value


def _public_demo_content(raw_content: object) -> dict:
    """Make synthetic origins explicit while preserving the audited calculations."""
    if not isinstance(raw_content, dict):
        raise ValueError("Verified credit report content must be a JSON object.")
    content = json.loads(json.dumps(raw_content))
    required = {
        "executive_summary",
        "transaction_summary",
        "facilities_requested",
        "financial_performance_forecast",
        "coverage_and_sensitivity",
        "balance_sheet_debt_capacity",
        "industry_and_competitive_landscape",
        "recommendation",
        "disclaimer",
        "financial_scenario_appendix",
    }
    if not required.issubset(content):
        raise ValueError("Verified credit content is missing sections required for the public sample.")

    content = _replace_tree(content, "Preliminary draft - information outstanding.", "Fictional sample - information outstanding.")
    content = _replace_tree(
        content,
        "Answers are management representations.",
        "All business, statement, facility and answer details in this report are invented.",
    )
    content = _replace_tree(content, "management-supplied intake information", "fictional sample answers")
    content = _replace_tree(content, "management-supplied", "fictional sample")
    content = _replace_tree(content, "management-entered", "fictional sample")
    content = _replace_case_insensitive(
        content,
        "management-stated source; verify against a",
        "fictional sample answer; in a real engagement, verify against the borrower's",
    )
    content = _replace_tree(content, "Management response (unverified)", "Fictional sample answer")
    content = _replace_tree(content, "management representations", "fictional sample answers")
    content = _replace_tree(content, "editable management scenario submitted for this report", "fictional sample scenario used for demonstration")
    content = _replace_tree(content, "supplied proposed facility assumptions", "fictional sample facility assumptions")
    content = _replace_tree(content, "supplied facility assumptions", "fictional sample facility assumptions")
    content = _replace_tree(content, "Proposed / supplied detail", "Fictional sample facility detail")
    content = _replace_tree(content, "No additional context supplied.", "No additional fictional sample context.")
    content = _replace_tree(content, "Transaction context supplied", "Fictional sample transaction context")
    content = _replace_tree(content, "Facility structure supplied", "Fictional sample facility structure")
    content = _replace_tree(content, "Security structure supplied", "Fictional sample security structure")
    content = _replace_tree(content, "No public source was supplied", "No company-specific public source was used")
    content = _replace_tree(content, "uploaded trading history", "fictional sample trading history")
    content = _replace_tree(content, "uploaded financial statements", "fictional sample financial statements")
    content = _replace_tree(content, "uploaded financials", "fictional sample financials")
    content = _replace_tree(content, "uploaded accounts", "fictional sample accounts")
    content = _replace_tree(content, "uploaded statements", "fictional sample statements")
    content = _replace_tree(content, "uploaded EBITDA", "fictional sample EBITDA")
    content = _replace_tree(content, "uploaded pack", "fictional sample pack")
    content = _replace_case_insensitive(content, "uploaded", "fictional sample")
    content = _replace_tree(content, "supplied facility request", "fictional sample facility request")
    content = _replace_tree(content, "supplied facility amount", "fictional sample facility amount")
    content = _replace_tree(content, "supplied facility", "fictional sample facility")
    content = _replace_tree(content, "supplied security value", "fictional sample security value")
    content = _replace_tree(content, "supplied security", "fictional sample security")
    content = _replace_tree(content, "supplied value", "sample value")
    content = _replace_tree(content, "appraisal is supplied", "sample appraisal is available")
    content = _replace_tree(content, "divided by supplied", "divided by the entered sample")
    content = _replace_tree(content, "on supplied", "on fictional sample")
    content = _replace_tree(content, "where supplied", "where available for the sample")
    content = _replace_tree(content, "is supplied", "is available")
    content = _replace_tree(content, "was supplied", "was used")
    content = _replace_tree(content, "user-supplied", "fictional sample")
    content = _replace_tree(content, "Value submitted", "Fictional sample value")
    content = _replace_tree(content, "submitted inputs", "fictional sample inputs")
    content = _replace_tree(content, "We recommend treating this as a screening-only credit paper until the conditions precedent are cleared.", "This fictional example demonstrates screening-only credit language; it is not a recommendation concerning a real borrower.")
    content = _replace_tree(content, "The lender should proceed only if", "In a real engagement, a lender would need to confirm that")

    executive = content["executive_summary"]
    if not isinstance(executive, dict):
        raise ValueError("Credit executive summary must be an object.")
    executive["narrative"] = (
        "PUBLIC FICTIONAL SAMPLE: All businesses, financial statements, facility details and answers in this report are invented for demonstration. "
        "This is not an assessment of an actual borrower, a lending recommendation or a bank decision.\n\n"
        + str(executive.get("narrative") or "")
    )

    recommendation = content["recommendation"]
    if not isinstance(recommendation, dict):
        raise ValueError("Credit recommendation section must be an object.")
    recommendation["narrative"] = str(recommendation.get("narrative") or "").replace(
        "the requested facility of", "the fictional sample facility of"
    )

    appendix = content["financial_scenario_appendix"]
    if not isinstance(appendix, dict):
        raise ValueError("The verified credit report must include its financial scenario appendix.")
    appendix["narrative"] = (
        "This appendix demonstrates the financial scenario model using entirely fictional sample inputs. "
        "Forecasts are illustrative; read the limitations and any unavailable balance-sheet status before use."
    )
    limitations = appendix.get("limitations_table")
    if isinstance(limitations, dict):
        for row in limitations.get("rows", []):
            if isinstance(row, list) and row and "editable, management-entered scenario" in str(row[0]):
                row[0] = (
                    "Fictional scenario inputs are used for demonstration and are not audited or independently verified. "
                    "AccountIQ recalculated the sample inputs for this appendix."
                )

    market_context = content["industry_and_competitive_landscape"]
    snapshot = market_context.get("market_snapshot") if isinstance(market_context, dict) else None
    if not isinstance(snapshot, dict) or not snapshot.get("snapshot_id") or not snapshot.get("as_of_date"):
        raise ValueError("The credit report must retain its market-intelligence snapshot reference.")
    snapshot_date = date.fromisoformat(str(snapshot["as_of_date"])).strftime("%-d %B %Y")
    market_context["narrative"] = str(market_context.get("narrative") or "") + (
        f"\n\nSnapshot reference: {snapshot['snapshot_id']} (market data checked as at {snapshot_date})."
    )

    disclaimer = str(content.get("disclaimer") or "")
    content["disclaimer"] = (
        "This fully fictional sample demonstrates report structure and calculations only. It does not assess an actual borrower, "
        "recommend lending, represent a bank decision or create any professional engagement. "
        + disclaimer
    )
    return content


def _verify_source_run(run_directory: Path) -> tuple[dict, dict, str]:
    verification_path = run_directory / "verification.json"
    content_path = run_directory / "credit-report-content.json"
    if not verification_path.is_file() or not content_path.is_file():
        raise ValueError("Input directory needs verification.json and credit-report-content.json from verify_pilot.py.")
    verification = json.loads(verification_path.read_text(encoding="utf-8"))
    content = json.loads(content_path.read_text(encoding="utf-8"))
    expected_snapshot_id = str(verification.get("expected_market_snapshot_id") or "")
    valuation_snapshot = verification.get("valuation_market_snapshot_verified") or {}
    credit_snapshot = verification.get("credit_market_snapshot_verified") or {}
    checks = (
        verification.get("data") == "entirely fictional",
        verification.get("status") == "passed",
        verification.get("external_message_sent") is False,
        verification.get("live_payment") is False,
        verification.get("all_extracted_rows_match_expected_source_keys") is True,
        verification.get("expected_source_period_row_count") == 84,
        verification.get("unpaid_release_blocked") is True,
        verification.get("regular_download_blocked_before_release") is True,
        verification.get("bank_credit_evidence_report_generated") is True,
        verification.get("credit_scenario_debt_rollforward_verified") is True,
        verification.get("credit_historical_pnl_balance_sheet_and_cash_flow_verified") is True,
        verification.get("cash_flow_subtotal_not_used_in_credit_reports") is True,
        bool(expected_snapshot_id),
        valuation_snapshot.get("snapshot_id") == expected_snapshot_id,
        credit_snapshot.get("snapshot_id") == expected_snapshot_id,
    )
    if not all(checks):
        raise ValueError("The source run is not a passed fictional 84-row valuation and credit verification.")

    market_index = json.loads((ROOT / "sector_reports" / "quarterly" / "index.json").read_text(encoding="utf-8"))
    current_file = market_index.get("current_snapshot")
    snapshots = market_index.get("snapshots") or []
    current_entry = next((entry for entry in snapshots if entry.get("file") == current_file), None)
    if current_entry is None or current_entry.get("snapshot_id") != expected_snapshot_id:
        raise ValueError("The verified report run does not use the current indexed market snapshot.")

    artifact_audits = verification.get("bank_credit_artifact_audits") or {}
    if not all(
        isinstance(artifact_audits.get(name), dict) and artifact_audits[name].get("passed") is True
        for name in ("html", "pdf")
    ):
        raise ValueError("The source run must have passed credit HTML and PDF artifact audits.")
    if not isinstance(content, dict) or "financial_scenario_appendix" not in content:
        raise ValueError("The source run does not include the recalculated credit scenario appendix.")
    return verification, content, expected_snapshot_id


def generate_public_sample(
    run_directory: Path,
    output_path: Path,
    *,
    prepared_at: str,
    report_id: int = 9025,
) -> dict:
    """Render and audit an immutable fictional sample from a verified run."""
    verification, raw_content, snapshot_id = _verify_source_run(run_directory.expanduser().resolve())
    output_path = output_path.expanduser().resolve()
    if output_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing sample: {output_path}")
    content = _public_demo_content(raw_content)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_report_pdf(
        output_path,
        company_name="SYNTHETIC SAMPLE - Fictional Workshop Ltd",
        report_label="Demo Bank Credit Paper",
        report_type="bank_credit_paper",
        intake_answers={},
        sections=content,
        section_order=_report_section_order("bank_credit_paper", content),
        section_titles=_REPORT_SECTION_TITLES,
        report_id=report_id,
        generated_at=prepared_at,
        demo_mode=True,
    )
    pdf_audit = audit_bank_credit_report_pdf(output_path, demo_mode=True)
    if not pdf_audit.passed:
        output_path.unlink(missing_ok=True)
        raise ValueError(json.dumps(pdf_audit.as_dict(), indent=2))

    import pdfplumber

    with pdfplumber.open(output_path) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
    text = "\n".join(pages)
    required_text = (
        "PUBLIC FICTIONAL SAMPLE",
        "DEMO DATA - NOT FOR RELIANCE",
        f"Snapshot reference: {snapshot_id}",
    )
    if any(marker not in text for marker in required_text):
        output_path.unlink(missing_ok=True)
        raise ValueError("Generated credit PDF is missing its public sample disclosure, watermark or current market snapshot.")
    if any("DEMO DATA - NOT FOR RELIANCE" not in page for page in pages):
        output_path.unlink(missing_ok=True)
        raise ValueError("Generated credit PDF must carry its not-for-reliance watermark on every page.")
    forbidden = ("CONFIDENTIAL", "Preliminary draft", "UNRELEASED OPERATOR PREVIEW")
    if any(marker.casefold() in text.casefold() for marker in forbidden):
        output_path.unlink(missing_ok=True)
        raise ValueError("Generated public credit sample contains confidential, draft or operator-preview language.")
    if re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text):
        output_path.unlink(missing_ok=True)
        raise ValueError("Generated public credit sample must not contain an email address.")

    return {
        "verification_run_status": verification["status"],
        "source_period_rows_matched": verification["expected_source_period_row_count"],
        "market_snapshot_id": snapshot_id,
        "path": str(output_path),
        "pages": len(pages),
        "sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
        "audit": pdf_audit.as_dict(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verified-run-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--prepared-at", required=True, help="Report timestamp in YYYY-MM-DD HH:MM:SS format.")
    parser.add_argument("--report-id", type=int, default=9025)
    args = parser.parse_args()
    result = generate_public_sample(args.verified_run_dir, args.output, prepared_at=args.prepared_at, report_id=args.report_id)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
