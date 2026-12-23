"""Recovery must preserve the original uploaded document bytes."""
import hashlib
import sqlite3
from contextlib import closing

import pytest

from scripts import pilot_backup as backup


PHRASE = "fictional recovery test passphrase 2026"


def make_store(root):
    (root / "pdfs").mkdir(parents=True)
    source = root / "pdfs" / "accounts.pdf"
    source.write_bytes(b"fictional original statement")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    with closing(sqlite3.connect(root / "accountiq.db")) as db:
        db.execute("CREATE TABLE documents (filepath TEXT, content_sha256 TEXT)")
        db.execute("INSERT INTO documents VALUES (?, ?)", (str(source), digest))
        db.commit()
    return source


def test_backup_rejects_changed_uploaded_statement(tmp_path):
    root = tmp_path / "store"
    source = make_store(root)
    source.write_bytes(b"changed statement")
    archive = tmp_path / "backup.aqb"
    with pytest.raises(backup.BackupError, match="upload SHA-256"):
        backup.create_encrypted_backup(root, archive, PHRASE)
    assert not archive.exists()
    assert not list(tmp_path.glob("*.partial"))


def test_restore_rejects_older_archive_with_mismatched_upload_hash(tmp_path, monkeypatch):
    root = tmp_path / "store"
    source = make_store(root)
    source.write_bytes(b"changed statement")
    archive = tmp_path / "older-backup.aqb"
    # Simulate a backup created before upload hashes were checked.
    with monkeypatch.context() as legacy:
        legacy.setattr(backup, "_validate_document_hashes", lambda *args: None)
        backup.create_encrypted_backup(root, archive, PHRASE)
    scratch = tmp_path / "scratch"
    scratch.mkdir(mode=0o700)
    with pytest.raises(backup.BackupError, match="upload SHA-256"):
        backup.verify_encrypted_backup(archive, scratch, PHRASE)
    with pytest.raises(backup.BackupError, match="upload SHA-256"):
        backup.restore_backup(archive, tmp_path / "recovered", PHRASE)
    assert not (tmp_path / "recovered").exists()
    assert not list(scratch.iterdir())


def test_valid_upload_hash_survives_relocation(tmp_path):
    root = tmp_path / "store"
    source = make_store(root)
    archive = tmp_path / "backup.aqb"
    backup.create_encrypted_backup(root, archive, PHRASE)
    recovered = tmp_path / "recovered"
    backup.restore_backup(archive, recovered, PHRASE)
    with closing(sqlite3.connect(recovered / "accountiq.db")) as db:
        path, digest = db.execute("SELECT filepath, content_sha256 FROM documents").fetchone()
    assert path == str(recovered / "pdfs" / "accounts.pdf")
    assert hashlib.sha256((recovered / "pdfs" / "accounts.pdf").read_bytes()).hexdigest() == digest
    assert source.read_bytes() == (recovered / "pdfs" / "accounts.pdf").read_bytes()
