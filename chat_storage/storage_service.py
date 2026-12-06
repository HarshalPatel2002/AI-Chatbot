"""SQLite persistence for accounts and conversation history.

* Conversations are stored as JSON (bytes are base64-wrapped). Pickle is never loaded at runtime.
* Only the thread being written is re-serialised, so cost does not grow with total history.
* Passwords use PBKDF2-HMAC-SHA256; legacy 120k-iteration hashes are upgraded transparently on login.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import sqlite3
import time
import uuid

from core.log import get_logger
from core.paths import data_dir

log = get_logger(__name__)

STORAGE_DIR = data_dir()
DB_FILE = STORAGE_DIR / "chatbot.db"

PBKDF2_ITERATIONS = 600_000
LEGACY_ITERATIONS = 120_000
MIN_PASSWORD_LEN = 8
MAX_PASSWORD_LEN = 256
MAX_FAILED_LOGINS = 5
LOCKOUT_SECONDS = 900
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_SCHEMA_READY: set[str] = set()


def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS threads (
            thread_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            title TEXT NOT NULL,
            position INTEGER NOT NULL,
            updated_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_threads_user ON threads(user_id, position);
        CREATE TABLE IF NOT EXISTS thread_data (
            thread_id TEXT PRIMARY KEY,
            messages_json TEXT NOT NULL,
            FOREIGN KEY(thread_id) REFERENCES threads(thread_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS login_attempts (
            email TEXT NOT NULL,
            ts REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_login_attempts ON login_attempts(email, ts);
        """
    )


def _connect() -> sqlite3.Connection:
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_FILE), check_same_thread=False, timeout=15)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    key = str(DB_FILE)
    if key not in _SCHEMA_READY:
        _ensure_schema(conn)
        conn.commit()
        _SCHEMA_READY.add(key)
    return conn


# ---------------------------------------------------------------- JSON message codec
def _encode(obj):
    if isinstance(obj, (bytes, bytearray)):
        return {"__bytes__": base64.b64encode(bytes(obj)).decode("ascii")}
    raise TypeError(f"Cannot serialise {type(obj).__name__}")


def _decode(obj):
    if len(obj) == 1 and "__bytes__" in obj:
        return base64.b64decode(obj["__bytes__"])
    return obj


def dumps_messages(messages) -> str:
    return json.dumps(messages, default=_encode, separators=(",", ":"))


def loads_messages(raw: str):
    return json.loads(raw, object_hook=_decode)


# ---------------------------------------------------------------- passwords
def _hash_password(password: str, salt: bytes | None = None, iterations: int | None = None) -> str:
    salt = salt or os.urandom(16)
    iterations = iterations or PBKDF2_ITERATIONS
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${dk.hex()}"


def _verify_password(password: str, stored_hash: str) -> tuple[bool, bool]:
    """Return (is_valid, needs_upgrade)."""
    try:
        if stored_hash.startswith("pbkdf2_sha256$"):
            _, iterations_s, salt_hex, dk_hex = stored_hash.split("$")
            iterations = int(iterations_s)
        else:  # legacy "salt:hash" format
            salt_hex, dk_hex = stored_hash.split(":", 1)
            iterations = LEGACY_ITERATIONS
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), iterations)
        ok = hmac.compare_digest(dk.hex(), dk_hex)
        return ok, ok and iterations < PBKDF2_ITERATIONS
    except Exception:
        return False, False


# ---------------------------------------------------------------- accounts
def register_user(email: str, password: str) -> tuple[bool, str]:
    email_clean = (email or "").strip().lower()
    if len(email_clean) > 254 or not _EMAIL_RE.match(email_clean):
        return False, "Enter a valid email address."
    if not (MIN_PASSWORD_LEN <= len(password or "") <= MAX_PASSWORD_LEN):
        return False, f"Password must be {MIN_PASSWORD_LEN}-{MAX_PASSWORD_LEN} characters."
    user_id = uuid.uuid4().hex[:24]
    conn = _connect()
    try:
        conn.execute(
            "INSERT INTO users (user_id, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (user_id, email_clean, _hash_password(password), time.time()),
        )
        conn.commit()
        return True, user_id
    except sqlite3.IntegrityError:
        return False, "Unable to create an account with those details. Try signing in instead."
    finally:
        conn.close()


