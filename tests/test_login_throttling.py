import asyncio
import sqlite3
import time
from types import SimpleNamespace

import aiosqlite
import pytest

import auth
import db


async def sign_in(client, email, password="wrong-password"):
    return await client.post("/auth/login", data={"email": email, "password": password})


async def test_login_limit_normalises_email_and_resets_after_success(client, fresh_db, monkeypatch):
    monkeypatch.setattr(auth, "LOGIN_ATTEMPT_LIMIT", 2)
    await client.post("/auth/register", data={"email": "owner@example.invalid", "password": "correcthorse"})
    assert (await sign_in(client, " OWNER@example.invalid ")).status_code == 401
    assert (await sign_in(client, "owner@example.invalid", "correcthorse")).status_code == 200
    assert (await sign_in(client, "owner@example.invalid")).status_code == 401
    assert (await sign_in(client, "owner@example.invalid")).status_code == 401
    limited = await sign_in(client, "owner@example.invalid", "correcthorse")
    assert limited.status_code == 429
    assert 1 <= int(limited.headers["Retry-After"]) <= auth.LOGIN_WINDOW_SECONDS


async def test_unknown_accounts_are_checked_and_limited_without_storing_email(client, fresh_db, monkeypatch):
    checked = []
    monkeypatch.setattr(auth, "LOGIN_ATTEMPT_LIMIT", 2)
    monkeypatch.setattr(auth, "verify_password", lambda password, hashed: checked.append(hashed) or False)
    for _ in range(2):
        assert (await sign_in(client, "missing@example.invalid")).status_code == 401
    assert checked == [auth._DUMMY_PASSWORD_HASH] * 2
    assert (await sign_in(client, "missing@example.invalid")).status_code == 429
    async with aiosqlite.connect(db.DB_PATH) as connection:
        async with connection.execute("SELECT account_key FROM login_attempt_windows") as cursor:
            keys = [row[0] for row in await cursor.fetchall()]
    assert len(keys) == 2
    assert all(len(key) == 64 and "@" not in key for key in keys)


async def test_login_reservations_are_atomic_and_expire(client, fresh_db, monkeypatch):
    monkeypatch.setattr(auth, "LOGIN_ATTEMPT_LIMIT", 3)
    monkeypatch.setattr(auth, "verify_password", lambda *_: False)
    monkeypatch.setattr(auth, "time", SimpleNamespace(time=lambda: 1000))
    responses = await asyncio.gather(*(sign_in(client, "race@example.invalid") for _ in range(12)))
    assert sorted(response.status_code for response in responses) == [401] * 3 + [429] * 9
    monkeypatch.setattr(auth, "time", SimpleNamespace(time=lambda: 1000 + auth.LOGIN_WINDOW_SECONDS))
    assert (await sign_in(client, "race@example.invalid")).status_code == 401


async def test_global_limit_bounds_random_addresses_and_expires(client, fresh_db, monkeypatch):
    monkeypatch.setattr(auth, "LOGIN_GLOBAL_LIMIT", 2)
    monkeypatch.setattr(auth, "verify_password", lambda *_: False)
    monkeypatch.setattr(auth, "time", SimpleNamespace(time=lambda: 1000))
    for email in ("one@example.invalid", "two@example.invalid"):
        assert (await sign_in(client, email)).status_code == 401
    limited = await sign_in(client, "three@example.invalid")
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) == auth.LOGIN_GLOBAL_WINDOW_SECONDS
    monkeypatch.setattr(auth, "time", SimpleNamespace(time=lambda: 1000 + auth.LOGIN_GLOBAL_WINDOW_SECONDS))
    assert (await sign_in(client, "three@example.invalid")).status_code == 401


async def test_registration_and_login_share_password_length_limit(client, fresh_db):
    credentials = {"email": "length@example.invalid", "password": "x" * 1025}
    assert (await client.post("/auth/register", data=credentials)).status_code == 422
    assert (await client.post("/auth/login", data=credentials)).status_code == 422


def test_startup_removes_only_expired_login_counters(tmp_path, monkeypatch):
    path = tmp_path / "login.db"
    monkeypatch.setattr(db, "DB_PATH", path)
    db.init_db()
    with sqlite3.connect(path) as connection:
        connection.executemany(
            "INSERT INTO login_attempt_windows VALUES (?, ?, ?)",
            [("expired", 1, int(time.time()) - 1), ("active", 1, int(time.time()) + 600)],
        )
    db.init_db()
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT account_key FROM login_attempt_windows").fetchall() == [("active",)]
