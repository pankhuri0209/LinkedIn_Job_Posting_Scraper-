"""Helpers for persisting scraped data for downstream analysis."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional
import json

import pandas as pd

from .parser import JobPost


class StorageClient:
    """Writes raw and processed artifacts into the data directory tree."""

    def __init__(self, raw_dir: Path, processed_dir: Path) -> None:
        self.raw_dir = raw_dir
        self.processed_dir = processed_dir
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    def persist_raw_html(self, html_snippets: Iterable[str], label: str) -> Path:
        payload = list(html_snippets)
        target = self.raw_dir / f"{label}.json"
        target.write_text(json.dumps(payload, indent=2))
        return target

    def persist_processed_posts(self, posts: List[JobPost], label: str) -> Path:
        frame = pd.DataFrame(
            [
                {
                    "post_id": post.post_id,
                    "author": post.author,
                    "post_url": post.post_url,
                    "author_url": post.author_url,
                    "author_headline": post.author_headline,
                    "company": post.company,
                    "content": post.content,
                    "posted_at": post.posted_at.isoformat(),
                    "reactions": post.reactions,
                    "comments": post.comments,
                    "shares": post.shares,
                    "media_urls": "|".join(post.media_urls),
                    "hashtags": " ".join(post.hashtags),
                    "is_job_posting": post.is_job_posting,
                    **post.metadata,
                }
                for post in posts
            ]
        )
        target = self.processed_dir / f"{label}.csv"
        frame.to_csv(target, index=False)
        return target

    def persist_job_listings(self, jobs: List[Dict[str, Any]], label: str) -> Optional[Path]:
        if not jobs:
            return None
        frame = pd.DataFrame(jobs)
        target = self.processed_dir / f"{label}_jobs.csv"
        frame.to_csv(target, index=False)
        return target
