import json
import os
from urllib import request, error
from dotenv import load_dotenv

load_dotenv()

def generate_answer(question, chunks):
    provider = os.getenv("LLM_PROVIDER", "mock").lower()
    if provider not in {"openai", "openai-compatible"}:
        return {
            "answer": chunks[0]["text"] if chunks else None,
            "mode": "mock",
            "note": "Retrieval-only mock mode; no hosted LLM was configured.",
        }

    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    if not api_key:
        return {"answer": None, "mode": "mock", "note": "OPENAI_API_KEY is not configured."}

    context = "\n\n".join(
        f"Source: {chunk['title']} | Section: {chunk['section']}\n{chunk['text']}"
        for chunk in chunks
    )
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Answer only from the supplied approved context. If unsupported, say the knowledge base does not contain the answer. Distinguish facts from recommendations."},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
        "temperature": 0,
    }
    req = request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=20) as response:
            body = json.loads(response.read().decode("utf-8"))
        return {
            "answer": body["choices"][0]["message"]["content"],
            "mode": "openai-compatible",
            "note": "Generated from retrieved approved context.",
        }
    except Exception as exc:
        if isinstance(exc, error.HTTPError):
            if exc.code == 429:
                note = "Hosted provider unavailable: account quota exhausted (HTTP 429)."
            else:
                note = f"Hosted provider unavailable: HTTP {exc.code}."
        else:
            note = f"Hosted provider unavailable: {type(exc).__name__}"
        return {"answer": None, "mode": "mock", "note": note}

def generate_copilot_answer(question, evidence, sources=None):
    provider = os.getenv("LLM_PROVIDER", "mock").lower()
    if provider not in {"openai", "openai-compatible"}:
        return {"answer": evidence, "mode": "mock", "note": "Grounded demo mode; no hosted LLM was configured."}

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return {"answer": evidence, "mode": "mock", "note": "OPENAI_API_KEY is not configured."}

    source_text = "\n".join(f"- {source}" for source in (sources or []))
    payload = {
        "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "messages": [
            {
                "role": "system",
                "content": (
                    "Use only the supplied operational evidence and sources. "
                    "Clearly distinguish facts, assumptions, and recommendations. "
                    "Do not invent metrics or policies. Keep recommendations investigatory "
                    "and require human approval for consequential actions."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Operational evidence:\n{evidence}\n\n"
                    f"Sources:\n{source_text or 'No RAG sources retrieved.'}\n\n"
                    f"Question:\n{question}"
                ),
            },
        ],
        "temperature": 0,
    }
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    req = request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=20) as response:
            body = json.loads(response.read().decode("utf-8"))
        return {
            "answer": body["choices"][0]["message"]["content"],
            "mode": "openai",
            "note": "Generated from database evidence and retrieved sources.",
        }
    except Exception as exc:
        if isinstance(exc, error.HTTPError):
            if exc.code == 429:
                provider_note = "Hosted provider unavailable: account quota exhausted (HTTP 429)."
            else:
                provider_note = f"Hosted provider unavailable: HTTP {exc.code}."
        else:
            provider_note = f"Hosted provider unavailable: {type(exc).__name__}"
        return {
            "answer": evidence,
            "mode": "mock",
            "note": provider_note + " Evidence-only fallback used.",
        }
