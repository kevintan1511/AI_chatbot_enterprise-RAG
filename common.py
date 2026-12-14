"""Shared helpers for env loading, HTTP requests, and VS Code quick-filter formatting."""

from datetime import datetime, timezone, timedelta
import json
import os
from pathlib import Path
from typing import Any
import requests

VN_TZ = timezone(timedelta(hours=7))


def today_vn() -> str:
    """Return current date string in Asia/Ho_Chi_Minh timezone (YYYY-MM-DD)."""
    return datetime.now(VN_TZ).strftime("%Y-%m-%d")


def now_vn_iso() -> str:
    """Return current timestamp string in Asia/Ho_Chi_Minh timezone."""
    return datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S ICT")


def load_env_file(env_path: Path) -> None:
    """Load KEY=VALUE pairs from a local .env file without overriding existing env vars."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def load_topics(root_dir: Path) -> dict[str, Any]:
    """Read shared topic definitions from topics.json."""
    return json.loads((root_dir / "topics.json").read_text(encoding="utf-8"))


def get_json(url: str, headers: dict[str, str], params: dict[str, Any] | None = None) -> Any:
    """Perform a GET request and return parsed JSON."""
    resp = requests.get(url, headers=headers, params=params, timeout=20)
    resp.raise_for_status()
    return resp.json()


def clean_cell(text: Any, max_len: int = 100) -> str:
    """Normalize text for single-line pipe-delimited VS Code quick-filter files."""
    s = " ".join(str(text or "").replace("|", "/").split())
    if len(s) > max_len:
        return s[: max_len - 3] + "..."
    return s


def format_quick_filter_lines(items: list[dict[str, Any]]) -> list[str]:
    """Format normalized items into single-line strings optimized for VS Code Ctrl+F."""
    lines = []
    for item in items:
        tags = ",".join(item.get("tags", [])[:6]) or "-"
        line = (
            f"[{item['role']}] | [{item['source']}] | [{item['topic']}] | "
            f"{clean_cell(item['title'], 80)} | "
            f"dl:{item.get('downloads', 0)} | score:{item.get('score', 0)} | "
            f"tags:{clean_cell(tags, 60)} | {item['url']}"
        )
        lines.append(line)
    return lines


def write_quick_filter(path: Path, header_title: str, items: list[dict[str, Any]]) -> None:
    """Write header metadata and quick-filter lines to a .txt file."""
    header = [
        f"# {header_title}",
        f"# Updated: {now_vn_iso()} | Total items: {len(items)}",
        "# VS Code Tip: Ctrl+F roi go [AI_ENGINEER], [DATA_SCIENCE], [DATA_ANALYST], [HF_MODEL], [HF_DATASET], [KAGGLE_DATASET], [KAGGLE_COMP], hoac ten chu de (rag, ecommerce, fraud...)",
        "-" * 100,
    ]
    path.write_text("\n".join(header + format_quick_filter_lines(items)) + "\n", encoding="utf-8")


def write_daily_markdown(path: Path, title: str, items: list[dict[str, Any]]) -> None:
    """Write a readable daily Markdown digest grouped by role."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# {title} ({today_vn()})",
        "",
        f"- **Updated**: `{now_vn_iso()}`",
        f"- **Total collected**: `{len(items)}`",
        "",
    ]
    by_role: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        by_role.setdefault(item["role"], []).append(item)

    for role, group in by_role.items():
        lines.append(f"## {role} ({len(group)})")
        lines.append("")
        lines.append("| Source | Topic | Title / ID | Downloads | Score/Likes | Tags | Link |")
        lines.append("| :--- | :--- | :--- | ---: | ---: | :--- | :--- |")
        for it in group:
            tags = ", ".join(it.get("tags", [])[:4]) or "-"
            lines.append(
                f"| {it['source']} | {it['topic']} | {clean_cell(it['title'], 55)} | "
                f"{it.get('downloads', 0)} | {it.get('score', 0)} | {clean_cell(tags, 35)} | [Open]({it['url']}) |"
            )
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
