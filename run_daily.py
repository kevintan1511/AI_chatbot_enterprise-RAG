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
        f"> Cap nhat tu dong hang ngay tu **Hugging Face** & **Kaggle** | Lan cap nhat gan nhat: `{now_vn_iso()}`",
        "",
        "## Thong ke hom nay",
        "",
        f"- **Tong so tai nguyen da loc**: `{len(all_items)}`",
        f"- **Theo nguon**: HF Models `{by_source['HF_MODEL']}` | HF Datasets `{by_source['HF_DATASET']}` | Kaggle Datasets `{by_source['KAGGLE_DATASET']}` | Kaggle Competitions `{by_source['KAGGLE_COMP']}`",
        f"- **Theo dinh huong nghe**: AI Engineer `{by_role['AI_ENGINEER']}` | Data Science `{by_role['DATA_SCIENCE']}` | Data Analyst `{by_role['DATA_ANALYST']}`",
        "",
        "## File loc nhanh cho VS Code",
        "",
        "- [`quick_filter_all.txt`](quick_filter_all.txt): Tong hop ca Hugging Face + Kaggle (1 dong / muc, bam `Ctrl+F` loc ngay).",
        "- [`huggingface/hf_quick_filter.txt`](huggingface/hf_quick_filter.txt): Chi rieng Hugging Face.",
        "- [`kaggle/kaggle_quick_filter.txt`](kaggle/kaggle_quick_filter.txt): Chi rieng Kaggle.",
        f"- Bao cao chi tiet hom nay: [Hugging Face ({today})](huggingface/data/daily/{today}.md) | [Kaggle ({today})](kaggle/data/daily/{today}.md)",
        "",
        "## Chu de dang theo doi (Huong ra san pham ban duoc)",
        "",
        "| Role | Topic | Tu khoa | San pham dau ra cho khach hang |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for role, entries in config["roles"].items():
        for e in entries:
            lines.append(f"| `{role}` | `{e['topic']}` | `{', '.join(e['queries'])}` | {e['product']} |")

    lines.extend(
        [
            "",
            "## Cach chay thu cong tren may",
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
