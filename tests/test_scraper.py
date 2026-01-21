"""Tests for the LinkedIn scraper orchestration layer."""
from __future__ import annotations

from typing import Dict, List, Tuple

import pytest

from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from src import scraper as scraper_module
from src.config import ScraperConfig


class FakeWait:
    """Minimal stand-in for selenium's WebDriverWait that evaluates predicates immediately."""

    def __init__(self, driver, timeout):
        self.driver = driver
        self.timeout = timeout

    def until(self, condition):
        result = condition(self.driver)
        if not result:
            raise TimeoutException("condition not satisfied")
        return result


class FakeEC:
    """Subset of expected conditions used by the scraper."""

    @staticmethod
    def presence_of_element_located(locator):
        def _predicate(driver):
            try:
                return driver.find_element(*locator)
            except NoSuchElementException:
                return False

        return _predicate

    @staticmethod
    def element_to_be_clickable(locator):
        def _predicate(driver):
            try:
                return driver.find_element(*locator)
            except NoSuchElementException:
                return False

        return _predicate

    @staticmethod
    def url_contains(partial: str):
        def _predicate(driver):
            return partial in driver.current_url

        return _predicate


class DummyElement:
    """Basic element supporting clear/send/click operations."""

    def __init__(self, text: str = "", attributes: Dict[str, str] | None = None):
        self.text = text
        self._attributes = attributes or {}
        self.cleared = False
        self.clicked = False
        self.sent_values: List[str] = []
        self.driver = None

    def attach_driver(self, driver) -> None:
        self.driver = driver

    def clear(self) -> None:
        self.cleared = True

    def send_keys(self, value) -> None:
        self.sent_values.append(value)
        if value == Keys.RETURN and self.driver is not None:
            self.driver.current_url = scraper_module.LinkedInScraper.FEED_URL

    def click(self) -> None:
        self.clicked = True

    def get_attribute(self, name: str):  # noqa: ANN001
        return self._attributes.get(name)

    def find_element(self, *args, **kwargs):  # noqa: ANN001, ANN002
        raise NoSuchElementException

    def find_elements(self, *args, **kwargs):  # noqa: ANN001, ANN002
        return []


class DummyDriver:
    """Simple driver that records navigation and exposes mapped elements."""

    def __init__(self) -> None:
        self.current_url = "https://www.linkedin.com/login"
        self.page_source = ""
        self.get_calls: List[str] = []
        self.added_cookies: List[Dict[str, str]] = []
        self.single_elements: Dict[Tuple[str, str], DummyElement] = {}
        self.multi_elements: Dict[Tuple[str, str], List[DummyElement]] = {}
        self.scrolled = 0
        self.closed = False

    def add_single(self, locator: Tuple[str, str], element: DummyElement) -> None:
        self.single_elements[locator] = element
        if hasattr(element, "attach_driver"):
            element.attach_driver(self)

    def add_multi(self, locator: Tuple[str, str], elements: List[DummyElement]) -> None:
        self.multi_elements[locator] = elements
        for element in elements:
            if hasattr(element, "attach_driver"):
                element.attach_driver(self)

    def get(self, url: str) -> None:
        self.get_calls.append(url)
        self.current_url = url

    def execute_script(self, script: str) -> None:  # noqa: ARG002
        self.scrolled += 1

    def quit(self) -> None:
        self.closed = True

    def add_cookie(self, cookie: Dict[str, str]) -> None:
        self.added_cookies.append(cookie)

    def get_cookies(self) -> List[Dict[str, str]]:
        return []

    def find_element(self, by: str, value: str) -> DummyElement:
        key = (by, value)
        if key not in self.single_elements:
            raise NoSuchElementException(f"Missing element for {key}")
        return self.single_elements[key]

    def find_elements(self, by: str, value: str) -> List[DummyElement]:
        return self.multi_elements.get((by, value), [])


class DummyPostElement:
    """WebElement stand-in with nested children for extract_post_data tests."""

    def __init__(self) -> None:
        self.attr_map: Dict[str, str] = {"data-urn": "urn:li:activity:789"}
        self.children: Dict[Tuple[str, str], DummyElement] = {}
        self.list_children: Dict[Tuple[str, str], List[DummyElement]] = {}

    def set_child(self, selector: str, element: DummyElement) -> None:
        self.children[(By.CSS_SELECTOR, selector)] = element

    def set_list(self, selector: str, elements: List[DummyElement]) -> None:
        self.list_children[(By.CSS_SELECTOR, selector)] = elements

    def get_attribute(self, name: str):  # noqa: ANN001
        return self.attr_map.get(name)

    def find_element(self, by: str, value: str) -> DummyElement:
        key = (by, value)
        if key not in self.children:
            raise NoSuchElementException
        return self.children[key]

    def find_elements(self, by: str, value: str) -> List[DummyElement]:
        return self.list_children.get((by, value), [])


