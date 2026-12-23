"""A stopped-store backup must remain verifiable after its process exits."""
from contextlib import closing
import asyncio
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

import aiosqlite
import pytest
from fastapi import HTTPException
from auth import verify_password
from db import record_patterns


def _init_pilot_database(data):
    data.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    environment['ACCOUNTIQ_DB_PATH'] = str(data / 'accountiq.db')
    environment['PYTHONPATH'] = str(Path(__file__).resolve().parents[1] / 'backend')
    initialized = subprocess.run(
        [sys.executable, '-c', 'from db import init_db; init_db()'],
        cwd=Path(__file__).resolve().parents[1] / 'backend',
        env=environment,
        text=True,
        capture_output=True,
    )
    assert initialized.returncode == 0, initialized.stderr
    return data / 'accountiq.db'


def _seed_company(db_path, *, company_id, user_id, name, pdf_root, with_report=False):
    company_dir = pdf_root / str(company_id)
    company_dir.mkdir(parents=True, exist_ok=True)
    source_path = company_dir / f'statements-{company_id}.pdf'
    source_path.write_bytes(b'fictional source file')
    with closing(sqlite3.connect(db_path)) as db:
        db.execute(
            '''INSERT INTO companies (id, name, exchange, user_id, description)
               VALUES (?, ?, 'Private', ?, ?)''',
            (company_id, name, user_id, f'fictional description for {name}'),
        )
        doc_id = db.execute(
            '''INSERT INTO documents (company_id, filename, filepath, user_id)
               VALUES (?, ?, ?, ?)''',
            (company_id, source_path.name, str(source_path), user_id),
        ).lastrowid
        db.execute(
            '''INSERT INTO financial_rows
               (document_id, company_id, statement, row_key, row_label, period, value, source_text)
               VALUES (?, ?, 'pnl', 'revenue', 'Revenue', '2025', 100, 'Revenue')''',
            (doc_id, company_id),
        )
        db.execute(
            '''INSERT INTO confirmed_label_mappings
               (user_id, statement, section, normalised_label, raw_label, canonical_key, source_document_id)
               VALUES (?, 'pnl', '', 'revenue', 'Revenue', 'revenue', ?)''',
            (user_id, doc_id),
        )
        report_id = None
        if with_report:
            report_id = db.execute(
                "INSERT INTO reports (id, company_id, user_id, report_type, status, content) VALUES (?, ?, ?, 'valuation_advisory', 'awaiting_review', '{}')",
                (company_id * 10, company_id, user_id),
            ).lastrowid
            db.execute(
                '''INSERT INTO report_intake (report_id, source_document_id, source_document_ids, answers)
                   VALUES (?, ?, ?, '{}')''',
                (report_id, doc_id, json.dumps([doc_id])),
            )
            db.execute('INSERT INTO pilot_reviews (report_id) VALUES (?)', (report_id,))
            db.execute(
                "INSERT INTO pilot_events (report_id, operator_id, action, detail) VALUES (?, ?, 'reviewed', 'fictional test event')",
                (report_id, user_id),
            )
            db.execute(
                "INSERT INTO purchases (report_id, user_id, provider, amount_cents, status) VALUES (?, ?, 'e2e', 0, 'failed')",
                (report_id, user_id),
            )
        db.commit()
    return doc_id, report_id, source_path


def test_operator_creation_uses_pilot_store_and_refuses_duplicate_changes(tmp_path):
    data = tmp_path / "pilot"
    database = data / "operator-db" / "accountiq.db"
    script = Path(__file__).resolve().parents[1] / "scripts" / "pilot_operator.py"
    command = [
        sys.executable,
        str(script),
        "--data-dir",
        str(data),
        "--db-path",
        str(database),
        "create-operator",
        "--email",
        "Pilot-Operator@example.invalid",
    ]
    original_password = "SyntheticPilotPassword2026!"
    created = subprocess.run(
        command,
        input=f"{original_password}\n{original_password}\n",
        text=True,
        capture_output=True,
    )
    assert created.returncode == 0, created.stderr
    assert "Operator created in the private pilot database" in created.stdout

    with closing(sqlite3.connect(database)) as db:
        user = db.execute(
            "SELECT email, hashed_pw, is_admin FROM users"
        ).fetchone()
    assert user is not None
    assert user[0] == "pilot-operator@example.invalid"
    assert user[2] == 1
    assert verify_password(original_password, user[1])

    duplicate_password = "DifferentPilotPassword2026!"
    duplicate = subprocess.run(
        command,
        input=f"{duplicate_password}\n{duplicate_password}\n",
        text=True,
        capture_output=True,
    )
    assert duplicate.returncode != 0
    assert "Account already exists" in duplicate.stderr
    with closing(sqlite3.connect(database)) as db:
        stored_password = db.execute(
            "SELECT hashed_pw FROM users WHERE email=?",
            ("pilot-operator@example.invalid",),
        ).fetchone()[0]
    assert verify_password(original_password, stored_password)
    assert not verify_password(duplicate_password, stored_password)


