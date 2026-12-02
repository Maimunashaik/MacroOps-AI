import hashlib
import os
import sqlite3

DEMO_USERS = {
    "manager": "Operations Manager",
    "fulfillment": "Fulfillment Manager",
    "delivery": "Delivery Operations Manager",
    "regional": "Regional Manager",
    "associate": "Frontline Associate",
}

PAGE_ROLES = {
    "Dashboard": set(DEMO_USERS.values()),
    "Analytics": set(DEMO_USERS.values()),
    "Orders & SLA": set(DEMO_USERS.values()),
    "Exceptions": {"Operations Manager", "Fulfillment Manager", "Regional Manager", "Frontline Associate"},
    "Knowledge Assistant": set(DEMO_USERS.values()),
    "AI Copilot": {"Operations Manager", "Fulfillment Manager", "Delivery Operations Manager", "Regional Manager"},
    "Model Insights": {"Operations Manager", "Fulfillment Manager", "Delivery Operations Manager", "Regional Manager"},
    "Settings": set(DEMO_USERS.values()),
}

def password_hash(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def seed_demo_users(db_path="data/macroops.db"):
    with sqlite3.connect(db_path) as conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
        if "username" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN username TEXT")
        if "password_hash" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")
        demo_password = os.getenv("DEMO_PASSWORD", "macroops-demo")
        for username, role in DEMO_USERS.items():
            conn.execute(
                "INSERT OR IGNORE INTO users(name, role, username, password_hash) VALUES (?, ?, ?, ?)",
                (role, role, username, password_hash(demo_password)),
            )

def authenticate(username, password, db_path="data/macroops.db"):
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT name, role, password_hash FROM users WHERE username=?",
            (username.strip().lower(),),
        ).fetchone()
    if row and row[2] == password_hash(password):
        return {"name": row[0], "role": row[1]}
    return None

def can_access(role, page):
    return page in PAGE_ROLES and role in PAGE_ROLES[page]
