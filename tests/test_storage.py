"""Tests for persisting scraped artifacts."""
from __future__ import annotations

import json

import pandas as pd

from src.parser import JobPost
from src.storage import StorageClient


def test_persist_raw_html_writes_json(tmp_path) -> None:
    storage = StorageClient(raw_dir=tmp_path / "raw", processed_dir=tmp_path / "processed")
    snippets = ["<div>one</div>", "<div>two</div>"]

    target = storage.persist_raw_html(snippets, label="batch_001")

    assert target.exists()
    payload = json.loads(target.read_text())
    assert payload == snippets


def test_persist_processed_posts_writes_csv(tmp_path) -> None:
    storage = StorageClient(raw_dir=tmp_path / "raw", processed_dir=tmp_path / "processed")
    job_post = JobPost(
        post_id="urn:li:activity:456",
        author="Pat Recruiter",
        post_url="https://linkedin.com/feed/update/456",
        author_url="https://linkedin.com/in/pat",
        author_headline="Talent Lead",
        company="Example Inc",
        content="We are hiring product designers",
        posted_at=pd.Timestamp("2024-05-01T12:00:00Z"),
        reactions=42,
        comments=3,
        shares=1,
        media_urls=["https://cdn.example.com/img.png"],
        hashtags=["#hiring"],
        is_job_posting=True,
        metadata={"keyword": "designer"},
    )

    target = storage.persist_processed_posts([job_post], label="batch_001")

    assert target.exists()
    frame = pd.read_csv(target)
    assert frame.shape[0] == 1
    row = frame.iloc[0]
    assert row["post_id"] == job_post.post_id
    assert row["author"] == job_post.author
    assert row["media_urls"] == "https://cdn.example.com/img.png"
    assert row["hashtags"] == "#hiring"
    assert row["keyword"] == "designer"
