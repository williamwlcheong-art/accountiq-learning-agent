"""Render a public fictional valuation sample from a passed synthetic pilot run."""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from main import _REPORT_SECTION_TITLES, _report_section_order  # noqa: E402
from report_quality import audit_valuation_report_content, audit_valuation_report_pdf  # noqa: E402
from report_rendering import write_report_pdf  # noqa: E402


def _replace_tree(value: object, old: str, new: str) -> object:
    if isinstance(value, str):
        return value.replace(old, new)
    if isinstance(value, list):
        return [_replace_tree(item, old, new) for item in value]
    if isinstance(value, dict):
        return {key: _replace_tree(item, old, new) for key, item in value.items()}
    return value


def _public_demo_content(raw_content: object) -> dict:
    """Keep tested financial output while labelling synthetic answers honestly."""
    if not isinstance(raw_content, dict):
        raise ValueError("Verified report content must be a JSON object.")
    content = json.loads(json.dumps(raw_content))
    required = {
        "introduction",
        "executive_summary",
        "business_overview",
        "valuation_assumptions",
        "sensitivity_and_risks",
        "financial_scenario_appendix",
    }
    if not required.issubset(content):
        raise ValueError("Verified valuation content is missing sections required for the public sample.")

    content["introduction"] = str(content["introduction"] or "").replace(
        "## Client and report purpose", "## Fictional sample report and purpose"
    ).replace(
        "management-confirmed private inputs",
        "fictional sample answers; these are not actual management-confirmed private inputs",
    ).replace(
        "It is prepared for the client or intended user to assess a preliminary going-concern value.",
        "It demonstrates the AccountIQ report format and is not a client result or professional valuation opinion.",
    ).replace(
        "It is confidential to the intended user and should not be relied on without independent professional advice.",
        "This fictional sample is publicly provided only to demonstrate report structure; do not rely on it for a transaction or lending decision.",
    )
    content["executive_summary"] = _replace_tree(
        content["executive_summary"],
        "Answers are management representations.",
        "Answers are management representations in actual engagement reports; this sample uses fictional answers, not real owner information.",
    )
    content["executive_summary"] = _replace_tree(
        content["executive_summary"],
        "Preliminary draft - information outstanding.",
        "Fictional sample - information outstanding.",
    )
    content["business_overview"] = str(content["business_overview"] or "").replace(
        "## Client business background", "## Fictional sample business context"
    ).replace(
        "management-supplied intake information", "fictional sample answers"
    ).replace(
        "management representations", "fictional sample answers"
    )

    assumptions = content["valuation_assumptions"]
    if not isinstance(assumptions, dict):
        raise ValueError("Valuation assumptions must be an object.")
    assumptions["narrative"] = str(assumptions.get("narrative") or "").replace(
        "management-confirmed private inputs",
        "fictional sample answers; these are not actual management-confirmed private inputs",
    )
    table = assumptions.get("table")
    if not isinstance(table, dict) or not isinstance(table.get("rows"), list):
        raise ValueError("Valuation assumptions need their source table.")
    for row in table["rows"]:
        if isinstance(row, list):
            row[:] = [
                "Fictional sample answer, not actual management-confirmed private input."
                if str(cell).strip().casefold() == "management-confirmed private input"
                else cell
                for cell in row
            ]

    risks = content["sensitivity_and_risks"]
    if isinstance(risks, dict):
        risk_table = risks.get("specific_risk_factors")
        if isinstance(risk_table, dict):
            risk_table["headers"] = [
                "Fictional sample input" if str(value).strip().casefold() == "management input" else value
                for value in risk_table.get("headers", [])
            ]
            for row in risk_table.get("rows", []):
                if isinstance(row, list):
                    row[:] = [
                        str(value).replace(
                            "Management-supplied context should be confirmed and reflected in diligence, forecast cases or reliance limitations.",
                            "Fictional sample context is invented and should be checked against real evidence before reliance.",
                        )
                        for value in row
                    ]
        management_evidence = risks.get("management_evidence")
        if isinstance(management_evidence, dict):
            management_evidence["headers"] = [
                "Fictional sample answer"
                if str(value).strip().casefold() == "management response (unverified)"
                else value
                for value in management_evidence.get("headers", [])
            ]

    appendix = content["financial_scenario_appendix"]
    if not isinstance(appendix, dict):
        raise ValueError("The verified report must include the financial scenario appendix.")
    appendix["narrative"] = (
        "This appendix demonstrates AccountIQ's financial scenario model using entirely fictional sample inputs. "
        "Forecasts are illustrative; read the limitations and any unavailable balance-sheet status before use."
    )
    scenario_table = appendix.get("table")
    if isinstance(scenario_table, dict):
        scenario_table["headers"] = [
            "Fictional sample value" if str(value).strip().casefold() == "value submitted" else value
            for value in scenario_table.get("headers", [])
        ]
    limitations = appendix.get("limitations_table")
    if isinstance(limitations, dict):
        for row in limitations.get("rows", []):
            if isinstance(row, list) and row and "editable, management-entered scenario" in str(row[0]):
                row[0] = (
                    "Fictional scenario inputs are used for demonstration and are not audited or independently verified. "
                    "AccountIQ recalculated the sample inputs for this appendix."
                )

    market_position = content.get("market_position")
    snapshot = market_position.get("market_snapshot") if isinstance(market_position, dict) else None
    if not isinstance(snapshot, dict) or not snapshot.get("snapshot_id") or not snapshot.get("as_of_date"):
        raise ValueError("The valuation report must retain its market-intelligence snapshot reference.")
    snapshot_date = date.fromisoformat(str(snapshot["as_of_date"])).strftime("%-d %B %Y")
    market_position["narrative"] = str(market_position.get("narrative") or "") + (
        f"\n\nSnapshot reference: {snapshot['snapshot_id']} (market data checked as at {snapshot_date})."
    )
    return content