@pytest.fixture
def scraper_setup(tmp_path, monkeypatch):
    """Provide a scraper instance wired to a dummy driver and fake waits."""

    driver = DummyDriver()
    monkeypatch.setattr(scraper_module, "WebDriverWait", FakeWait)
    monkeypatch.setattr(scraper_module, "EC", FakeEC)
    monkeypatch.setattr(scraper_module.LinkedInScraper, "_build_driver", lambda self: driver)

    config = ScraperConfig(
        linkedin_email="user@example.com",
        linkedin_password="super-secret",
        data_dir=tmp_path / "data",
        persist_session_cookies=False,
        use_random_user_agent=False,
        proxy_list=tuple(),
    )

    scraper = scraper_module.LinkedInScraper(config=config)
    scraper.simulate_mouse_movements = lambda *args, **kwargs: None
    scraper._persist_cookies = lambda *args, **kwargs: None  # type: ignore[attr-defined]
    scraper.smart_delay = lambda *args, **kwargs: None
    return scraper, driver


def test_login_submits_credentials_and_tracks_requests(scraper_setup) -> None:
    scraper, driver = scraper_setup
    username = DummyElement()
    password = DummyElement()
    driver.add_single((By.ID, "username"), username)
    driver.add_single((By.ID, "password"), password)

    scraper.login("user@example.com", "p@ssw0rd")

    assert driver.get_calls[0] == scraper_module.LinkedInScraper.LOGIN_URL
    assert username.cleared
    assert username.sent_values == ["user@example.com"]
    assert password.cleared
    assert password.sent_values[-2:] == ["p@ssw0rd", Keys.RETURN]
    assert scraper.requests_this_session == 1


def test_search_posts_navigates_and_clicks_filter(scraper_setup) -> None:
    scraper, driver = scraper_setup
    posts_button = DummyElement()
    driver.add_single((By.XPATH, "//button[contains(@aria-label, 'Posts')]") , posts_button)

    scraper.search_posts("hiring engineers")

    expected = (
        "https://www.linkedin.com/search/results/content/?keywords="
        "hiring+engineers&origin=GLOBAL_SEARCH_HEADER"
    )
    assert driver.get_calls[-1] == expected
    assert posts_button.clicked
    assert scraper.requests_this_session == 1


def test_extract_post_data_builds_job_post(scraper_setup) -> None:
    scraper, _driver = scraper_setup
    post_element = DummyPostElement()
    post_element.set_child("span.update-components-actor__name", DummyElement(text="Jamie Recruiter"))
    post_element.set_child("a.app-aware-link", DummyElement(attributes={"href": "https://linkedin.com/in/jamie"}))
    post_element.set_child("span.feed-shared-actor__sub-description", DummyElement(text="Talent Lead"))
    post_element.set_child("span.feed-shared-actor__description", DummyElement(text="Example Co"))
    post_element.set_child("div.update-components-text", DummyElement(text="We're #Hiring backend engineers"))
    post_element.set_child("span.visually-hidden", DummyElement(text="2 hours ago"))
    post_element.set_child(
        "span.social-details-social-counts__reactions-count",
        DummyElement(text="1.2k"),
    )
    post_element.set_child(
        "span.social-details-social-counts__comments",
        DummyElement(text="12"),
    )
    post_element.set_child(
        "span.social-details-social-counts__shares",
        DummyElement(text="3"),
    )
    post_element.set_list(
        "img",
        [DummyElement(attributes={"src": "https://cdn.example.com/image.png"})],
    )

    job_post = scraper.extract_post_data(post_element)

    assert job_post.post_id == "urn:li:activity:789"
    assert job_post.author == "Jamie Recruiter"
    assert job_post.author_headline == "Talent Lead"
    assert job_post.company == "Example Co"
    assert job_post.media_urls == ["https://cdn.example.com/image.png"]
    assert job_post.reactions == 1200
    assert job_post.comments == 12
    assert job_post.shares == 3
    assert "#Hiring" in job_post.hashtags
    assert job_post.is_job_posting is True
```}