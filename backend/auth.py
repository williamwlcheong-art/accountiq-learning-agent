"""
Auth routes and dependency for AccountIQ.
Register, login, logout, get_current_user.

Uses PyJWT (HS256) for tokens and pwdlib (Argon2) for password hashing.
Tokens are stored in HTTP-only cookies named 'accountiq_session'.
"""
import os
import secrets
import logging
import hashlib
import hmac
import asyncio
import threading
import time
from datetime import datetime, timedelta, UTC

from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, Form, HTTPException, Response
import aiosqlite
import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from db import get_db
from report_email import password_reset_email_available, send_password_reset_email

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

SECRET_KEY = os.environ.get("SECRET_KEY", "").strip()
ALGORITHM = "HS256"
TOKEN_EXPIRE_DAYS = 7
COOKIE_NAME = "accountiq_session"
COOKIE_MAX_AGE = TOKEN_EXPIRE_DAYS * 24 * 60 * 60  # 604800
COOKIE_SECURE = (
    os.environ.get("COOKIE_SECURE", "true").strip().lower()
    in {"1", "true", "yes", "on"}
)
OWNER_EMAIL = os.environ.get("OWNER_EMAIL", "").strip().lower()
PASSWORD_MIN_LEN = 8
PASSWORD_RESET_TTL_SECONDS = 60 * 60
PASSWORD_RESET_COOLDOWN_SECONDS = 5 * 60
LOGIN_ATTEMPT_LIMIT = 10
LOGIN_WINDOW_SECONDS = 15 * 60
LOGIN_GLOBAL_LIMIT = 300
LOGIN_GLOBAL_WINDOW_SECONDS = 60
# Bound Argon2 memory consumption across password hashing and verification.
_password_work_slots = threading.BoundedSemaphore(4)
_DUMMY_PASSWORD_HASH = "$argon2id$v=19$m=65536,t=3,p=4$FTHDI8Gh58e01kYY81+ECQ$t+adBrigjTf3WrI8TT8CAMmbhx3NLoVvyMEY4PMtA5Y"
DEFAULT_AUTH_BYPASS_EMAIL = "demo@accountiq.local"
_TRUE_ENV_VALUES = {"1", "true", "yes", "on"}

_password_hash = PasswordHash.recommended()

auth_router = APIRouter(prefix="/auth", tags=["auth"])


# ---------------------------------------------------------------------------
# Password + token helpers
# ---------------------------------------------------------------------------

def hash_password(plain: str) -> str:
    return _password_hash.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _password_hash.verify(plain, hashed)
    except Exception:
        return False


def _verify_login_password(plain: str, hashed: str) -> bool:
    with _password_work_slots:
        return verify_password(plain, hashed)


def _hash_password_bounded(plain: str) -> str:
    with _password_work_slots:
        return hash_password(plain)


async def _reserve_window(db, key: str, now: int, limit: int, seconds: int) -> None:
    async with db.execute(
        """INSERT INTO login_attempt_windows (account_key, attempts, expires_at)
           VALUES (?, 1, ?)
           ON CONFLICT(account_key) DO UPDATE SET attempts=attempts+1
           WHERE attempts<? RETURNING attempts""",
        (key, now + seconds, limit),
    ) as cur:
        reserved = await cur.fetchone()
    if not reserved:
        async with db.execute(
            "SELECT expires_at FROM login_attempt_windows WHERE account_key=?", (key,)
        ) as cur:
            window = await cur.fetchone()
        retry_after = max(1, window["expires_at"] - now) if window else seconds
        raise HTTPException(429, "Too many sign-in attempts. Please try again later.",
                            headers={"Retry-After": str(retry_after)})


