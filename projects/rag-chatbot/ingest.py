"""Document loader and overlapping text chunker for enterprise RAG."""

import csv
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile

SUPPORTED_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".docx", ".pdf"}


def _read_docx(path: Path) -> str:
    """Extract paragraph text from a .docx archive without external dependencies."""
    paragraphs: list[str] = []
    with zipfile.ZipFile(path, "r") as zf:
        if "word/document.xml" not in zf.namelist():
            return ""
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    for elem in root.iter():
        if elem.tag.endswith("}p"):
            texts = [t.text for t in elem.iter() if t.tag.endswith("}t") and t.text]
            joined = "".join(texts).strip()
            if joined:
                paragraphs.append(joined)
    return "\n".join(paragraphs)


def _read_csv(path: Path) -> str:
    rows: list[str] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        headers = next(reader, None)
        for row in reader:
            if headers and len(headers) == len(row):
                pairs = [f"{h}: {v}" for h, v in zip(headers, row) if v.strip()]
                rows.append(" | ".join(pairs))
            else:
                rows.append(" | ".join(c.strip() for c in row if c.strip()))
    return "\n".join(rows)


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            f"File PDF '{path.name}' can thu vien 'pypdf'. Hay chay: pip install pypdf"
        ) from exc
    reader = PdfReader(str(path))
    pages = []
    for idx, page in enumerate(reader.pages, start=1):
        txt = (page.extract_text() or "").strip()
        if txt:
            pages.append(f"[Trang {idx}]\n{txt}")
    return "\n\n".join(pages)


def load_document_text(path: Path) -> str:
    """Read raw text from supported file formats (.txt, .md, .csv, .json, .docx, .pdf)."""
    ext = path.suffix.lower()
    if ext in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="ignore")
    if ext == ".json":
        data = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
        return json.dumps(data, indent=2, ensure_ascii=False)
    if ext == ".csv":
        return _read_csv(path)
    if ext == ".docx":
        return _read_docx(path)
    if ext == ".pdf":
        return _read_pdf(path)
    raise ValueError(f"Unsupported file extension: {ext}")


def chunk_text(text: str, chunk_size: int = 550, overlap: int = 100) -> list[str]:
    """Split text into overlapping chunks while respecting paragraph boundaries."""
    cleaned = re.sub(r"\r\n?", "\n", text).strip()
    if not cleaned:
        return []

    paragraphs = [p.strip() for p in re.split(r"\n{2,}", cleaned) if p.strip()]
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if len(para) > chunk_size:
            if current:
                chunks.append(current.strip())
                current = ""
            start = 0
            while start < len(para):
                end = min(start + chunk_size, len(para))
                chunks.append(para[start:end].strip())
                if end == len(para):
                    break
                start = max(0, end - overlap)
            continue

        candidate = f"{current}\n\n{para}".strip() if current else para
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            chunks.append(current.strip())
            tail = current[-overlap:].strip() if overlap and len(current) > overlap else ""
            current = f"{tail}\n\n{para}".strip() if tail else para

    if current.strip():
        chunks.append(current.strip())
    return chunks


def ingest_directory(docs_dir: Path, chunk_size: int = 550, overlap: int = 100) -> tuple[list[dict], list[str]]:
    """Scan docs_dir recursively and return normalized chunk records plus any warnings."""
    records: list[dict] = []
    warnings: list[str] = []
    if not docs_dir.exists():
        return records, [f"Thu muc tai lieu khong ton tai: {docs_dir}"]

    for file_path in sorted(docs_dir.rglob("*")):
        if not file_path.is_file() or file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        try:
            raw_text = load_document_text(file_path)
        except Exception as exc:
            warnings.append(f"{file_path.name}: {exc}")
            continue

        rel_name = str(file_path.relative_to(docs_dir))
        for idx, chunk in enumerate(chunk_text(raw_text, chunk_size=chunk_size, overlap=overlap), start=1):
            records.append(
                {
                    "doc_name": rel_name,
                    "chunk_id": idx,
                    "text": chunk,
                }
            )
    return records, warnings
