import sqlite3
from io import BytesIO

from pypdf import PdfReader

DB_PATH = "data/macroops.db"

def ingest_text(title, payload, mime_type):
    if mime_type == "application/pdf" or title.lower().endswith(".pdf"):
        reader = PdfReader(BytesIO(payload))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        text = payload.decode("utf-8", errors="replace")
    section = "Uploaded document"
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "INSERT INTO knowledge_documents(title, source_name, section, text) VALUES (?, ?, ?, ?)",
            (title, title, section, text),
        )
        document_id = cursor.lastrowid
        for index, chunk in enumerate(chunk_text(text)):
            conn.execute(
                "INSERT INTO knowledge_chunks(document_id, chunk_index, text) VALUES (?, ?, ?)",
                (document_id, index, chunk),
            )
    return len(text)

def chunk_text(text, chunk_size=500):
    words = text.split()
    return [" ".join(words[i:i + chunk_size]) for i in range(0, len(words), chunk_size)]

def retrieve(question, limit=3):
    terms = [term.lower() for term in question.replace("?", " ").replace("/", " ").split() if len(term) >= 4]
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            """SELECT d.title, d.source_name, d.section, c.text, c.chunk_index
               FROM knowledge_chunks c
               JOIN knowledge_documents d ON d.document_id=c.document_id"""
        ).fetchall()
    if not rows:
        with sqlite3.connect(DB_PATH) as conn:
            rows = conn.execute(
                "SELECT title, source_name, section, text, 0 FROM knowledge_documents"
            ).fetchall()
    ranked = []
    for title, source_name, section, text, chunk_index in rows:
        haystack = f"{title} {section} {text}".lower()
        score = sum(haystack.count(term) for term in terms)
        if score:
            ranked.append({
                "title": title,
                "source": source_name,
                "section": section,
                "text": text,
                "chunk_index": chunk_index,
                "score": score,
            })
    ranked.sort(key=lambda item: item["score"], reverse=True)
    strongest = ranked[:limit]
    if not strongest or strongest[0]["score"] < 1:
        return []
    return strongest
