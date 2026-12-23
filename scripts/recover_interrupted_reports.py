"""Inspect or mark interrupted report jobs failed after all workers stop.

Run against a local database only. The ordinary report retry workflow performs
the current source and payment checks before it queues a new attempt.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path


def recover_reports(database: Path, report_ids: list[int], *, apply: bool = False,
                    workers_stopped: bool = False) -> dict:
    if not database.is_absolute() or not database.is_file():
        raise ValueError("Provide an existing absolute database path.")
    if any(report_id <= 0 for report_id in report_ids):
        raise ValueError("Report IDs must be positive.")
    if apply and (not workers_stopped or not report_ids):
        raise ValueError("Applying recovery requires report IDs and confirmation that all workers stopped.")

    mode = "rw" if apply else "ro"
    with closing(sqlite3.connect(f"{database.resolve().as_uri()}?mode={mode}", uri=True)) as db, db:
        db.row_factory = sqlite3.Row
        if apply:
            db.execute("BEGIN IMMEDIATE")
        where = "status IN ('queued', 'generating')"
        params: list[int] = []
        if report_ids:
            params = sorted(set(report_ids))
            where += f" AND id IN ({','.join('?' for _ in params)})"
        rows = db.execute(f"SELECT id, status FROM reports WHERE {where} ORDER BY id", params).fetchall()
        if apply:
            found = {row["id"] for row in rows}
            if found != set(params):
                raise ValueError("Every selected report must still be queued or generating. No changes made.")
            db.executemany(
                """UPDATE reports SET status='failed', completed_at=NULL,
                   error_message='Report preparation was interrupted. An operator can review and retry.'
                   WHERE id=? AND status IN ('queued', 'generating')""",
                [(report_id,) for report_id in params],
            )
            db.executemany(
                """UPDATE pilot_reviews SET state='awaiting_review', approved_fingerprint=NULL,
                   approved_summary_fingerprint=NULL, delivered_at=NULL WHERE report_id=?""",
                [(report_id,) for report_id in params],
            )
        return {"applied": apply, "reports": [dict(row) for row in rows]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--report-id", type=int, action="append", default=[])
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm-all-workers-stopped", action="store_true")
    args = parser.parse_args()
    try:
        result = recover_reports(args.database, args.report_id, apply=args.apply,
                                 workers_stopped=args.confirm_all_workers_stopped)
    except (ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
