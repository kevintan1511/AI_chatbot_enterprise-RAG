"""Publish daily scraped AI/DS/DA resources as a versioned Kaggle Dataset."""

import csv
import json
import os
from pathlib import Path
import shutil
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
KG_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from common import load_env_file, today_vn


def _export_unified_csv(dst_csv: Path) -> int:
    rows = []
    for src in (ROOT_DIR / "huggingface" / "data" / "latest.json", KG_DIR / "data" / "latest.json"):
        if src.exists():
            data = json.loads(src.read_text(encoding="utf-8"))
            rows.extend(data.get("items", []))

    fields = ["role", "source", "topic", "title", "downloads", "score", "tags", "url", "updated_at"]
    with dst_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for item in rows:
            writer.writerow(
                {
                    "role": item.get("role", ""),
                    "source": item.get("source", ""),
                    "topic": item.get("topic", ""),
                    "title": item.get("title", ""),
                    "downloads": item.get("downloads", 0),
                    "score": item.get("score", 0),
                    "tags": ", ".join(item.get("tags", [])),
                    "url": item.get("url", ""),
                    "updated_at": item.get("updated_at", ""),
                }
            )
    return len(rows)


def publish_dataset_to_kaggle() -> str | None:
    """Create or update a Kaggle Dataset with today's AI/DS/DA radar CSV + JSON."""
    load_env_file(KG_DIR / ".env")
    username = os.getenv("KAGGLE_USERNAME", "").strip()
    key = (os.getenv("KAGGLE_KEY") or os.getenv("KAGGLE_API_TOKEN") or "").strip()
    slug = os.getenv("KAGGLE_DATASET_SLUG", "ai-daily-radar").strip() or "ai-daily-radar"

    if not username or not key:
        print("[Kaggle Publish] Skipped: set KAGGLE_USERNAME and KAGGLE_KEY (or KAGGLE_API_TOKEN) in kaggle/.env or Secrets.")
        return None

    os.environ["KAGGLE_USERNAME"] = username
    os.environ["KAGGLE_KEY"] = key

    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()

    bundle = KG_DIR / "publish_bundle"
    if bundle.exists():
        shutil.rmtree(bundle)
    bundle.mkdir(parents=True, exist_ok=True)

    count = _export_unified_csv(bundle / "ai_daily_radar.csv")
    shutil.copy2(ROOT_DIR / "quick_filter_all.txt", bundle / "quick_filter_all.txt")
    shutil.copy2(ROOT_DIR / "README.md", bundle / "README.md")

    dataset_ref = f"{username}/{slug}"
    metadata = {
        "title": "AI Engineer, Data Science & Data Analyst Daily Radar",
        "id": dataset_ref,
        "licenses": [{"name": "CC0-1.0"}],
    }
    (bundle / "dataset-metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    try:
        api.dataset_status(dataset_ref)
        exists = True
    except Exception:
        exists = False

    if exists:
        api.dataset_create_version(
            str(bundle),
            version_notes=f"Daily update {today_vn()} ({count} items)",
            quiet=False,
        )
    else:
        api.dataset_create_new(str(bundle), public=True, quiet=False)

    shutil.rmtree(bundle, ignore_errors=True)
    url = f"https://www.kaggle.com/datasets/{dataset_ref}"
    print(f"[Kaggle Publish] Dataset updated: {url}")
    return url


if __name__ == "__main__":
    publish_dataset_to_kaggle()
