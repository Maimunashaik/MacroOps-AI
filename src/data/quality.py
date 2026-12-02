import sqlite3
import pandas as pd


REQUIRED_ORDER_COLUMNS = {
    "order_id", "customer_ref", "store_id", "order_datetime", "order_status",
    "item_count", "promised_time", "sla_status",
}

def validate_orders(frame):
    missing_columns = sorted(REQUIRED_ORDER_COLUMNS - set(frame.columns))
    duplicate_ids = int(frame["order_id"].duplicated().sum()) if "order_id" in frame else 0
    missing_values = int(frame.isna().sum().sum())
    invalid_item_counts = 0
    if "item_count" in frame:
        numeric = pd.to_numeric(frame["item_count"], errors="coerce")
        invalid_item_counts = int(((numeric.isna()) | (numeric < 0)).sum())
    invalid_dates = 0
    if "order_datetime" in frame:
        invalid_dates = int(pd.to_datetime(frame["order_datetime"], errors="coerce", format="ISO8601").isna().sum())

    return {
        "row_count": len(frame),
        "missing_columns": missing_columns,
        "duplicate_order_ids": duplicate_ids,
        "missing_values": missing_values,
        "invalid_item_counts": invalid_item_counts,
        "invalid_order_dates": invalid_dates,
        "passed": not (missing_columns or duplicate_ids or missing_values or invalid_item_counts or invalid_dates),
    }

def quality_report(db_path="data/macroops.db"):
    with sqlite3.connect(db_path) as conn:
        orders = pd.read_sql_query("SELECT * FROM orders", conn)
        exceptions = pd.read_sql_query("SELECT * FROM exceptions", conn)
        inventory = pd.read_sql_query("SELECT * FROM inventory", conn)
    order_report = validate_orders(orders)
    return {
        "orders": order_report,
        "exception_duplicates": int(exceptions["exception_id"].duplicated().sum()) if not exceptions.empty else 0,
        "inventory_rows": len(inventory),
        "inventory_missing_values": int(inventory.isna().sum().sum()) if not inventory.empty else 0,
    }

def import_orders_csv(csv_bytes, db_path="data/macroops.db"):
    frame = pd.read_csv(pd.io.common.BytesIO(csv_bytes))
    report = validate_orders(frame)
    if not report["passed"]:
        return {"imported": 0, "report": report}

    frame["order_datetime"] = pd.to_datetime(frame["order_datetime"], errors="raise")
    frame["promised_time"] = pd.to_datetime(frame["promised_time"], errors="raise")
    if "actual_delivery_time" in frame:
        frame["actual_delivery_time"] = pd.to_datetime(frame["actual_delivery_time"], errors="coerce")

    records = []
    for row in frame.itertuples(index=False):
        actual = getattr(row, "actual_delivery_time", None)
        actual_text = actual.isoformat(timespec="seconds") if hasattr(actual, "isoformat") else (str(actual) if pd.notna(actual) else None)
        records.append((
            str(row.order_id), str(row.customer_ref), str(row.store_id),
            row.order_datetime.isoformat(timespec="seconds"), str(row.order_status),
            int(row.item_count), getattr(row, "picking_start", None),
            getattr(row, "picking_end", None), getattr(row, "rider_id", None),
            int(getattr(row, "rider_available", 0) or 0),
            float(getattr(row, "delivery_distance_km", 0) or 0),
            row.promised_time.isoformat(timespec="seconds"),
            actual_text,
            str(row.sla_status),
        ))

    with sqlite3.connect(db_path) as conn:
        conn.executemany(
            """INSERT OR IGNORE INTO orders(
                 order_id, customer_ref, store_id, order_datetime, order_status,
                 item_count, picking_start, picking_end, rider_id, rider_available,
                 delivery_distance_km, promised_time, actual_delivery_time, sla_status
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            records,
        )
        imported = conn.total_changes
    report["imported"] = imported
    return {"imported": imported, "report": report}
