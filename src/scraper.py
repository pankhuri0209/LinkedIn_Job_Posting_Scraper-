"""Robust LinkedIn automation helpers with resilient login and extraction logic."""
from __future__ import annotations

import logging
import random
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence
from urllib.parse import quote_plus

import undetected_chromedriver as uc
from bs4 import BeautifulSoup, Tag
from selenium.common.exceptions import NoSuchElementException, TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from .config import Config
from .logger import get_logger
from .parser import JobPost
from .storage import StorageClient


class SessionLimitExceeded(RuntimeError):
    """Backward compatible placeholder for legacy imports."""


class LinkedInScraper:
    """High-level wrapper around Selenium flows needed for the hiring scraper."""

    LOGIN_URL = "https://www.linkedin.com/login"
    FEED_URL = "https://www.linkedin.com/feed/"

    def __init__(
        self,
        *,
        config: Config | None = None,
        headless: bool | None = None,
        logger: logging.Logger | None = None,
        version_main: int | None = None,
        driver: WebDriver | None = None,
        wait_factory: Callable[[WebDriver, int], WebDriverWait] | None = None,
    ) -> None:
        self.config = config or Config()
        self.headless = headless if headless is not None else self.config.headless
        self.logger = logger or get_logger(self.__class__.__name__, self.config.log_level)
        self.chrome_version = version_main
        self.logs_dir = Path(self.config.project_root) / "logs"
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.wait_timeout = max(int(self.config.download_wait_seconds or 10), 10)
        self._wait_factory = wait_factory or (lambda drv, timeout: WebDriverWait(drv, timeout))
        self.requests_this_session = 0
        self.storage = StorageClient(self.config.raw_data_dir, self.config.processed_data_dir)
        self.driver = driver or self._build_driver()
        self.wait = self._wait_factory(self.driver, self.wait_timeout)

    def _build_driver(self) -> WebDriver:
        options = uc.ChromeOptions()
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-notifications")
        options.add_argument("--start-maximized")
        options.add_argument(
            "user-agent="
            + (
                self.config.user_agent
                or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
        )
        if self.headless:
            options.add_argument("--headless=new")
        chrome_kwargs: dict[str, Any] = {"options": options}
        if self.chrome_version:
            chrome_kwargs["version_main"] = self.chrome_version
        try:
            driver = uc.Chrome(**chrome_kwargs)
            self.logger.debug("Chrome driver initialized (headless=%s)", self.headless)
            return driver
        except WebDriverException as exc:  # pragma: no cover
            self.logger.error("Unable to launch Chrome: %s", exc)
            raise

    def _record_request(self) -> None:
        self.requests_this_session += 1
        if self.requests_this_session > self.config.max_requests_per_session:
            raise SessionLimitExceeded(
                f"Exceeded configured request budget ({self.config.max_requests_per_session})"
            )

    def login(self, email: str, password: str) -> bool:
        """Attempt to sign into LinkedIn using resilient selectors."""

        def locate_input(selectors: Sequence[tuple[str, str]], description: str) -> Any:
            return self._locate_with_fallback(selectors, description)

        self.logger.info("Starting LinkedIn login flow")
        self.driver.get(self.LOGIN_URL)
        self._record_request()
        time.sleep(random.uniform(2, 4))
        self._capture_screenshot("01_login_page.png")

        email_field = locate_input(
            [
                (By.ID, "username"),
                (By.NAME, "session_key"),
                (By.CSS_SELECTOR, "input[name='session_key']"),
            ],
            "email field",
        )
        password_field = locate_input(
            [
                (By.ID, "password"),
                (By.NAME, "session_password"),
                (By.CSS_SELECTOR, "input[name='session_password']"),
            ],
            "password field",
        )

        email_field.clear()
        time.sleep(random.uniform(0.4, 0.8))
        self._human_type(email_field, email)
        password_field.clear()
        time.sleep(random.uniform(0.4, 0.8))
        self._human_type(password_field, password)
        self._capture_screenshot("02_before_login.png")

        login_button = self._locate_with_fallback(
            [
                (By.XPATH, "//button[@type='submit']"),
                (By.CSS_SELECTOR, "button.btn__primary--large"),
                (By.XPATH, "//button[contains(text(), 'Sign in')]") ,
            ],
            "login button",
            clickable=True,
        )
        self.driver.execute_script("arguments[0].scrollIntoView(true);", login_button)
        time.sleep(0.5)
        login_button.click()

        if self._is_captcha_present():
            self.handle_captcha()

        time.sleep(random.uniform(5, 7))
        self._capture_screenshot("03_after_login.png")
        if self._check_login_success():
            self.logger.info("LinkedIn login successful")
            return True
        self.logger.info("Login verification required; triggering challenge handler")
        return self._handle_login_challenges()

    def authenticate(self) -> bool:
        """Backward-compatible entry-point used by the legacy runner."""

        email = self.config.linkedin_email
        password = self.config.linkedin_password
        if not email or not password:
            self.logger.warning("LinkedIn credentials missing; skipping login step")
            return False
        if self.login(email, password):
            return True
        if self.login_alternative(email, password):
            return True
        raise RuntimeError("Unable to authenticate with provided credentials")

    def refresh_identity(self) -> None:
        """Placeholder for proxy rotation hooks expected by the CLI runner."""

        if not self.config.rotate_proxies or not self.config.proxy_list:
            self.logger.debug("Refresh identity requested but no proxies configured")
            return
        self.logger.info("Proxy rotation requested; reinitializing browser session")
        self.close()
        time.sleep(random.uniform(1, 3))
        self.driver = self._build_driver()
        self.wait = self._wait_factory(self.driver, self.wait_timeout)

    def fetch_posts(
        self,
        *,
        keywords: Sequence[str] | None = None,
        scroll_cycles: int = 5,
        max_posts: int = 50,
        enforce_validation: bool = False,
    ) -> tuple[List[str], List[JobPost]]:
        """Compatibility shim that returns raw HTML plus parsed `JobPost` rows."""

        keywords = tuple(keywords or self.config.search_keywords or ("hiring",))
        max_posts = max(1, max_posts)
        raw_html_snippets: List[str] = []
        parsed_posts: List[JobPost] = []

        for keyword in keywords:
            self.search_posts(keyword)
            posts = self.scroll_and_extract_posts(scroll_cycles)
            if enforce_validation and posts:
                posts, _ = self.validate_posts_are_tech_jobs(posts)
            for post in posts:
                html = post.get("raw_html", "")
                if html:
                    raw_html_snippets.append(html)
                parsed_posts.append(self._convert_post_dict(post))
                if len(parsed_posts) >= max_posts:
                    break
            if len(parsed_posts) >= max_posts:
                break

        return raw_html_snippets, parsed_posts

    def login_alternative(self, email: str, password: str) -> bool:
        """Backup login method with more explicit waits."""

        self.logger.info("Using alternative login flow")
        self.driver.get(self.LOGIN_URL)
        self._record_request()
        time.sleep(5)
        try:
            email_field = self._locate_with_fallback(
                [
                    (By.ID, "username"),
                    (By.NAME, "session_key"),
                    (By.CSS_SELECTOR, "input[name='session_key']"),
                    (By.XPATH, "//input[@id='username']"),
                ],
                "email field",
                timeout=10,
            )
            email_field.click()
            self._human_type(email_field, email)
            password_field = self._locate_with_fallback(
                [
                    (By.ID, "password"),
                    (By.NAME, "session_password"),
                    (By.CSS_SELECTOR, "input[name='session_password']"),
                    (By.XPATH, "//input[@id='password']"),
                ],
                "password field",
                timeout=10,
            )
            password_field.click()
            self._human_type(password_field, password)
            try:
                submit_button = self._locate_with_fallback(
                    [
                        (By.XPATH, "//button[@type='submit']"),
                        (By.CSS_SELECTOR, "button[type='submit']"),
                        (By.XPATH, "//button[contains(text(), 'Sign in')]") ,
                    ],
                    "submit button",
                    clickable=True,
                    timeout=10,
                )
                submit_button.click()
            except TimeoutException:
                self.logger.debug("Fallback submit button not found; sending RETURN")
                password_field.send_keys(Keys.RETURN)
            time.sleep(8)
            return self._check_login_success()
        except TimeoutException as exc:
            self.logger.error("Alternative login failed: %s", exc)
            return False

    def handle_captcha(self) -> None:
        self.logger.warning("Captcha detected. Awaiting manual resolution.")
        input("Solve the CAPTCHA in the browser, then press Enter to continue...")

    def _is_captcha_present(self) -> bool:
        url = self.driver.current_url.lower()
        if "checkpoint" in url or "captcha" in url:
            return True
        return "captcha" in self.driver.page_source.lower()

    def _check_login_success(self) -> bool:
        current_url = self.driver.current_url.lower()
        if any(token in current_url for token in ("feed", "mynetwork", "/in/")):
            return True
        try:
            self.driver.find_element(By.CSS_SELECTOR, "nav.global-nav")
            return True
        except NoSuchElementException:
            return False

    def _handle_login_challenges(self) -> bool:
        url = self.driver.current_url.lower()
        if "checkpoint" in url or "challenge" in url:
            self.logger.warning("Security verification required (url=%s)", url)
            input("Complete the verification in the browser, then press Enter...")
            time.sleep(3)
            return self._check_login_success()
        try:
            self.driver.find_element(By.ID, "input__phone_verification_pin")
            self.logger.warning("Two-factor prompt detected; awaiting input")
            input("Enter the code in the browser, then press Enter to continue...")
            time.sleep(3)
            return self._check_login_success()
        except NoSuchElementException:
            return False

    def search_posts(self, keyword: str) -> bool:
        encoded = quote_plus(keyword)
        search_url = (
            "https://www.linkedin.com/search/results/content/?keywords="
            f"{encoded}&origin=GLOBAL_SEARCH_HEADER"
        )
        self.logger.info("Opening search results for '%s'", keyword)
        self.driver.get(search_url)
        self._record_request()
        try:
            self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.search-results-container")))
            try:
                posts_button = self._locate_with_fallback(
                    [
                        (By.XPATH, "//button[contains(@aria-label, 'Posts')]") ,
                        (By.CSS_SELECTOR, "button[aria-label*='Posts']"),
                    ],
                    "posts filter",
                    clickable=True,
                    timeout=5,
                )
                posts_button.click()
            except TimeoutException:
                self.logger.debug("Posts filter button not found for keyword '%s'", keyword)
            return True
        except TimeoutException:
            self.logger.warning("Search results did not finish loading; continuing anyway")
            return False

    def search_software_engineer_jobs(self, location: str = "United States") -> bool:
        """Open the LinkedIn Jobs vertical filtered for software engineering roles."""

        try:
            job_search_url = (
                "https://www.linkedin.com/jobs/search/?"
                "keywords=software%20engineer"
                f"&location={quote_plus(location)}"
                "&f_TPR=r86400&f_JT=F&sortBy=DD"
            )
            self.logger.info("Navigating to LinkedIn Jobs search (location=%s)", location)
            self.driver.get(job_search_url)
            self._record_request()
            time.sleep(random.uniform(3, 5))
            self.logger.debug("Jobs search page loaded")
            return True
        except Exception as exc:  # pragma: no cover - selenium timing
            self.logger.error("Unable to navigate to LinkedIn Jobs search: %s", exc)
            return False

    def search_posts_with_tech_keywords(self, scroll_count: int = 3) -> List[Dict[str, Any]]:
        """Run a series of highly specific post searches and collect the results."""

        tech_queries = [
            '"software engineer" opening USA',
            '"backend engineer" hiring USA',
            '"full stack developer" position USA',
            "SDE hiring USA apply",
            '"we are hiring" "software engineer" USA',
            '"join our team" engineer remote USA',
        ]
        for query in tech_queries:
            self.logger.info("Searching posts for query '%s'", query)
            search_url = (
                "https://www.linkedin.com/search/results/content/?"
                f"keywords={quote_plus(query)}&origin=GLOBAL_SEARCH_HEADER&sid=xyz"
            )
            self.driver.get(search_url)
            self._record_request()
            time.sleep(random.uniform(3, 5))
            try:
                posts_filter = self._locate_with_fallback(
                    [
                        (By.XPATH, "//button[contains(text(), 'Posts')]") ,
                        (By.XPATH, "//button[contains(@aria-label, 'Posts')]") ,
                        (By.CSS_SELECTOR, "button[aria-label*='Posts']"),
                    ],
                    "Posts filter",
                    clickable=True,
                    timeout=5,
                )
                posts_filter.click()
                time.sleep(2)
            except TimeoutException:
                self.logger.debug("Unable to click Posts filter for query '%s'", query)
            posts = self.scroll_and_extract_posts(scroll_count=scroll_count)
            if posts:
                return posts
        return []

    def validate_posts_are_tech_jobs(
        self, posts: Sequence[Dict[str, Any]]
    ) -> tuple[List[Dict[str, Any]], Dict[str, int]]:
        """Ensure scraped posts contain substantive USA-based tech hiring content."""

        stats = {
            "too_short": 0,
            "no_sde_keywords": 0,
            "non_tech_role": 0,
            "valid": 0,
        }
        required_any = ("engineer", "developer", "software", "sde", "programming")
        valid_posts: List[Dict[str, Any]] = []
        for post in posts:
            content = (post.get("content") or "").lower()
            if len(content) < 100:
                stats["too_short"] += 1
                post["validation_reason"] = "Content too short"
                continue
            if not any(keyword in content for keyword in required_any):
                stats["no_sde_keywords"] += 1
                post["validation_reason"] = "Missing SDE keywords"
                continue
            if "recruiter" in content or "talent acquisition" in content:
                if "software" not in content and "engineer" not in content:
                    stats["non_tech_role"] += 1
                    post["validation_reason"] = "Recruiting post"
                    continue
            stats["valid"] += 1
            post["validation_reason"] = "Valid tech role"
            valid_posts.append(post)
        self.logger.info(
            "Validation summary: %s valid | %s short | %s missing keywords | %s non-tech",
            stats["valid"],
            stats["too_short"],
            stats["no_sde_keywords"],
            stats["non_tech_role"],
        )
        return valid_posts, stats

    def scroll_and_extract_posts(self, scroll_count: int = 5) -> List[Dict[str, Any]]:
        self.logger.info("Scrolling %s times to load posts", scroll_count)
        collected: List[Dict[str, Any]] = []
        seen_ids: set[str] = set()
        for index in range(scroll_count):
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(random.uniform(2, 4))
            batch = self._extract_current_posts()
            for post in batch:
                post_id = post.get("post_id")
                if not post_id or post_id in seen_ids:
                    continue
                seen_ids.add(post_id)
                collected.append(post)
            self.logger.debug("Scroll %s/%s yielded %s posts (total=%s)", index + 1, scroll_count, len(batch), len(collected))
        self.logger.info("Extracted %s unique posts", len(collected))
        return collected

    def _extract_current_posts(self) -> List[Dict[str, Any]]:
        soup = BeautifulSoup(self.driver.page_source, "html.parser")
        selectors = [
            "div.feed-shared-update-v2",
            "div[data-id]",
            "div.update-components-update-v2",
            "li.profile-creator-shared-feed-update__container",
        ]
        for selector in selectors:
            matches = soup.select(selector)
            if matches:
                return [self._extract_post_data(elem, idx) for idx, elem in enumerate(matches) if elem]
        return []

    @staticmethod
    def _extract_post_data(element: Tag, fallback_index: int) -> Dict[str, Any]:
        post_id = element.get("data-id") or element.get("data-urn") or f"post_{fallback_index}_{int(time.time())}"
        author_elem = element.select_one("span.update-components-actor__name") or element.select_one('span[dir="ltr"] span[aria-hidden="true"]')
        author = author_elem.get_text(strip=True) if author_elem else "Unknown"
        author_link_elem = element.select_one('a[href*="/in/"]')
        author_profile = author_link_elem['href'] if author_link_elem else ""
        if author_profile and not author_profile.startswith('http'):
            author_profile = f"https://www.linkedin.com{author_profile}"
        company_elem = element.select_one("span.update-components-actor__description") or element.select_one("span.t-14.t-normal")
        company = company_elem.get_text(strip=True) if company_elem else ""
        content_elem = element.select_one("div.feed-shared-update-v2__description") or element.select_one("div.update-components-text") or element.select_one('span[dir="ltr"]')
        content = content_elem.get_text(strip=True) if content_elem else ""
        time_elem = element.select_one("span.update-components-actor__sub-description") or element.select_one("span.visually-hidden")
        timestamp = time_elem.get_text(strip=True) if time_elem else ""
        engagement = LinkedInScraper._extract_engagement(element)
        post_url_elem = element.select_one('a[href*="/feed/update/"]')
        post_url = post_url_elem['href'] if post_url_elem else ""
        if post_url and not post_url.startswith('http'):
            post_url = f"https://www.linkedin.com{post_url}"
        hashtags = [token for token in content.split() if token.startswith("#")]
        return {
            "post_id": post_id,
            "url": post_url,
            "author": author,
            "author_profile": author_profile,
            "company": company,
            "content": content,
            "timestamp": timestamp,
            "likes": engagement["likes"],
            "comments": engagement["comments"],
            "shares": engagement["shares"],
            "hashtags": hashtags,
            "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "raw_html": str(element),
        }

    @staticmethod
    def _extract_engagement(element: Tag) -> Dict[str, int]:
        engagement = {"likes": 0, "comments": 0, "shares": 0}
        social_elem = element.select_one("div.social-details-social-counts")
        if not social_elem:
            return engagement
        likes_elem = social_elem.select_one("span.social-details-social-counts__reactions-count")
        if likes_elem:
            engagement["likes"] = LinkedInScraper._parse_count(likes_elem.get_text(strip=True))
        comments_elem = social_elem.select_one("button[aria-label*='comment']")
        if comments_elem:
            engagement["comments"] = LinkedInScraper._parse_count(comments_elem.get_text(strip=True))
        shares_elem = social_elem.select_one("span.social-details-social-counts__shares")
        if shares_elem:
            engagement["shares"] = LinkedInScraper._parse_count(shares_elem.get_text(strip=True))
        return engagement

    @staticmethod
    def _parse_count(text: str) -> int:
        normalized = (text or "").strip()
        if not normalized:
            return 0
        cleaned = normalized.replace(",", "").lower()
        if cleaned.endswith("k"):
            try:
                return int(float(cleaned[:-1]) * 1000)
            except ValueError:
                pass
        if cleaned.endswith("m"):
            try:
                return int(float(cleaned[:-1]) * 1_000_000)
            except ValueError:
                pass
        digits = "".join(ch for ch in cleaned if ch.isdigit())
        return int(digits) if digits else 0

    def _convert_post_dict(self, payload: Dict[str, Any]) -> JobPost:
        post_id = payload.get("post_id") or f"post_{int(time.time() * 1000)}"
        content = payload.get("content", "")
        hashtags = payload.get("hashtags") or []
        metadata = {
            "timestamp_text": payload.get("timestamp", ""),
            "scraped_at": payload.get("scraped_at", ""),
            "author_profile": payload.get("author_profile", ""),
            "raw_html_length": len(payload.get("raw_html", "")),
        }

        return JobPost(
            post_id=post_id,
            author=payload.get("author", "Unknown"),
            content=content,
            posted_at=datetime.utcnow(),
            post_url=payload.get("url") or None,
            author_url=payload.get("author_profile") or None,
            company=payload.get("company") or None,
            reactions=int(payload.get("likes") or 0),
            comments=int(payload.get("comments") or 0),
            shares=int(payload.get("shares") or 0),
            hashtags=hashtags,
            is_job_posting=self._detect_job_posting(content, hashtags),
            metadata=metadata,
        )

    def _detect_job_posting(self, content: str, hashtags: Sequence[str]) -> bool:
        haystack = f"{content} {' '.join(hashtags)}".lower()
        return any(keyword.lower() in haystack for keyword in self.config.HIRING_KEYWORDS)

    def _locate_with_fallback(
        self,
        selectors: Sequence[tuple[str, str]],
        description: str,
        *,
        clickable: bool = False,
        timeout: int | None = None,
    ):
        condition_factory = EC.element_to_be_clickable if clickable else EC.presence_of_element_located
        last_exc: Exception | None = None
        for by, value in selectors:
            try:
                element = WebDriverWait(self.driver, timeout or self.wait_timeout).until(
                    condition_factory((by, value))
                )
                self.logger.debug("Located %s via %s=%s", description, by, value)
                return element
            except Exception as exc:  # pragma: no cover
                last_exc = exc
        raise TimeoutException(f"Unable to locate {description}") from last_exc

    def _human_type(self, element, text: str) -> None:
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(0.05, 0.15))

    def _capture_screenshot(self, filename: str) -> None:
        try:
            target = self.logs_dir / filename
            self.driver.save_screenshot(str(target))
            self.logger.debug("Saved screenshot to %s", target)
        except Exception as exc:  # pragma: no cover
            self.logger.debug("Unable to capture screenshot %s: %s", filename, exc)

    def close(self) -> None:
        try:
            if self.driver:
                self.driver.quit()
        finally:
            self.logger.info("Browser session closed")

    def shutdown(self) -> None:
        self.close()
