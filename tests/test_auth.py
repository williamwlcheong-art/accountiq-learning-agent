"""Tests for AUTH-04 (register), AUTH-05 (login/session), AUTH-06 (logout), AUTH-08 (account)."""
import pytest


# Helper — used across tests
async def _register(client, email="alice@example.com", password="correcthorse"):
    return await client.post(
        "/auth/register",
        data={"email": email, "password": password},
    )


async def _login(client, email="alice@example.com", password="correcthorse"):
    return await client.post(
        "/auth/login",
        data={"email": email, "password": password},
    )


# ------------------------------------------------------------------
# AUTH-04: Register
# ------------------------------------------------------------------

async def test_register_success(client, fresh_db):
    r = await _register(client)
    assert r.status_code in (200, 201), r.text
    cookies = r.headers.get("set-cookie", "")
    assert "accountiq_session=" in cookies, f"missing session cookie: {cookies!r}"


async def test_registration_hash_does_not_block_other_requests(client, fresh_db, monkeypatch):
    import asyncio
    import threading

    import auth

    started = threading.Event()
    release = threading.Event()
    original = auth.hash_password
    loop_thread = threading.get_ident()
    hash_threads = []

    def slow_hash(password):
        hash_threads.append(threading.get_ident())
        started.set()
        release.wait(timeout=5)
        return original(password)

    monkeypatch.setattr(auth, "hash_password", slow_hash)
    registration = asyncio.create_task(_register(client, email="responsive@example.invalid"))
    try:
        assert await asyncio.to_thread(started.wait, 3)
        health = await asyncio.wait_for(client.get("/health"), timeout=2)
        assert health.status_code == 200
        assert not registration.done()
        assert hash_threads == [hash_threads[0]] and hash_threads[0] != loop_thread
    finally:
        release.set()
        result = await registration
    assert result.status_code == 201


async def test_concurrent_password_resets_consume_token_once(client, fresh_db):
    import asyncio
    import hashlib
    import time

    import aiosqlite
    import main

    registered = await _register(client, email="reset-race@example.invalid")
    assert registered.status_code == 201
    token = "r" * 48
    now = int(time.time())
    async with aiosqlite.connect(main.DB_PATH) as db:
        await db.execute(
            "INSERT INTO password_reset_tokens (user_id, token_hash, expires_at, created_at) VALUES (?, ?, ?, ?)",
            (registered.json()["id"], hashlib.sha256(token.encode()).hexdigest(), now + 300, now),
        )
        await db.commit()
    responses = await asyncio.gather(*(
        client.post("/auth/password-reset/confirm", data={"token": token, "new_password": password})
        for password in ("new-password-one", "new-password-two")
    ))
    assert sorted(response.status_code for response in responses) == [200, 400]
    async with aiosqlite.connect(main.DB_PATH) as db:
        row = await (await db.execute("SELECT session_version FROM users WHERE id=?", (registered.json()["id"],))).fetchone()
    assert row[0] == 2


async def test_register_rejects_missing_signing_key(client, fresh_db, monkeypatch):
    import auth

    monkeypatch.setattr(auth, "SECRET_KEY", "")
    response = await _register(client, email="no-key@example.com")

    assert response.status_code == 503
    assert response.json()["detail"] == "Authentication is temporarily unavailable"
    assert "accountiq_session" not in response.headers.get("set-cookie", "")


async def test_register_database_errors_are_not_returned_to_client(client, fresh_db):
    import auth
    import main

    class BrokenDatabase:
        def execute(self, *_args, **_kwargs):
            raise RuntimeError("internal_auth_schema_details")

    async def db_override():
        yield BrokenDatabase()

    main.app.dependency_overrides[auth.get_db] = db_override
    try:
        response = await _register(client, email="db-error@example.com")
    finally:
        main.app.dependency_overrides.pop(auth.get_db, None)

    assert response.status_code == 500
    assert response.json()["detail"] == "An internal error occurred. Please try again."
    assert "internal_auth_schema_details" not in response.text


async def test_register_short_password(client, fresh_db):
    r = await _register(client, password="short7c")  # 7 chars
    assert r.status_code in (400, 422), r.text


async def test_register_duplicate(client, fresh_db):
    r1 = await _register(client, email="dup@example.com")
    assert r1.status_code in (200, 201)
    r2 = await _register(client, email="dup@example.com")
    assert r2.status_code == 409, r2.text


