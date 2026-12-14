"""Run both Hugging Face and Kaggle collectors and build unified VS Code + GitHub outputs."""

from collections import Counter
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from common import load_topics, now_vn_iso, today_vn, write_quick_filter
from huggingface.fetch_hf import collect_huggingface
from kaggle.fetch_kaggle import collect_kaggle


def build_readme(all_items: list[dict]) -> None:
    """Update root README.md with daily stats, topic roadmap, and VS Code filter guide."""
    config = load_topics(ROOT_DIR)
    by_role = Counter(it["role"] for it in all_items)
    by_source = Counter(it["source"] for it in all_items)
    today = today_vn()

    lines = [
        "# AI / Data Science / Data Analyst Daily Radar",
        "",
        f"> Cập nhật tự động hằng ngày từ **Hugging Face** & **Kaggle** | Lần cập nhật gần nhất: `{now_vn_iso()}`",
        "",
        "## Thống kê hôm nay",
        "",
        f"- **Tổng số tài nguyên đã lọc**: `{len(all_items)}`",
        f"- **Theo nguồn**: HF Models `{by_source['HF_MODEL']}` | HF Datasets `{by_source['HF_DATASET']}` | Kaggle Datasets `{by_source['KAGGLE_DATASET']}` | Kaggle Competitions `{by_source['KAGGLE_COMP']}`",
        f"- **Theo định hướng nghề**: AI Engineer `{by_role['AI_ENGINEER']}` | Data Science `{by_role['DATA_SCIENCE']}` | Data Analyst `{by_role['DATA_ANALYST']}`",
        "",
        "## File lọc nhanh cho VS Code",
        "",
        "- [`quick_filter_all.txt`](quick_filter_all.txt): Tổng hợp cả Hugging Face + Kaggle (1 dòng / mục, bấm `Ctrl+F` lọc ngay).",
        "- [`huggingface/hf_quick_filter.txt`](huggingface/hf_quick_filter.txt): Chỉ riêng Hugging Face.",
        "- [`kaggle/kaggle_quick_filter.txt`](kaggle/kaggle_quick_filter.txt): Chỉ riêng Kaggle.",
        f"- Báo cáo chi tiết hôm nay: [Hugging Face ({today})](huggingface/data/daily/{today}.md) | [Kaggle ({today})](kaggle/data/daily/{today}.md)",
        "",
        "## Chủ đề đang theo dõi (Hướng ra sản phẩm bán được)",
        "",
        "| Role | Topic | Từ khóa | Sản phẩm đầu ra cho khách hàng |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for role, entries in config["roles"].items():
        for e in entries:
            lines.append(f"| `{role}` | `{e['topic']}` | `{', '.join(e['queries'])}` | {e['product']} |")

    lines.extend(
        [
            "",
            "## Dự án đang triển khai",
            "",
            "- [**Chatbot Hỏi Đáp Tài Liệu Doanh Nghiệp (Enterprise RAG MVP)**](projects/rag-chatbot/README.md): Nạp tài liệu nội bộ (`.txt`, `.md`, `.csv`, `.json`, `.docx`, `.pdf`), tìm kiếm tiếng Việt có dấu & không dấu, trả lời kèm trích dẫn nguồn và giao diện Web/API.",
            "",
            "## Cách chạy thủ công trên máy",
            "",
            "```bash",
            "pip install -r requirements.txt",
            "python run_daily.py",
            "```",
        ]
    )
    (ROOT_DIR / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    """Collect data from both platforms and generate unified summaries."""
    hf_items = collect_huggingface()
    kg_items = collect_kaggle()
    all_items = sorted(hf_items + kg_items, key=lambda x: (x["role"], x["source"], -x["downloads"]))
    write_quick_filter(ROOT_DIR / "quick_filter_all.txt", "ALL SOURCES QUICK FILTER (HF + KAGGLE)", all_items)
    build_readme(all_items)
    print(f"[Daily Radar] Done! Total unified items: {len(all_items)}")


if __name__ == "__main__":
    main()