def test_encrypted_wal_backup_survives_process_exit_and_restores(tmp_path):
    data = tmp_path / "source"
    data.mkdir()
    database = data / "nested-db" / "accountiq.db"
    database.parent.mkdir()
    with closing(sqlite3.connect(database)) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE sample (value TEXT)")
        db.execute("INSERT INTO sample VALUES ('fictional backup evidence')")
        db.commit()
    (data / "pdfs").mkdir()
    (data / "pdfs" / "fictional.txt").write_text("Fictional source file")
    with closing(sqlite3.connect(database)) as db:
        db.execute("CREATE TABLE documents (id INTEGER PRIMARY KEY, filepath TEXT NOT NULL)")
        db.execute(
            "INSERT INTO documents (filepath) VALUES (?)",
            (str(data / "pdfs" / "fictional.txt"),),
        )
        db.commit()
    os.chmod(data / "pdfs", 0o755)
    os.chmod(data / "pdfs" / "fictional.txt", 0o644)
    destination = tmp_path / "backup.aqb"
    script = Path(__file__).resolve().parents[1] / "scripts" / "pilot_operator.py"
    passphrase = "synthetic-only backup passphrase 2026"
    created = subprocess.run(
        [sys.executable, str(script), "--data-dir", str(data), "--db-path", str(database), "backup", "--destination", str(destination)],
        input=f"{passphrase}\n{passphrase}\n",
        text=True,
        capture_output=True,
    )
    assert created.returncode == 0, created.stderr
    assert "Encrypted backup created with hashes" in created.stdout
    encrypted = destination.read_bytes()
    assert encrypted.startswith(b"AIQBK\x01")
    assert b"fictional backup evidence" not in encrypted
    assert b"Fictional source file" not in encrypted
    assert os.stat(destination).st_mode & 0o777 == 0o600

    # Preserve the old copy for recovery review, then restore into a different
    # machine path while retaining the nested database location.
    data.rename(tmp_path / "preserved-source")
    scratch = tmp_path / "private-verification"
    scratch.mkdir(mode=0o700)
    verify_command = [
        sys.executable, str(script), "--data-dir", str(data), "verify-backup",
        "--source", str(destination), "--scratch-dir", str(scratch),
    ]
    verified = subprocess.run(verify_command, input=f"{passphrase}\n", text=True, capture_output=True)
    assert verified.returncode == 0, verified.stderr
    assert "2 files checked. No store was installed" in verified.stdout
    assert not list(scratch.iterdir())
    assert not data.exists()
    wrong = subprocess.run(verify_command, input="wrong passphrase\n", text=True, capture_output=True)
    assert wrong.returncode != 0
    assert "Backup authentication failed" in wrong.stderr
    assert not list(scratch.iterdir())
    scratch.chmod(0o755)
    insecure = subprocess.run(verify_command, input=f"{passphrase}\n", text=True, capture_output=True)
    assert insecure.returncode != 0
    assert "no group or other access" in insecure.stderr
    assert not list(scratch.iterdir())
    scratch.chmod(0o700)
    restore_data = tmp_path / "replacement-machine" / "pilot"
    restored_database = restore_data / "nested-db" / "accountiq.db"
    wrong_database_path = subprocess.run(
        [sys.executable, str(script), "--data-dir", str(restore_data), "restore", "--source", str(destination), "--confirm-data-dir", str(restore_data)],
        input=f"{passphrase}\n",
        text=True,
        capture_output=True,
    )
    assert wrong_database_path.returncode != 0
    assert "Configured pilot database path does not match" in wrong_database_path.stderr
    assert not restore_data.exists()

    restored_run = subprocess.run(
        [sys.executable, str(script), "--data-dir", str(restore_data), "--db-path", str(restored_database), "restore", "--source", str(destination), "--confirm-data-dir", str(restore_data)],
        input=f"{passphrase}\n",
        text=True,
        capture_output=True,
    )
    assert restored_run.returncode == 0, restored_run.stderr
    assert "Backup authenticated, verified and restored" in restored_run.stdout
    assert "document paths were rebased" in restored_run.stdout
    with closing(sqlite3.connect(restored_database)) as restored:
        assert restored.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert restored.execute("SELECT value FROM sample").fetchone()[0] == "fictional backup evidence"
        assert restored.execute("SELECT filepath FROM documents").fetchone()[0] == str(
            restore_data / "pdfs" / "fictional.txt"
        )
    assert (restore_data / "pdfs" / "fictional.txt").read_text() == "Fictional source file"
    assert not (restore_data / "manifest.json").exists()
    assert os.stat(restore_data).st_mode & 0o777 == 0o700
    assert os.stat(restore_data / "pdfs").st_mode & 0o777 == 0o700
    assert os.stat(restore_data / "pdfs" / "fictional.txt").st_mode & 0o777 == 0o600
    assert os.stat(restored_database.parent).st_mode & 0o777 == 0o700
    assert os.stat(restored_database).st_mode & 0o777 == 0o600


