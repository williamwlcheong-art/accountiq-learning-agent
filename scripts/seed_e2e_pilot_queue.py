"""Insert fictional queue records into a Playwright-generated temporary database only."""

import json
import os
import sqlite3
import tempfile
from pathlib import Path


def main():
    root_value = os.environ.get("ACCOUNTIQ_E2E_DATA_ROOT", "")
    root = Path(root_value).resolve()
    if (os.environ.get("ACCOUNTIQ_E2E_PILOT_QUEUE_SEED") != "true"
            or os.environ.get("ACCOUNTIQ_E2E_CLEANUP_TEMP_ROOT") != "true"
            or os.environ.get("ACCOUNTIQ_E2E_MODE") != "true"
            or os.environ.get("ACCOUNTIQ_E2E_DB_PATH")
            or os.environ.get("ACCOUNTIQ_E2E_DATA_DIR")
            or root.parent != Path(tempfile.gettempdir()).resolve()
            or not root.name.startswith("accountiq-e2e-")):
        raise SystemExit("Refusing to seed anything except a generated Playwright test database.")
    database = root / "data" / "accountiq_e2e.db"
    with sqlite3.connect(f"{database.as_uri()}?mode=rw", uri=True) as db:
        row = db.execute("SELECT id FROM users WHERE email=? AND is_admin=1", ("owner-e2e@example.com",)).fetchone()
        if not row:
            raise SystemExit("Register the isolated E2E administrator before seeding.")
        user_id = row[0]
        ids = []
        for name, payment, count in (("Fictional Harbour", "unconfirmed", 2),
                                     ("Fictional Harbour Advisory", "waived", 1),
                                     ("Fictional Queue", "confirmed", 100)):
            company_id = db.execute("INSERT INTO companies (name, exchange, user_id) VALUES (?, 'Private', ?)",
                                    (name, user_id)).lastrowid
            for _ in range(count):
                report_id = db.execute("""INSERT INTO reports
                    (company_id, user_id, report_type, status, generation_mode, demo_mode, content)
                    VALUES (?, ?, 'valuation_advisory', 'done', 'evidence', 0, '{}')""",
                    (company_id, user_id)).lastrowid
                db.execute("INSERT INTO pilot_reviews (report_id, payment_status) VALUES (?, ?)", (report_id, payment))
                ids.append(report_id)
    print(json.dumps({"unconfirmed": ids[:2], "waived": ids[2], "latest": ids[-1]}))


if __name__ == "__main__":
    main()
