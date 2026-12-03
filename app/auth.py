"""Password and API-key authentication for support users."""

import hashlib
import hmac
import os
import secrets
from typing import Annotated

import psycopg
from dotenv import load_dotenv
from fastapi import Cookie, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg.rows import dict_row

load_dotenv(".env")
DATABASE_URL = os.environ["DATABASE_URL"]
bearer_scheme = HTTPBearer(auto_error=False)

USER_IDS = ["AGENT001", "AGENT002", "AGENT003", "AGENT004", "LEAD001"]
PBKDF2_ITERATIONS = 310_000


def hash_password(password: str) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITERATIONS)
    return f"{PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password without comparing hashes using ordinary equality."""
    try:
        iterations, salt_hex, digest_hex = stored_hash.split("$")
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except ValueError, TypeError:
        return False


def authenticate_password(user_id: str, password: str) -> dict | None:
    """Authenticate an active user against their stored password hash."""
    with psycopg.connect(DATABASE_URL, connect_timeout=5, row_factory=dict_row) as conn:
        user = conn.execute(
            """
            SELECT user_id, full_name, email, user_role, assigned_queue,
                   password_hash
            FROM users
            WHERE user_id = %s AND active = TRUE;
            """,
            (user_id.strip().upper(),),
        ).fetchone()

    if not user or not user["password_hash"]:
        return None

    if not verify_password(password, user["password_hash"]):
        return None

    user.pop("password_hash")
    return dict(user)


def create_session(user_id: str) -> str:
    """Create an eight-hour session; only its SHA-256 hash is stored."""
    token = secrets.token_urlsafe(48)
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
        conn.execute(
            """
            INSERT INTO user_sessions (user_id, session_token_hash, expires_at)
            VALUES (%s, %s, NOW() + INTERVAL '8 hours');
            """,
            (user_id, token_hash),
        )
    return token


def revoke_session(token: str | None) -> None:
    """Invalidate a session token on logout."""
    if not token:
        return

    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
        conn.execute(
            "DELETE FROM user_sessions WHERE session_token_hash = %s;",
            (token_hash,),
        )


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session_token: Annotated[str | None, Cookie()] = None,
) -> dict:
    """Authenticate by browser session cookie or legacy API key."""

    if session_token:
        token_hash = hashlib.sha256(session_token.encode()).hexdigest()
        try:
            with psycopg.connect(
                DATABASE_URL, connect_timeout=5, row_factory=dict_row
            ) as conn:
                user = conn.execute(
                    """
                    SELECT u.user_id, u.full_name, u.email, u.user_role,
                           u.assigned_queue
                    FROM user_sessions s
                    JOIN users u ON u.user_id = s.user_id
                    WHERE s.session_token_hash = %s
                      AND s.expires_at > NOW()
                      AND u.active = TRUE;
                    """,
                    (token_hash,),
                ).fetchone()
        except psycopg.Error as exc:
            raise HTTPException(503, "Authentication service unavailable.") from exc

        if user:
            return dict(user)

    # Retain API-key access for existing integrations and testing.
    supplied_key = credentials.credentials if credentials else None
    matched_user_id = None

    if supplied_key:
        for user_id in USER_IDS:
            expected_key = os.getenv(f"API_KEY_{user_id}")
            if expected_key and secrets.compare_digest(supplied_key, expected_key):
                matched_user_id = user_id

    if matched_user_id:
        try:
            with psycopg.connect(
                DATABASE_URL, connect_timeout=5, row_factory=dict_row
            ) as conn:
                user = conn.execute(
                    """
                    SELECT user_id, full_name, email, user_role, assigned_queue
                    FROM users
                    WHERE user_id = %s AND active = TRUE;
                    """,
                    (matched_user_id,),
                ).fetchone()
        except psycopg.Error as exc:
            raise HTTPException(503, "Authentication service unavailable.") from exc

        if user:
            return dict(user)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Please log in with a valid username and password.",
    )
