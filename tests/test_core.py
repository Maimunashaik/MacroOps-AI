import sqlite3
from datetime import datetime, timezone

import pandas as pd

from src.analytics.kpi import kpis
from src.copilot.service import answer
from src.data.seed import seed_database
from src.rag.retrieval import retrieve
from src.ml.sla_model import train_sla_model
from src.data.quality import validate_orders
from src.rag.provider import generate_answer


def test_seed_database_and_schema():
    seed_database()
    with sqlite3.connect("data/macroops.db") as conn:
        assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 180
        tables = {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )}
    assert {"orders", "inventory", "picking", "delivery", "exceptions",
            "knowledge_documents", "prediction_results", "audit_logs"} <= tables


def test_kpi_calculations():
    seed_database()
    frame = pd.DataFrame([
        {"order_status": "Delivered", "sla_status": "On Time"},
        {"order_status": "Delivered", "sla_status": "Breached"},
        {"order_status": "Pending", "sla_status": "At Risk"},
    ])
    values = kpis(frame)
    assert values["total_orders"] == 3
    assert values["completed_orders"] == 2
    assert values["delayed_orders"] == 2
    assert abs(values["sla_breach_rate"] - (100 / 3)) < 0.000001
    assert values["on_time_delivery_rate"] == 50.0


def test_rag_does_not_return_unrelated_content():
    seed_database()
    assert retrieve("procedure for inventory discrepancy above ten units")
    assert not retrieve("quantum astrophysics recipe")


def test_rag_rider_and_inventory_sources_are_distinct():
    seed_database()
    inventory = retrieve("inventory discrepancy above 10 units")
    rider = retrieve("what should happen when a rider is unavailable")
    assert inventory
    assert rider
    assert "inventory" in inventory[0]["title"].lower()
    assert "rider" in rider[0]["title"].lower()
    assert "chunk_index" in inventory[0]


def test_copilot_uses_database_evidence():
    seed_database()
    result = answer("How many orders are delayed today?")
    assert "synthetic" in result["answer"].lower()
    assert "SLA" in result["answer"]


def test_copilot_requires_no_sql_from_user():
    seed_database()
    result = answer("DELETE FROM orders")
    assert "Evidence available" in result["answer"]


def test_sla_model_reports_labeled_synthetic_metrics():
    seed_database()
    result = train_sla_model()
    assert set(("precision", "recall", "f1", "roc_auc", "confusion_matrix")) <= set(result)


def test_order_validation_rejects_duplicates_missing_fields_and_bad_dates():
    frame = pd.DataFrame([
        {
            "order_id": "SYN-1",
            "customer_ref": "CUST-1",
            "store_id": "STORE-1",
            "order_datetime": "not-a-date",
            "order_status": "Pending",
            "item_count": -1,
            "promised_time": "2026-12-02T18:00:00",
            "sla_status": "On Track",
        },
        {
            "order_id": "SYN-1",
            "customer_ref": "CUST-2",
            "store_id": "STORE-2",
            "order_datetime": "2026-12-02T17:00:00",
            "order_status": "Delivered",
            "item_count": 2,
            "promised_time": "2026-12-02T18:00:00",
            "sla_status": "On Time",
        },
    ])
    report = validate_orders(frame)
    assert not report["passed"]
    assert report["duplicate_order_ids"] == 1
    assert report["invalid_item_counts"] == 1
    assert report["invalid_order_dates"] == 1


def test_rag_provider_mock_mode_is_safe(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    chunks = [{"title": "Sample SOP", "section": "Test", "text": "Approved sample text."}]
    result = generate_answer("What is the rule?", chunks)
    assert result["mode"] == "mock"
    assert result["answer"] == "Approved sample text."


def test_exception_search_update_and_history_schema():
    seed_database()
    with sqlite3.connect("data/macroops.db") as conn:
        exception = conn.execute(
            "SELECT exception_id, exception_type, status FROM exceptions LIMIT 1"
        ).fetchone()
        assert exception is not None
        exception_id = exception[0]
        conn.execute(
            "UPDATE exceptions SET assigned_person=?, status=?, resolution_notes=?, root_cause=?, resolved_time=? WHERE exception_id=?",
            ("Test Reviewer", "Resolved", "Test resolution", "Test supported cause",
             datetime.now(timezone.utc).isoformat(timespec="seconds"), exception_id),
        )
        conn.execute(
            "INSERT INTO exception_history(exception_id, action, details, actor, created_at) VALUES (?, ?, ?, ?, ?)",
            (exception_id, "resolved", "Test resolution", "Test Reviewer",
             datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )
        conn.commit()
        updated = conn.execute(
            "SELECT assigned_person, status, resolution_notes, root_cause FROM exceptions WHERE exception_id=?",
            (exception_id,),
        ).fetchone()
        history_count = conn.execute(
            "SELECT COUNT(*) FROM exception_history WHERE exception_id=?", (exception_id,)
        ).fetchone()[0]
    assert updated == ("Test Reviewer", "Resolved", "Test resolution", "Test supported cause")
    assert history_count >= 1


def test_copilot_on_time_and_priority_answers():
    seed_database()
    on_time = answer("What is the on-time delivery rate?")
    priority = answer("Which operational area needs attention first?")
    assert "on-time metric" in on_time["answer"].lower()
    assert "highest composite attention stores" in priority["answer"].lower()
    assert "synthetic" in priority["answer"].lower()
