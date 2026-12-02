# Known Limitations

- There was no source repository, real dataset, approved documentation, credentials, or configured identity provider.
- Seeded operational data is synthetic and must not be used for real decisions.
- The RAG implementation uses document chunk-style lexical retrieval and a mock answer mode; embeddings and a hosted LLM are not configured.
- The copilot executes only predefined read-only SQLite aggregates and does not accept unrestricted SQL.
- The SLA model is a demonstration trained on synthetic labels and has no real-world validation.
- CSV import currently supports order exports and uses INSERT OR IGNORE for duplicate protection.
- Hosted RAG generation is provider-ready, but its live behavior depends on external credentials and network access.
- OpenAI mode is configured locally. Live generation currently cannot succeed until the account has available API credits; the app uses evidence-only fallback.
- Demo authentication uses a fixed demo password and Streamlit session state, not a production identity provider or server-side session service.
- The Streamlit UI is a working MVP rather than a separate production API/frontend deployment.
