"""Flask Web UI and REST API for the Enterprise Document QA (RAG) Chatbot."""

import os
from pathlib import Path
from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename

from ingest import SUPPORTED_EXTENSIONS
from rag_engine import DEFAULT_DOCS_DIR, DEFAULT_STORE_DIR, EnterpriseRAG

app = Flask(__name__)
rag = EnterpriseRAG(docs_dir=DEFAULT_DOCS_DIR, store_dir=DEFAULT_STORE_DIR)


@app.get("/")
def home():
    return render_template("index.html", docs=rag.list_documents())


@app.get("/health")
def health():
    docs = rag.list_documents()
    return jsonify({"status": "ok", "documents": len(docs), "chunks": len(rag.index.chunks)})


@app.get("/api/docs")
def get_docs():
    return jsonify({"documents": rag.list_documents(), "total_chunks": len(rag.index.chunks)})


@app.post("/api/ingest")
def api_ingest():
    uploaded = request.files.get("file")
    saved_name = None
    if uploaded and uploaded.filename:
        safe_name = secure_filename(uploaded.filename)
        if Path(safe_name).suffix.lower() not in SUPPORTED_EXTENSIONS:
            return jsonify({"error": f"Dinh dang khong ho tro. Ho tro: {sorted(SUPPORTED_EXTENSIONS)}"}), 400
        DEFAULT_DOCS_DIR.mkdir(parents=True, exist_ok=True)
        uploaded.save(DEFAULT_DOCS_DIR / safe_name)
        saved_name = safe_name

    _, warnings = rag.reindex()
    return jsonify(
        {
            "uploaded": saved_name,
            "documents": rag.list_documents(),
            "total_chunks": len(rag.index.chunks),
            "warnings": warnings,
        }
    )


@app.post("/api/chat")
def api_chat():
    payload = request.get_json(silent=True) or {}
    question = str(payload.get("question") or "")
    top_k = int(payload.get("top_k") or 4)
    mode = str(payload.get("mode") or "auto")
    result = rag.ask(question=question, top_k=top_k, mode=mode)
    return jsonify(result)


if __name__ == "__main__":
    app.run(host=os.getenv("APP_HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")), debug=False)
