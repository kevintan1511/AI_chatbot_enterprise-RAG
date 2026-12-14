# AI / Data Science / Data Analyst Daily Radar

> Cập nhật tự động hằng ngày từ **Hugging Face** & **Kaggle** | Lần cập nhật gần nhất: `2026-12-14 15:08:21 ICT`

## Thống kê hôm nay

- **Tổng số tài nguyên đã lọc**: `350`
- **Theo nguồn**: HF Models `115` | HF Datasets `111` | Kaggle Datasets `114` | Kaggle Competitions `10`
- **Theo định hướng nghề**: AI Engineer `135` | Data Science `128` | Data Analyst `87`

## File lọc nhanh cho VS Code

- [`quick_filter_all.txt`](quick_filter_all.txt): Tổng hợp cả Hugging Face + Kaggle (1 dòng / mục, bấm `Ctrl+F` lọc ngay).
- [`huggingface/hf_quick_filter.txt`](huggingface/hf_quick_filter.txt): Chỉ riêng Hugging Face.
- [`kaggle/kaggle_quick_filter.txt`](kaggle/kaggle_quick_filter.txt): Chỉ riêng Kaggle.
- Báo cáo chi tiết hôm nay: [Hugging Face (2026-12-14)](huggingface/data/daily/2026-12-14.md) | [Kaggle (2026-12-14)](kaggle/data/daily/2026-12-14.md)

## Chủ đề đang theo dõi (Hướng ra sản phẩm bán được)

| Role | Topic | Từ khóa | Sản phẩm đầu ra cho khách hàng |
| :--- | :--- | :--- | :--- |
| `AI_ENGINEER` | `rag-chatbot` | `rag, embedding, document-qa` | Chatbot hỏi đáp tài liệu / RAG doanh nghiệp |
| `AI_ENGINEER` | `vietnamese-ai` | `vietnamese, ocr, speech-recognition` | Trích xuất chứng từ OCR & AI tiếng Việt |
| `AI_ENGINEER` | `llm-agent` | `function-calling, agent, lora` | AI Agent tự động hóa & fine-tune nhẹ |
| `DATA_SCIENCE` | `forecasting` | `forecasting, time-series, demand` | Dự báo doanh thu & tồn kho |
| `DATA_SCIENCE` | `fraud-churn-risk` | `fraud, churn, credit-scoring` | Phát hiện gian lận & dự đoán rời bỏ |
| `DATA_SCIENCE` | `recommendation` | `recommendation, recommender` | Hệ thống gợi ý sản phẩm |
| `DATA_ANALYST` | `ecommerce-sales` | `ecommerce, retail, sales` | Dashboard doanh thu & hiệu suất bán hàng |
| `DATA_ANALYST` | `customer-marketing` | `customer-segmentation, marketing, rfm` | Phân khúc khách hàng & tối ưu Marketing ROI |

## Dự án đang triển khai

- [**Web Demo chạy trực tiếp trên GitHub Pages**](https://kevintan1511.github.io/AI_chatbot_enterprise-RAG/) (mã nguồn tại [`docs/index.html`](docs/index.html) — bật trong GitHub *Settings -> Pages -> Branch: `main` / `/docs`*). 
- [**Chatbot Hỏi Đáp Tài Liệu Doanh Nghiệp (Enterprise RAG MVP - Python Flask)**](projects/rag-chatbot/README.md): Nạp tài liệu nội bộ (`.txt`, `.md`, `.csv`, `.json`, `.docx`, `.pdf`), tìm kiếm tiếng Việt có dấu & không dấu, trả lời kèm trích dẫn nguồn và giao diện Web/API (sẵn sàng deploy lên Hugging Face Spaces).

## Cách chạy thủ công trên máy

```bash
pip install -r requirements.txt
python run_daily.py
# Nếu muốn đẩy đồng thời Dataset lên Hugging Face & Kaggle:
python run_daily.py --publish
```
