"""Run both Hugging Face and Kaggle collectors, build summaries, and optionally publish."""

import argparse
from collections import Counter
import importlib.util
import os
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from common import load_topics, now_vn_iso, today_vn, write_quick_filter


def _load_local_module(module_name: str, file_path: Path):
    """Load a local script directly by file path to avoid shadowing PyPI packages."""
    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module from {file_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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
            "- [**Web Demo chạy trực tiếp trên GitHub Pages**](https://kevintan1511.github.io/AI_chatbot_enterprise-RAG/) (mã nguồn tại [`docs/index.html`](docs/index.html) — bật trong GitHub *Settings -> Pages -> Branch: `main` / `/docs`*). ",
            "- [**Chatbot Hỏi Đáp Tài Liệu Doanh Nghiệp (Enterprise RAG MVP - Python Flask)**](projects/rag-chatbot/README.md): Nạp tài liệu nội bộ (`.txt`, `.md`, `.csv`, `.json`, `.docx`, `.pdf`), tìm kiếm tiếng Việt có dấu & không dấu, trả lời kèm trích dẫn nguồn và giao diện Web/API (sẵn sàng deploy lên Hugging Face Spaces).",
            "",
            "## Cách chạy thủ công trên máy",
            "",
            "```bash",
            "pip install -r requirements.txt",
            "python run_daily.py",
            "# Nếu muốn đẩy đồng thời Dataset lên Hugging Face & Kaggle:",
            "python run_daily.py --publish",
            "```",
        ]
    )
    (ROOT_DIR / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_publishers(deploy_space: bool = False) -> None:
    """Publish collected datasets to Hugging Face and Kaggle if Write credentials are set."""
    pub_hf = _load_local_module("local_publish_hf", ROOT_DIR / "huggingface" / "publish_hf.py")
    pub_kg = _load_local_module("local_publish_kaggle", ROOT_DIR / "kaggle" / "publish_kaggle.py")

    try:
        pub_hf.publish_dataset_to_hf()
    except Exception as exc:
        print(f"[HF Publish] Warning: {exc}")

    if deploy_space:
        try:
            pub_hf.publish_rag_space_to_hf()
        except Exception as exc:
            print(f"[HF Space] Warning: {exc}")

    try:
        pub_kg.publish_dataset_to_kaggle()
    except Exception as exc:
        print(f"[Kaggle Publish] Warning: {exc}")


def main() -> None:
    """Collect data from both platforms, generate summaries, and optionally publish."""
    parser = argparse.ArgumentParser(description="Daily Hugging Face & Kaggle Radar")
    parser.add_argument("--publish", action="store_true", help="Also publish datasets to Hugging Face & Kaggle")
    parser.add_argument("--deploy-space", action="store_true", help="Also deploy RAG Chatbot to Hugging Face Space")
    args = parser.parse_args()

    fetch_hf = _load_local_module("local_fetch_hf", ROOT_DIR / "huggingface" / "fetch_hf.py")
    fetch_kg = _load_local_module("local_fetch_kaggle", ROOT_DIR / "kaggle" / "fetch_kaggle.py")

    hf_items = fetch_hf.collect_huggingface()
    kg_items = fetch_kg.collect_kaggle()
    all_items = sorted(hf_items + kg_items, key=lambda x: (x["role"], x["source"], -x["downloads"]))
    write_quick_filter(ROOT_DIR / "quick_filter_all.txt", "ALL SOURCES QUICK FILTER (HF + KAGGLE)", all_items)
    build_readme(all_items)
    print(f"[Daily Radar] Done! Total unified items: {len(all_items)}")

    if args.publish or os.getenv("PUBLISH_DAILY") == "1":
        run_publishers(deploy_space=args.deploy_space)


if __name__ == "__main__":
    main()