def _is_locked(conn: sqlite3.Connection, email: str) -> bool:
    cutoff = time.time() - LOCKOUT_SECONDS
    conn.execute("DELETE FROM login_attempts WHERE ts < ?", (cutoff,))
    (count,) = conn.execute("SELECT COUNT(*) FROM login_attempts WHERE email = ? AND ts >= ?", (email, cutoff)).fetchone()
    return count >= MAX_FAILED_LOGINS


def authenticate_user(email: str, password: str) -> tuple[bool, dict | str]:
    email_clean = (email or "").strip().lower()
    generic = "Invalid email or password."
    if len(password or "") > MAX_PASSWORD_LEN or len(email_clean) > 254:
        return False, generic
    conn = _connect()
    try:
        if _is_locked(conn, email_clean):
            conn.commit()
            return False, "Too many failed attempts. Please wait a few minutes and try again."
        row = conn.execute(
            "SELECT user_id, email, password_hash FROM users WHERE email = ?", (email_clean,)
        ).fetchone()
        if row:
            ok, upgrade = _verify_password(password, row[2])
        else:
            _hash_password(password, b"\x00" * 16)  # equalise timing so unknown emails are not distinguishable
            ok, upgrade = False, False
        if not ok:
            conn.execute("INSERT INTO login_attempts (email, ts) VALUES (?, ?)", (email_clean, time.time()))
            conn.commit()
            return False, generic
        conn.execute("DELETE FROM login_attempts WHERE email = ?", (email_clean,))
        if upgrade:
            conn.execute("UPDATE users SET password_hash = ? WHERE user_id = ?", (_hash_password(password), row[0]))
        conn.commit()
        return True, {"user_id": row[0], "email": row[1]}
    finally:
        conn.close()


# ---------------------------------------------------------------- history
def load_history(user_id: str):
    """Return (chat_threads, chat_titles, thread_histories) for one user. A corrupt thread never hides the others."""
    conn = _connect()
    try:
        rows = conn.execute(
            """
            SELECT t.thread_id, t.title, d.messages_json
            FROM threads t LEFT JOIN thread_data d ON t.thread_id = d.thread_id
            WHERE t.user_id = ? ORDER BY t.position ASC
            """,
            (user_id,),
        ).fetchall()
    except sqlite3.Error:
        log.exception("Could not read chat history.")
        return [], {}, {}
    finally:
        conn.close()

    chat_threads, chat_titles, thread_histories = [], {}, {}
    for tid, title, raw in rows:
        chat_threads.append(tid)
        chat_titles[tid] = title
        try:
            thread_histories[tid] = loads_messages(raw) if raw else []
        except Exception:
            log.exception("Thread %s could not be decoded; showing it empty.", tid)
            thread_histories[tid] = []
    return chat_threads, chat_titles, thread_histories


def save_history(chat_threads, chat_titles, thread_histories, user_id: str, only_thread: str | None = None):
    """Upsert titles/ordering for all threads, and message bodies for `only_thread` (or all when None)."""
    conn = _connect()
    try:
        now = time.time()
        with conn:
            for pos, tid in enumerate(chat_threads):
                owner = conn.execute("SELECT user_id FROM threads WHERE thread_id = ?", (tid,)).fetchone()
                if owner and owner[0] != user_id:
                    log.warning("Refusing to overwrite a thread owned by another user.")
                    continue
                conn.execute(
                    """
                    INSERT INTO threads (thread_id, user_id, title, position, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(thread_id) DO UPDATE SET
                        title = excluded.title, position = excluded.position, updated_at = excluded.updated_at
                    """,
                    (tid, user_id, chat_titles.get(tid, "New Chat"), pos, now),
                )
                if only_thread is None or tid == only_thread:
                    conn.execute(
                        """
                        INSERT INTO thread_data (thread_id, messages_json) VALUES (?, ?)
                        ON CONFLICT(thread_id) DO UPDATE SET messages_json = excluded.messages_json
                        """,
                        (tid, dumps_messages(thread_histories.get(tid, []))),
                    )
    finally:
        conn.close()


def delete_thread_from_disk(thread_id, chat_threads, chat_titles, thread_histories, user_id: str):
    """Delete a thread from memory and SQLite (thread_data is removed by ON DELETE CASCADE)."""
    if thread_id in chat_threads:
        chat_threads.remove(thread_id)
    chat_titles.pop(thread_id, None)
    thread_histories.pop(thread_id, None)
    conn = _connect()
    try:
        with conn:
            conn.execute("DELETE FROM threads WHERE thread_id = ? AND user_id = ?", (thread_id, user_id))
    finally:
        conn.close()
