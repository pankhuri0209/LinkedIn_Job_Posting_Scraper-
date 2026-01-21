"""Parsers to transform LinkedIn markup into structured records."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from bs4 import BeautifulSoup

from .config import Config


@dataclass
class JobPost:
    """Represents a normalized LinkedIn post or job snippet."""

    post_id: str
    author: str
    content: str
    posted_at: datetime
    post_url: Optional[str] = None
    author_url: Optional[str] = None
    author_headline: Optional[str] = None
    company: Optional[str] = None
    reactions: int = 0
    comments: int = 0
    shares: int = 0
    media_urls: List[str] = field(default_factory=list)
    hashtags: List[str] = field(default_factory=list)
    is_job_posting: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


class JobPostParser:
    """Convert HTML fragments fetched from LinkedIn into `JobPost` objects."""

    def parse(self, html: str) -> JobPost:
        soup = BeautifulSoup(html, "lxml")
        post_id = soup.find("div", {"data-urn": True})
        body = soup.find("div", class_="update-components-text")
        author = soup.find("span", class_="feed-shared-actor__title")
        timestamp = soup.find("span", class_="visually-hidden")
        author_link = soup.find("a", class_="app-aware-link")
        company = soup.find("span", class_="feed-shared-actor__description")

        content_text = body.get_text(" ", strip=True) if body else ""
        hashtags = [token for token in content_text.split() if token.startswith("#")]
        return JobPost(
            post_id=post_id["data-urn"] if post_id else "unknown",
            author=(author.get_text(strip=True) if author else "unknown"),
            post_url=(author_link["href"] if author_link else None),
            author_url=(author_link["href"] if author_link else None),
            company=(company.get_text(strip=True) if company else None),
            content=content_text,
            posted_at=self._parse_timestamp(timestamp.get_text(strip=True) if timestamp else None),
            hashtags=hashtags,
            metadata={"raw_html_length": len(html)},
        )

    @staticmethod
    def _parse_timestamp(raw: str | None) -> datetime:
        if not raw:
            return datetime.utcnow()
        # LinkedIn exposes relative timestamps; hooking in NLP later.
        return datetime.utcnow()


class PostParser:
    """Strict content filters that isolate USA-based software engineering roles."""

    def __init__(self, config: Config | None = None) -> None:
        self.config = config or Config()
        self.sde_titles: Tuple[str, ...] = (
            "software engineer",
            "software development engineer",
            "sde",
            "sde-1",
            "sde-2",
            "sde-3",
            "backend engineer",
            "back-end engineer",
            "frontend engineer",
            "front-end engineer",
            "full stack engineer",
            "full-stack developer",
            "fullstack engineer",
            "senior software engineer",
            "junior software engineer",
            "staff engineer",
            "principal engineer",
            "software developer",
            "application developer",
            "python developer",
            "java developer",
            "javascript developer",
            ".net engineer",
            "node.js developer",
            "react developer",
            "mobile engineer",
            "ios engineer",
            "android engineer",
            "devops engineer",
            "cloud engineer",
            "platform engineer",
            "machine learning engineer",
            "ml engineer",
            "ai engineer",
            "data engineer",
            "infrastructure engineer",
        )
        self.exclude_titles: Tuple[str, ...] = (
            "recruiter",
            "recruitment",
            "talent acquisition",
            "hr specialist",
            "account manager",
            "sales",
            "marketing",
            "business development",
            "customer success",
            "support specialist",
            "operations manager",
            "project manager",
            "product manager",
            "analyst",
        )
        self.tech_keywords: Tuple[str, ...] = (
            "programming",
            "coding",
            "development",
            "software",
            "application",
            "java",
            "python",
            "javascript",
            "c++",
            "typescript",
            "golang",
            "rust",
            "react",
            "angular",
            "vue",
            "node.js",
            "django",
            "spring",
            "flask",
            "aws",
            "azure",
            "gcp",
            "cloud",
            "kubernetes",
            "docker",
            "api",
            "rest",
            "graphql",
            "microservices",
            "database",
            "git",
            "agile",
            "scrum",
            "ci/cd",
        )
        self.strong_post_markers: Tuple[str, ...] = (
            "apply here",
            "apply now",
            "application",
            "apply at",
            "send resume",
            "submit resume",
            "cv to",
            "job description",
            "responsibilities",
            "requirements",
            "qualifications",
            "years of experience",
            "bachelor",
            "compensation",
            "salary",
            "benefits",
            "greenhouse.io",
            "lever.co",
            "workday",
            "job id",
            "position id",
            "req id",
            "requisition",
        )
        self.weak_post_markers: Tuple[str, ...] = (
            "hiring",
            "we are hiring",
            "we're hiring",
            "join our team",
            "looking for",
        )
        self.required_any: Tuple[str, ...] = (
            "engineer",
            "developer",
            "software",
            "sde",
            "programming",
        )

    def is_software_engineer_role(self, content: str) -> Tuple[bool, float, str]:
        text_lower = content.lower()
        for exclude in self.exclude_titles:
            if exclude in text_lower and "software" not in text_lower and "engineer" not in text_lower:
                return False, 0.0, "Excluded role type"

        found_titles: List[str] = [title for title in self.sde_titles if title in text_lower]
        if not found_titles:
            return False, 0.0, "No SDE title found"

        confidence = min(1.0, len(found_titles) * 0.3)
        tech_hits = sum(1 for keyword in self.tech_keywords if keyword in text_lower)
        confidence = min(1.0, confidence + min(0.4, tech_hits * 0.05))
        role_str = ", ".join(found_titles[:2])
        return True, confidence, role_str or found_titles[0]

    def is_actual_job_posting(self, content: str) -> Tuple[bool, str]:
        text_lower = content.lower()
        strong_hits = sum(1 for indicator in self.strong_post_markers if indicator in text_lower)
        has_weak = any(marker in text_lower for marker in self.weak_post_markers)
        if strong_hits >= 2:
            return True, "Strong job posting indicators"
        if has_weak and len(content) > 200:
            return True, "Detailed hiring post"
        return False, "Generic hiring mention only"

    def is_usa_based(self, content: str) -> Tuple[bool, float, str]:
        text_lower = content.lower()
        states = self.config.USA_LOCATIONS.get("states", ())
        state_codes = self.config.USA_LOCATIONS.get("state_codes", ())
        major_cities = self.config.USA_LOCATIONS.get("major_cities", ())
        tech_hubs = self.config.USA_LOCATIONS.get("tech_hubs", ())

        hits: List[str] = []
        for collection in (states, major_cities, tech_hubs):
            for token in collection:
                if token.lower() in text_lower:
                    hits.append(token)

        code_hits = 0
        for code in state_codes:
            needle = code.lower()
            if f" {needle} " in text_lower or f",{needle}" in text_lower:
                code_hits += 1

        remote_flag = "remote" in text_lower and any(term in text_lower for term in ("usa", "united states", "us"))
        if not hits and not code_hits and not remote_flag:
            return False, 0.0, ""

        confidence = min(1.0, 0.2 * len(set(hits)) + 0.1 * code_hits + (0.3 if remote_flag else 0.0))
        location = hits[0] if hits else ("Remote USA" if remote_flag else "USA")
        return True, confidence or 0.5, location

    def filter_post(self, post_data: Dict[str, Any]) -> Tuple[bool, str]:
        content = post_data.get("content", "")
        if len(content) < 50:
            return False, "Content too short"

        is_job, job_reason = self.is_actual_job_posting(content)
        if not is_job:
            return False, f"Not a job posting: {job_reason}"

        is_sde, sde_conf, role = self.is_software_engineer_role(content)
        if not is_sde:
            return False, f"Not SDE role: {role}"

        is_usa, usa_conf, location = self.is_usa_based(content)
        if not is_usa:
            return False, "Not USA-based"

        post_data["filter_scores"] = {
            "sde_confidence": round(sde_conf, 2),
            "usa_confidence": round(usa_conf, 2),
            "overall": round((sde_conf + usa_conf) / 2, 2),
        }
        post_data["detected_role"] = role
        post_data["detected_location"] = location
        return True, "✓ Passed all filters"
