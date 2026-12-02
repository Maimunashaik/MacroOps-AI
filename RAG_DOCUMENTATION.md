# RAG Documentation

The implementation supports PDF and text upload, extraction, and document records. Text is retrievable by repeated-term scoring.

Mock answer behavior uses the most relevant retrieved document text and identifies the document title and section. It does not invent missing SOP rules.

For production RAG, add approved document metadata, embedding generation, a persistent vector store, strict chunk provenance, reranking, and an OpenAI-compatible or enterprise-hosted generator.
Set `LLM_PROVIDER=openai-compatible`, `OPENAI_API_KEY`, `OPENAI_MODEL`, and optionally `OPENAI_BASE_URL` to enable the provider. The provider answers only from retrieved context and remains unavailable safely when credentials are missing.
