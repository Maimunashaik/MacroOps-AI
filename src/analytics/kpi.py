import sqlite3
import pandas as pd

def kpis(orders: pd.DataFrame, db_path="data/macroops.db"):
    total = len(orders)
    completed = int((orders["order_status"] == "Delivered").sum()) if not orders.empty else 0
    delayed = int(orders["sla_status"].isin(["Breached", "At Risk"]).sum()) if not orders.empty else 0
    breaches = int((orders["sla_status"] == "Breached").sum()) if not orders.empty else 0
    on_time = int((orders["sla_status"] == "On Time").sum()) if not orders.empty else 0
    with sqlite3.connect(db_path) as conn:
        inventory = pd.read_sql_query("SELECT stock_on_hand, stock_reserved FROM inventory", conn)
        exceptions = pd.read_sql_query("SELECT status FROM exceptions", conn)
    if not inventory.empty:
        accurate = ((inventory["stock_on_hand"] - inventory["stock_reserved"]) >= 0).mean() * 100
    else:
        accurate = 0.0
    return {
        "total_orders": total,
        "completed_orders": completed,
        "pending_orders": int(orders["order_status"].isin(["Pending", "Preparing", "Out for Delivery"]).sum()) if not orders.empty else 0,
        "delayed_orders": delayed,
        "sla_breach_rate": (breaches / total * 100) if total else 0.0,
        "on_time_delivery_rate": (on_time / completed * 100) if completed else 0.0,
        "inventory_accuracy": float(accurate),
        "picking_productivity": (completed / max(8, len(orders)) * 60) if total else 0.0,
        "stockout_frequency": int((inventory["stock_on_hand"] <= 0).sum()) if not inventory.empty else 0,
        "active_exceptions": int(exceptions["status"].isin(["Open", "Investigating"]).sum()) if not exceptions.empty else 0,
    }