def test_restored_pilot_preserves_review_binding_and_source_paths(tmp_path, monkeypatch):
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    from pilot_backup import create_encrypted_backup, restore_backup, verify_encrypted_backup
    from pilot import _snapshot, delivery_snapshot
    from pilot_client_summary import ClientSummary, summary_fingerprint

    data = tmp_path / "original"
    database = _init_pilot_database(data)
    with closing(sqlite3.connect(database)) as db:
        db.execute("INSERT INTO users (id, email, hashed_pw, is_admin) VALUES (1, 'operator@example.invalid', 'hash', 1)")
        db.commit()
    document_id, report_id, _ = _seed_company(
        database, company_id=10, user_id=1, name="Fictional Recovery Ltd",
        pdf_root=data / "pdfs", with_report=True,
    )
    with closing(sqlite3.connect(database)) as db:
        db.execute("UPDATE reports SET status='done', generation_mode='evidence', demo_mode=0 WHERE id=?", (report_id,))
        db.commit()

    async def snapshot(path):
        async with aiosqlite.connect(path) as db:
            db.row_factory = aiosqlite.Row
            return await _snapshot(db, report_id)

    fingerprint = asyncio.run(snapshot(database))["fingerprint"]
    summary = ClientSummary.model_validate({
        "purpose": "Indicative valuation for a fictional recovery rehearsal.",
        "reviewer": "Fictional reviewer, adviser",
        "evidence": "The synthetic statements support a limited indicative range.",
        "issues": ["Customer concentration remains unverified.", "Forecast margins require confirmation.", "Debt maturity needs lender evidence."],
        "actions": [{"action": "Obtain customer contracts", "reason": "Confirm recurring revenue", "owner_timing": "Owner before review"}] * 3,
        "conversation": "Arrange a review after the evidence is confirmed.",
    }).model_dump()
    digest = summary_fingerprint(summary, fingerprint)
    with closing(sqlite3.connect(database)) as db:
        db.execute("""UPDATE pilot_reviews SET state='released', payment_status='waived',
                      approved_fingerprint=?, reviewed_by=1, client_summary=?,
                      summary_report_fingerprint=?, approved_summary_fingerprint=? WHERE report_id=?""",
                   (fingerprint, json.dumps(summary), fingerprint, digest, report_id))
        db.commit()

    phrase = "synthetic recovery rehearsal passphrase 2026"
    archive = tmp_path / "readback.aqb"
    create_encrypted_backup(data, archive, phrase)
    scratch = tmp_path / "scratch"
    scratch.mkdir(mode=0o700)
    assert verify_encrypted_backup(archive, scratch, phrase)["file_count"] == 2
    assert not list(scratch.iterdir())
    restored = tmp_path / "recovered"
    restore_backup(archive, restored, phrase)

    async def check_restored():
        async with aiosqlite.connect(restored / "accountiq.db") as db:
            db.row_factory = aiosqlite.Row
            released = await delivery_snapshot(db, report_id, owner_id=1)
            assert released["fingerprint"] == fingerprint
            assert released["pilot_release_checked"] is True
            async with db.execute("SELECT filepath FROM documents WHERE id=?", (document_id,)) as cursor:
                source = Path((await cursor.fetchone())["filepath"])
            assert source == restored / "pdfs" / "10" / "statements-10.pdf"
            assert source.read_bytes() == b"fictional source file"
            await db.execute("UPDATE reports SET content=? WHERE id=?", ('{"changed":true}', report_id))
            await db.commit()
            with pytest.raises(HTTPException) as error:
                await delivery_snapshot(db, report_id, owner_id=1)
            assert error.value.status_code == 403

    asyncio.run(check_restored())


def test_encrypted_backup_rejects_wrong_passphrase_and_tampering_without_partial_restore(tmp_path):
    data = tmp_path / "source"
    data.mkdir()
    with closing(sqlite3.connect(data / "accountiq.db")) as db:
        db.execute("CREATE TABLE sample (value TEXT)")
        db.execute("INSERT INTO sample VALUES ('fictional backup evidence')")
        db.commit()
    script = Path(__file__).resolve().parents[1] / "scripts" / "pilot_operator.py"
    passphrase = "synthetic-only backup passphrase 2026"
    backup = tmp_path / "backup.aqb"
    created = subprocess.run(
        [sys.executable, str(script), "--data-dir", str(data), "backup", "--destination", str(backup)],
        input=f"{passphrase}\n{passphrase}\n",
        text=True,
        capture_output=True,
    )
    assert created.returncode == 0, created.stderr
    data.rename(tmp_path / "preserved-source")

    wrong_passphrase = subprocess.run(
        [sys.executable, str(script), "--data-dir", str(data), "restore", "--source", str(backup), "--confirm-data-dir", str(data)],
        input="incorrect synthetic backup passphrase\n",
        text=True,
        capture_output=True,
    )
    assert wrong_passphrase.returncode != 0
    assert "Backup authentication failed" in wrong_passphrase.stderr
    assert not data.exists()

    tampered = tmp_path / "tampered.aqb"
    tampered_bytes = bytearray(backup.read_bytes())
    tampered_bytes[-20] ^= 0x01
    tampered.write_bytes(tampered_bytes)
    changed = subprocess.run(
        [sys.executable, str(script), "--data-dir", str(data), "restore", "--source", str(tampered), "--confirm-data-dir", str(data)],
        input=f"{passphrase}\n",
        text=True,
        capture_output=True,
    )
    assert changed.returncode != 0
    assert "Backup authentication failed" in changed.stderr
    assert not data.exists()