async def _reserve_login_attempt(db: aiosqlite.Connection, email: str, now: int) -> str:
    """Atomically reserve slots across workers before checking a password."""
    key = hmac.new(SECRET_KEY.encode(), ("login:" + email).encode(), hashlib.sha256).hexdigest()
    global_key = hmac.new(SECRET_KEY.encode(), b"global:login", hashlib.sha256).hexdigest()
    await db.execute("DELETE FROM login_attempt_windows WHERE expires_at<=?", (now,))
    try:
        # The global cap bounds work and storage for attempts using random addresses.
        await _reserve_window(db, global_key, now, LOGIN_GLOBAL_LIMIT, LOGIN_GLOBAL_WINDOW_SECONDS)
        await _reserve_window(db, key, now, LOGIN_ATTEMPT_LIMIT, LOGIN_WINDOW_SECONDS)
    except HTTPException:
        await db.commit()
        raise
    await db.commit()
    return key


def create_access_token(data: dict) -> str:
    if len(SECRET_KEY) < 32:
        raise RuntimeError("SECRET_KEY must contain at least 32 characters before issuing sessions")
    to_encode = dict(data)
    to_encode["exp"] = datetime.now(UTC) + timedelta(days=TOKEN_EXPIRE_DAYS)
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=COOKIE_MAX_AGE,
        secure=COOKIE_SECURE,
        path="/",
    )


def auth_bypass_enabled() -> bool:
    """Return whether local no-login testing is enabled.

    This is intentionally controlled by an explicit environment variable rather
    than piggy-backing on demo mode. Demo mode makes deterministic no-key report
    generation safe; this flag separately controls whether protected routes
    should receive a local test user without a browser session cookie.
    """
    return (
        os.environ.get("ACCOUNTIQ_AUTH_DISABLED", "").strip().lower()
        in _TRUE_ENV_VALUES
    )


async def _get_or_create_auth_bypass_user(db: aiosqlite.Connection) -> dict:
    """Return a deterministic local user for no-login development testing."""
    email = (
        os.environ.get("ACCOUNTIQ_AUTH_BYPASS_EMAIL", DEFAULT_AUTH_BYPASS_EMAIL)
        .strip()
        .lower()
        or DEFAULT_AUTH_BYPASS_EMAIL
    )

    async with db.execute(
        "SELECT id, email, is_admin, created_at FROM users WHERE email=?", (email,)
    ) as cur:
        user = await cur.fetchone()
    if user:
        return dict(user)

    # Give the synthetic account an unusable random password so it cannot be
    # logged into accidentally if auth is later re-enabled.
    hashed = await asyncio.to_thread(_hash_password_bounded, secrets.token_urlsafe(32))
    try:
        await db.execute(
            "INSERT INTO users (email, hashed_pw, is_admin) VALUES (?, ?, 0)",
            (email, hashed),
        )
        await db.commit()
    except Exception as e:
        if "UNIQUE constraint" not in str(e):
            raise

    async with db.execute(
        "SELECT id, email, is_admin, created_at FROM users WHERE email=?", (email,)
    ) as cur:
        user = await cur.fetchone()
    if not user:
        raise HTTPException(500, "Local auth bypass user could not be created")
    return dict(user)


# ---------------------------------------------------------------------------
# Dependency
# ---------------------------------------------------------------------------

