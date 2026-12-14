"""RAG answer engine supporting both external OpenAI-compatible LLM and local extractive fallback."""

import os
from pathlib import Path
import re
import time
import requests

from ingest import ingest_directory
from retriever import LocalVectorIndex, tokenize

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DOCS_DIR = BASE_DIR / "docs_sample"
DEFAULT_STORE_DIR = BASE_DIR / "vector_store"


def load_local_env() -> None:
    """Load optional .env configuration for external LLM API."""
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def _extractive_answer(question: str, hits: list[dict]) -> str:
    """Build a concise grounded Vietnamese answer directly from top matching sentences."""
    q_tokens = set(tokenize(question))
    top_score = hits[0]["score"]
    relevant_hits = [h for h in hits if h["score"] >= top_score * 0.6]
    scored_lines: list[tuple[float, str, str]] = []

    for hit in relevant_hits:
        cite = f"[{hit['doc_name']} #doan-{hit['chunk_id']}]"
        for line in hit["text"].splitlines():
            clean = line.strip()
            if len(clean) < 8 or clean.startswith("# "):
                continue
            line_tokens = set(tokenize(clean))
            overlap = len(q_tokens & line_tokens)
            line_score = hit["score"] * 1.5 + 0.08 * overlap
            scored_lines.append((line_score, clean, cite))

    scored_lines.sort(key=lambda x: -x[0])
    chosen: list[str] = []
    seen_text: set[str] = set()
    for _, clean, cite in scored_lines:
        normalized = re.sub(r"\s+", " ", clean.lstrip("-*# "))
        if normalized in seen_text:
            continue
        seen_text.add(normalized)
        chosen.append(f"- {normalized} {cite}")
        if len(chosen) >= 6:
            break

    if not chosen:
        top = hits[0]
        return f"Thong tin lien quan tim thay trong tai lieu [{top['doc_name']} #doan-{top['chunk_id']}]:\n{top['text']}"

    return "Dua tren tai lieu noi bo da nap, thong tin phu hop nhat la:\n" + "\n".join(chosen)


def _llm_answer(question: str, hits: list[dict], base_url: str, api_key: str, model: str) -> str:
    """Generate a grounded answer via an OpenAI-compatible chat completions endpoint."""
    context_blocks = [
        f"[{h['doc_name']} #doan-{h['chunk_id']} | score={h['score']}]\n{h['text']}"
        for h in hits
    ]
    system_prompt = (
        "Ban la tro ly AI hoi dap tai lieu noi bo doanh nghiep. "
        "Chi tra loi dua tren CONTEXT duoc cung cap ben duoi. "
        "Luon trich dan nguon theo dang [ten_file #doan-X]. "
        "Neu context khong co thong tin, hay noi ro la tai lieu chua de cap, khong duoc tu suy dien."
    )
    user_prompt = f"CONTEXT:\n{'\n\n---\n\n'.join(context_blocks)}\n\nCAU HOI: {question}"

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    resp = requests.post(
        f"{base_url.rstrip('/')}/chat/completions",
        headers=headers,
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.1,
            "max_tokens": 500,
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


class EnterpriseRAG:
    """Stateful RAG service managing ingestion, vector indexing, and grounded QA."""

    def __init__(self, docs_dir: Path = DEFAULT_DOCS_DIR, store_dir: Path = DEFAULT_STORE_DIR):
        load_local_env()
        self.docs_dir = docs_dir
        self.store_dir = store_dir
        self.index = self._load_or_build_index()

    def _load_or_build_index(self) -> LocalVectorIndex:
        if (self.store_dir / "index.json").exists() and (self.store_dir / "vectors.npz").exists():
            return LocalVectorIndex.load(self.store_dir)
        index, _ = self.reindex()
        return index

    def reindex(self) -> tuple[LocalVectorIndex, list[str]]:
        """Re-read all documents in docs_dir and rebuild vector store."""
        chunks, warnings = ingest_directory(self.docs_dir, chunk_size=700, overlap=120)
        self.index = LocalVectorIndex.build(chunks)
        self.index.save(self.store_dir)
        return self.index, warnings

    def list_documents(self) -> list[dict]:
        """Return unique document names and chunk counts currently indexed."""
        counts: dict[str, int] = {}
        for c in self.index.chunks:
            counts[c["doc_name"]] = counts.get(c["doc_name"], 0) + 1
        return [{"doc_name": name, "chunks": n} for name, n in sorted(counts.items())]

    def ask(self, question: str, top_k: int = 4, min_score: float = 0.16, mode: str = "auto") -> dict:
        """Answer a question with source citations and hallucination guardrails."""
        t0 = time.perf_counter()
        q = question.strip()
        if not q:
            return {"answer": "Vui long nhap cau hoi.", "citations": [], "mode": "guardrail", "latency_ms": 0}

        hits = self.index.search(q, top_k=top_k)
        if not hits or hits[0]["score"] < min_score:
            latency = int((time.perf_counter() - t0) * 1000)
            return {
                "answer": (
                    "Khong tim thay thong tin phu hop trong bo tai lieu da nap. "
                    "Vui long kiem tra lai tu khoa hoac upload them tai lieu lien quan."
                ),
                "citations": hits,
                "mode": "guardrail",
                "latency_ms": latency,
            }

        base_url = os.getenv("LLM_BASE_URL", "").strip()
        api_key = os.getenv("LLM_API_KEY", "").strip()
        model = os.getenv("LLM_MODEL", "").strip()

        used_mode = "local-extractive"
        if mode != "local" and base_url and model:
            try:
                answer = _llm_answer(q, hits, base_url, api_key, model)
                used_mode = f"llm:{model}"
            except Exception as exc:
                answer = _extractive_answer(q, hits) + f"\n\n(Fallback local vi LLM loi: {exc})"
        else:
            answer = _extractive_answer(q, hits)

        latency = int((time.perf_counter() - t0) * 1000)
        return {
            "answer": answer,
            "citations": hits,
            "mode": used_mode,
            "latency_ms": latency,
        }
