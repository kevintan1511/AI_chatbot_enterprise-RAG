"""Publish daily scraped AI/DS/DA dataset and optional RAG Space to Hugging Face Hub."""

import os
from pathlib import Path
import shutil
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
HF_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from common import load_env_file, today_vn


def _resolve_write_token() -> str:
    load_env_file(HF_DIR / ".env")
    return (os.getenv("HF_WRITE_TOKEN") or os.getenv("HF_TOKEN") or "").strip()


def publish_dataset_to_hf() -> str | None:
    """Upload daily radar data files to a Hugging Face Dataset repository."""
    token = _resolve_write_token()
    if not token:
        print("[HF Publish] Skipped: missing HF_WRITE_TOKEN / HF_TOKEN.")
        return None

    from huggingface_hub import HfApi

    api = HfApi(token=token)
    who = api.whoami()
    role = who.get("auth", {}).get("accessToken", {}).get("role")
    if role == "read":
        print("[HF Publish] Skipped: current token only has 'read' permission. Set HF_WRITE_TOKEN with a Write token.")
        return None

    username = who["name"]
    repo_name = os.getenv("HF_DATASET_REPO", "ai-daily-radar").strip() or "ai-daily-radar"
    repo_id = f"{username}/{repo_name}" if "/" not in repo_name else repo_name

    api.create_repo(repo_id=repo_id, repo_type="dataset", exist_ok=True)

    bundle = HF_DIR / "publish_bundle"
    if bundle.exists():
        shutil.rmtree(bundle)
    bundle.mkdir(parents=True, exist_ok=True)

    for src, dst_name in [
        (ROOT_DIR / "README.md", "README.md"),
        (ROOT_DIR / "quick_filter_all.txt", "quick_filter_all.txt"),
        (HF_DIR / "data" / "latest.json", "hf_latest.json"),
        (ROOT_DIR / "kaggle" / "data" / "latest.json", "kaggle_latest.json"),
    ]:
        if src.exists():
            shutil.copy2(src, bundle / dst_name)

    api.upload_folder(
        repo_id=repo_id,
        repo_type="dataset",
        folder_path=str(bundle),
        commit_message=f"chore(daily): update AI/DS/DA radar dataset ({today_vn()})",
    )
    shutil.rmtree(bundle, ignore_errors=True)
    url = f"https://huggingface.co/datasets/{repo_id}"
    print(f"[HF Publish] Dataset updated: {url}")
    return url


def publish_rag_space_to_hf() -> str | None:
    """Deploy projects/rag-chatbot as a Docker Hugging Face Space."""
    token = _resolve_write_token()
    if not token:
        print("[HF Space] Skipped: missing HF_WRITE_TOKEN / HF_TOKEN.")
        return None

    from huggingface_hub import HfApi

    api = HfApi(token=token)
    who = api.whoami()
    role = who.get("auth", {}).get("accessToken", {}).get("role")
    if role == "read":
        print("[HF Space] Skipped: token has 'read' role only. Set HF_WRITE_TOKEN with Write permission.")
        return None

    username = who["name"]
    space_name = os.getenv("HF_SPACE_REPO", "enterprise-rag-chatbot").strip() or "enterprise-rag-chatbot"
    repo_id = f"{username}/{space_name}" if "/" not in space_name else space_name

    api.create_repo(repo_id=repo_id, repo_type="space", space_sdk="docker", exist_ok=True)

    rag_dir = ROOT_DIR / "projects" / "rag-chatbot"
    api.upload_folder(
        repo_id=repo_id,
        repo_type="space",
        folder_path=str(rag_dir),
        ignore_patterns=[".env", "__pycache__/**", "*.pyc", "tests/**"],
        commit_message=f"deploy: update Enterprise RAG Chatbot Space ({today_vn()})",
    )
    url = f"https://huggingface.co/spaces/{repo_id}"
    print(f"[HF Space] Deployed: {url}")
    return url


if __name__ == "__main__":
    publish_dataset_to_hf()
