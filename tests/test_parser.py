"""Tests for the HTML-to-JobPost parser."""
from __future__ import annotations

from src.parser import JobPostParser


def test_parse_extracts_core_fields_and_hashtags() -> None:
    html = (
        '<div data-urn="urn:li:activity:123">'
        "<span class='feed-shared-actor__title'>Alex Hiring</span>"
        "<a class='app-aware-link' href='https://linkedin.com/in/alex'></a>"
        "<span class='feed-shared-actor__description'>Acme Corp</span>"
        "<div class='update-components-text'>We are #Hiring engineers now!</div>"
        "<span class='visually-hidden'>1 day ago</span>"
        "</div>"
    )

    parser = JobPostParser()
    post = parser.parse(html)

    assert post.post_id == "urn:li:activity:123"
    assert post.author == "Alex Hiring"
    assert post.company == "Acme Corp"
    assert post.post_url == "https://linkedin.com/in/alex"
    assert post.content.startswith("We are")
    assert post.hashtags == ["#Hiring"]
    assert post.metadata["raw_html_length"] == len(html)


def test_parse_assigns_defaults_when_fields_missing() -> None:
    parser = JobPostParser()
    post = parser.parse("<div></div>")

    assert post.post_id == "unknown"
    assert post.author == "unknown"
    assert post.post_url is None
    assert post.hashtags == []
    assert post.content == ""
```}