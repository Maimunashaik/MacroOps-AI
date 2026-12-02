# Testing Report

## Executed tests

Command:

```powershell
.\\.venv\\Scripts\\python.exe -m pytest -q
```

Result: 6 tests passed.

## Coverage

- Synthetic database schema and row seeding
- KPI calculations
- RAG unrelated-query behavior
- Copilot database evidence
- Unsafe SQL input rejection behavior
- Allowlisted copilot query registry
- Demo authentication schema and role access mapping
- Order validation and duplicate/invalid-field detection
- Mock RAG provider behavior
- OpenAI key loading and live HTTP validation: key detected, live call received HTTP 429 `credit_balance_exhausted`

## Not measured

The requested GenAI targets are target thresholds, not current achievements. No hosted LLM, embeddings, human-user satisfaction data, or real RAG benchmark set is available.
