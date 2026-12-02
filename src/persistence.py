import sqlite3
from datetime import datetime, timezone
import json

DB_PATH = "data/macroops.db"

def log_audit(actor, action, details):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO audit_logs(actor, action, details, created_at) VALUES (?, ?, ?, ?)",
            (actor, action, details, datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )

def create_chat_session(username, title="Operations question"):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "INSERT INTO chat_sessions(username, title, created_at) VALUES (?, ?, ?)",
            (username, title, datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )
        return cursor.lastrowid

def add_chat_message(session_id, role, content, sources=None):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO chat_messages(session_id, role, content, sources, created_at) VALUES (?, ?, ?, ?, ?)",
            (session_id, role, content, json.dumps(sources or []),
             datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )

def list_chat_history(username, limit=20):
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute(
            """SELECT m.role, m.content, m.sources, m.created_at
               FROM chat_messages m
               JOIN chat_sessions s ON s.session_id=m.session_id
               WHERE s.username=? ORDER BY m.message_id DESC LIMIT ?""",
            (username, limit),
        ).fetchall()
