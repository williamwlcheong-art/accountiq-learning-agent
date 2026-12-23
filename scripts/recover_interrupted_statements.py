"""Inspect interrupted statement extraction or mark selected jobs failed."""
import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path


def recover_statements(database: Path, document_ids: list[int], *, apply: bool = False,
                       workers_stopped: bool = False) -> dict:
    if not database.is_absolute() or not database.is_file():
        raise ValueError("Provide an existing absolute database path.")
    if any(document_id <= 0 for document_id in document_ids):
        raise ValueError("Document IDs must be positive.")
    if apply and (not workers_stopped or not document_ids):
        raise ValueError("Applying recovery requires document IDs and confirmation that all workers stopped.")
    mode = "rw" if apply else "ro"
    with closing(sqlite3.connect(f"{database.resolve().as_uri()}?mode={mode}", uri=True)) as db, db:
        db.row_factory = sqlite3.Row
        if apply:
            db.execute("BEGIN IMMEDIATE")
        ids = sorted(set(document_ids))
        where = "extraction_status IN ('pending', 'processing')"
        if ids:
            where += f" AND id IN ({','.join('?' for _ in ids)})"
        rows = db.execute(f"SELECT id, extraction_status FROM documents WHERE {where} ORDER BY id", ids).fetchall()
        if apply:
            if {row["id"] for row in rows} != set(ids):
                raise ValueError("Every selected statement must still be pending or processing. No changes made.")
            db.executemany(
                "UPDATE documents SET extraction_status='failed', updated_at=datetime('now') WHERE id=?",
                [(document_id,) for document_id in ids],
            )
        return {"applied": apply, "documents": [dict(row) for row in rows]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--document-id", type=int, action="append", default=[])
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm-all-workers-stopped", action="store_true")
    args = parser.parse_args()
    try:
        result = recover_statements(args.database, args.document_id, apply=args.apply,
                                    workers_stopped=args.confirm_all_workers_stopped)
    except (ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
