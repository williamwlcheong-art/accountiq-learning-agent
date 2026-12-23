"""Rehearse encrypted recovery of a fictional, fully generated pilot workspace."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from io import BytesIO

import aiosqlite
import pdfplumber

from pilot_backup import create_encrypted_backup, restore_backup, verify_encrypted_backup


async def check_restored(root: Path, fingerprints: dict) -> dict:
    # Import only after the caller directs all rendering into the disposable store.
    import main
    from pilot import delivery_snapshot
    from pilot_client_summary import ClientSummary, render_client_summary

    results = {}
    async with aiosqlite.connect(root / "accountiq.db") as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT id, filepath, content_sha256 FROM documents") as cursor:
            documents = await cursor.fetchall()
        for document in documents:
            path = Path(document["filepath"])
            assert path.is_relative_to(root / "pdfs") and path.is_file()
            if document["content_sha256"]:
                assert hashlib.sha256(path.read_bytes()).hexdigest() == document["content_sha256"]
        for report_id, expected in fingerprints.items():
            report = await delivery_snapshot(db, report_id)
            assert report["fingerprint"] == expected["fingerprint"]
            assert bool(report.get("pilot_release_checked")) == expected["released"]
            response = await main._build_report_pdf(report, json.loads(report["intake"].get("answers", "{}")))
            try:
                with pdfplumber.open(response.path) as pdf:
                    text = " ".join(page.extract_text() or "" for page in pdf.pages)
                    assert report["name"] in text
                    results[report["report_type"]] = {"pages": len(pdf.pages), "rendered": True}
            finally:
                if response.background is not None:
                    await response.background()
            if expected["released"]:
                summary = ClientSummary.model_validate(report["approved_client_summary"])
                content = render_client_summary(
                    summary, business=report["name"], report_id=report_id,
                    report_fingerprint=report["fingerprint"], reviewed_at=report["summary_reviewed_at"],
                )
                with pdfplumber.open(BytesIO(content)) as pdf:
                    assert len(pdf.pages) == 1
                    assert report["name"] in (pdf.pages[0].extract_text() or "")
                results["reviewed_client_summary"] = {"pages": 1, "rendered": True}
    assert len(documents) == 3
    assert {"valuation_advisory", "bank_credit_paper", "reviewed_client_summary"} <= results.keys()
    return {"source_files_verified": len(documents), "reports": results}


def main() -> None:
    repo = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="accountiq-recovery-replay-") as temporary:
        work = Path(temporary).resolve()
        original = work / "replay"
        run = subprocess.run([
            sys.executable, str(repo / "scripts/verify_pilot.py"), "--output", str(original),
            "--include-scanned-fx-effect", "--scenario-opening-balance-difference-nzd", "3000",
        ], cwd=repo, capture_output=True, text=True)
        if run.returncode:
            raise RuntimeError("The fictional source-to-report replay failed: " + run.stderr[-1500:])
        store = original / "data"
        with closing(sqlite3.connect(store / "accountiq.db")) as db:
            reports = db.execute("""SELECT r.id, p.state FROM reports r
                LEFT JOIN pilot_reviews p ON p.report_id=r.id ORDER BY r.id""").fetchall()

        restored = work / "restored"
        os.environ["ACCOUNTIQ_DATA_DIR"] = str(restored)
        os.environ["ACCOUNTIQ_DB_PATH"] = str(restored / "accountiq.db")
        sys.path.insert(0, str(repo / "backend"))
        import aiosqlite
        from pilot import _snapshot

        async def capture():
            result = {}
            async with aiosqlite.connect(store / "accountiq.db") as db:
                db.row_factory = aiosqlite.Row
                for report_id, state in reports:
                    row = await _snapshot(db, report_id)
                    result[report_id] = {"fingerprint": row["fingerprint"], "released": state == "released"}
            return result

        fingerprints = asyncio.run(capture())
        phrase = secrets.token_urlsafe(36)
        archive = work / "readback.aqb"
        create_encrypted_backup(store, archive, phrase)
        scratch = work / "scratch"
        scratch.mkdir(mode=0o700)
        verify_encrypted_backup(archive, scratch, phrase)
        assert not list(scratch.iterdir())
        restore_backup(archive, restored, phrase)
        print(json.dumps({"status": "passed", **asyncio.run(check_restored(restored, fingerprints))}, indent=2))


if __name__ == "__main__":
    main()
