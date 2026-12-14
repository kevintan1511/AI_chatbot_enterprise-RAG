"""Collect Kaggle datasets and competitions for configured AI/DS/DA topics."""

import json
import os
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
KG_DIR = Path(__file__).resolve().parent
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

KAGGLE_API = "https://www.kaggle.com/api/v1"


def _extract_tags(raw_tags: list | None) -> list[str]:
    names = []
    for t in raw_tags or []:
        if isinstance(t, dict) and t.get("name"):
            names.append(str(t["name"]))
        elif isinstance(t, str):
            names.append(t)
    return names[:8]


def _normalize_dataset(raw: dict, role: str, topic: str) -> dict:
    ref = raw.get("ref") or ""
    url = raw.get("url") or f"https://www.kaggle.com/datasets/{ref}"
    return {
        "uid": f"KAGGLE_DATASET:{ref}",
        "source": "KAGGLE_DATASET",
        "role": role,
        "topic": topic,
        "title": f"{raw.get('title') or ref} ({ref})",
        "summary": (raw.get("subtitle") or "").strip()[:200],
        "downloads": int(raw.get("downloadCount") or 0),
        "score": int(raw.get("voteCount") or 0),
        "tags": _extract_tags(raw.get("tags")),
        "url": url,
        "updated_at": raw.get("lastUpdated") or "",
    }


def _normalize_competition(raw: dict) -> dict:
    url = raw.get("url") or raw.get("ref") or ""
    if url and not url.startswith("http"):
        url = f"https://www.kaggle.com/competitions/{url}"
    title = raw.get("title") or "Competition"
    reward = raw.get("reward") or "Knowledge"
    return {
        "uid": f"KAGGLE_COMP:{url}",
        "source": "KAGGLE_COMP",
        "role": "DATA_SCIENCE",
        "topic": f"competition-{str(raw.get('category') or 'general').lower().replace(' ', '-')}",
        "title": f"{title} [Reward: {reward}]",
        "summary": (raw.get("description") or "").strip()[:200],
        "downloads": int(raw.get("teamCount") or 0),
        "score": int(raw.get("kernelCount") or 0),
        "tags": _extract_tags(raw.get("tags")),
        "url": url,
        "updated_at": raw.get("deadline") or "",
    }


def collect_kaggle() -> list[dict]:
    """Fetch Kaggle datasets across configured topics plus active competitions."""
    load_env_file(KG_DIR / ".env")
    token = os.getenv("KAGGLE_API_TOKEN")
    if not token:
        raise RuntimeError("Missing KAGGLE_API_TOKEN in environment or kaggle/.env")

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    config = load_topics(ROOT_DIR)
    limit = int(config.get("max_items_per_query", 5))

    seen: dict[str, dict] = {}
    for role, topic_list in config["roles"].items():
        for entry in topic_list:
            topic = entry["topic"]
            for query in entry["queries"]:
                rows = get_json(
                    f"{KAGGLE_API}/datasets/list",
                    headers=headers,
                    params={"search": query, "sortBy": "hottest", "page": 1},
                )
                for raw in rows[:limit]:
                    norm = _normalize_dataset(raw, role, topic)
                    if norm["uid"] not in seen:
                        seen[norm["uid"]] = norm

    comps = get_json(
        f"{KAGGLE_API}/competitions/list",
        headers=headers,
        params={"sortBy": "latestDeadline", "page": 1},
    )
    for raw in comps[:10]:
        norm = _normalize_competition(raw)
        if norm["uid"] not in seen:
            seen[norm["uid"]] = norm

    items = sorted(seen.values(), key=lambda x: (x["role"], -x["downloads"], -x["score"]))

    data_dir = KG_DIR / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "latest.json").write_text(
        json.dumps({"updated_at": now_vn_iso(), "count": len(items), "items": items}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    write_quick_filter(KG_DIR / "kaggle_quick_filter.txt", "KAGGLE QUICK FILTER (VS Code)", items)
    write_daily_markdown(data_dir / "daily" / f"{today_vn()}.md", "Kaggle Daily Digest", items)
    return items


if __name__ == "__main__":
    results = collect_kaggle()
    print(f"[Kaggle] Collected {len(results)} unique items.")