async def test_registration_is_closed_when_customer_access_is_not_open(client, fresh_db, monkeypatch):
    monkeypatch.delenv("ACCOUNTIQ_SELF_REGISTRATION_ENABLED", raising=False)
    monkeypatch.setenv("ACCOUNTIQ_E2E_MODE", "false")
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")

    response = await _register(client, email="not-open@example.com")

    assert response.status_code == 403
    assert "Account creation is not open" in response.json()["detail"]
    assert "accountiq_session" not in response.headers.get("set-cookie", "")


# ------------------------------------------------------------------
# AUTH-05: Login + session
# ------------------------------------------------------------------

async def test_login_sets_cookie(client, fresh_db):
    await _register(client, email="login@example.com")
    # Drop cookies from registration to test login independently
    client.cookies.clear()
    r = await _login(client, email="login@example.com")
    assert r.status_code == 200, r.text
    cookies = r.headers.get("set-cookie", "")
    assert "accountiq_session=" in cookies


async def test_login_rejects_missing_signing_key(client, fresh_db, monkeypatch):
    import auth

    await _register(client, email="login-no-key@example.com")
    monkeypatch.setattr(auth, "SECRET_KEY", "")
    client.cookies.clear()

    response = await _login(client, email="login-no-key@example.com")

    assert response.status_code == 503
    assert response.json()["detail"] == "Authentication is temporarily unavailable"


async def test_cookie_attributes(client, fresh_db):
    """Cookie must be HttpOnly and have ~7-day max-age."""
    await _register(client, email="attr@example.com")
    client.cookies.clear()
    r = await _login(client, email="attr@example.com")
    cookie_header = r.headers.get("set-cookie", "").lower()
    assert "httponly" in cookie_header, f"cookie not httponly: {cookie_header!r}"
    # 7 days = 604800 seconds; allow exact match
    assert "max-age=604800" in cookie_header, (
        f"max-age not 7 days: {cookie_header!r}"
    )
    assert "samesite=lax" in cookie_header, f"samesite!=lax: {cookie_header!r}"


async def test_secure_cookie_attribute_is_respected_on_login_and_logout(
    client, fresh_db, monkeypatch
):
    import auth

    await _register(client, email="secure-cookie@example.com")
    monkeypatch.setattr(auth, "COOKIE_SECURE", True)
    client.cookies.clear()

    login_response = await _login(client, email="secure-cookie@example.com")
    logout_response = await client.post("/auth/logout")

    assert "; secure" in login_response.headers.get("set-cookie", "").lower()
    assert "; secure" in logout_response.headers.get("set-cookie", "").lower()


async def test_me_authenticated(client, fresh_db):
    await _register(client, email="me@example.com")
    # cookie should now be persisted on the AsyncClient instance
    r = await client.get("/auth/me")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["email"] == "me@example.com"


async def test_me_unauthenticated(client, fresh_db):
    client.cookies.clear()
    r = await client.get("/auth/me")
    assert r.status_code == 401


async def test_auth_disabled_returns_local_demo_user_without_cookie(
    client,
    fresh_db,
    monkeypatch,
):
    monkeypatch.setenv("ACCOUNTIQ_AUTH_DISABLED", "true")
    client.cookies.clear()

    r = await client.get("/auth/me")

    assert r.status_code == 200, r.text
    body = r.json()
    assert body["email"] == "demo@accountiq.local"
    assert body["is_admin"] == 0


# ------------------------------------------------------------------
# AUTH-06: Logout
# ------------------------------------------------------------------

async def test_logout(client, fresh_db):
    await _register(client, email="out@example.com")
    r = await client.post("/auth/logout")
    assert r.status_code == 200, r.text
    # Cookie should be cleared (Set-Cookie with Max-Age=0 or expired)
    cookie_header = r.headers.get("set-cookie", "").lower()
    assert "accountiq_session=" in cookie_header
    assert ("max-age=0" in cookie_header) or ("expires=" in cookie_header)


async def test_protected_after_logout(client, fresh_db):
    await _register(client, email="plo@example.com")
    await client.post("/auth/logout")
    client.cookies.clear()
    r = await client.get("/auth/me")
    assert r.status_code == 401


# ------------------------------------------------------------------
# AUTH-08: Account details
# ------------------------------------------------------------------

async def test_me_returns_user_fields(client, fresh_db):
    await _register(client, email="fields@example.com")
    r = await client.get("/auth/me")
    assert r.status_code == 200
    body = r.json()
    assert "id" in body
    assert body["email"] == "fields@example.com"
    assert "created_at" in body


# ------------------------------------------------------------------
# Cross-cutting: protected route enforcement
# ------------------------------------------------------------------

