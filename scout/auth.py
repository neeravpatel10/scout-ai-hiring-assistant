"""Logins for the web app: two demo accounts, two roles, sessions in the workspace database.

    ananya / demo-recruiter   recruiter        everything
    farhan / demo-manager     hiring_manager   read, compare, notes, stages among new..interview; nothing that
                                               sends, erases, screens, changes a job or touches Gmail
Override the users with SCOUT_USERS in .env, a JSON list: [{"username", "password", "role", "display_name"}].
These are demo passwords for a local classroom app: change them (SCOUT_USERS) before anyone else can reach it, and
set SCOUT_DEMO_LOGINS=0 to hide the one-click demo buttons. Passwords are stored only as salted scrypt hashes."""
import hashlib
import hmac
import json
import os
import secrets
from datetime import datetime, timedelta

from . import storage

ROLES = ("recruiter", "hiring_manager")
MANAGER_STAGES = ("new", "screened", "shortlisted", "interview")
SESSION_HOURS = 8
COOKIE = "scout_session"
DEMO = [{"username": "ananya", "password": "demo-recruiter", "role": "recruiter", "display_name": "Ananya (recruiter)"},
        {"username": "farhan", "password": "demo-manager", "role": "hiring_manager",
         "display_name": "Farhan (hiring manager)"}]
TABLES = """
CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, display_name TEXT, role TEXT, salt TEXT, hash TEXT);
CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, username TEXT NOT NULL, expires TEXT NOT NULL);
"""
_SYNCED: set = set()        # database files whose users table matches the config, in this process


def configured() -> list[dict]:
    """The users from SCOUT_USERS (JSON), else the two demo accounts."""
    users = json.loads(os.getenv("SCOUT_USERS") or "null") or DEMO
    for u in users:
        if u.get("role") not in ROLES or not u.get("username") or not u.get("password"):
            raise ValueError(f"SCOUT_USERS: every user needs a username, a password and a role in {ROLES}")
    return users


def _hash(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()


def _db():
    """A connection with the auth tables; the users table is (re)written from the config once per process."""
    db = storage.connect()
    db.executescript(TABLES)
    if storage.db_path() not in _SYNCED:
        users = configured()
        db.execute("DELETE FROM users")
        for u in users:
            salt = secrets.token_bytes(16)
            db.execute("INSERT INTO users VALUES (?,?,?,?,?)", (u["username"].lower(), u.get("display_name") or u["username"],
                                                                 u["role"], salt.hex(), _hash(u["password"], salt)))
        _SYNCED.add(storage.db_path())
    return db


def public(row) -> dict:
    return {"username": row["username"], "display_name": row["display_name"], "role": row["role"]}


def login(username: str, password: str) -> tuple[dict, str] | None:
    """(the user, a new session token), or None for a wrong username or password (same answer for both)."""
    db = _db()
    try:
        row = db.execute("SELECT * FROM users WHERE username = ?", ((username or "").strip().lower(),)).fetchone()
        given = _hash(password or "", bytes.fromhex(row["salt"]) if row else b"no-such-user-salt")
        if row is None or not hmac.compare_digest(given, row["hash"]):
            return None
        token = secrets.token_urlsafe(32)
        expires = (datetime.now() + timedelta(hours=SESSION_HOURS)).isoformat(timespec="seconds")
        db.execute("INSERT INTO sessions VALUES (?,?,?)", (token, row["username"], expires))
        return public(row), token
    finally:
        db.close()


def user_for(token: str | None) -> dict | None:
    """The logged-in user for a session token, or None (no token, unknown, expired: expired ones are deleted)."""
    if not token:
        return None
    db = _db()
    try:
        db.execute("DELETE FROM sessions WHERE expires < ?", (datetime.now().isoformat(timespec="seconds"),))
        row = db.execute("SELECT u.* FROM sessions s JOIN users u ON u.username = s.username WHERE s.token = ?",
                         (token,)).fetchone()
        return public(row) if row else None
    finally:
        db.close()


def logout(token: str | None) -> None:
    db = _db()
    try:
        db.execute("DELETE FROM sessions WHERE token = ?", (token or "",))
    finally:
        db.close()


def demo_logins_shown() -> bool:
    return os.getenv("SCOUT_DEMO_LOGINS", "1") != "0"
