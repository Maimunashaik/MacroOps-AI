# Deployment Guide

## Local run

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py --server.port 8501
```

## Streamlit Community Cloud or a container platform

Use Python 3.12, `requirements.txt`, and `app.py`.

Set secrets from `.env.example` only if an external provider is added. The default application runs in mock/local mode.

Run database migration setup:

```powershell
python migrate.py
```

## Before production

- Replace SQLite demo storage with managed PostgreSQL or another approved database.
- Add authentication and role authorization.
- Replace lexical retrieval with embeddings and a vector store.
- Configure an approved LLM provider.
- Run migrations and backup procedures.
- Deploy over HTTPS.
