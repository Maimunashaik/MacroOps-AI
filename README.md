# MacroOps AI

MacroOps AI is a synthetic-data demonstration platform for fulfillment and last-mile operations intelligence. It provides an operational dashboard, order/SLA monitoring, exception workflow, knowledge retrieval, an evidence-based copilot, and an explicitly labeled demonstration SLA risk model.

> The seed records and documents are synthetic. They are not real company data or official SOPs.

## Quick start

```powershell
py -3.12 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL shown by Streamlit.

## Demo users

Use username `manager`, `fulfillment`, `delivery`, `regional`, or `associate` with password `macroops-demo`.

## Tests

```powershell
.\\.venv\\Scripts\\python.exe -m pytest -q
```

## Main modules

- Dashboard: database-derived KPIs and charts
- Orders & SLA: search, filters, detail, SLA highlighting
- Exceptions: list, assignment, status, resolution notes
- Knowledge Assistant: PDF/text ingestion and lexical retrieval in mock mode
- AI Copilot: restricted database evidence and retrieved sources
- Model Insights: clearly labeled demonstration logistic-regression pipeline