def test_backup_refuses_document_paths_outside_the_archived_pdf_store(tmp_path):
    data = tmp_path / "pilot"
    data.mkdir()
    external_document = tmp_path / "external.pdf"
    external_document.write_bytes(b"fictional source outside the pilot data directory")
    with closing(sqlite3.connect(data / "accountiq.db")) as db:
        db.execute("CREATE TABLE documents (id INTEGER PRIMARY KEY, filepath TEXT NOT NULL)")
        db.execute("INSERT INTO documents (filepath) VALUES (?)", (str(external_document),))
        db.commit()
    backup = tmp_path / "backup.aqb"
    script = Path(__file__).resolve().parents[1] / "scripts" / "pilot_operator.py"
    passphrase = "synthetic-only backup passphrase 2026"
    result = subprocess.run(
        [sys.executable, str(script), "--data-dir", str(data), "backup", "--destination", str(backup)],
        input=f"{passphrase}\n{passphrase}\n",
        text=True,
        capture_output=True,
    )
    assert result.returncode != 0
    assert "outside the data directory" in result.stderr
    assert not backup.exists()


def test_legacy_plaintext_backup_directory_remains_restorable(tmp_path):
    data = tmp_path / "source"
    data.mkdir()
    (data / "pdfs").mkdir()
    (data / "pdfs" / "legacy.pdf").write_bytes(b"fictional legacy source document")
    db_path = data / "accountiq.db"
    with closing(sqlite3.connect(db_path)) as db:
        db.execute("CREATE TABLE sample (value TEXT)")
        db.execute("INSERT INTO sample VALUES ('legacy fictional evidence')")
        db.execute("CREATE TABLE documents (id INTEGER PRIMARY KEY, filepath TEXT NOT NULL)")
        db.execute(
            "INSERT INTO documents (filepath) VALUES (?)",
            (str(data / "pdfs" / "legacy.pdf"),),
        )
        db.commit()
    (data / "exports").mkdir()
    (data / "exports" / "report.pdf").write_bytes(b"fictional legacy report")
    legacy = tmp_path / "legacy-backup"
    legacy.mkdir()
    shutil.copyfile(db_path, legacy / "accountiq.db")
    (legacy / "pdfs").mkdir()
    shutil.copyfile(data / "pdfs" / "legacy.pdf", legacy / "pdfs" / "legacy.pdf")
    (legacy / "exports").mkdir()
    shutil.copyfile(data / "exports" / "report.pdf", legacy / "exports" / "report.pdf")
    files = [
        legacy / "accountiq.db",
        legacy / "pdfs" / "legacy.pdf",
        legacy / "exports" / "report.pdf",
    ]
    manifest = {
        # Earlier plaintext backups may not have recorded their source path.
        "files": {
            path.relative_to(legacy).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in files
        },
    }
    (legacy / "manifest.json").write_text(json.dumps(manifest))
    data.rename(tmp_path / "preserved-source")

    script = Path(__file__).resolve().parents[1] / "scripts" / "pilot_operator.py"
    restored_run = subprocess.run(
        [sys.executable, str(script), "--data-dir", str(data), "restore", "--source", str(legacy), "--confirm-data-dir", str(data)],
        text=True,
        capture_output=True,
    )
    assert restored_run.returncode == 0, restored_run.stderr
    assert "Legacy plaintext backup hash-checked" in restored_run.stdout
    with closing(sqlite3.connect(data / "accountiq.db")) as restored:
        assert restored.execute("SELECT value FROM sample").fetchone()[0] == "legacy fictional evidence"
        assert restored.execute("SELECT filepath FROM documents").fetchone()[0] == str(
            data / "pdfs" / "legacy.pdf"
        )
    assert (data / "pdfs" / "legacy.pdf").read_bytes() == b"fictional legacy source document"
    assert (data / "exports" / "report.pdf").read_bytes() == b"fictional legacy report"


