---
title: Enterprise RAG Chatbot
emoji: 🤖
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
---

# Chatbot Hỏi Đáp Tài Liệu Doanh Nghiệp (Enterprise RAG MVP)

Sản phẩm mẫu cho khách hàng doanh nghiệp: **Hỏi đáp tài liệu nội bộ (PDF, DOCX, TXT, MD, CSV, JSON) có trích dẫn nguồn**, chống ảo giác, hỗ trợ tiếng Việt có dấu và không dấu.

## Tính năng chính
- **Chạy ngay không cần GPU hay phí API**: Tích hợp bộ tìm kiếm Vector TF-IDF + N-gram (hỗ trợ tiếng Việt có dấu & không dấu) và trích xuất câu trả lời kèm `[ten_file #doan-X]`.
- **Nâng cấp lên LLM trong 10 giây**: Chỉ cần điền `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` trong `.env` để kết nối **Ollama (local)**, **OpenAI**, **Gemini** hoặc **Hugging Face Router**.
- **Giao diện Web + REST API (`Flask`)**: Tải lên tài liệu trực tiếp, re-index và chat thử ngay trên trình duyệt.

## Cách chạy ngay
```bash
cd projects/rag-chatbot
python app.py
```
Sau đó mở trình duyệt tại: `http://127.0.0.1:5000`

Hoặc hỏi nhanh qua terminal:
```bash
python cli.py --ask "Gói Chatbot AI Starter giá bao nhiêu?"
```

## Chạy kiểm thử
```bash
python -m unittest tests/test_rag.py -v
```