async def get_current_user(
    accountiq_session: str | None = Cookie(default=None),
    db: aiosqlite.Connection = Depends(get_db),
) -> dict:
    """Return the authenticated user dict, or raise 401."""
    if auth_bypass_enabled():
        return await _get_or_create_auth_bypass_user(db)

    if not accountiq_session:
        raise HTTPException(401, "Not authenticated")
    if len(SECRET_KEY) < 32:
        raise HTTPException(503, "Authentication is temporarily unavailable")
    try:
        payload = jwt.decode(accountiq_session, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(401, "Invalid token")
    except InvalidTokenError:
        raise HTTPException(401, "Invalid or expired token")
    async with db.execute(
        "SELECT id, email, is_admin, created_at, session_version FROM users WHERE id=?", (user_id,)
    ) as cur:
        user_row = await cur.fetchone()
    if not user_row:
        raise HTTPException(401, "User not found")
    if payload.get("session_version", 1) != user_row["session_version"]:
        raise HTTPException(401, "Session expired. Please sign in again.")
    user = dict(user_row)
    user.pop("session_version", None)
    return user


async def require_admin(
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Return user if admin, else 403. Unauthenticated callers still get 401 (from get_current_user)."""
    if not current_user.get("is_admin"):
        raise HTTPException(403, "Admin access required")
    return current_user


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@auth_router.get("/config")
async def auth_config():
    return {
        "password_reset_available": (
            len(SECRET_KEY) >= 32
            and not auth_bypass_enabled()
            and password_reset_email_available()
        )
    }

@auth_router.post("/register", status_code=201)
async def register(
    response: Response,
    email: str = Form(..., max_length=320),
    password: str = Form(..., max_length=1024),
    db: aiosqlite.Connection = Depends(get_db),
):
    from pilot import pilot_mode_enabled, registration_available
    if pilot_mode_enabled():
        raise HTTPException(403, "Registration is closed for the private operator-run pilot.")
    if not registration_available():
        raise HTTPException(403, "Account creation is not open. Existing users can still sign in.")
    if len(SECRET_KEY) < 32:
        raise HTTPException(503, "Authentication is temporarily unavailable")
    email = email.strip().lower()
    if not email or "@" not in email:
        raise HTTPException(400, "Valid email required")
    if len(password) < PASSWORD_MIN_LEN:
        raise HTTPException(
            400, f"Password must be at least {PASSWORD_MIN_LEN} characters"
        )

    hashed = await asyncio.to_thread(_hash_password_bounded, password)
    try:
        async with db.execute(
            "INSERT INTO users (email, hashed_pw) VALUES (?, ?)",
            (email, hashed),
        ) as cur:
            user_id = cur.lastrowid
        await db.commit()
    except aiosqlite.IntegrityError as e:
        if "UNIQUE constraint" in str(e):
            raise HTTPException(409, "Email already registered") from e
        logger.exception("Database integrity error while registering an account")
        raise HTTPException(500, "An internal error occurred. Please try again.") from e
    except Exception as e:
        logger.exception("Unexpected error while registering an account")
        raise HTTPException(500, "An internal error occurred. Please try again.") from e

    # Promote to admin if registration email matches OWNER_EMAIL (per D-02)
    if OWNER_EMAIL and email == OWNER_EMAIL:
        await db.execute("UPDATE users SET is_admin = 1 WHERE id = ?", (user_id,))
        await db.commit()

    token = create_access_token({"sub": str(user_id), "email": email, "session_version": 1})
    _set_session_cookie(response, token)
    logger.info("Account registration completed")
    return {"id": user_id, "email": email}


@auth_router.post("/login")
async def login(
    response: Response,
    email: str = Form(..., max_length=320),
    password: str = Form(..., max_length=1024),
    db: aiosqlite.Connection = Depends(get_db),
):
    if len(SECRET_KEY) < 32:
        raise HTTPException(503, "Authentication is temporarily unavailable")
    email = email.strip().lower()
    attempt_key = await _reserve_login_attempt(db, email, int(time.time()))
    async with db.execute(
        "SELECT id, email, hashed_pw, session_version FROM users WHERE email=?", (email,)
    ) as cur:
        row = await cur.fetchone()
    verified = await asyncio.to_thread(
        _verify_login_password, password, row["hashed_pw"] if row else _DUMMY_PASSWORD_HASH,
    )
    if not row or not verified:
        logger.info("Account login failed")
        raise HTTPException(401, "Invalid email or password")
    await db.execute("DELETE FROM login_attempt_windows WHERE account_key=?", (attempt_key,))
    await db.commit()
    token = create_access_token({
        "sub": str(row["id"]),
        "email": row["email"],
        "session_version": row["session_version"],
    })
    _set_session_cookie(response, token)
    logger.info("Account login completed")
    return {"id": row["id"], "email": row["email"]}


@auth_router.post("/password-reset/request")
async def request_password_reset(
    background_tasks: BackgroundTasks,
    email: str = Form(..., max_length=320),
    db: aiosqlite.Connection = Depends(get_db),
):
    """Start a reset without revealing whether an account exists."""
    generic_message = "If an account exists, and email delivery is available, you will receive a reset link."
    if (
        len(SECRET_KEY) < 32
        or auth_bypass_enabled()
        or not password_reset_email_available()
    ):
        return {"message": generic_message}

    normalized_email = email.strip().lower()
    now = int(time.time())
    try:
        async with db.execute(
            "SELECT id, email FROM users WHERE email=?", (normalized_email,)
        ) as cur:
            user = await cur.fetchone()
        if not user:
            return {"message": generic_message}

        await db.execute(
            "DELETE FROM password_reset_tokens WHERE expires_at<=? OR used_at IS NOT NULL",
            (now,),
        )
        async with db.execute(
            "SELECT id FROM password_reset_tokens WHERE user_id=? AND used_at IS NULL "
            "AND expires_at>? AND created_at>? LIMIT 1",
            (user["id"], now, now - PASSWORD_RESET_COOLDOWN_SECONDS),
        ) as cur:
            recent_token = await cur.fetchone()
        if recent_token:
            await db.commit()
            return {"message": generic_message}

        await db.execute("DELETE FROM password_reset_tokens WHERE user_id=?", (user["id"],))
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        await db.execute(
            "INSERT INTO password_reset_tokens (user_id, token_hash, expires_at, created_at) "
            "VALUES (?, ?, ?, ?)",
            (user["id"], token_hash, now + PASSWORD_RESET_TTL_SECONDS, now),
        )
        await db.commit()
    except Exception as exc:
        await db.rollback()
        logger.exception("Could not prepare a password reset")
        raise HTTPException(500, "Password reset could not be started. Please try again.") from exc

    app_base_url = os.getenv("APP_BASE_URL", "").strip().rstrip("/")
    reset_link = f"{app_base_url}/reset-password#token={raw_token}"
    background_tasks.add_task(send_password_reset_email, user["email"], reset_link)
    return {"message": generic_message}


@auth_router.post("/password-reset/confirm")
async def confirm_password_reset(
    token: str = Form(..., min_length=32, max_length=256),
    new_password: str = Form(..., min_length=PASSWORD_MIN_LEN, max_length=1024),
    db: aiosqlite.Connection = Depends(get_db),
):
    if len(SECRET_KEY) < 32:
        raise HTTPException(503, "Authentication is temporarily unavailable")
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = int(time.time())
    try:
        # Check eligibility before spending hash work. Consume the token with
        # the atomic update below after hashing, using a fresh expiry check.
        async with db.execute(
            "SELECT 1 FROM password_reset_tokens WHERE token_hash=? AND used_at IS NULL AND expires_at>?",
            (token_hash, now),
        ) as cur:
            eligible = await cur.fetchone()
        if not eligible:
            raise HTTPException(400, "This password reset link is invalid or expired.")
        hashed_password = await asyncio.to_thread(_hash_password_bounded, new_password)
        now = int(time.time())
        async with db.execute(
            "UPDATE password_reset_tokens SET used_at=? "
            "WHERE token_hash=? AND used_at IS NULL AND expires_at>? RETURNING user_id",
            (now, token_hash, now),
        ) as cur:
            reset = await cur.fetchone()
        if not reset:
            await db.rollback()
            raise HTTPException(400, "This password reset link is invalid or expired.")

        await db.execute(
            "UPDATE users SET hashed_pw=?, session_version=session_version+1 WHERE id=?",
            (hashed_password, reset["user_id"]),
        )
        await db.execute(
            "DELETE FROM password_reset_tokens WHERE user_id=?", (reset["user_id"],)
        )
        await db.commit()
    except HTTPException:
        raise
    except Exception as exc:
        await db.rollback()
        logger.exception("Could not complete a password reset")
        raise HTTPException(500, "Password reset could not be completed. Please try again.") from exc
    return {"ok": True}


@auth_router.post("/logout")
async def logout(response: Response):
    # Overwrite the cookie with Max-Age=0 to clear it
    response.set_cookie(
        key=COOKIE_NAME,
        value="",
        httponly=True,
        samesite="lax",
        max_age=0,
        secure=COOKIE_SECURE,
        path="/",
    )
    return {"ok": True}


@auth_router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    return current_user