async def test_protected_route_no_auth(client, fresh_db):
    """Unauthenticated GET /companies must return 401."""
    client.cookies.clear()
    r = await client.get("/companies")
    assert r.status_code == 401, r.text


async def test_protected_route_with_auth(client, fresh_db):
    import auth as _auth_module
    _auth_module.OWNER_EMAIL = "prot@example.com"
    try:
        await _register(client, email="prot@example.com")
    finally:
        _auth_module.OWNER_EMAIL = ""
    r = await client.get("/companies")
    assert r.status_code == 200, r.text


async def test_health_remains_public(client, fresh_db):
    """AUTH-* — /health must NOT be gated."""
    import main as _main

    client.cookies.clear()
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "database": "ok"}
    assert str(_main.DB_PATH) not in r.text


async def test_health_reports_missing_database_without_creating_it(client, tmp_path, monkeypatch):
    import main as _main

    missing_database = tmp_path / "missing" / "accountiq.db"
    monkeypatch.setattr(_main, "DB_PATH", missing_database)

    response = await client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "unavailable"}
    assert not missing_database.exists()
    assert str(missing_database) not in response.text


async def test_startup_requires_signing_key_when_auth_is_enabled(monkeypatch):
    import main

    monkeypatch.setenv("SECRET_KEY", "")
    monkeypatch.setenv("ACCOUNTIQ_AUTH_DISABLED", "false")
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "false")

    with pytest.raises(RuntimeError, match="SECRET_KEY of at least 32 characters"):
        async with main.lifespan(main.app):
            pass


async def test_startup_blocks_unsafe_hosted_private_pilot_configuration(monkeypatch):
    import main

    monkeypatch.setenv("ACCOUNTIQ_DEPLOYMENT_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "a9c97e5d408e117cefc2aa1566a4519b7ebcf396d806f201d97a93ad6612c7b2")
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setenv("APP_BASE_URL", "https://accountiq.co.nz")
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "true")
    monkeypatch.setenv("ACCOUNTIQ_AUTH_DISABLED", "false")
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "false")
    monkeypatch.setenv("ACCOUNTIQ_E2E_MODE", "false")
    monkeypatch.setenv("ACCOUNTIQ_PAYMENTS_ENABLED", "false")
    monkeypatch.setenv("ACCOUNTIQ_SELF_REGISTRATION_ENABLED", "false")
    monkeypatch.setenv("ACCOUNTIQ_SERVE_LEGACY_FRONTEND", "false")

    with pytest.raises(RuntimeError, match="COOKIE_SECURE must be explicitly true"):
        async with main.lifespan(main.app):
            pass


