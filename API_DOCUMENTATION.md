# API Documentation

The current MVP exposes its features through the Streamlit UI rather than a separate HTTP API.

## Internal service interfaces

| Function | Purpose |
|---|---|
| `src.analytics.kpi.kpis(orders)` | Calculates dashboard metrics from order data |
| `src.rag.retrieval.ingest_text(title, payload, mime_type)` | Ingests text or PDF content |
| `src.rag.retrieval.retrieve(question, limit=3)` | Retrieves relevant knowledge chunks |
| `src.copilot.service.answer(question)` | Returns database evidence and knowledge sources |
| `src.ml.sla_model.train_sla_model(db_path)` | Trains/evaluates a synthetic demonstration model |

All database reads should remain allowlisted and parameterized. The copilot must not accept or generate arbitrary SQL.
