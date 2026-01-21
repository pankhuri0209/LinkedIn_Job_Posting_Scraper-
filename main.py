"""Main execution flow for the LinkedIn hiring scraper."""
from __future__ import annotations

import time
from typing import Dict, List, Optional, Tuple

from src.config import load_config
from src.job_scraper import LinkedInJobScraper
from src.logger import get_logger
from src.parser import JobPost, PostParser
from src.scraper import LinkedInScraper


def collect_job_listings(
    scraper: LinkedInScraper,
    *,
    location: str,
    logger,
) -> Tuple[List[Dict[str, str]], Optional[str]]:
    job_scraper = LinkedInJobScraper(scraper.driver, logger=logger.getChild("jobs"))
    jobs = job_scraper.scrape_jobs(keyword="software engineer", location=location, max_jobs=scraper.config.max_posts_per_run)
    label = f"sde_jobs_{int(time.time())}"
    job_path = scraper.storage.persist_job_listings(jobs, label)
    if job_path:
        logger.info("Stored %s software engineering jobs at %s", len(jobs), job_path)
    else:
        logger.warning("No software engineering jobs matched the filters")
    return jobs, str(job_path) if job_path else None


def collect_targeted_posts(
    scraper: LinkedInScraper,
    parser: PostParser,
    logger,
) -> Tuple[List[JobPost], Dict[str, int]]:
    targeted_posts = scraper.search_posts_with_tech_keywords(scroll_count=3)
    validated_posts, validation_stats = scraper.validate_posts_are_tech_jobs(targeted_posts)
    strict_posts: List[JobPost] = []
    raw_payload: List[str] = []
    for post in validated_posts:
        passed, reason = parser.filter_post(post)
        if not passed:
            logger.debug("Skipping post: %s", reason)
            continue
        strict_posts.append(scraper._convert_post_dict(post))
        if post.get("raw_html"):
            raw_payload.append(post["raw_html"])
    if strict_posts:
        label = f"run_{int(time.time())}"
        scraper.storage.persist_processed_posts(strict_posts, label=label)
        if raw_payload:
            scraper.storage.persist_raw_html(raw_payload, label=label)
        logger.info("Stored %s high-confidence posts (label=%s)", len(strict_posts), label)
    else:
        logger.warning("No posts survived strict SDE/USA filtering")
    return strict_posts, validation_stats


def build_summary(
    *,
    duration_seconds: float,
    job_count: int,
    job_path: Optional[str],
    post_count: int,
    validation_stats: Dict[str, int],
) -> str:
    lines = [
        "LinkedIn Engineering Hiring Summary",
        f"Duration: {duration_seconds:.1f}s",
        f"Software engineering jobs scraped: {job_count}",
        f"Job listings file: {job_path or 'n/a'}",
        f"Strictly filtered posts: {post_count}",
        "Validation stats:",
        f"  - Valid tech posts: {validation_stats.get('valid', 0)}",
        f"  - Too short: {validation_stats.get('too_short', 0)}",
        f"  - Missing SDE keywords: {validation_stats.get('no_sde_keywords', 0)}",
        f"  - Non-tech roles: {validation_stats.get('non_tech_role', 0)}",
    ]
    return "\n".join(lines)


def main() -> None:
    start_time = time.time()
    config = load_config()
    logger = get_logger("main", config.log_level)
    scraper = LinkedInScraper(config=config, logger=logger.getChild("scraper"))
    parser = PostParser(config=config)

    logger.info("Starting LinkedIn hiring scrape run")

    try:
        scraper.authenticate()
        jobs, job_path = collect_job_listings(scraper, location="United States", logger=logger)
        posts, validation_stats = collect_targeted_posts(scraper, parser, logger)
        summary = build_summary(
            duration_seconds=time.time() - start_time,
            job_count=len(jobs),
            job_path=job_path,
            post_count=len(posts),
            validation_stats=validation_stats,
        )
        logger.info("%s", summary)
    except Exception as exc:  # pragma: no cover
        logger.exception("LinkedIn scraper failed: %s", exc)
        raise
    finally:
        scraper.shutdown()
        logger.info("Scraper session closed")


if __name__ == "__main__":
    main()