async def test_startup_blocks_hosted_default_storage_paths_before_database_init(monkeypatch):
    import main

    monkeypatch.setenv("ACCOUNTIQ_DEPLOYMENT_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "a9c97e5d408e117cefc2aa1566a4519b7ebcf396d806f201d97a93ad6612c7b2")
    monkeypatch.setenv("COOKIE_SECURE", "true")
    monkeypatch.setenv("APP_BASE_URL", "https://accountiq.co.nz")
    monkeypatch.setenv("ACCOUNTIQ_PILOT_MODE", "true")
    monkeypatch.setenv("ACCOUNTIQ_AUTH_DISABLED", "false")
    monkeypatch.setenv("ACCOUNTIQ_DEMO_MODE", "false")
    monkeypatch.setenv("ACCOUNTIQ_E2E_MODE", "false")
    monkeypatch.setenv("ACCOUNTIQ_PAYMENTS_ENABLED", "false")
    monkeypatch.setenv("ACCOUNTIQ_SELF_REGISTRATION_ENABLED", "false")
    monkeypatch.setenv("ACCOUNTIQ_SERVE_LEGACY_FRONTEND", "false")
    monkeypatch.delenv("ACCOUNTIQ_DATA_DIR", raising=False)
    monkeypatch.delenv("ACCOUNTIQ_DB_PATH", raising=False)
    monkeypatch.setattr(main, "init_db", lambda: pytest.fail("database initialization must not run"))

    with pytest.raises(RuntimeError, match="ACCOUNTIQ_DATA_DIR must explicitly name"):
        async with main.lifespan(main.app):
            pass


async def test_password_reset_is_non_enumerating_single_use_and_invalidates_sessions(
    client, fresh_db, monkeypatch
):
    import hashlib
    from urllib.parse import parse_qs, urlsplit

    import aiosqlite
    import auth
    import main as main_module

    monkeypatch.setenv("SMTP_HOST", "smtp.example.invalid")
    monkeypatch.setenv("SMTP_USER", "accountiq@example.invalid")
    monkeypatch.setenv("SMTP_PASSWORD", "test-only-smtp-password")
    monkeypatch.setenv("APP_BASE_URL", "https://accountiq.example")
    monkeypatch.setattr(auth, "SECRET_KEY", "test-secret-key-with-at-least-32-characters")
    sent: list[tuple[str, str]] = []

    async def capture_email(email: str, link: str):
        sent.append((email, link))

    monkeypatch.setattr(auth, "send_password_reset_email", capture_email)
    registered = await _register(client, email="reset@example.invalid", password="old-password")
    assert registered.status_code == 201
    assert (await client.get("/auth/me")).status_code == 200

    known = await client.post(
        "/auth/password-reset/request", data={"email": "RESET@example.invalid"}
    )
    unknown = await client.post(
        "/auth/password-reset/request", data={"email": "missing@example.invalid"}
    )
    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json()
    assert "reset@example.invalid" not in known.text
    assert len(sent) == 1
    assert sent[0][0] == "reset@example.invalid"

    token = parse_qs(urlsplit(sent[0][1]).fragment)["token"][0]
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        row = await (await db.execute(
            "SELECT token_hash, expires_at, used_at FROM password_reset_tokens"
        )).fetchone()
    assert row is not None
    assert row[0] == hashlib.sha256(token.encode()).hexdigest()
    assert token not in row[0]
    assert row[2] is None

    confirmed = await client.post(
        "/auth/password-reset/confirm",
        data={"token": token, "new_password": "new-password-123"},
    )
    assert confirmed.status_code == 200
    assert confirmed.json() == {"ok": True}
    assert (await client.get("/auth/me")).status_code == 401

    client.cookies.clear()
    old_login = await _login(client, email="reset@example.invalid", password="old-password")
    new_login = await _login(client, email="reset@example.invalid", password="new-password-123")
    assert old_login.status_code == 401
    assert new_login.status_code == 200

    reused = await client.post(
        "/auth/password-reset/confirm",
        data={"token": token, "new_password": "another-password-123"},
    )
    assert reused.status_code == 400
    assert "invalid or expired" in reused.json()["detail"]


async def test_password_reset_cooldown_and_configuration_gates(client, fresh_db, monkeypatch):
    import auth

    monkeypatch.setenv("SMTP_HOST", "smtp.example.invalid")
    monkeypatch.setenv("SMTP_USER", "accountiq@example.invalid")
    monkeypatch.setenv("SMTP_PASSWORD", "test-only-smtp-password")
    monkeypatch.setenv("APP_BASE_URL", "https://accountiq.example")
    monkeypatch.setattr(auth, "SECRET_KEY", "test-secret-key-with-at-least-32-characters")
    sent: list[str] = []

    async def capture_email(email: str, _link: str):
        sent.append(email)

    monkeypatch.setattr(auth, "send_password_reset_email", capture_email)
    await _register(client, email="cooldown@example.invalid")
    first = await client.post(
        "/auth/password-reset/request", data={"email": "cooldown@example.invalid"}
    )
    second = await client.post(
        "/auth/password-reset/request", data={"email": "cooldown@example.invalid"}
    )
    assert first.json() == second.json()
    assert sent == ["cooldown@example.invalid"]
    assert (await client.get("/auth/config")).json() == {"password_reset_available": True}

    monkeypatch.setenv("APP_BASE_URL", "http://accountiq.example")
    assert (await client.get("/auth/config")).json() == {"password_reset_available": False}


async def test_password_reset_rejects_expired_tokens(client, fresh_db, monkeypatch):
    import hashlib
    import time

    import aiosqlite
    import main as main_module

    await _register(client, email="expired-reset@example.invalid")
    async with aiosqlite.connect(main_module.DB_PATH) as db:
        user_id = (await (await db.execute(
            "SELECT id FROM users WHERE email=?", ("expired-reset@example.invalid",)
        )).fetchone())[0]
        token = "x" * 48
        await db.execute(
            "INSERT INTO password_reset_tokens (user_id, token_hash, expires_at, created_at) "
            "VALUES (?, ?, ?, ?)",
            (user_id, hashlib.sha256(token.encode()).hexdigest(), int(time.time()) - 1, int(time.time()) - 3601),
        )
        await db.commit()

    response = await client.post(
        "/auth/password-reset/confirm",
        data={"token": token, "new_password": "new-password-123"},
    )
    assert response.status_code == 400
    assert "invalid or expired" in response.json()["detail"]
