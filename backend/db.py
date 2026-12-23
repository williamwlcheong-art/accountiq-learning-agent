"""
Database schema and connection management for AccountIQ Learning Agent.
SQLite via aiosqlite for async FastAPI compatibility.
"""
import os
import json
import sqlite3
from pathlib import Path

import aiosqlite

_DB_PATH_OVERRIDE = os.environ.get("ACCOUNTIQ_DB_PATH", "").strip()
DB_PATH = (
    Path(_DB_PATH_OVERRIDE).expanduser().resolve()
    if _DB_PATH_OVERRIDE
    else Path(__file__).parent.parent / "data" / "accountiq_learning.db"
)

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

-- Companies master table
CREATE TABLE IF NOT EXISTS companies (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    ticker      TEXT,                        -- e.g. "AIR" for Air NZ
    exchange    TEXT,                        -- NZX / ASX / Private
    sector      TEXT,
    country     TEXT    DEFAULT 'NZ',
    created_at  TEXT    DEFAULT (datetime('now')),
    UNIQUE(name, exchange)
);

-- Every uploaded PDF document
CREATE TABLE IF NOT EXISTS documents (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id      INTEGER REFERENCES companies(id),
    filename        TEXT    NOT NULL,
    filepath        TEXT    NOT NULL UNIQUE,
    content_sha256  TEXT,
    report_type     TEXT,                    -- 'annual_report' | 'compilation' | 'management_accounts'
    entity_type     TEXT,                    -- 'listed' | 'sme'
    fiscal_year_end TEXT,                    -- e.g. '2025-03-31'
    page_count      INTEGER,
    has_ocr         INTEGER DEFAULT 0,       -- 1 if OCR was needed
    extraction_status TEXT DEFAULT 'pending', -- pending | processing | done | failed
    extraction_model  TEXT,                  -- rule-based or live provider model used
    raw_provider_response TEXT,              -- full JSON from the live provider
    confidence_score  REAL,                 -- 0–1 overall confidence
    created_at      TEXT    DEFAULT (datetime('now')),
    updated_at      TEXT    DEFAULT (datetime('now'))
);

-- Individual financial rows extracted (P&L, balance sheet and cash-flow rows)
CREATE TABLE IF NOT EXISTS financial_rows (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER REFERENCES documents(id) ON DELETE CASCADE,
    company_id  INTEGER REFERENCES companies(id),
    statement   TEXT    NOT NULL,    -- 'pnl' | 'bs' | 'cf' | 'eq'
    row_key     TEXT    NOT NULL,    -- canonical key e.g. 'revenue', 'cash_and_bank'
    row_label   TEXT    NOT NULL,    -- display label e.g. 'Revenue', 'Cash & bank'
    period      TEXT    NOT NULL,    -- e.g. '2025', '2024'
    source_period TEXT,               -- exact source duration / balance-sheet date when available
    source_page INTEGER,              -- PDF page when the source line can be matched unambiguously
    value       REAL,                -- null = not found / dash
    currency    TEXT    DEFAULT 'NZD',
    unit        TEXT    DEFAULT 'whole',  -- 'whole' | 'thousands' | 'millions'
    source_text TEXT,                -- raw line from PDF that produced this value
    confidence  REAL,                -- per-row confidence 0–1
    created_at  TEXT    DEFAULT (datetime('now'))
);

-- Label patterns: what raw PDF labels map to canonical row keys
CREATE TABLE IF NOT EXISTS label_patterns (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    canonical_key   TEXT    NOT NULL,   -- e.g. 'revenue'
    statement       TEXT    NOT NULL,   -- 'pnl' | 'bs'
    raw_label       TEXT    NOT NULL,   -- normalised label found in PDF
    entity_type     TEXT,               -- 'listed' | 'sme' | null (any)
    exchange        TEXT,               -- 'NZX' | 'ASX' | null (any)
    match_count     INTEGER DEFAULT 1,  -- how many docs confirmed this mapping
    last_seen       TEXT    DEFAULT (datetime('now')),
    UNIQUE(canonical_key, raw_label)
);

