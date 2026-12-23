"""Exercise real customer uploads, classification, generation and delivery.

Usage: python scripts/verify_accounts_to_reports.py --spec PRIVATE_SPEC.json
The spec contains cases with business_name, files, intake_answers by report type,
optional source-reviewed unit/currency confirmations, confirmed classifications,
and explicit preferred sources for overlaps. A confirmation must come from
review of that exact original file; this verifier never infers one from another
document or from the apparent size of its financial values.
No financial rows, reports, authentication or report functions are mocked. The
isolated run opts into registration and enables the same in-process generation
gate used by the pytest client. Its insecure-cookie setting is only for the
local HTTP TestClient; these process-only settings do not change deployed access
control.
Original inputs and monetary expectations should remain in a private spec.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import html as html_lib
import json
import math
import os
import secrets
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def assert_market_report_basis(content, report_type, snapshot, artifact=None):
    """Check the selected vintage and trade observation through report delivery."""
    section_key = {
        "valuation_advisory": "market_position",
        "bank_credit_paper": "industry_and_competitive_landscape",
    }[report_type]
    section = content.get(section_key) or {}
    basis = section.get("market_snapshot") or {}
    for key in ("snapshot_id", "as_of_date", "next_review_date"):
        if not snapshot.get(key) or basis.get(key) != snapshot[key]:
            raise RuntimeError(f"Report market snapshot mismatch: {key}")
    trade = next(item for item in snapshot["macro_indicators"] if item["id"] == "goods_trade_balance")
    expected = [trade["label"], f'{trade["value"]:,.1f} {trade["unit"]}', trade["period"]]
    rows = (section.get("table") or {}).get("rows") or []
    if not any(row[:3] == expected for row in rows):
        raise RuntimeError("Report market trade observation does not match the selected snapshot")
    if artifact is not None:
        # PDF text extraction may wrap the snapshot identifier across lines.
        compact = "".join(html_lib.unescape(artifact).split())
        if "".join(snapshot["snapshot_id"].split()) not in compact:
            raise RuntimeError("Selected market snapshot identifier missing from delivered report")
        for field in expected:
            if "".join(field.split()) not in compact:
                raise RuntimeError(f"Market trade observation missing from delivered report: {field}")
    return {"snapshot_id": snapshot["snapshot_id"], "trade_period": trade["period"],
            "trade_value": trade["value"], "unit": trade["unit"]}


@contextmanager
def _private_output_permissions():
    """Restrict generated financial evidence to the current local user."""
    previous_umask = os.umask(0o077)
    try:
        yield
    finally:
        os.umask(previous_umask)


def assert_report_expectations(case, report_type, artifact, artifact_name):
    text = artifact if isinstance(artifact, str) else json.dumps(artifact, ensure_ascii=False)
    # Browser HTML escapes punctuation such as apostrophes. Compare the
    # rendered text content rather than its transport encoding. PDF table
    # extraction can reorder text between columns, so specs may add shorter
    # format-specific phrases while retaining common expectations.
    text = html_lib.unescape(text)
    expected = list(case.get("expected_report_text", {}).get(report_type, []))
    if report_type == "valuation_advisory":
        expected.extend(case.get("expected_summary", []))
    if artifact_name == "report HTML":
        expected.extend(case.get("expected_html_text", {}).get(report_type, []))
    elif artifact_name == "report PDF":
        expected.extend(case.get("expected_pdf_text", {}).get(report_type, []))
    if case.get("financial_scenario") is not None and artifact_name in {"report HTML", "report PDF"}:
        expected.extend([
            "Three-year indicative cash-flow scenario",
            "Selected balance-sheet scenario",
        ])
        if case["financial_scenario"].get("include_reverse_stress"):
            expected.append("Cash reserve reverse stress")
    if artifact_name == "report PDF":
        expected.extend(case.get("expected_scenario_pdf_text", []))
    for phrase in expected:
        if phrase not in text:
            raise RuntimeError(
                f"{artifact_name} is missing expected {report_type} text: {phrase}"
            )
    for phrase in case.get("forbidden_report_text", {}).get(report_type, []):
        if phrase in text:
            raise RuntimeError(
                f"{artifact_name} contains forbidden {report_type} text: {phrase}"
            )


def assert_financial_tieouts(review, expected_financials):
    """Tie normalized values and optional source coordinates to reviewed rows."""
    identity_fields = ("statement", "row_key", "period")
    provenance_fields = (
        "period_label", "source_filename", "source_page", "raw_label", "currency",
    )
    for expected in expected_financials:
        row = next(
            (
                candidate for candidate in review.get("rows", [])
                if all(candidate.get(key) == expected.get(key) for key in identity_fields)
            ),
            None,
        )
        try:
            observed_value = float(row["value"]) if row is not None else float("nan")
            expected_value = float(expected["value"])
            tolerance = float(expected.get("tolerance", 1))
        except (KeyError, TypeError, ValueError):
            observed_value = float("nan")
            expected_value = float("nan")
            tolerance = float("nan")
        if (
            not math.isfinite(observed_value)
            or not math.isfinite(expected_value)
            or not math.isfinite(tolerance)
            or tolerance < 0
            or abs(observed_value - expected_value) > tolerance
        ):
            raise RuntimeError(f"Source tie-out failed: {expected}; extracted {row}")
        for field in provenance_fields:
            if field in expected and row.get(field) != expected[field]:
                raise RuntimeError(
                    f"Source provenance tie-out failed for {expected}: "
                    f"{field} expected {expected[field]!r}, extracted {row.get(field)!r}"
                )


def assert_scenario_source_bindings(review, case):
    """Tie optional scenario starting amounts to explicitly selected reviewed rows."""
    scenario = case.get("financial_scenario")
    for field, terms in case.get("scenario_source_bindings", {}).items():
        if not isinstance(scenario, dict) or not terms:
            raise RuntimeError(f"Missing scenario or source terms for {field}")
        total = 0.0
        for term in terms:
            matches = [
                row for row in review.get("rows", [])
                if all(row.get(key) == term[key] for key in ("statement", "row_key", "period"))
            ]
            if len(matches) != 1:
                raise RuntimeError(f"Scenario source binding is ambiguous or missing: {term}")
            total += float(matches[0]["value"]) * float(term.get("factor", 1))
        actual = float(scenario["base"][field])
        if not math.isfinite(total) or not math.isfinite(actual) or abs(total - actual) > 0.01:
            raise RuntimeError(f"Scenario source binding failed for {field}: {actual} vs {total}")


def reviewed_source_value(review, source):
    matches = [row for row in review["rows"] if all(
        row.get(key) == source[key] for key in ("statement", "row_key", "period")
    )]
    if len(matches) != 1:
        raise RuntimeError(f"Reviewed source is missing or ambiguous: {source}")
    return float(matches[0]["value"])


def assert_report_table_expectations(content, expected_tables):
    """Check selected compiled rows against independently supplied cell values."""
    for section, expected_rows in expected_tables.items():
        table = (content.get(section) or {}).get("table") or {}
        rows = table.get("rows") or []
        for label, expected_cells in expected_rows.items():
            matches = [row for row in rows if row and row[0] == label]
            if len(matches) != 1 or matches[0][1:1 + len(expected_cells)] != expected_cells:
                raise RuntimeError(
                    f"Report table tie-out failed for {section} / {label}: "
                    f"expected {expected_cells!r}, found {matches!r}"
                )


def assert_source_review_expectations(source_reviews, expected_source_reviews):
    """Check document-level currency and scale against each named source."""
    for expected in expected_source_reviews:
        filename = expected["filename"]
        source = next((item for item in source_reviews if item.get("filename") == filename), None)
        if source is None:
            raise RuntimeError(f"Source review tie-out failed: no review for {filename}")
        for field in ("currency", "unit"):
            if field in expected and source.get(field) != expected[field]:
                raise RuntimeError(
                    f"Source review tie-out failed for {filename}: {field} "
                    f"expected {expected[field]!r}, extracted {source.get(field)!r}"
                )


def assert_private_beta_selection(case, research):
    """Verify the sourced private beta when a case explicitly requests it."""
    if not case.get("verify_beta_selection"):
        return
    beta = research.get("private_beta") if isinstance(research, dict) else None
    if not isinstance(beta, dict):
        raise RuntimeError("Private-company beta selection was requested but no sourced beta was retained")

    expected = case.get("expected_private_beta", {})
    for key in ("industry", "dataset_id", "as_of_date", "geography"):
        expected_value = expected.get(key)
        if expected_value and beta.get(key) != expected_value:
            raise RuntimeError(
                f"Private-company beta {key} mismatch: expected {expected_value!r}, got {beta.get(key)!r}"
            )

    try:
        total_beta = float(beta["total_unlevered_beta"])
        market_beta = float(beta["market_unlevered_beta"])
        correlation = float(beta["market_correlation"])
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError("Private-company beta is missing its sourced total beta or reconciliation inputs") from exc
    if correlation <= 0 or abs(total_beta - market_beta / correlation) > 1e-9:
        raise RuntimeError("Private-company total unlevered beta does not reconcile to market beta / correlation")

    source = (beta.get("source_provenance") or {}).get("beta")
    if not isinstance(source, dict) or not all(source.get(key) for key in ("filename", "sha256", "sheet", "as_of_date")):
        raise RuntimeError("Private-company beta is missing dataset source provenance")
    source_hash = str(source["sha256"])
    if len(source_hash) != 64 or any(character not in "0123456789abcdef" for character in source_hash.lower()):
        raise RuntimeError("Private-company beta source hash is invalid")

    activity_phrase = expected.get("activity_phrase")
    evidence = beta.get("selection_evidence") or []
    if activity_phrase and not any(activity_phrase.casefold() in str(item.get("excerpt", "")).casefold()
                                   for item in evidence if isinstance(item, dict)):
        raise RuntimeError("Private-company beta has no activity evidence matching the expected business description")


def apply_source_confirmations(client, document_id, lines, confirmations, expect):
    """Apply only explicit, filename-keyed confirmations from source review."""
    unknown_fields = set(confirmations) - {"currency", "unit"}
    if unknown_fields:
        raise RuntimeError(f"Unsupported source confirmation fields: {sorted(unknown_fields)}")
    for field, endpoint, allowed_key in (
        ("currency", "currency-confirmation", "currency_confirmation_allowed"),
        ("unit", "unit-confirmation", "unit_confirmation_allowed"),
    ):
        confirmed_value = confirmations.get(field)
        if confirmed_value is None:
            continue
        current_value = lines.get(field)
        if current_value is not None:
            if str(current_value).lower() != str(confirmed_value).lower():
                raise RuntimeError(
                    f"Source confirmation conflicts with identified {field} for {lines['filename']}"
                )
            continue
        if not lines.get(allowed_key):
            raise RuntimeError(
                f"Source review cannot confirm {field} for {lines['filename']}"
            )
        expect(client.post(
            f"/wizard/document/{document_id}/{endpoint}",
            json={field: confirmed_value},
        ))
    return expect(client.get(f"/wizard/document/{document_id}/line-items"))


def run(spec_path: Path, output: Path) -> dict:
    # The verifier writes extracted client values, intake answers, report
    # content, and complete PDFs. Apply a private umask to every file and
    # directory created during the run, including files produced by FastAPI.
    with _private_output_permissions():
        return _run_with_private_output(spec_path, output)


def _run_with_private_output(spec_path: Path, output: Path) -> dict:
    spec = json.loads(spec_path.read_text())
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    # Keep auth and generation permissive only inside this disposable process
    # and its private DB. TestClient uses local HTTP, so its session cookie must
    # not carry the Secure attribute.
    os.environ.update({
        "ACCOUNTIQ_DB_PATH": str(output / "app.db"),
        "ACCOUNTIQ_DATA_DIR": str(output / "data"),
        "ACCOUNTIQ_DEMO_MODE": "false", "ACCOUNTIQ_E2E_MODE": "false",
        "ACCOUNTIQ_AUTH_DISABLED": "false", "ACCOUNTIQ_REPORT_GENERATION_MODE": "evidence",
        "ACCOUNTIQ_PILOT_MODE": "false", "ACCOUNTIQ_SELF_REGISTRATION_ENABLED": "true",
        "COOKIE_SECURE": "false",
        "OPENAI_API_KEY": "", "SMTP_HOST": "", "OWNER_EMAIL": "",
        "SECRET_KEY": secrets.token_urlsafe(48),
    })
    sys.path.insert(0, str(ROOT / "backend"))
    from fastapi.testclient import TestClient
    from main import app
    import main as app_main

    # The customer generation route is intentionally closed outside checkout.
    # This standalone, disposable verifier uses evidence mode and a private DB,
    # so enable the same scoped test bypass as the pytest client.
    app_main.REPORT_GENERATION_TEST_BYPASS = True

    def save(name, value):
        (output / name).write_text(json.dumps(value, indent=2), encoding="utf-8")

    def expect(response, code=200):
        if response.status_code != code:
            raise RuntimeError(f"{response.request.url.path}: HTTP {response.status_code}: {response.text[:1600]}")
        return response.json()

    # Retain report inputs and rendered browser artifacts before their quality
    # gates so a real-account rejection can be diagnosed from its exact output.
    active_report: dict = {}
    real_build_report_view = app_main._build_report_view

    def capture_build_report_view(row, answers):
        active_report.update(id=row["id"], report_type=row["report_type"])
        return real_build_report_view(row, answers)

    app_main._build_report_view = capture_build_report_view
    for audit_name, suffix in (
        ("audit_valuation_report_html", "valuation"),
        ("audit_bank_credit_report_html", "credit"),
    ):
        original_audit = getattr(app_main, audit_name)

        def capture_html_audit(html, *, demo_mode=False, _audit=original_audit, _suffix=suffix):
            report_id = active_report.get("id", "unknown")
            (output / f"report-{report_id}-{_suffix}.html").write_text(html, encoding="utf-8")
            audit = _audit(html, demo_mode=demo_mode)
            save(f"report-{report_id}-{_suffix}-html-audit.json", audit.as_dict())
            return audit

        setattr(app_main, audit_name, capture_html_audit)

    real_prepare_report_delivery = app_main._prepare_report_delivery

    async def capture_report_delivery(row, answers):
        active_report.update(id=row["id"], report_type=row["report_type"])
        save(f"report-{row['id']}-attempted-content.json", row["content"])
        save(f"report-{row['id']}-attempted-intake.json", answers)
        await real_prepare_report_delivery(row, answers)

    app_main._prepare_report_delivery = capture_report_delivery

    evidence = {"started_at": datetime.now(timezone.utc).isoformat(), "engine": "evidence", "demo_mode": False,
                "e2e_mode": False, "pilot_mode": False, "cases": []}
    try:
        with TestClient(app) as client:
            for index, case in enumerate(spec["cases"]):
                label = case.get("id", str(index + 1))
                record = {"id": label, "business_name": case["business_name"], "reports": []}
                evidence["cases"].append(record)
                expect(client.post("/auth/register", data={
                    "email": f"verification-{secrets.token_hex(8)}@example.invalid",
                    "password": secrets.token_urlsafe(24),
                }), 201)
                files = [Path(name).expanduser().resolve() for name in case["files"]]
                record["sources"] = [{"filename": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
                upload = expect(client.post("/wizard/upload", data={"business_name": case["business_name"]},
                    files=[("files", (p.name, p.read_bytes(), "application/pdf")) for p in files]), 201)
                if upload["demo_mode"]:
                    raise RuntimeError("Verification cannot accept demo extraction.")
                save(f"{label}-upload.json", upload)
                source_confirmations = case.get("source_confirmations", {})
                if not isinstance(source_confirmations, dict):
                    raise RuntimeError("source_confirmations must be keyed by the exact uploaded filename")
                observed_filenames = set()
                for document_id in upload["document_ids"]:
                    status = expect(client.get(f"/wizard/document/{document_id}/status"))
                    if status["extraction_status"] != "done":
                        raise RuntimeError(f"Extraction failed: {status}")
                    lines = expect(client.get(f"/wizard/document/{document_id}/line-items"))
                    filename = lines["filename"]
                    observed_filenames.add(filename)
                    confirmations = source_confirmations.get(filename, {})
                    if confirmations:
                        lines = apply_source_confirmations(
                            client, document_id, lines, confirmations, expect
                        )
                    record.setdefault("source_reviews", []).append({
                        "filename": filename,
                        "currency": lines.get("currency"),
                        "currency_source": lines.get("currency_source"),
                        "unit": lines.get("unit"),
                        "unit_source": lines.get("unit_source"),
                    })
                    save(f"{label}-source-{document_id}.json", lines)
                    selected = []
                    for item in lines["line_items"]:
                        for mapping in case.get("classifications", []):
                            if all(item.get(key) == mapping[key] for key in ("raw_label", "statement", "section")):
                                selected.append({"line_index": item["line_index"], "canonical_key": mapping["canonical_key"]})
                    if selected:
                        expect(client.post(f"/wizard/document/{document_id}/mappings", json={"mappings": selected}))
                unknown_confirmations = set(source_confirmations) - observed_filenames
                if unknown_confirmations:
                    raise RuntimeError(
                        f"Source confirmations name files not uploaded in this case: {sorted(unknown_confirmations)}"
                    )
                payload = {"company_id": upload["company_id"], "source_document_ids": upload["document_ids"]}
                review = expect(client.post("/wizard/financial-review", json=payload))
                save(f"{label}-review-before.json", review)
                overrides = {}
                for review_round in range(10):
                    changed = False
                    for conflict in review["conflicts"]:
                        if conflict["id"] in overrides:
                            continue
                        preferred_sources = case.get("preferred_sources", {})
                        preferred = preferred_sources.get(conflict["id"], preferred_sources.get(conflict["period"]))
                        source = next((s for s in conflict["sources"] if preferred and preferred in s["filename"]), None)
                        if source is None:
                            raise RuntimeError(f"Explicit source choice required for {conflict['id']}")
                        overrides[conflict["id"]] = source["document_id"]
                        changed = True
                    payload["financial_reconciliation_overrides"] = overrides
                    review = expect(client.post("/wizard/financial-review", json=payload))
                    save(f"{label}-financial-review-round-{review_round + 1}.json", review)
                    if review["invalid_override_ids"]:
                        for conflict_id in review["invalid_override_ids"]:
                            overrides.pop(conflict_id, None)
                        changed = True
                    if not review["unresolved_conflict_ids"] and not review["invalid_override_ids"]:
                        break
                    if not changed and all(conflict_id in overrides for conflict_id in review["unresolved_conflict_ids"]):
                        raise RuntimeError(f"Financial-source review did not converge: {review['unresolved_conflict_ids']}")
                else:
                    raise RuntimeError(f"Financial-source review exceeded 10 rounds: {review['unresolved_conflict_ids']}")
                save(f"{label}-financial-review.json", review)
                if review["unresolved_conflict_ids"] or review["invalid_override_ids"]:
                    raise RuntimeError(f"Unresolved financial-source differences: {review['unresolved_conflict_ids']}")
                for review_key in ("currency_review", "unit_review"):
                    source_review = review.get(review_key) or {}
                    if not source_review.get("ready", True):
                        raise RuntimeError(
                            f"{review_key} is not complete: {source_review.get('message') or source_review.get('issue')}"
                        )
                assert_source_review_expectations(
                    record.get("source_reviews", []),
                    case.get("expected_source_reviews", []),
                )
                assert_financial_tieouts(
                    review,
                    case.get("expected_financials", []),
                )
                assert_scenario_source_bindings(review, case)
                for report_type, answers in case["intake_answers"].items():
                    if not review["readiness"][report_type]["ready"]:
                        raise RuntimeError(f"Financial readiness failed: {review['readiness'][report_type]}")
                    save(f"{label}-{report_type}-intake.json", answers)
                    scenario = case.get("financial_scenario")
                    job = expect(client.post("/wizard/report/generate", json={
                        **payload, "report_type": report_type, "intake_answers": answers,
                        **({"financial_scenario": {"include_in_report": True, "calculation_payload": scenario}}
                           if scenario is not None else {}),
                    }), 201)
                    report_id = job["report_id"]
                    status = expect(client.get(f"/wizard/report/{report_id}/status"))
                    save(f"{label}-{report_type}-status.json", status)
                    if status["status"] != "done" or status["demo_mode"]:
                        raise RuntimeError(f"Report did not complete: {status}")
                    # Inspect the persisted result, not just a successful job status.
                    # This synchronous read is confined to the standalone verifier.
                    with sqlite3.connect(output / "app.db") as db:
                        db.row_factory = sqlite3.Row
                        stored = dict(db.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone())
                    if stored["generation_mode"] != "evidence" or stored["demo_mode"]:
                        raise RuntimeError("Unexpected report generation engine")
                    content = json.loads(stored["content"])
                    if case.get("verify_report_glance"):
                        glance = expect(client.get(f"/wizard/report/{report_id}/status")).get("report_glance")
                        summary_table = content.get("executive_summary", {}).get("table", {})
                        required = ({"Enterprise value before marketability discount",
                                     "Indicative equity value after marketability discount"}
                                    if report_type == "valuation_advisory" else
                                    {"Requested senior debt", "Gross screening debt ceiling", "Binding constraint"})
                        if (not isinstance(glance, dict) or glance.get("headers") != summary_table.get("headers")
                                or not all(row in summary_table.get("rows", []) for row in glance.get("rows", []))
                                or not required <= {row[0] for row in glance.get("rows", [])}):
                            raise RuntimeError("Report status headline figures do not match the published summary")
                    research = json.loads(stored["research_evidence"] or "{}")
                    if case.get("verify_market_snapshot"):
                        from market_intelligence import load_current_market_intelligence
                        _index, market_snapshot = load_current_market_intelligence()
                        market_audit = assert_market_report_basis(content, report_type, market_snapshot)
                    assert_report_expectations(case, report_type, content, "report content")
                    assert_report_table_expectations(
                        content, case.get("expected_report_tables", {}).get(report_type, {})
                    )
                    if scenario is not None:
                        appendix = content.get("financial_scenario_appendix")
                        if not isinstance(appendix, dict):
                            raise RuntimeError("Requested financial scenario appendix is missing")
                        for table_name, expected_rows in case.get("expected_scenario_tables", {}).items():
                            assert_report_table_expectations(
                                {table_name: {"table": appendix.get(table_name)}},
                                {table_name: expected_rows},
                            )
                    if report_type == "valuation_advisory":
                        assert_private_beta_selection(case, research)
                        if case.get("verify_valuation_bridges"):
                            if __package__:
                                from .audit_private_beta_replay import audit_report_bridge
                            else:
                                from audit_private_beta_replay import audit_report_bridge
                            record["valuation_bridge_audit"] = audit_report_bridge(content, research)
                        if case.get("verify_dcf_cash_flows"):
                            if __package__:
                                from .audit_private_beta_replay import audit_dcf_cash_flows
                            else:
                                from audit_private_beta_replay import audit_dcf_cash_flows
                            if not {"revenue", "ebitda", "operating_working_capital"} <= case.get("scenario_source_bindings", {}).keys():
                                raise RuntimeError("DCF audit requires reviewed revenue, EBITDA and working-capital bindings")
                            basis = {key: case["financial_scenario"]["base"][key]
                                     for key in ("revenue", "ebitda", "operating_working_capital")}
                            basis["depreciation"] = reviewed_source_value(review, case["dcf_depreciation_source"])
                            record["dcf_cash_flow_audit"] = audit_dcf_cash_flows(content, research, basis)
                    if report_type == "bank_credit_paper" and case.get("credit_ebitda_source"):
                        if __package__:
                            from .audit_credit_replay import audit_credit_report
                        else:
                            from audit_credit_replay import audit_credit_report
                        record["credit_bridge_audit"] = audit_credit_report(
                            content, answers, reviewed_source_value(review, case["credit_ebitda_source"])
                        )
                    save(f"{label}-{report_type}.json", content)
                    save(f"{label}-{report_type}-research.json", research)
                    facts = research.get("client_background") or []
                    if answers.get("company_website") and case.get("require_website_background", True):
                        if not facts:
                            raise RuntimeError("Website background acceptance failed: no supported client facts were retained")
                        for fact in facts:
                            if not all(fact.get(key) for key in ("text", "source_text", "source_url", "retrieved_at")):
                                raise RuntimeError("Website background has incomplete source provenance")
                            sources = research.get("evidence_sources") or []
                            if not any(source.get("url") == fact["source_url"] and source.get("status") == "retrieved"
                                       and fact["source_text"] in source.get("excerpt", "") for source in sources):
                                raise RuntimeError("Website background does not tie to a retrieved source passage")
                    base = f"/wizard/report/{report_id}"
                    html = client.get(base + "/view")
                    if html.status_code != 200:
                        raise RuntimeError(f"Browser delivery failed: {html.text[:1500]}")
                    assert_report_expectations(case, report_type, html.text, "report HTML")
                    (output / f"{label}-{report_type}.html").write_text(html.text)
                    pdf = client.get(base + "/pdf")
                    if pdf.status_code != 200 or not pdf.content.startswith(b"%PDF"):
                        raise RuntimeError(f"PDF delivery failed: {pdf.text[:1500]}")
                    (output / f"{label}-{report_type}.pdf").write_bytes(pdf.content)
                    import io
                    import pdfplumber
                    with pdfplumber.open(io.BytesIO(pdf.content)) as document:
                        page_text = [page.extract_text() or "" for page in document.pages]
                    normalise = lambda text: " ".join(text.split())
                    pdf_text = normalise(" ".join(page_text))
                    assert_report_expectations(case, report_type, pdf_text, "report PDF")
                    if case.get("verify_market_snapshot"):
                        assert_market_report_basis(content, report_type, market_snapshot, html.text)
                        assert_market_report_basis(content, report_type, market_snapshot, pdf_text)
                    for fact in facts:
                        if normalise(fact["text"]) not in pdf_text:
                            raise RuntimeError("A retained client background fact is missing from the delivered PDF")
                    record["reports"].append({"type": report_type, "report_id": report_id, "status": "done",
                                               "pdf_bytes": len(pdf.content), "pdf_pages": len(page_text),
                                               "website_facts": len(facts), "website_provenance_checked": bool(facts),
                                               **({"market_snapshot_audit": market_audit} if case.get("verify_market_snapshot") else {}),
                                               "scenario_appendix_checked": scenario is not None,
                                               "scenario_tables_checked": len(case.get("expected_scenario_tables", {})) if scenario is not None else 0})
                    print(f"VERIFIED {label}: {report_type} browser + PDF ({len(pdf.content)} bytes)", flush=True)
                # A new upload must learn classifications, never copy prior amounts.
                # Different-year/amount PDFs are covered separately by the extraction
                # regression suite; this verifies persistence with the original files.
                if case.get("classifications"):
                    repeat = expect(client.post("/wizard/upload", data={"business_name": case["business_name"]},
                        files=[("files", (p.name, p.read_bytes(), "application/pdf")) for p in files]), 201)
                    reused = []
                    for document_id in repeat["document_ids"]:
                        lines = expect(client.get(f"/wizard/document/{document_id}/line-items"))
                        save(f"{label}-repeat-source-{document_id}.json", lines)
                        for item in lines["line_items"]:
                            for mapping in case["classifications"]:
                                if all(item.get(key) == mapping[key] for key in ("raw_label", "statement", "section")):
                                    if item.get("canonical_key") != mapping["canonical_key"] or item.get("mapping_status") != "confirmed":
                                        raise RuntimeError(f"Confirmed classification was not reused: {mapping}")
                                    reused.append({**mapping, "document_id": document_id, "values": item["values"]})
                    if not reused:
                        raise RuntimeError("Mapping reuse acceptance did not encounter any confirmed source labels")
                    save(f"{label}-mapping-reuse.json", reused)
                    record["reused_classification_lines"] = len(reused)
                save("verification.json", evidence)
        evidence["status"] = "passed"
    except Exception as exc:
        evidence.update(status="failed", error=str(exc))
        raise
    finally:
        save("verification.json", evidence)
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "output" / "verification" / datetime.now().strftime("%Y%m%d-%H%M%S"))
    args = parser.parse_args()
    print(json.dumps(run(args.spec.resolve(), args.output.resolve()), indent=2))
