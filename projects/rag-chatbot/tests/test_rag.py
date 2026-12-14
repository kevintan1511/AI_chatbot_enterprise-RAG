"""Unit and integration tests for Enterprise RAG Chatbot."""

from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import app
from ingest import chunk_text, load_document_text
from rag_engine import EnterpriseRAG


class TestEnterpriseRAG(unittest.TestCase):
    def test_chunk_text_overlap(self):
        text = "\n\n".join([f"Doan van thu {i} " + ("x" * 180) for i in range(5)])
        chunks = chunk_text(text, chunk_size=300, overlap=50)
        self.assertGreaterEqual(len(chunks), 3)

    def test_docx_extraction_without_external_lib(self):
        with tempfile.TemporaryDirectory() as tmp:
            docx_path = Path(tmp) / "hop_dong.docx"
            xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>Thoi han hop dong la 24 thang.</w:t></w:r></w:p></w:body>'
                '</w:document>'
            )
            with zipfile.ZipFile(docx_path, "w") as zf:
                zf.writestr("word/document.xml", xml)
            extracted = load_document_text(docx_path)
            self.assertIn("Thoi han hop dong la 24 thang.", extracted)

    def test_vietnamese_accented_and_unaccented_retrieval(self):
        with tempfile.TemporaryDirectory() as tmp:
            rag = EnterpriseRAG(docs_dir=ROOT / "docs_sample", store_dir=Path(tmp))
            res_acc = rag.ask("Nhân viên chính thức có bao nhiêu ngày phép năm?")
            self.assertIn("12 ngày phép năm", res_acc["answer"])
            self.assertGreaterEqual(len(res_acc["citations"]), 1)

            res_no_acc = rag.ask("goi starter gia bao nhieu tien")
            self.assertIn("8.000.000", res_no_acc["answer"])

    def test_out_of_scope_guardrail(self):
        with tempfile.TemporaryDirectory() as tmp:
            rag = EnterpriseRAG(docs_dir=ROOT / "docs_sample", store_dir=Path(tmp))
            res = rag.ask("Cong thuc nau pho bo truyen thong gom nhung gi?")
            self.assertEqual(res["mode"], "guardrail")

    def test_flask_endpoints(self):
        client = app.test_client()
        health = client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.get_json()["status"], "ok")

        chat = client.post("/api/chat", json={"question": "bao hanh phan cung bao lau"})
        self.assertEqual(chat.status_code, 200)
        body = chat.get_json()
        self.assertIn("12 tháng", body["answer"])


if __name__ == "__main__":
    unittest.main()
