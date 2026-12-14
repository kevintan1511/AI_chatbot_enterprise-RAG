"""Collect trending/top Hugging Face models and datasets for configured AI/DS/DA topics."""

import json
import os
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
HF_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from common import (
    get_json,
    load_env_file,
    load_topics,
    now_vn_iso,
    today_vn,
    write_daily_markdown,
    write_quick_filter,
)

HF_API = "https://huggingface.co/api"


def _normalize_record(raw: dict, kind: str, role: str, topic: str) -> dict:
    item_id = raw.get("id") or raw.get("modelId") or "unknown"
    if kind == "HF_MODEL":
        url = f"https://huggingface.co/{item_id}"
    else:
        url = f"https://huggingface.co/datasets/{item_id}"

    tags = [t for t in (raw.get("tags") or []) if not t.startswith("license:")][:8]
    if raw.get("pipeline_tag") and raw["pipeline_tag"] not in tags:
        tags.insert(0, raw["pipeline_tag"])

    return {
        "uid": f"{kind}:{item_id}",
        "source": kind,
        "role": role,
        "topic": topic,
        "title": item_id,
        "summary": (raw.get("description") or raw.get("pipeline_tag") or "").strip()[:200],
        "downloads": int(raw.get("downloads") or 0),
        "score": int(raw.get("likes") or 0),
        "tags": tags,
        "url": url,
        "updated_at": raw.get("lastModified") or raw.get("createdAt") or "",
    }


def collect_huggingface() -> list[dict]:
    """Fetch Hugging Face models and datasets across all configured topics."""
    load_env_file(HF_DIR / ".env")
    token = os.getenv("HF_TOKEN")
    if not token:
        raise RuntimeError("Missing HF_TOKEN in environment or huggingface/.env")

    headers = {"Authorization": f"Bearer {token}"}
    config = load_topics(ROOT_DIR)
    limit = int(config.get("max_items_per_query", 5))

    seen: dict[str, dict] = {}
    for role, topic_list in config["roles"].items():
        for entry in topic_list:
            topic = entry["topic"]
            for query in entry["queries"]:
                for endpoint, kind in (("models", "HF_MODEL"), ("datasets", "HF_DATASET")):
                    rows = get_json(
                        f"{HF_API}/{endpoint}",
                        headers=headers,
                        params={
                            "search": query,
                            "sort": "downloads",
                            "direction": -1,
                            "limit": limit,
                        },
                    )
                    for raw in rows:
                        norm = _normalize_record(raw, kind, role, topic)
                        if norm["uid"] not in seen:
                            seen[norm["uid"]] = norm

    items = sorted(seen.values(), key=lambda x: (x["role"], -x["downloads"], -x["score"]))

    data_dir = HF_DIR / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "latest.json").write_text(
        json.dumps({"updated_at": now_vn_iso(), "count": len(items), "items": items}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    write_quick_filter(HF_DIR / "hf_quick_filter.txt", "HUGGING FACE QUICK FILTER (VS Code)", items)
    write_daily_markdown(data_dir / "daily" / f"{today_vn()}.md", "Hugging Face Daily Digest", items)
    return items


if __name__ == "__main__":
    results = collect_huggingface()
    print(f"[Hugging Face] Collected {len(results)} unique items.")
