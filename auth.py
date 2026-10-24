
import sqlite3
import hashlib
import secrets
from pathlib import Path
from datetime import datetime, timedelta, timezone

AUTH_DB = Path(__file__).parent / "auth.db"


def get_auth_connection():
    return sqlite3.connect(AUTH_DB, timeout=10)


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600_000
    )

    return salt.hex() + ":" + password_hash.hex()


def verify_password(password, stored_hash):
    try:
        salt_hex, expected_hash = stored_hash.split(":")
        salt = bytes.fromhex(salt_hex)

        actual_hash = hash_password(password, salt)
        return secrets.compare_digest(actual_hash, stored_hash)
    except (ValueError, TypeError):
        return False


def create_auth_database():
    with get_auth_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
            )
        """)

        # Store persistent login sessions
        conn.execute("""
            CREATE TABLE IF NOT EXISTS login_sessions (
                token_hash TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                expires_at TEXT NOT NULL
            )
        """)


def create_user(username, password, role):
    if role not in ("admin", "manager", "staff"):
        raise ValueError("Invalid role")

    with get_auth_connection() as conn:
        conn.execute("""
            INSERT INTO users
            (username, password_hash, role)
            VALUES (?, ?, ?)
        """, (
            username,
            hash_password(password),
            role
        ))


def authenticate(username, password):
    with get_auth_connection() as conn:
        conn.row_factory = sqlite3.Row

        user = conn.execute("""
            SELECT username, password_hash, role
            FROM users
            WHERE username = ?
              AND active = 1
        """, (username,)).fetchone()

    if user and verify_password(
        password,
        user["password_hash"]
    ):
        return {
            "username": user["username"],
            "role": user["role"]
        }

    return None

# Create a persistent login session lasting 12 hours
def create_login_session(username):
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    expires_at = (
        datetime.now(timezone.utc) + timedelta(hours=12)
    ).isoformat()

    with get_auth_connection() as conn:
        conn.execute("""
            INSERT INTO login_sessions
            (token_hash, username, expires_at)
            VALUES (?, ?, ?)
        """, (token_hash, username, expires_at))

    return token


# Restore an employee's login using a session token
def validate_login_session(token):
    if not token or not isinstance(token, str):
        return None

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    with get_auth_connection() as conn:
        conn.row_factory = sqlite3.Row

        session = conn.execute("""
            SELECT
                users.username,
                users.role,
                login_sessions.expires_at
            FROM login_sessions
            JOIN users
                ON users.username = login_sessions.username
            WHERE login_sessions.token_hash = ?
              AND users.active = 1
        """, (token_hash,)).fetchone()

    if session is None:
        return None

    try:
        expiration = datetime.fromisoformat(session["expires_at"])
    except (ValueError, TypeError):
        return None

    if expiration.tzinfo is None:
        return None

    if datetime.now(timezone.utc) >= expiration:
        revoke_login_session(token)
        return None

    return {
        "username": session["username"],
        "role": session["role"]
    }


# Invalidate a login session when an employee logs out
def revoke_login_session(token):
    if not token or not isinstance(token, str):
        return

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    with get_auth_connection() as conn:
        conn.execute("""
            DELETE FROM login_sessions
            WHERE token_hash = ?
        """, (token_hash,))