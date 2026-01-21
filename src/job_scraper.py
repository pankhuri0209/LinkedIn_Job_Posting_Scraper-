"""Scraper utilities for LinkedIn's dedicated Jobs search experience."""
from __future__ import annotations

import logging
import random
import time
from typing import Dict, List, Optional
from urllib.parse import quote_plus

from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class LinkedInJobScraper:
    """Extract structured job listings from the LinkedIn Jobs vertical."""

    def __init__(
        self,
        driver: WebDriver,
        *,
        logger: Optional[logging.Logger] = None,
        wait_timeout: int = 15,
    ) -> None:
        self.driver = driver
        self.logger = logger or logging.getLogger(self.__class__.__name__)
        self.wait = WebDriverWait(driver, wait_timeout)

    def scrape_jobs(
        self,
        keyword: str = "software engineer",
        location: str = "United States",
        *,
        max_jobs: int = 50,
    ) -> List[Dict[str, str]]:
        """Navigate the jobs vertical, scroll results, and capture job cards."""

        search_url = (
            "https://www.linkedin.com/jobs/search/?"
            f"keywords={quote_plus(keyword)}"
            f"&location={quote_plus(location)}"
            "&f_TPR=r86400"  # posted in the past 24 hours
            "&f_JT=F"  # full-time
            "&sortBy=DD"  # newest first
        )
        self.logger.info("Navigating to LinkedIn Jobs search: %s", search_url)
        self.driver.get(search_url)
        time.sleep(random.uniform(3, 5))
        jobs: List[Dict[str, str]] = []

        self._scroll_results(scroll_passes=6)
        job_cards = self._find_job_cards()
        if not job_cards:
            self.logger.warning("No job cards were detected on the Jobs results page")
            return jobs

        self.logger.info("Found %s job cards; extracting up to %s", len(job_cards), max_jobs)
        for index, card in enumerate(job_cards[:max_jobs], start=1):
            try:
                self.driver.execute_script("arguments[0].scrollIntoView(true);", card)
                time.sleep(random.uniform(0.4, 0.8))
                card.click()
                self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.jobs-search__job-details--container")))
                job_details = self._extract_job_details()
                if job_details:
                    job_details["rank"] = index
                    jobs.append(job_details)
                    self.logger.debug("Captured job %s: %s at %s", index, job_details.get("title"), job_details.get("company"))
            except Exception as exc:  # pragma: no cover - selenium timing issues
                self.logger.debug("Unable to capture job %s: %s", index, exc)
        self.logger.info("Captured %s job listings", len(jobs))
        return jobs

    def _scroll_results(self, *, scroll_passes: int) -> None:
        for _ in range(scroll_passes):
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(random.uniform(1.0, 2.0))

    def _find_job_cards(self):  # noqa: ANN001 - Selenium element list
        selectors = [
            "ul.jobs-search__results-list li",
            "ul.jobs-search-results__list li",
            "div.jobs-search-results-list div.jobs-search-results__list-item",
        ]
        for selector in selectors:
            cards = self.driver.find_elements(By.CSS_SELECTOR, selector)
            if cards:
                return cards
        return []

    def _extract_job_details(self) -> Dict[str, str] | None:
        def _text(*selectors: str) -> str:
            for selector in selectors:
                try:
                    value = self.driver.find_element(By.CSS_SELECTOR, selector).text.strip()
                    if value:
                        return value
                except NoSuchElementException:
                    continue
            return ""

        def _attr(selector: str, attribute: str) -> str:
            try:
                element = self.driver.find_element(By.CSS_SELECTOR, selector)
                return element.get_attribute(attribute) or ""
            except NoSuchElementException:
                return ""

        title = _text("h1.topcard__title", "h2.top-card-layout__title")
        company = _text("a.topcard__org-name-link", "span.topcard__flavor")
        location = _text("span.topcard__flavor--bullet", "span.top-card-layout__first-description")
        description = _text("div.show-more-less-html__markup", "div.jobs-description__content")
        apply_link = _attr("a.top-card-layout__cta", "href") or _attr("a.topcard__button--link", "href")
        if not title or not company:
            return None
        return {
            "title": title,
            "company": company,
            "location": location,
            "description": description,
            "apply_link": apply_link,
            "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