-- Only explicit customer confirmations can influence subsequent extraction.
CREATE TABLE IF NOT EXISTS confirmed_label_mappings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    statement TEXT NOT NULL,
    section TEXT NOT NULL DEFAULT '',
    normalised_label TEXT NOT NULL,
    raw_label TEXT NOT NULL,
    canonical_key TEXT NOT NULL,
    source_document_id INTEGER REFERENCES documents(id) ON DELETE SET NULL,
    confirmed_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(user_id, statement, section, normalised_label)
);

-- Per-document extraction log for debugging
CREATE TABLE IF NOT EXISTS extraction_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER REFERENCES documents(id) ON DELETE CASCADE,
    level       TEXT    DEFAULT 'info',   -- info | warn | error
    message     TEXT,
    created_at  TEXT    DEFAULT (datetime('now'))
);

-- Authenticated users
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    email       TEXT    NOT NULL UNIQUE,
    hashed_pw   TEXT    NOT NULL,
    created_at  TEXT    DEFAULT (datetime('now'))
);

-- Short-lived, keyed login counters survive process restarts and contain no email.
CREATE TABLE IF NOT EXISTS login_attempt_windows (
    account_key TEXT PRIMARY KEY,
    attempts INTEGER NOT NULL,
    expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS login_attempt_expiry ON login_attempt_windows(expires_at);

-- Single-use password-reset tokens are stored only as SHA-256 digests.
CREATE TABLE IF NOT EXISTS password_reset_tokens (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  TEXT NOT NULL UNIQUE,
    expires_at  INTEGER NOT NULL,
    created_at  INTEGER NOT NULL,
    used_at     INTEGER
);

-- Source provenance for learned shared label patterns. This lets an operator
-- remove one company's contributions without discarding mappings learned from
-- other source documents.
CREATE TABLE IF NOT EXISTS label_pattern_sources (
    label_pattern_id INTEGER NOT NULL REFERENCES label_patterns(id) ON DELETE CASCADE,
    source_document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    PRIMARY KEY (label_pattern_id, source_document_id)
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_fin_rows_doc    ON financial_rows(document_id);
CREATE INDEX IF NOT EXISTS idx_fin_rows_company ON financial_rows(company_id);
CREATE INDEX IF NOT EXISTS idx_fin_rows_key    ON financial_rows(row_key, period);
CREATE INDEX IF NOT EXISTS idx_patterns_key    ON label_patterns(canonical_key);
CREATE INDEX IF NOT EXISTS idx_patterns_raw    ON label_patterns(raw_label);
CREATE INDEX IF NOT EXISTS idx_users_email     ON users(email);
CREATE INDEX IF NOT EXISTS idx_password_reset_user_created
    ON password_reset_tokens(user_id, created_at);
"""


def get_sync_conn() -> sqlite3.Connection:
    """Synchronous connection used for one-off setup."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


async def get_db() -> aiosqlite.Connection:
    """Async dependency for FastAPI routes."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("PRAGMA foreign_keys=ON")
        yield db


def _migrate_db(conn: sqlite3.Connection):
    """Add columns introduced in v2/v3 — safe to run on an existing database."""
    for sql in [
        "ALTER TABLE documents ADD COLUMN narrative TEXT",
        "ALTER TABLE documents ADD COLUMN reporting_standard TEXT DEFAULT 'UNKNOWN'",
        # Provider-neutral live extraction payload. Existing installations retain
        # their historical raw-response column for backwards compatibility.
        "ALTER TABLE documents ADD COLUMN raw_provider_response TEXT",
        "ALTER TABLE documents ADD COLUMN content_sha256 TEXT",
        # Record currency evidence separately from values stored on extracted
        # rows; old rows may contain the historical implicit NZD default.
        "ALTER TABLE documents ADD COLUMN source_currency TEXT",
        "ALTER TABLE documents ADD COLUMN confirmed_currency TEXT",
        "ALTER TABLE documents ADD COLUMN currency_source TEXT",
        # Preserve source scale evidence and require an owner confirmation when
        # the statement text does not establish one safe document-wide unit.
        "ALTER TABLE documents ADD COLUMN source_unit TEXT",
        "ALTER TABLE documents ADD COLUMN confirmed_unit TEXT",
        "ALTER TABLE documents ADD COLUMN unit_source TEXT",
        # Preserve the exact reporting period separately from the fiscal-year
        # key used to match comparative columns across source documents.
        "ALTER TABLE financial_rows ADD COLUMN source_period TEXT",
        # Allow owners to jump from an extracted figure to its source PDF page.
        "ALTER TABLE financial_rows ADD COLUMN source_page INTEGER",
        # Preserve the original extraction when an owner transcribes a PDF
        # amount. These fields travel with the individual source-period row.
        "ALTER TABLE financial_rows ADD COLUMN review_original_value REAL",
        "ALTER TABLE financial_rows ADD COLUMN value_review_reason TEXT",
        "ALTER TABLE financial_rows ADD COLUMN value_reviewed_by INTEGER",
        "ALTER TABLE financial_rows ADD COLUMN value_reviewed_at TEXT",
        # Phase 2: user ownership columns
        "ALTER TABLE companies ADD COLUMN user_id INTEGER",
        "ALTER TABLE documents ADD COLUMN user_id INTEGER",
        # Phase 3: business profile description
        "ALTER TABLE companies ADD COLUMN description TEXT",
        # Phase 3.5: admin role
        "ALTER TABLE users ADD COLUMN is_admin INTEGER NOT NULL DEFAULT 0",
        # Incremented on password reset to invalidate existing JWT sessions.
        "ALTER TABLE users ADD COLUMN session_version INTEGER NOT NULL DEFAULT 1",
    ]:
        try:
            conn.execute(sql)
        except sqlite3.OperationalError:
            pass  # column already exists

    # Re-evaluate existing source text with the conservative currency detector.
    # Rows and amounts stay untouched; files without clear currency evidence are
    # marked unverified and require an explicit owner confirmation before use.
    from rule_extractor import _detect_currency_and_unit, _detect_financial_unit_scale

    legacy_documents = conn.execute(
        "SELECT id, raw_provider_response FROM documents WHERE currency_source IS NULL"
    ).fetchall()
    for document_id, raw_response in legacy_documents:
        try:
            parsed = json.loads(raw_response or "{}")
        except (TypeError, ValueError):
            parsed = {}
        pages = parsed.get("source_pages") if isinstance(parsed, dict) else None
        if isinstance(pages, list) and pages:
            source_currency, _, currency_conflict = _detect_currency_and_unit(
                [str(page or "") for page in pages]
            )
            currency_source = (
                "source_conflict" if currency_conflict
                else "source_identified" if source_currency
                else "legacy_unverified"
            )
        else:
            source_currency = None
            currency_source = "legacy_unverified"
        conn.execute(
            "UPDATE documents SET source_currency=?, currency_source=? WHERE id=?",
            (source_currency, currency_source, document_id),
        )

    legacy_unit_documents = conn.execute(
        "SELECT id, raw_provider_response FROM documents WHERE unit_source IS NULL"
    ).fetchall()
    for document_id, raw_response in legacy_unit_documents:
        try:
            parsed = json.loads(raw_response or "{}")
        except (TypeError, ValueError):
            parsed = {}
        pages = parsed.get("source_pages") if isinstance(parsed, dict) else None
        if isinstance(pages, list) and pages:
            source_unit, unit_conflict = _detect_financial_unit_scale(
                [str(page or "") for page in pages]
            )
            unit_source = (
                "source_conflict" if unit_conflict
                else "source_identified" if source_unit
                else "legacy_unverified"
            )
        else:
            source_unit = None
            unit_source = "legacy_unverified"
        conn.execute(
            "UPDATE documents SET source_unit=?, unit_source=? WHERE id=?",
            (source_unit, unit_source, document_id),
        )
        # financial_rows.value remains in its original source scale. Update
        # only the scale metadata used for calculations; unresolved documents
        # must not inherit the old implicit-whole default.
        conn.execute(
            "UPDATE financial_rows SET unit=? WHERE document_id=?",
            (source_unit if unit_source == "source_identified" else None, document_id),
        )

    # Phase 2: rebuild companies UNIQUE constraint to include user_id.
    # SQLite cannot ALTER a UNIQUE constraint — must use table-rename pattern.
    # Idempotency guard: skip if UNIQUE(name, exchange, user_id) already present.
    cur = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='companies'"
    )
    schema_row = cur.fetchone()
    schema_sql = schema_row[0] if schema_row else ""

    if "UNIQUE(name, exchange, user_id)" not in schema_sql:
        # Clean up any failed previous attempt — use try/except so a missing
        # companies_new table doesn't abort the whole migration.
        try:
            cur2 = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='companies_new'"
            )
            if cur2.fetchone():
                conn.execute("DROP TABLE companies_new")
        except sqlite3.OperationalError:
            pass

        # Use individual conn.execute() calls inside an explicit transaction so
        # the ALTER TABLE changes made above are NOT committed before this block
        # runs.  executescript() issues an implicit COMMIT before it starts,
        # which can leave the DB partially migrated on a crash between the two
        # phases.
        conn.execute("BEGIN")
        try:
            conn.execute("""
                CREATE TABLE companies_new (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    name        TEXT    NOT NULL,
                    ticker      TEXT,
                    exchange    TEXT,
                    sector      TEXT,
                    country     TEXT    DEFAULT 'NZ',
                    created_at  TEXT    DEFAULT (datetime('now')),
                    user_id     INTEGER,
                    description TEXT,
                    UNIQUE(name, exchange, user_id)
                )
            """)
            conn.execute("""
                INSERT INTO companies_new
                    SELECT id, name, ticker, exchange, sector, country, created_at, user_id, description
                    FROM companies
            """)
            conn.execute("DROP TABLE companies")
            conn.execute("ALTER TABLE companies_new RENAME TO companies")
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise

    # Apply these after the legacy companies-table rebuild so fresh databases
    # and upgrades both retain the profile columns.
    for sql in [
        "ALTER TABLE companies ADD COLUMN products_services TEXT",
        "ALTER TABLE companies ADD COLUMN market_position TEXT",
        "ALTER TABLE companies ADD COLUMN management_overview TEXT",
        "ALTER TABLE companies ADD COLUMN profile_adjustments_json TEXT",
        "ALTER TABLE companies ADD COLUMN profile_version INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE companies ADD COLUMN profile_updated_at TEXT",
    ]:
        try:
            conn.execute(sql)
        except sqlite3.OperationalError as exc:
            if "duplicate column name" not in str(exc):
                raise

    # Phase 2: indexes for user_id query performance
    for idx_sql in [
        "CREATE INDEX IF NOT EXISTS idx_companies_user ON companies(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_documents_user  ON documents(user_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_documents_company_user_sha256 "
        "ON documents(company_id, user_id, content_sha256) "
        "WHERE company_id IS NOT NULL AND user_id IS NOT NULL AND content_sha256 IS NOT NULL",
    ]:
        try:
            conn.execute(idx_sql)
        except sqlite3.OperationalError:
            pass

    # Phase 3: business profile child tables (ownership via company_id, no user_id column)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS management_team (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER REFERENCES companies(id) ON DELETE CASCADE,
            name        TEXT NOT NULL,
            title       TEXT,
            bio         TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS ebitda_adjustments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER REFERENCES companies(id) ON DELETE CASCADE,
            label       TEXT NOT NULL,
            amount      REAL NOT NULL,
            rationale   TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        )
    """)
    # Index for fast child-list queries by company
    for idx_sql in [
        "CREATE INDEX IF NOT EXISTS idx_mgmt_team_company ON management_team(company_id)",
        "CREATE INDEX IF NOT EXISTS idx_ebitda_adj_company ON ebitda_adjustments(company_id)",
    ]:
        try:
            conn.execute(idx_sql)
        except sqlite3.OperationalError:
            pass

    # Phase 5: report job state machine + intake answers
    conn.execute("""CREATE TABLE IF NOT EXISTS wizard_drafts (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        content TEXT NOT NULL,
        updated_at TEXT DEFAULT (datetime('now'))
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS wizard_draft_items (
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        draft_key TEXT NOT NULL,
        content TEXT NOT NULL,
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        save_sequence INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (user_id, draft_key)
    )""")
    try:
        conn.execute("ALTER TABLE wizard_draft_items ADD COLUMN save_sequence INTEGER NOT NULL DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER REFERENCES companies(id) ON DELETE CASCADE,
            user_id         INTEGER REFERENCES users(id),
            report_type     TEXT    NOT NULL,
            status          TEXT    NOT NULL DEFAULT 'queued',
            content         TEXT,
            error_message   TEXT,
            demo_mode       INTEGER DEFAULT 0,
            generation_mode TEXT    DEFAULT 'provider',
            research_evidence TEXT,
            created_at      TEXT    DEFAULT (datetime('now')),
            completed_at    TEXT
        )
    """)
    try:
        conn.execute("ALTER TABLE reports ADD COLUMN demo_mode INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    try:
        conn.execute("ALTER TABLE reports ADD COLUMN generation_mode TEXT DEFAULT 'provider'")
    except sqlite3.OperationalError:
        pass
    try:
        conn.execute("ALTER TABLE reports ADD COLUMN research_evidence TEXT")
    except sqlite3.OperationalError:
        pass
    conn.execute("""
        CREATE TABLE IF NOT EXISTS report_intake (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id   INTEGER REFERENCES reports(id) ON DELETE CASCADE,
            source_document_id INTEGER REFERENCES documents(id),
            source_document_ids TEXT,
            answers     TEXT    NOT NULL,
            created_at  TEXT    DEFAULT (datetime('now'))
        )
    """)
    try:
        conn.execute("ALTER TABLE report_intake ADD COLUMN source_document_id INTEGER REFERENCES documents(id)")
    except sqlite3.OperationalError:
        pass
    try:
        conn.execute("ALTER TABLE report_intake ADD COLUMN source_document_ids TEXT")
    except sqlite3.OperationalError:
        pass
    for idx_sql in [
        "CREATE INDEX IF NOT EXISTS idx_reports_company  ON reports(company_id)",
        "CREATE INDEX IF NOT EXISTS idx_reports_user     ON reports(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_reports_status   ON reports(status)",
        "CREATE INDEX IF NOT EXISTS idx_report_intake_rpt ON report_intake(report_id)",
        "CREATE INDEX IF NOT EXISTS idx_report_intake_source_doc ON report_intake(source_document_id)",
    ]:
        try:
            conn.execute(idx_sql)
        except sqlite3.OperationalError:
            pass

    conn.execute("""CREATE TABLE IF NOT EXISTS pilot_reviews (
        report_id INTEGER PRIMARY KEY REFERENCES reports(id) ON DELETE CASCADE,
        state TEXT NOT NULL DEFAULT 'awaiting_review',
        payment_status TEXT NOT NULL DEFAULT 'unconfirmed',
        payment_reference TEXT, amount_minor INTEGER, payment_note TEXT,
        approved_fingerprint TEXT, reviewed_by INTEGER REFERENCES users(id),
        reviewed_at TEXT, review_note TEXT, delivered_at TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS pilot_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        report_id INTEGER NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
        operator_id INTEGER NOT NULL REFERENCES users(id), action TEXT NOT NULL,
        detail TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""")
    for column in ("client_summary TEXT", "summary_report_fingerprint TEXT", "approved_summary_fingerprint TEXT"):
        try:
            conn.execute(f"ALTER TABLE pilot_reviews ADD COLUMN {column}")
        except sqlite3.OperationalError:
            pass
    conn.execute("""CREATE TABLE IF NOT EXISTS purchases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        report_id INTEGER NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id),
        provider TEXT NOT NULL CHECK(provider IN ('stripe', 'e2e')),
        stripe_checkout_session_id TEXT UNIQUE,
        stripe_payment_intent_id TEXT,
        checkout_url TEXT,
        amount_cents INTEGER NOT NULL CHECK(amount_cents >= 0),
        currency TEXT NOT NULL DEFAULT 'nzd',
        status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'paid', 'failed', 'expired')),
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        paid_at TEXT
    )""")
    conn.execute("""CREATE INDEX IF NOT EXISTS idx_purchases_report_status
        ON purchases(report_id, status, id)""")
    conn.execute("""CREATE UNIQUE INDEX IF NOT EXISTS idx_purchases_one_pending_per_report
        ON purchases(report_id) WHERE status='pending'""")
    conn.execute("""CREATE TABLE IF NOT EXISTS stripe_webhook_events (
        event_id TEXT PRIMARY KEY,
        event_type TEXT NOT NULL,
        received_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""")

    # Move the previous one-draft-per-user record into a scoped draft item.
    # Keep the legacy table intact so this migration never silently rewrites it.
    for legacy in conn.execute(
        "SELECT user_id, content, updated_at FROM wizard_drafts"
    ).fetchall():
        try:
            content = json.loads(legacy["content"])
        except (TypeError, ValueError):
            content = {}
        company_id = content.get("company_id") if isinstance(content, dict) else None
        business_name = (
            str(content.get("business_name") or "").strip()
            if isinstance(content, dict) else ""
        )
        if isinstance(company_id, int) and company_id > 0:
            draft_key = f"company:{company_id}"
        elif business_name:
            draft_key = f"name:{' '.join(business_name.casefold().split())}"
        else:
            draft_key = "default"
        conn.execute(
            """INSERT OR IGNORE INTO wizard_draft_items
               (user_id, draft_key, content, updated_at) VALUES (?, ?, ?, ?)""",
            (legacy["user_id"], draft_key, legacy["content"], legacy["updated_at"] or ""),
        )
    conn.commit()


def init_db():
    """Create all tables if they don't exist (called at startup)."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = get_sync_conn()
    try:
        conn.executescript(SCHEMA)
        conn.execute("DELETE FROM login_attempt_windows WHERE expires_at <= unixepoch('now')")
        conn.commit()
        _migrate_db(conn)
        print(f"[DB] Initialised at {DB_PATH}")
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Pattern helpers
# ---------------------------------------------------------------------------

def normalise_label(text: str) -> str:
    """Lower-case, collapse whitespace, strip punctuation for matching."""
    import re
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


async def record_patterns(db: aiosqlite.Connection, mappings: list[dict], *, commit: bool = True):
    """
    Upsert label→canonical_key patterns learned from a document.
    mappings: [{"canonical_key": str, "statement": str, "raw_label": str,
                "entity_type": str|None, "exchange": str|None}]
    """
    source_document_id = mappings[0].get("source_document_id") if mappings else None
    source_user_id = None
    if source_document_id is not None:
        async with db.execute(
            "SELECT user_id FROM documents WHERE id=?", (source_document_id,)
        ) as cur:
            source_document = await cur.fetchone()
        source_user_id = source_document["user_id"] if source_document else None

    for m in mappings:
        raw = normalise_label(m["raw_label"])
        if not raw:
            continue
        if source_document_id is not None:
            inserted = await db.execute("""
                INSERT INTO label_patterns (canonical_key, statement, raw_label, entity_type, exchange)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(canonical_key, raw_label) DO NOTHING
            """, (m["canonical_key"], m["statement"], raw,
                  m.get("entity_type"), m.get("exchange")))
            async with db.execute(
                "SELECT id FROM label_patterns WHERE canonical_key=? AND raw_label=?",
                (m["canonical_key"], raw),
            ) as cur:
                pattern = await cur.fetchone()
            if pattern:
                source = await db.execute(
                    """INSERT OR IGNORE INTO label_pattern_sources
                       (label_pattern_id, source_document_id, user_id)
                       VALUES (?, ?, ?)""",
                    (pattern["id"], source_document_id, source_user_id),
                )
                if source.rowcount and not inserted.rowcount:
                    await db.execute(
                        """UPDATE label_patterns
                           SET match_count=match_count + 1, last_seen=datetime('now')
                           WHERE id=?""",
                        (pattern["id"],),
                    )
        else:
            await db.execute("""
                INSERT INTO label_patterns (canonical_key, statement, raw_label, entity_type, exchange)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(canonical_key, raw_label) DO UPDATE SET
                    match_count = match_count + 1,
                    last_seen   = datetime('now')
            """, (m["canonical_key"], m["statement"], raw,
                  m.get("entity_type"), m.get("exchange")))
    if commit:
        await db.commit()


async def get_pattern_library(db: aiosqlite.Connection) -> dict:
    """
    Return pattern library as {statement: {canonical_key: [raw_labels]}}
    ordered by match_count descending.
    """
    async with db.execute("""
        SELECT statement, canonical_key, raw_label, match_count
        FROM label_patterns
        ORDER BY match_count DESC
    """) as cur:
        rows = await cur.fetchall()

    lib: dict = {}
    for row in rows:
        stmt = row["statement"]
        key  = row["canonical_key"]
        lib.setdefault(stmt, {}).setdefault(key, []).append(row["raw_label"])
    return lib


async def get_confirmed_mappings(db: aiosqlite.Connection, user_id: int) -> list[dict]:
    async with db.execute(
        "SELECT statement, section, raw_label, canonical_key FROM confirmed_label_mappings WHERE user_id=?",
        (user_id,),
    ) as cur:
        return [dict(row) for row in await cur.fetchall()]