def test_private_pilot_launcher_restricts_store_and_keeps_database_inside_it(tmp_path):
    script = Path(__file__).resolve().parents[1] / "scripts" / "start-pilot-backend.sh"
    data = tmp_path / "pilot"
    data.mkdir(mode=0o755)
    database_dir = data / "nested-db"
    database_dir.mkdir(mode=0o755)
    env = os.environ.copy()
    env.update({
        "ACCOUNTIQ_PILOT_DATA_DIR": str(data),
        "ACCOUNTIQ_PILOT_DB_PATH": str(database_dir / "accountiq.db"),
        "ACCOUNTIQ_PYTHON": shutil.which("true") or "/usr/bin/true",
        "ACCOUNTIQ_PILOT_OPENAI_EXTRACTION_ENABLED": "false",
    })
    previous_umask = os.umask(0o022)
    try:
        launched = subprocess.run(["bash", str(script)], env=env, text=True, capture_output=True)
    finally:
        os.umask(previous_umask)
    assert launched.returncode == 0, launched.stderr
    assert os.stat(data).st_mode & 0o777 == 0o700
    assert os.stat(database_dir).st_mode & 0o777 == 0o700

    env["ACCOUNTIQ_PILOT_DB_PATH"] = str(data / "accountiq.db")
    default_database = subprocess.run(["bash", str(script)], env=env, text=True, capture_output=True)
    assert default_database.returncode == 0, default_database.stderr

    env["ACCOUNTIQ_PILOT_DB_PATH"] = str(tmp_path / "outside" / "accountiq.db")
    rejected = subprocess.run(["bash", str(script)], env=env, text=True, capture_output=True)
    assert rejected.returncode != 0
    assert "must be inside the private pilot data store" in rejected.stderr

    env["ACCOUNTIQ_PILOT_DB_PATH"] = str(data / "PDFS" / "accountiq.db")
    rejected_reserved = subprocess.run(["bash", str(script)], env=env, text=True, capture_output=True)
    assert rejected_reserved.returncode != 0
    assert "must not overlap a reserved store path" in rejected_reserved.stderr

    env["ACCOUNTIQ_PILOT_DB_PATH"] = str(database_dir / "linked.db")
    # Nonstandard filenames are rejected before filesystem/database setup.
    rejected_filename = subprocess.run(["bash", str(script)], env=env, text=True, capture_output=True)
    assert rejected_filename.returncode != 0
    assert "filename must be accountiq.db" in rejected_filename.stderr

    (database_dir / "accountiq.db").symlink_to(tmp_path / "outside.db")
    env["ACCOUNTIQ_PILOT_DB_PATH"] = str(database_dir / "accountiq.db")
    rejected_symlink = subprocess.run(["bash", str(script)], env=env, text=True, capture_output=True)
    assert rejected_symlink.returncode != 0
    assert "must not be a symlink" in rejected_symlink.stderr


def test_company_erasure_previews_requires_exact_confirmation_and_preserves_other_company(tmp_path):
    data = tmp_path / 'pilot'
    db_path = _init_pilot_database(data)
    pdf_root = data / 'pdfs'
    exports = data / 'exports'
    exports.mkdir()
    with closing(sqlite3.connect(db_path)) as db:
        db.execute("INSERT INTO users (id, email, hashed_pw, is_admin) VALUES (1, 'client@example.invalid', 'hash', 0)")
        db.execute("INSERT INTO users (id, email, hashed_pw, is_admin) VALUES (2, 'operator@example.invalid', 'hash', 1)")
        db.commit()
    target_doc, target_report, source_path = _seed_company(
        db_path, company_id=10, user_id=1, name='Fictional Target Limited', pdf_root=pdf_root, with_report=True
    )
    other_doc, other_report, other_source = _seed_company(
        db_path, company_id=20, user_id=2, name='Fictional Other Limited', pdf_root=pdf_root, with_report=True
    )
    with closing(sqlite3.connect(db_path)) as db:
        db.execute(
            "INSERT INTO wizard_draft_items (user_id, draft_key, content) VALUES (1, 'company:10', ?)",
            (json.dumps({'company_id': 10, 'business_name': 'Fictional Target Limited'}),),
        )
        db.execute(
            "INSERT INTO wizard_draft_items (user_id, draft_key, content) VALUES (2, 'company:20', ?)",
            (json.dumps({'company_id': 20, 'business_name': 'Fictional Other Limited'}),),
        )
        target_shared = db.execute(
            "INSERT INTO label_patterns (canonical_key, statement, raw_label, match_count) VALUES ('revenue', 'pnl', 'revenue', 2)"
        ).lastrowid
        target_private = db.execute(
            "INSERT INTO label_patterns (canonical_key, statement, raw_label) VALUES ('debt', 'bs', 'director loan')"
        ).lastrowid
        db.execute(
            'INSERT INTO label_pattern_sources (label_pattern_id, source_document_id, user_id) VALUES (?, ?, 1)',
            (target_shared, target_doc),
        )
        db.execute(
            'INSERT INTO label_pattern_sources (label_pattern_id, source_document_id, user_id) VALUES (?, ?, 2)',
            (target_shared, other_doc),
        )
        db.execute(
            'INSERT INTO label_pattern_sources (label_pattern_id, source_document_id, user_id) VALUES (?, ?, 1)',
            (target_private, target_doc),
        )
        db.execute(
            '''INSERT INTO financial_rows
               (document_id, company_id, statement, row_key, row_label, period, value, source_text)
               VALUES (?, ?, 'bs', 'debt', 'Director loan', '2025', 10, 'Director loan')''',
            (target_doc, 10),
        )
        db.commit()
    for filename in (
        f'report-{target_report}.pdf',
        f'report-{target_report}-operator-preview.pdf',
        f'approved-report-{target_report}-fixture.pdf',
        f'report-{other_report}.pdf',
    ):
        (exports / filename).write_bytes(b'fictional report')

    script = Path(__file__).resolve().parents[1] / 'scripts' / 'pilot_operator.py'
    preview = subprocess.run(
        [sys.executable, str(script), '--data-dir', str(data), 'erase-company', '--company-id', '10'],
        text=True,
        capture_output=True,
    )
    assert preview.returncode == 0, preview.stderr
    assert 'Preview only' in preview.stdout
    assert source_path.exists()

    unconfirmed = subprocess.run(
        [sys.executable, str(script), '--data-dir', str(data), 'erase-company', '--company-id', '10', '--apply', '--confirm-company-id', '11', '--reason', 'client_request'],
        text=True,
        capture_output=True,
    )
    assert unconfirmed.returncode != 0
    assert 'exactly match' in unconfirmed.stderr
    assert source_path.exists()

    erased = subprocess.run(
        [sys.executable, str(script), '--data-dir', str(data), 'erase-company', '--company-id', '10', '--apply', '--confirm-company-id', '10', '--reason', 'client_request'],
        text=True,
        capture_output=True,
    )
    assert erased.returncode == 0, erased.stderr
    assert not source_path.exists()
    assert not (exports / f'report-{target_report}.pdf').exists()
    assert not (exports / f'report-{target_report}-operator-preview.pdf').exists()
    assert not (exports / f'approved-report-{target_report}-fixture.pdf').exists()
    assert (exports / f'report-{other_report}.pdf').exists()
    assert other_source.exists()

    with closing(sqlite3.connect(db_path)) as db:
        assert db.execute('SELECT 1 FROM companies WHERE id=10').fetchone() is None
        assert db.execute('SELECT 1 FROM companies WHERE id=20').fetchone() is not None
        assert db.execute('SELECT 1 FROM documents WHERE id=?', (target_doc,)).fetchone() is None
        assert db.execute('SELECT 1 FROM financial_rows WHERE document_id=?', (target_doc,)).fetchone() is None
        for table in ('report_intake', 'pilot_reviews', 'pilot_events', 'purchases'):
            assert db.execute(f'SELECT 1 FROM {table} WHERE report_id=?', (target_report,)).fetchone() is None
        assert db.execute('SELECT 1 FROM reports WHERE id=?', (target_report,)).fetchone() is None
        assert db.execute('SELECT 1 FROM label_pattern_sources WHERE source_document_id=?', (target_doc,)).fetchone() is None
        assert db.execute('SELECT 1 FROM label_pattern_sources WHERE source_document_id=?', (other_doc,)).fetchone() is not None
        assert db.execute('SELECT 1 FROM label_patterns WHERE id=?', (target_shared,)).fetchone() is not None
        assert db.execute('SELECT match_count FROM label_patterns WHERE id=?', (target_shared,)).fetchone()[0] == 1
        assert db.execute('SELECT 1 FROM label_patterns WHERE id=?', (target_private,)).fetchone() is None
        assert db.execute('SELECT 1 FROM confirmed_label_mappings WHERE source_document_id=?', (other_doc,)).fetchone() is not None
        assert db.execute('SELECT 1 FROM wizard_draft_items WHERE user_id=1').fetchone() is None
        assert db.execute('SELECT 1 FROM wizard_draft_items WHERE user_id=2').fetchone() is not None
        assert db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    audit = json.loads((data / 'erasure-log.jsonl').read_text().splitlines()[0])
    assert audit['company_id'] == 10
    assert audit['reason'] == 'client_request'


