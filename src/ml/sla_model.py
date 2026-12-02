import sqlite3
from datetime import datetime, timezone

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

def train_sla_model(db_path="data/macroops.db"):
    with sqlite3.connect(db_path) as conn:
        frame = pd.read_sql_query(
            "SELECT item_count, delivery_distance_km, rider_available, sla_status FROM orders",
            conn,
        )
    if frame.empty:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0, "roc_auc": None}
    frame["target"] = frame["sla_status"].eq("Breached").astype(int)
    features = frame[["item_count", "delivery_distance_km", "rider_available"]].fillna(0)
    target = frame["target"]
    if target.nunique() < 2 or len(frame) < 20:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0, "roc_auc": None}
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.25, random_state=42, stratify=target
    )
    model = Pipeline([
        ("scale", StandardScaler()),
        ("classifier", LogisticRegression(max_iter=500, random_state=42)),
    ])
    model.fit(x_train, y_train)
    predicted = model.predict(x_test)
    probability = model.predict_proba(x_test)[:, 1]
    all_probability = model.predict_proba(features)[:, 1]
    risk_levels = [
        "Low" if value < 0.33 else "Medium" if value < 0.66 else "High"
        for value in all_probability
    ]
    with sqlite3.connect(db_path) as conn:
        order_ids = pd.read_sql_query("SELECT order_id FROM orders", conn)["order_id"].tolist()
        conn.execute("DELETE FROM prediction_results")
        conn.executemany(
            """INSERT INTO prediction_results(order_id, probability, risk_level, model_version, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            [
                (order_id, float(probability), risk_level, "demo-logistic-v1",
                 datetime.now(timezone.utc).isoformat(timespec="seconds"))
                for order_id, probability, risk_level in zip(order_ids, all_probability, risk_levels)
            ],
        )
    return {
        "precision": float(precision_score(y_test, predicted, zero_division=0)),
        "recall": float(recall_score(y_test, predicted, zero_division=0)),
        "f1": float(f1_score(y_test, predicted, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, probability)) if len(set(y_test)) > 1 else None,
        "confusion_matrix": confusion_matrix(y_test, predicted).tolist(),
        "feature_coefficients": dict(zip(
            ["item_count", "delivery_distance_km", "rider_available"],
            model.named_steps["classifier"].coef_[0].tolist(),
        )),
        "model": model,
    }
