"""Shared pytest fixtures for AccountIQ tests."""
import os
import sys
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

# Ensure backend/ is importable
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

# Make helper imports used by a few test modules resolve to this already-loaded
# pytest conftest instead of executing the file a second time and creating a
# different temporary database.
_TESTS_DIR = Path(__file__).resolve().parent
if str(_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(_TESTS_DIR))
sys.modules.setdefault("conftest", sys.modules[__name__])

# Load .env before any module imports so SECRET_KEY and OPENAI_API_KEY are available.
# Walk up from the tests/ dir to find the .env (handles both worktree and main-repo runs).
_HERE = Path(__file__).resolve().parent
for _candidate in [
    _HERE.parent / ".env",
    _HERE.parent.parent / ".env",
    _HERE.parent.parent.parent / ".env",
    _HERE.parent.parent.parent.parent / ".env",  # main repo root when running in a git worktree
]:
    if _candidate.exists():
        from dotenv import load_dotenv as _load_dotenv
        _load_dotenv(_candidate, override=False)  # override=False: env vars already set by CI take precedence
        break

# Tests should not depend on a developer-local .env file. Use an isolated test
# identity and deterministic access gates before importing auth/main so local
# demo or pilot settings cannot leak into unrelated API tests.
os.environ["SECRET_KEY"] = "accountiq-test-secret-key-not-for-runtime-use"
os.environ["COOKIE_SECURE"] = "false"
os.environ["ACCOUNTIQ_AUTH_DISABLED"] = "false"
os.environ["ACCOUNTIQ_E2E_MODE"] = "false"
os.environ["ACCOUNTIQ_PILOT_MODE"] = "false"
os.environ["ACCOUNTIQ_SELF_REGISTRATION_ENABLED"] = "true"
# Test runs must never inherit live provider credentials or intake settings.
os.environ["OPENAI_API_KEY"] = ""
os.environ["SMTP_HOST"] = ""
os.environ["SMTP_USER"] = ""
os.environ["SMTP_PASSWORD"] = ""
os.environ["ACCOUNTIQ_DEPLOYMENT_ENV"] = "test"
os.environ["ACCOUNTIQ_INTAKE_APPROVED"] = "false"
os.environ["ACCOUNTIQ_CLAMD_SOCKET"] = ""
_TEST_DATA_DIR = tempfile.TemporaryDirectory(prefix="accountiq_test_data_")
os.environ["ACCOUNTIQ_DATA_DIR"] = _TEST_DATA_DIR.name

# Override DB_PATH before any test imports ``main``.  Do not import the full
# FastAPI application during collection: pure financial-model tests should not
# have to load document/PDF dependencies merely to discover their test cases.
_TMP_DB_FD, _TMP_DB_PATH = tempfile.mkstemp(suffix="_test.db")
os.close(_TMP_DB_FD)

import db as _db_module  # noqa: E402
_db_module.DB_PATH = Path(_TMP_DB_PATH)

# Initialise schema in the temp DB
_db_module.init_db()


def _application_module():
    """Import the ASGI application only for tests that actually exercise it."""
    import main as main_module

    # ``main`` imports DB_PATH by value, so preserve the isolated test database
    # when it is first loaded lazily.
    main_module.DB_PATH = Path(_TMP_DB_PATH)
    return main_module


@pytest_asyncio.fixture
async def client(monkeypatch):
    """AsyncClient wired to the FastAPI app with isolated DB."""
    monkeypatch.setenv("ACCOUNTIQ_SELF_REGISTRATION_ENABLED", "true")
    main_module = _application_module()
    monkeypatch.setattr(main_module, "REPORT_GENERATION_TEST_BYPASS", True)
    async with AsyncClient(
        transport=ASGITransport(app=main_module.app),
        base_url="http://test",
    ) as ac:
        yield ac


@pytest_asyncio.fixture
async def fresh_db():
    """Truncate users table between tests that need a clean slate."""
    import aiosqlite
    async with aiosqlite.connect(_TMP_DB_PATH) as conn:
        # Best-effort: only DELETE if table exists (auth plan creates it)
        try:
            await conn.execute("DELETE FROM login_attempt_windows")
            await conn.execute("DELETE FROM password_reset_tokens")
            await conn.execute("DELETE FROM users")
            await conn.commit()
        except Exception:
            pass
    yield


@pytest_asyncio.fixture
async def fresh_all_db():
    """Truncate all tables between isolation tests.

    Deletion order respects FK constraints (children before parents):
    financial_rows and extraction_log reference documents;
    documents references companies; companies and documents reference users.
    """
    import aiosqlite
    async with aiosqlite.connect(_TMP_DB_PATH) as conn:
        await conn.execute("PRAGMA foreign_keys=ON")
        for table in ["login_attempt_windows", "stripe_webhook_events", "purchases", "password_reset_tokens", "wizard_draft_items", "wizard_drafts", "confirmed_label_mappings", "label_pattern_sources", "label_patterns", "financial_rows", "extraction_log", "management_team", "ebitda_adjustments", "report_intake", "reports", "documents", "companies", "users"]:
            try:
                await conn.execute(f"DELETE FROM {table}")
            except Exception:
                pass
        try:
            await conn.commit()
        except Exception:
            pass
    yield