def test_company_erasure_refuses_source_paths_outside_company_directory(tmp_path):
    data = tmp_path / 'pilot'
    db_path = _init_pilot_database(data)
    external = tmp_path / 'external.pdf'
    external.write_bytes(b'fictional external file')
    with closing(sqlite3.connect(db_path)) as db:
        db.execute("INSERT INTO users (id, email, hashed_pw, is_admin) VALUES (1, 'client@example.invalid', 'hash', 0)")
        db.execute("INSERT INTO companies (id, name, exchange, user_id) VALUES (10, 'Fictional Target Limited', 'Private', 1)")
        db.execute(
            "INSERT INTO documents (company_id, filename, filepath, user_id) VALUES (10, 'external.pdf', ?, 1)",
            (str(external),),
        )
        db.commit()
    script = Path(__file__).resolve().parents[1] / 'scripts' / 'pilot_operator.py'
    result = subprocess.run(
        [sys.executable, str(script), '--data-dir', str(data), 'erase-company', '--company-id', '10', '--apply', '--confirm-company-id', '10', '--reason', 'client_request'],
        text=True,
        capture_output=True,
    )
    assert result.returncode != 0
    assert 'outside pdfs/10' in result.stderr
    assert external.exists()
    with closing(sqlite3.connect(db_path)) as db:
        assert db.execute('SELECT 1 FROM companies WHERE id=10').fetchone() is not None


def test_company_erasure_rechecks_expected_owner_before_moving_files(tmp_path):
    data = tmp_path / 'pilot'
    db_path = _init_pilot_database(data)
    source = _seed_company(
        db_path, company_id=10, user_id=1, name='Fictional Target Limited', pdf_root=data / 'pdfs'
    )[2]
    script = Path(__file__).resolve().parents[1] / 'scripts' / 'pilot_operator.py'

    result = subprocess.run(
        [sys.executable, str(script), '--data-dir', str(data), 'erase-company', '--company-id', '10',
         '--apply', '--confirm-company-id', '10', '--expected-user-id', '2',
         '--reason', 'client_request', '--require-quiescent'],
        text=True,
        capture_output=True,
    )

    assert result.returncode != 0
    assert 'not owned by the signed-in account' in result.stderr
    assert source.exists()
    with closing(sqlite3.connect(db_path)) as db:
        assert db.execute('SELECT 1 FROM companies WHERE id=10').fetchone() is not None


