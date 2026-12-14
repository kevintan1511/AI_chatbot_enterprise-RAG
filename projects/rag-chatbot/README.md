# Enterprise Document QA Chatbot (RAG MVP)

San pham mau cho khach hang doanh nghiep: **Hoi dap tai lieu noi bo (PDF, DOCX, TXT, MD, CSV, JSON) co trich dan nguon**, chong ao giac, ho tro tieng Viet co dau & khong dau.

## Tinh nang chinh
- **Chay ngay khong can GPU hay phi API**: Tich hop bo tim kiem Vector TF-IDF da chieu (ho tro tieng Viet co dau + khong dau) va trich xuat cau tra loi kem `[ten_file #doan-X]`.
- **Nang cap len LLM trong 10 giay**: Chi can dien `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` trong `.env` de ket noi **Ollama (local)**, **OpenAI**, **Gemini** hoac **Hugging Face Router**.
- **Giao dien Web + REST API (`Flask`)**: Upload tai lieu truc tiep, re-index va chat thu ngay tren trinh duyet.

## Cach chay ngay
```bash
cd projects/rag-chatbot
python app.py
```
Sau do mo trinh duyet tai: `http://127.0.0.1:5000`

Hoac hoi nhanh qua terminal:
```bash
python cli.py --ask "Goi Chatbot AI Starter gia bao nhieu?"
```

## Chay kiem thu
```bash
python -m unittest tests/test_rag.py -v
```
