import sqlite3
from contextlib import closing

import pytest

from scripts.recover_interrupted_reports import recover_reports


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "accountiq.db"
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE reports (id INTEGER PRIMARY KEY, status TEXT, completed_at TEXT, error_message TEXT);
            CREATE TABLE pilot_reviews (report_id INTEGER PRIMARY KEY, state TEXT, payment_status TEXT,
                approved_fingerprint TEXT, approved_summary_fingerprint TEXT, delivered_at TEXT);
            CREATE TABLE purchases (report_id INTEGER, status TEXT);
            INSERT INTO reports VALUES (1, 'queued', NULL, NULL), (2, 'generating', NULL, NULL),
                (3, 'done', 'yesterday', NULL);
            INSERT INTO pilot_reviews VALUES (2, 'released', 'confirmed', 'old', 'summary', 'yesterday');
            INSERT INTO purchases VALUES (2, 'paid');
        """)
    return path


def test_inspection_and_confirmation_do_not_modify_records(database):
    result = recover_reports(database, [])
    assert result == {"applied": False, "reports": [{"id": 1, "status": "queued"}, {"id": 2, "status": "generating"}]}
    with pytest.raises(ValueError, match="confirmation"):
        recover_reports(database, [2], apply=True)
    assert recover_reports(database, [2])["reports"][0]["status"] == "generating"


def test_recovery_is_scoped_and_preserves_payment(database):
    result = recover_reports(database, [2], apply=True, workers_stopped=True)
    assert result["applied"] is True
    with closing(sqlite3.connect(database)) as db:
        assert db.execute("SELECT status FROM reports ORDER BY id").fetchall() == [
            ("queued",), ("failed",), ("done",)]
        assert db.execute("SELECT state, payment_status, approved_fingerprint, approved_summary_fingerprint, delivered_at FROM pilot_reviews").fetchone() == (
            "awaiting_review", "confirmed", None, None, None)
        assert db.execute("SELECT status FROM purchases").fetchone() == ("paid",)


def test_mixed_invalid_selection_rolls_back(database):
    with pytest.raises(ValueError, match="Every selected report"):
        recover_reports(database, [1, 3], apply=True, workers_stopped=True)
    assert recover_reports(database, [1])["reports"][0]["status"] == "queued"


def test_recovery_requires_existing_absolute_path(tmp_path):
    with pytest.raises(ValueError, match="absolute database path"):
        recover_reports(tmp_path / "missing.db", [])
    assert not (tmp_path / "missing.db").exists()