def test_company_erasure_preserves_same_user_mapping_sourced_from_another_company(tmp_path):
    data = tmp_path / 'pilot'
    db_path = _init_pilot_database(data)
    with closing(sqlite3.connect(db_path)) as db:
        db.execute("INSERT INTO users (id, email, hashed_pw) VALUES (1, 'client@example.invalid', 'hash')")
        db.execute("INSERT INTO users (id, email, hashed_pw) VALUES (2, 'other@example.invalid', 'hash')")
        db.commit()
    target_doc, _, _ = _seed_company(
        db_path, company_id=10, user_id=1, name='Fictional Target Limited', pdf_root=data / 'pdfs'
    )
    other_doc, _, _ = _seed_company(
        db_path, company_id=20, user_id=2, name='Fictional Other Limited', pdf_root=data / 'pdfs'
    )
    with closing(sqlite3.connect(db_path)) as db:
        # This user's source-specific Revenue rule belongs to company 20. Company
        # 10 also has a Revenue line, so matching only user and label would
        # wrongly erase the still-valid mapping during company 10's erasure.
        db.execute('DELETE FROM confirmed_label_mappings WHERE source_document_id=?', (target_doc,))
        db.execute('UPDATE companies SET user_id=1 WHERE id=20')
        db.execute('UPDATE confirmed_label_mappings SET user_id=1 WHERE source_document_id=?', (other_doc,))
        db.commit()

    script = Path(__file__).resolve().parents[1] / 'scripts' / 'pilot_operator.py'
    erased = subprocess.run(
        [sys.executable, str(script), '--data-dir', str(data), 'erase-company', '--company-id', '10',
         '--apply', '--confirm-company-id', '10', '--reason', 'test_cleanup'],
        text=True,
        capture_output=True,
    )
    assert erased.returncode == 0, erased.stderr
    with closing(sqlite3.connect(db_path)) as db:
        mapping = db.execute(
            'SELECT user_id, source_document_id FROM confirmed_label_mappings WHERE normalised_label=?',
            ('revenue',),
        ).fetchone()
        assert mapping == (1, other_doc)
        assert db.execute('SELECT 1 FROM companies WHERE id=20').fetchone() is not None
        assert db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'


def test_company_erasure_stops_on_unlinked_mapping_until_operator_explicitly_resolves_it(tmp_path):
    data = tmp_path / 'pilot'
    db_path = _init_pilot_database(data)
    with closing(sqlite3.connect(db_path)) as db:
        db.execute("INSERT INTO users (id, email, hashed_pw) VALUES (1, 'client@example.invalid', 'hash')")
        db.execute("INSERT INTO users (id, email, hashed_pw) VALUES (2, 'other@example.invalid', 'hash')")
        db.commit()
    target_doc, _, target_source = _seed_company(
        db_path, company_id=10, user_id=1, name='Fictional Target Limited', pdf_root=data / 'pdfs'
    )
    other_doc, _, other_source = _seed_company(
        db_path, company_id=20, user_id=2, name='Fictional Other Limited', pdf_root=data / 'pdfs'
    )
    with closing(sqlite3.connect(db_path)) as db:
        db.execute('DELETE FROM confirmed_label_mappings WHERE source_document_id=?', (target_doc,))
        db.execute('UPDATE companies SET user_id=1 WHERE id=20')
        db.execute(
            'UPDATE confirmed_label_mappings SET user_id=1, source_document_id=NULL WHERE source_document_id=?',
            (other_doc,),
        )
        db.execute(
            '''INSERT INTO confirmed_label_mappings
               (user_id, statement, section, normalised_label, raw_label, canonical_key, source_document_id)
               VALUES (1, 'cf', '', 'revenue', 'Revenue', 'cash_receipts', NULL)'''
        )
        db.commit()

    script = Path(__file__).resolve().parents[1] / 'scripts' / 'pilot_operator.py'
    preview = subprocess.run(
        [sys.executable, str(script), '--data-dir', str(data), 'erase-company', '--company-id', '10'],
        text=True,
        capture_output=True,
    )
    assert preview.returncode == 0, preview.stderr
    assert '1 same-user confirmed mappings with no source document' in preview.stdout
    assert 'apply stops until you explicitly choose their disposition' in preview.stdout

    refused = subprocess.run(
        [sys.executable, str(script), '--data-dir', str(data), 'erase-company', '--company-id', '10',
         '--apply', '--confirm-company-id', '10', '--reason', 'client_request'],
        text=True,
        capture_output=True,
    )
    assert refused.returncode != 0
    assert 'no source-document provenance' in refused.stderr
    assert target_source.exists() and other_source.exists()
    with closing(sqlite3.connect(db_path)) as db:
        assert db.execute('SELECT 1 FROM companies WHERE id=10').fetchone() is not None
        assert db.execute('SELECT 1 FROM confirmed_label_mappings WHERE source_document_id IS NULL').fetchone() is not None

    applied = subprocess.run(
        [sys.executable, str(script), '--data-dir', str(data), 'erase-company', '--company-id', '10',
         '--apply', '--confirm-company-id', '10', '--reason', 'client_request', '--delete-unlinked-mappings'],
        text=True,
        capture_output=True,
    )
    assert applied.returncode == 0, applied.stderr
    assert not target_source.exists() and other_source.exists()
    with closing(sqlite3.connect(db_path)) as db:
        assert db.execute('SELECT 1 FROM companies WHERE id=10').fetchone() is None
        assert db.execute('SELECT 1 FROM companies WHERE id=20').fetchone() is not None
        assert db.execute('SELECT 1 FROM documents WHERE id=?', (other_doc,)).fetchone() is not None
        assert db.execute(
            'SELECT 1 FROM confirmed_label_mappings WHERE statement=? AND normalised_label=?',
            ('cf', 'revenue'),
        ).fetchone() is not None
        assert db.execute(
            'SELECT 1 FROM confirmed_label_mappings WHERE statement=? AND normalised_label=?',
            ('pnl', 'revenue'),
        ).fetchone() is None
        assert db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    audit = json.loads((data / 'erasure-log.jsonl').read_text().splitlines()[0])
    assert audit['unlinked_mappings_removed'] == 1