def _verify_source_run(run_directory: Path) -> tuple[dict, dict]:
    verification_path = run_directory / "verification.json"
    content_path = run_directory / "report-content.json"
    if not verification_path.is_file() or not content_path.is_file():
        raise ValueError("Input directory needs verification.json and report-content.json from verify_pilot.py.")
    verification = json.loads(verification_path.read_text(encoding="utf-8"))
    content = json.loads(content_path.read_text(encoding="utf-8"))
    required_flags = (
        verification.get("data") == "entirely fictional",
        verification.get("status") == "passed",
        verification.get("external_message_sent") is False,
        verification.get("live_payment") is False,
        verification.get("all_extracted_rows_match_expected_source_keys") is True,
        verification.get("expected_source_period_row_count") == 84,
        verification.get("unpaid_release_blocked") is True,
        verification.get("regular_download_blocked_before_release") is True,
    )
    if not all(required_flags):
        raise ValueError("The source run is not a passed, fictional 84-row pilot verification.")
    artifact_audits = verification.get("valuation_artifact_audits") or {}
    if not all(
        isinstance(artifact_audits.get(name), dict) and artifact_audits[name].get("passed") is True
        for name in ("content", "html", "pdf")
    ):
        raise ValueError("The source run must have passed valuation content, HTML and PDF audits.")
    if not isinstance(content, dict) or "financial_scenario_appendix" not in content:
        raise ValueError("The source run does not include the opt-in financial scenario appendix.")
    return verification, content


def generate_public_sample(
    run_directory: Path,
    output_path: Path,
    *,
    prepared_at: str,
    report_id: int = 9003,
) -> dict:
    """Render and audit an immutable fictional sample from a verified run."""
    verification, raw_content = _verify_source_run(run_directory.expanduser().resolve())
    output_path = output_path.expanduser().resolve()
    if output_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing sample: {output_path}")
    content = _public_demo_content(raw_content)
    content_audit = audit_valuation_report_content(content)
    if not content_audit.passed:
        raise ValueError(json.dumps(content_audit.as_dict(), indent=2))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_report_pdf(
        output_path,
        company_name="SYNTHETIC SAMPLE - Fictional Workshop Ltd",
        report_label="Demo Indicative Valuation Report",
        report_type="valuation_advisory",
        valuation_purpose="Understand what the business may be worth",
        intake_answers={
            "valuation_purpose": "understand_value",
            "owner_dependency": "not_sure",
            "customer_concentration": "not_sure",
            "revenue_quality": "not_sure",
            "revenue_outlook": "not_sure",
        },
        sections=content,
        section_order=_report_section_order("valuation_advisory", content),
        section_titles=_REPORT_SECTION_TITLES,
        report_id=report_id,
        generated_at=prepared_at,
        demo_mode=True,
    )
    pdf_audit = audit_valuation_report_pdf(output_path, demo_mode=True)
    if not pdf_audit.passed:
        output_path.unlink(missing_ok=True)
        raise ValueError(json.dumps(pdf_audit.as_dict(), indent=2))
    import pdfplumber

    with pdfplumber.open(output_path) as pdf:
        report_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    snapshot_id = verification["valuation_market_snapshot_verified"]["snapshot_id"]
    if f"Snapshot reference: {snapshot_id}" not in report_text:
        output_path.unlink(missing_ok=True)
        raise ValueError("Generated valuation PDF is missing its market-intelligence snapshot reference.")
    return {
        "verification_run_status": verification["status"],
        "source_period_rows_matched": verification["expected_source_period_row_count"],
        "market_snapshot_id": verification["valuation_market_snapshot_verified"]["snapshot_id"],
        "path": str(output_path),
        "sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
        "audit": pdf_audit.as_dict(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verified-run-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--prepared-at", required=True, help="Report timestamp in YYYY-MM-DD HH:MM:SS format.")
    parser.add_argument("--report-id", type=int, default=9003)
    args = parser.parse_args()
    print(json.dumps(generate_public_sample(args.verified_run_dir, args.output, prepared_at=args.prepared_at, report_id=args.report_id), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
