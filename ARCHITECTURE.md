# Architecture

MacroOps AI uses a modular Streamlit monolith:

- `app.py`: UI navigation and workflows
- `src/data`: SQLite schema and synthetic seed data
- `src/analytics`: shared KPI calculations
- `src/rag`: text/PDF ingestion and lexical retrieval
- `src/copilot`: predefined read-only evidence queries and source grounding
- `src/ml`: demonstration SLA prediction
- `tests`: focused unit and integration tests

The browser UI reads SQLite directly in this MVP. The database is the source for all displayed operational metrics. No dashboard KPI is hardcoded.

## Data flow

Operational data -> SQLite -> analytics/KPI service -> dashboard

Knowledge document -> text extraction -> chunking -> SQLite retrieval -> source-grounded response

Order features -> synthetic training data -> logistic regression -> labeled risk result