def test_learned_label_patterns_record_source_document_provenance(tmp_path):
    data = tmp_path / 'pilot'
    db_path = _init_pilot_database(data)
    with closing(sqlite3.connect(db_path)) as db:
        db.execute("INSERT INTO users (id, email, hashed_pw) VALUES (1, 'client@example.invalid', 'hash')")
        db.execute("INSERT INTO companies (id, name, exchange, user_id) VALUES (10, 'Fictional Target Limited', 'Private', 1)")
        doc_id = db.execute(
            "INSERT INTO documents (company_id, filename, filepath, user_id) VALUES (10, 'annual.pdf', ?, 1)",
            (str(data / 'pdfs' / '10' / 'annual.pdf'),),
        ).lastrowid
        db.commit()

    async def record_one_pattern():
        async with aiosqlite.connect(db_path) as db:
            db.row_factory = aiosqlite.Row
            await record_patterns(db, [{
                'canonical_key': 'revenue',
                'statement': 'pnl',
                'raw_label': 'Revenue / Sales',
                'entity_type': 'sme',
                'exchange': 'Private',
                'source_document_id': doc_id,
            }])
            await record_patterns(db, [{
                'canonical_key': 'revenue',
                'statement': 'pnl',
                'raw_label': 'Revenue / Sales',
                'entity_type': 'sme',
                'exchange': 'Private',
                'source_document_id': doc_id,
            }])
            async with db.execute(
                '''SELECT p.raw_label, p.match_count, s.source_document_id, s.user_id
                   FROM label_patterns p JOIN label_pattern_sources s ON s.label_pattern_id=p.id'''
            ) as cur:
                return await cur.fetchone()

    pattern = asyncio.run(record_one_pattern())
    assert tuple(pattern) == ('revenue sales', 1, doc_id, 1)


def test_company_erasure_refuses_reports_that_reference_another_companies_documents(tmp_path):
    data = tmp_path / 'pilot'
    db_path = _init_pilot_database(data)
    with closing(sqlite3.connect(db_path)) as db:
        db.execute("INSERT INTO users (id, email, hashed_pw) VALUES (1, 'client@example.invalid', 'hash')")
        db.execute("INSERT INTO users (id, email, hashed_pw) VALUES (2, 'other@example.invalid', 'hash')")
        db.commit()
    target_doc, _, source_path = _seed_company(
        db_path, company_id=10, user_id=1, name='Fictional Target Limited', pdf_root=data / 'pdfs'
    )
    _seed_company(
        db_path, company_id=20, user_id=2, name='Fictional Other Limited', pdf_root=data / 'pdfs', with_report=True
    )
    with closing(sqlite3.connect(db_path)) as db:
        report_id = db.execute(
            "INSERT INTO reports (company_id, user_id, report_type, status) VALUES (20, 2, 'valuation_advisory', 'awaiting_review')"
        ).lastrowid
        db.execute(
            "INSERT INTO report_intake (report_id, source_document_id, source_document_ids, answers) VALUES (?, ?, ?, '{}')",
            (report_id, target_doc, json.dumps([target_doc])),
        )
        db.commit()
    script = Path(__file__).resolve().parents[1] / 'scripts' / 'pilot_operator.py'
    result = subprocess.run(
        [sys.executable, str(script), '--data-dir', str(data), 'erase-company', '--company-id', '10', '--apply', '--confirm-company-id', '10', '--reason', 'client_request'],
        text=True,
        capture_output=True,
    )
    assert result.returncode != 0
    assert f'report {report_id} outside this company references its documents' in result.stderr
    assert source_path.exists()
    with closing(sqlite3.connect(db_path)) as db:
        assert db.execute('SELECT 1 FROM companies WHERE id=10').fetchone() is not None
