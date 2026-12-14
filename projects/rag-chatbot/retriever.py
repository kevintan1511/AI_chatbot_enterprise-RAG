"""Accent-tolerant Vietnamese & English TF-IDF vector retriever backed by NumPy."""

import json
import math
from pathlib import Path
import re
import unicodedata
import numpy as np

TOKEN_RE = re.compile(r"[0-9a-zA-Z\u00C0-\u1EF9]+")

# Pure grammatical filler words (both accented & plain) so out-of-scope queries do not false-match
STOPWORDS = {
    "la", "là", "cua", "của", "va", "và", "nhung", "những", "cac", "các",
    "gi", "gì", "thi", "thì", "ma", "mà", "boi", "bởi", "nhu", "như",
    "voi", "với", "trong", "tai", "tại", "day", "đây", "do", "đó", "nay", "này",
    "gom", "gồm", "the", "is", "are", "was", "were", "and", "or", "of", "to", "in", "for",
}


def strip_accents(text: str) -> str:
    """Remove Vietnamese/Latin diacritics so unaccented queries also match accented docs."""
    normalized = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")


def tokenize(text: str) -> list[str]:
    """Produce original lowercased and accent-stripped tokens excluding filler stopwords."""
    low = text.lower()
    raw_tokens = TOKEN_RE.findall(low)
    tokens: list[str] = []
    for tok in raw_tokens:
        plain = strip_accents(tok)
        if tok in STOPWORDS or plain in STOPWORDS or len(plain) < 2:
            continue
        tokens.append(tok)
        if plain != tok:
            tokens.append(plain)
    plain_seq = [strip_accents(t) for t in raw_tokens if strip_accents(t) not in STOPWORDS and len(strip_accents(t)) >= 2]
    for a, b in zip(plain_seq, plain_seq[1:]):
        tokens.append(f"{a}_{b}")
    return tokens


class LocalVectorIndex:
    """Persistent TF-IDF cosine-similarity index for RAG chunks."""

    def __init__(self, chunks: list[dict], vocab: dict[str, int], idf: np.ndarray, matrix: np.ndarray):
        self.chunks = chunks
        self.vocab = vocab
        self.idf = idf
        self.matrix = matrix

    @classmethod
    def build(cls, chunks: list[dict]) -> "LocalVectorIndex":
        """Build TF-IDF matrix from ingested document chunks."""
        if not chunks:
            return cls([], {}, np.zeros((0,), dtype=np.float32), np.zeros((0, 0), dtype=np.float32))

        tokenized_docs = [tokenize(c["text"] + " " + c["doc_name"]) for c in chunks]
        df: dict[str, int] = {}
        for toks in tokenized_docs:
            for term in set(toks):
                df[term] = df.get(term, 0) + 1

        vocab = {term: idx for idx, term in enumerate(sorted(df.keys()))}
        n_docs = len(chunks)
        n_terms = len(vocab)
        idf = np.zeros(n_terms, dtype=np.float32)
        for term, idx in vocab.items():
            idf[idx] = math.log((1.0 + n_docs) / (1.0 + df[term])) + 1.0

        matrix = np.zeros((n_docs, n_terms), dtype=np.float32)
        for row_idx, toks in enumerate(tokenized_docs):
            counts: dict[int, int] = {}
            for tok in toks:
                col_idx = vocab.get(tok)
                if col_idx is not None:
                    counts[col_idx] = counts.get(col_idx, 0) + 1
            for col_idx, cnt in counts.items():
                matrix[row_idx, col_idx] = (1.0 + math.log(cnt)) * idf[col_idx]
            norm = float(np.linalg.norm(matrix[row_idx]))
            if norm > 0:
                matrix[row_idx] /= norm

        return cls(chunks, vocab, idf, matrix)

    def save(self, store_dir: Path) -> None:
        """Persist index metadata and normalized TF-IDF matrix to disk."""
        store_dir.mkdir(parents=True, exist_ok=True)
        meta = {"chunks": self.chunks, "vocab": self.vocab}
        (store_dir / "index.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        np.savez_compressed(store_dir / "vectors.npz", idf=self.idf, matrix=self.matrix)

    @classmethod
    def load(cls, store_dir: Path) -> "LocalVectorIndex":
        """Load a persisted vector index from disk."""
        meta = json.loads((store_dir / "index.json").read_text(encoding="utf-8"))
        arrays = np.load(store_dir / "vectors.npz")
        return cls(meta["chunks"], meta["vocab"], arrays["idf"], arrays["matrix"])

    def search(self, query: str, top_k: int = 4) -> list[dict]:
        """Return top_k chunks ranked by cosine similarity."""
        if not self.chunks or self.matrix.shape[0] == 0:
            return []

        toks = tokenize(query)
        if not toks:
            return []

        q_vec = np.zeros(len(self.vocab), dtype=np.float32)
        counts: dict[int, int] = {}
        for tok in toks:
            col_idx = self.vocab.get(tok)
            if col_idx is not None:
                counts[col_idx] = counts.get(col_idx, 0) + 1
        if not counts:
            return []

        for col_idx, cnt in counts.items():
            q_vec[col_idx] = (1.0 + math.log(cnt)) * self.idf[col_idx]
        norm = float(np.linalg.norm(q_vec))
        if norm == 0:
            return []
        q_vec /= norm

        scores = self.matrix @ q_vec
        top_indices = np.argsort(-scores)[:top_k]
        results: list[dict] = []
        for idx in top_indices:
            score = float(scores[idx])
            if score <= 0:
                continue
            chunk = self.chunks[int(idx)]
            results.append(
                {
                    "doc_name": chunk["doc_name"],
                    "chunk_id": chunk["chunk_id"],
                    "text": chunk["text"],
                    "score": round(score, 4),
                }
            )
        return results
