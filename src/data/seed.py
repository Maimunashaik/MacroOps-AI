import random
import sqlite3
import hashlib
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "macroops.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    customer_ref TEXT NOT NULL,
    store_id TEXT NOT NULL,
    order_datetime TEXT NOT NULL,
    order_status TEXT NOT NULL,
    item_count INTEGER NOT NULL,
    picking_start TEXT,
    picking_end TEXT,
    rider_id TEXT,
    rider_available INTEGER,
    delivery_distance_km REAL,
    promised_time TEXT,
    actual_delivery_time TEXT,
    sla_status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS inventory (
    inventory_id INTEGER PRIMARY KEY,
    store_id TEXT NOT NULL,
    sku TEXT NOT NULL,
    stock_on_hand INTEGER NOT NULL,
    stock_reserved INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS picking (
    picking_id INTEGER PRIMARY KEY,
    order_id TEXT NOT NULL,
    picker_id TEXT,
    started_at TEXT,
    completed_at TEXT,
    items_picked INTEGER,
    FOREIGN KEY(order_id) REFERENCES orders(order_id)
);
CREATE TABLE IF NOT EXISTS delivery (
    delivery_id INTEGER PRIMARY KEY,
    order_id TEXT NOT NULL,
    rider_id TEXT,
    dispatch_time TEXT,
    delivered_time TEXT,
    distance_km REAL,
    status TEXT,
    FOREIGN KEY(order_id) REFERENCES orders(order_id)
);
CREATE TABLE IF NOT EXISTS exceptions (
    exception_id TEXT PRIMARY KEY,
    order_id TEXT,
    exception_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    description TEXT,
    detected_time TEXT NOT NULL,
    assigned_person TEXT,
    status TEXT NOT NULL,
    resolution_notes TEXT,
    resolved_time TEXT,
    FOREIGN KEY(order_id) REFERENCES orders(order_id)
);
CREATE TABLE IF NOT EXISTS knowledge_documents (
    document_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    source_name TEXT NOT NULL,
    section TEXT,
    text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS prediction_results (
    prediction_id INTEGER PRIMARY KEY,
    order_id TEXT NOT NULL,
    probability REAL NOT NULL,
    risk_level TEXT NOT NULL,
    model_version TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(order_id) REFERENCES orders(order_id)
);
CREATE TABLE IF NOT EXISTS audit_logs (
    audit_id INTEGER PRIMARY KEY,
    actor TEXT,
    action TEXT,
    details TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_sessions (
    session_id INTEGER PRIMARY KEY,
    username TEXT NOT NULL,
    title TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_messages (
    message_id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    sources TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(session_id) REFERENCES chat_sessions(session_id)
);
CREATE TABLE IF NOT EXISTS knowledge_chunks (
    chunk_id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    FOREIGN KEY(document_id) REFERENCES knowledge_documents(document_id)
);
CREATE TABLE IF NOT EXISTS exception_history (
    history_id INTEGER PRIMARY KEY,
    exception_id TEXT NOT NULL,
    action TEXT NOT NULL,
    details TEXT,
    actor TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(exception_id) REFERENCES exceptions(exception_id)
);
"""

def seed_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    exception_columns = {row[1] for row in conn.execute("PRAGMA table_info(exceptions)").fetchall()}
    if "root_cause" not in exception_columns:
        conn.execute("ALTER TABLE exceptions ADD COLUMN root_cause TEXT")
    if conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
        rng = random.Random(2026)
        now = datetime(2026, 12, 2, 18, 0)
        statuses = ["Pending", "Preparing", "Out for Delivery", "Delivered", "Cancelled"]
        for i in range(180):
            order_dt = now - timedelta(minutes=rng.randint(30, 7200))
            status = rng.choices(statuses, weights=[12, 18, 20, 42, 8])[0]
            item_count = rng.randint(1, 16)
            promised = order_dt + timedelta(minutes=rng.randint(35, 75))
            if status == "Delivered":
                actual = promised + timedelta(minutes=rng.randint(-12, 35))
                if actual <= promised:
                    sla = "On Time"
                elif actual <= promised + timedelta(minutes=15):
                    sla = "At Risk"
                else:
                    sla = "Breached"
                picking_end = order_dt + timedelta(minutes=rng.randint(8, 32))
                actual_text = actual.isoformat(timespec="seconds")
            else:
                sla = "Breached" if rng.random() < 0.18 else ("At Risk" if rng.random() < 0.28 else "On Track")
                picking_end = order_dt + timedelta(minutes=rng.randint(8, 35))
                actual_text = None
            conn.execute(
                """INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (f"SYN-{i+1001}", f"CUST-{rng.randint(100,999)}", f"STORE-{rng.randint(1,8):02d}",
                 order_dt.isoformat(timespec="seconds"), status, item_count,
                 (order_dt + timedelta(minutes=2)).isoformat(timespec="seconds"),
                 picking_end.isoformat(timespec="seconds"), f"RID-{rng.randint(1,24):02d}",
                 int(rng.random() > .15), round(rng.uniform(1.2, 18.0), 2),
                 promised.isoformat(timespec="seconds"), actual_text, sla),
            )
            conn.execute(
                "INSERT OR IGNORE INTO inventory(store_id, sku, stock_on_hand, stock_reserved) VALUES (?, ?, ?, ?)",
                (f"STORE-{rng.randint(1,8):02d}", f"SKU-{rng.randint(100,999)}", rng.randint(-2, 100), rng.randint(0,15)),
            )
            conn.execute(
                "INSERT OR IGNORE INTO picking(order_id, picker_id, started_at, completed_at, items_picked) VALUES (?, ?, ?, ?, ?)",
                (f"SYN-{i+1001}", f"PICK-{rng.randint(1,20):02d}",
                 order_dt.isoformat(timespec="seconds"), picking_end.isoformat(timespec="seconds"), item_count),
            )
            conn.execute(
                "INSERT OR IGNORE INTO delivery(order_id, rider_id, dispatch_time, delivered_time, distance_km, status) VALUES (?, ?, ?, ?, ?, ?)",
                (f"SYN-{i+1001}", f"RID-{rng.randint(1,24):02d}",
                 (order_dt + timedelta(minutes=rng.randint(20,45))).isoformat(timespec="seconds"),
                 actual_text, round(rng.uniform(1.2,18.0),2), status),
            )
            if i % 7 == 0:
                exc_type = rng.choice(["Inventory shortage", "Picking delay", "Rider unavailability", "Delivery delay", "SLA breach"])
                severity = rng.choice(["Low", "Medium", "High", "Critical"])
                conn.execute(
                    """INSERT INTO exceptions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (f"EXC-{i+2001}", f"SYN-{i+1001}", exc_type, severity,
                     "Synthetic exception generated for demonstration.", order_dt.isoformat(timespec="seconds"),
                     "Unassigned", rng.choice(["Open", "Investigating"]), None, None),
                )
        conn.execute(
            "INSERT OR IGNORE INTO knowledge_documents(title, source_name, section, text) VALUES (?, ?, ?, ?)",
            ("Synthetic Inventory SOP", "SAMPLE_INVENTORY_SOP.txt", "Discrepancy Review",
             "For discrepancies above 10 units, record the counted and system quantities, isolate affected stock, and escalate to the fulfillment manager for investigation. This is demonstration sample data and not an official company policy."),
        )
        conn.execute(
            "INSERT OR IGNORE INTO knowledge_documents(title, source_name, section, text) VALUES (?, ?, ?, ?)",
            ("Synthetic Rider Procedure", "SAMPLE_RIDER_PROCEDURE.txt", "Rider Unavailability",
             "When a rider is unavailable, check nearby rider availability, reassign from the approved dispatch pool, and log the reassignment. Escalate repeated unavailability to delivery operations. This is demonstration sample data."),
        )
    if conn.execute("SELECT COUNT(*) FROM knowledge_chunks").fetchone()[0] == 0:
        for document_id, title, text in conn.execute(
            "SELECT document_id, title, text FROM knowledge_documents"
        ).fetchall():
            words = text.split()
            for index, start in enumerate(range(0, len(words), 500)):
                chunk = " ".join(words[start:start + 500])
                conn.execute(
                    "INSERT INTO knowledge_chunks(document_id, chunk_index, text) VALUES (?, ?, ?)",
                    (document_id, index, chunk),
                )
    if conn.execute("SELECT COUNT(*) FROM picking").fetchone()[0] == 0:
        for order in conn.execute("SELECT order_id, item_count, picking_start, picking_end, rider_id FROM orders").fetchall():
            order_id, item_count, picking_start, picking_end, rider_id = order
            conn.execute(
                "INSERT INTO picking(order_id, picker_id, started_at, completed_at, items_picked) VALUES (?, ?, ?, ?, ?)",
                (order_id, "PICK-DEMO", picking_start, picking_end, item_count),
            )
            conn.execute(
                "INSERT INTO delivery(order_id, rider_id, dispatch_time, delivered_time, distance_km, status) VALUES (?, ?, ?, ?, ?, ?)",
                (order_id, rider_id or "RID-DEMO", picking_end,
                 conn.execute("SELECT actual_delivery_time FROM orders WHERE order_id=?", (order_id,)).fetchone()[0],
                 5.0, "Synthetic"),
            )
    conn.commit()
    conn.close()
