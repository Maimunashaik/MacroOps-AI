import sqlite3

SAFE_QUERIES = {
    "counts": """
        SELECT
          (SELECT COUNT(*) FROM orders) AS total_orders,
          (SELECT COUNT(*) FROM orders WHERE sla_status='Breached') AS breached_orders,
          (SELECT COUNT(*) FROM orders WHERE sla_status='At Risk') AS at_risk_orders,
          (SELECT COUNT(*) FROM exceptions WHERE status!='Resolved') AS active_exceptions,
          (SELECT COUNT(*) FROM orders WHERE order_status='Delivered') AS delivered_orders
    """,
    "store_exceptions": """
        SELECT o.store_id, COUNT(*) AS exception_count
        FROM exceptions e JOIN orders o ON o.order_id=e.order_id
        WHERE e.status!='Resolved'
        GROUP BY o.store_id
        ORDER BY exception_count DESC LIMIT 5
    """,
    "exception_reasons": """
        SELECT exception_type, COUNT(*) AS exception_count
        FROM exceptions
        GROUP BY exception_type
        ORDER BY exception_count DESC
    """,
    "delayed_today": """
        SELECT COUNT(*) AS delayed_count
        FROM orders
        WHERE date(order_datetime)=date('2026-12-02')
          AND sla_status IN ('Breached','At Risk')
    """,
    "on_time_rate": """
        SELECT
          COUNT(CASE WHEN sla_status='On Time' THEN 1 END) AS on_time_orders,
          COUNT(CASE WHEN order_status='Delivered' THEN 1 END) AS delivered_orders
        FROM orders
    """,
    "priority_stores": """
        SELECT o.store_id,
               COUNT(CASE WHEN o.sla_status IN ('Breached','At Risk') THEN 1 END) AS risk_orders,
               COUNT(e.exception_id) AS exception_count
        FROM orders o
        LEFT JOIN exceptions e ON e.order_id=o.order_id AND e.status!='Resolved'
        GROUP BY o.store_id
        HAVING risk_orders>0 OR exception_count>0
        ORDER BY (risk_orders*2 + exception_count) DESC
        LIMIT 5
    """,
}

def execute_allowlisted(name):
    if name not in SAFE_QUERIES:
        raise ValueError("Unsupported query")
    with sqlite3.connect("data/macroops.db") as conn:
        cursor = conn.execute(SAFE_QUERIES[name])
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
