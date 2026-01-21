"""Enhanced configuration helpers for the LinkedIn hiring scraper."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from dotenv import load_dotenv

load_dotenv()


class Config:
    """Container for runtime configuration and filter vocabularies."""

    JOB_TITLES_DEFAULT: Tuple[str, ...] = (
        "software engineer",
        "software development engineer",
        "sde",
        "sde-1",
        "sde-2",
        "sde-3",
        "backend engineer",
        "frontend engineer",
        "full stack engineer",
        "full-stack developer",
        "software developer",
        "senior software engineer",
        "junior software engineer",
        "staff software engineer",
        "principal engineer",
        "machine learning engineer",
        "data engineer",
        "devops engineer",
        "cloud engineer",
    )

    HIRING_KEYWORDS_DEFAULT: Tuple[str, ...] = (
        "hiring",
        "we're hiring",
        "we are hiring",
        "now hiring",
        "job opening",
        "open position",
        "join our team",
        "looking for",
        "seeking",
        "recruiting",
        "careers",
        "opportunity",
    )

    USA_LOCATIONS_DEFAULT: Dict[str, Sequence[str]] = {
        "states": (
            "Alabama",
            "Alaska",
            "Arizona",
            "Arkansas",
            "California",
            "Colorado",
            "Connecticut",
            "Delaware",
            "Florida",
            "Georgia",
            "Hawaii",
            "Idaho",
            "Illinois",
            "Indiana",
            "Iowa",
            "Kansas",
            "Kentucky",
            "Louisiana",
            "Maine",
            "Maryland",
            "Massachusetts",
            "Michigan",
            "Minnesota",
            "Mississippi",
            "Missouri",
            "Montana",
            "Nebraska",
            "Nevada",
            "New Hampshire",
            "New Jersey",
            "New Mexico",
            "New York",
            "North Carolina",
            "North Dakota",
            "Ohio",
            "Oklahoma",
            "Oregon",
            "Pennsylvania",
            "Rhode Island",
            "South Carolina",
            "South Dakota",
            "Tennessee",
            "Texas",
            "Utah",
            "Vermont",
            "Virginia",
            "Washington",
            "West Virginia",
            "Wisconsin",
            "Wyoming",
        ),
        "state_codes": (
            "AL",
            "AK",
            "AZ",
            "AR",
            "CA",
            "CO",
            "CT",
            "DE",
            "FL",
            "GA",
            "HI",
            "ID",
            "IL",
            "IN",
            "IA",
            "KS",
            "KY",
            "LA",
            "ME",
            "MD",
            "MA",
            "MI",
            "MN",
            "MS",
            "MO",
            "MT",
            "NE",
            "NV",
            "NH",
            "NJ",
            "NM",
            "NY",
            "NC",
            "ND",
            "OH",
            "OK",
            "OR",
            "PA",
            "RI",
            "SC",
            "SD",
            "TN",
            "TX",
            "UT",
            "VT",
            "VA",
            "WA",
            "WV",
            "WI",
            "WY",
        ),
        "major_cities": (
            "New York",
            "Los Angeles",
            "Chicago",
            "Houston",
            "Phoenix",
            "Philadelphia",
            "San Antonio",
            "San Diego",
            "Dallas",
            "San Jose",
            "Austin",
            "Jacksonville",
            "Fort Worth",
            "Columbus",
            "San Francisco",
            "Charlotte",
            "Indianapolis",
            "Seattle",
            "Denver",
            "Boston",
            "Washington DC",
            "Nashville",
            "Detroit",
            "Portland",
            "Las Vegas",
            "Miami",
            "Atlanta",
            "Raleigh",
            "Minneapolis",
            "Tampa",
        ),
        "tech_hubs": (
            "Silicon Valley",
            "Bay Area",
            "Seattle",
            "Austin",
            "Boston",
            "NYC",
            "San Francisco",
            "Palo Alto",
            "Mountain View",
            "Sunnyvale",
            "Redmond",
            "Cambridge",
            "Boulder",
            "San Diego",
            "Portland",
            "Raleigh-Durham",
            "Research Triangle",
            "Denver",
            "Atlanta",
            "Washington DC",
            "Arlington",
        ),
        "keywords": ("USA", "United States", "US", "Remote USA", "Remote - US"),
    }

    SEARCH_QUERIES_DEFAULT: Tuple[str, ...] = (
        "software engineer hiring USA",
        "SDE hiring United States",
        "software development engineer opening USA",
        "backend engineer hiring US",
        "frontend engineer job USA",
        "full stack engineer hiring USA",
    )

    EXCLUDE_KEYWORDS_DEFAULT: Tuple[str, ...] = (
        "India",
        "Canada",
        "UK",
        "Europe",
        "Asia",
        "Mexico",
        "overseas",
        "international",
        "offshore",
    )

    TECH_KEYWORDS_DEFAULT: Tuple[str, ...] = (
        "programming",
        "coding",
        "software development",
        "algorithms",
        "data structures",
        "api",
        "backend",
        "frontend",
        "full stack",
        "java",
        "python",
        "javascript",
        "c++",
        "react",
        "node",
        "aws",
        "cloud",
        "microservices",
        "agile",
        "git",
        "docker",
    )

    TECH_STACK_DEFAULT: Tuple[str, ...] = (
        "Python",
        "Java",
        "JavaScript",
        "TypeScript",
        "C++",
        "C#",
        "Go",
        "Rust",
        "React",
        "Angular",
        "Vue",
        "Node.js",
        "Django",
        "Flask",
        "Spring",
        "AWS",
        "Azure",
        "GCP",
        "Docker",
        "Kubernetes",
        "MongoDB",
        "PostgreSQL",
        "MySQL",
        "Redis",
        "Kafka",
        "RabbitMQ",
        "GraphQL",
        "REST",
    )

    def __init__(self) -> None:
        self.project_root = Path(__file__).resolve().parents[1]
        data_root = Path(os.getenv("DATA_DIR", self.project_root / "data"))
        self._raw_dir = Path(os.getenv("RAW_DATA_DIR", data_root / "raw")).resolve()
        self._processed_dir = Path(
            os.getenv("OUTPUT_DIR", data_root / "processed")
        ).resolve()
        self._raw_dir.mkdir(parents=True, exist_ok=True)
        self._processed_dir.mkdir(parents=True, exist_ok=True)

        self.LINKEDIN_EMAIL = os.getenv("LINKEDIN_EMAIL", "")
        self.LINKEDIN_PASSWORD = os.getenv("LINKEDIN_PASSWORD", "")
        self.linkedin_email = self.LINKEDIN_EMAIL
        self.linkedin_password = self.LINKEDIN_PASSWORD

        self.headless = self._env_bool("HEADLESS_MODE", False)
        self.user_agent = os.getenv(
            "SCRAPER_USER_AGENT",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
        )
        selenium_driver_path = os.getenv("SELENIUM_DRIVER_PATH")
        self.selenium_driver_path = (
            Path(selenium_driver_path).expanduser() if selenium_driver_path else None
        )
        self.scrape_delay_min = float(os.getenv("SCRAPE_DELAY_MIN", "3"))
        self.scrape_delay_max = float(os.getenv("SCRAPE_DELAY_MAX", "7"))
        if self.scrape_delay_max < self.scrape_delay_min:
            self.scrape_delay_min, self.scrape_delay_max = (
                self.scrape_delay_max,
                self.scrape_delay_min,
            )
        self.max_posts_per_keyword = int(os.getenv("MAX_POSTS_PER_KEYWORD", "50"))
        self.max_scroll_count = int(os.getenv("MAX_SCROLL_COUNT", "10"))
        self.max_posts_per_run = int(os.getenv("MAX_POSTS_PER_RUN", "200"))
        self.max_requests_per_session = int(os.getenv("MAX_REQUESTS_PER_SESSION", "120"))
        self.max_retry_attempts = int(os.getenv("MAX_RETRY_ATTEMPTS", "3"))
        self.retry_backoff_factor = float(os.getenv("RETRY_BACKOFF_FACTOR", "2"))
        self.download_wait_seconds = int(os.getenv("SCRAPER_WAIT_SECONDS", "5"))
        self.persist_session_cookies = self._env_bool("ENABLE_SESSION_COOKIES", True)
        self.session_cookie_path = Path(
            os.getenv("SESSION_COOKIE_PATH", data_root / "session_cookies.json")
        ).resolve()
        self.use_random_user_agent = self._env_bool("USE_RANDOM_USER_AGENT", True)
        self.enable_mouse_movements = self._env_bool("ENABLE_MOUSE_MOVES", True)
        self.viewport_width_range = (
            int(os.getenv("VIEWPORT_WIDTH_MIN", "1280")),
            int(os.getenv("VIEWPORT_WIDTH_MAX", "1920")),
        )
        self.viewport_height_range = (
            int(os.getenv("VIEWPORT_HEIGHT_MIN", "720")),
            int(os.getenv("VIEWPORT_HEIGHT_MAX", "1080")),
        )
        self.proxy_list = tuple(
            proxy.strip()
            for proxy in os.getenv("SCRAPER_PROXIES", "").split(",")
            if proxy.strip()
        )
        self.rotate_proxies = self._env_bool("ROTATE_PROXIES", False)
        self.log_level = os.getenv("SCRAPER_LOG_LEVEL", "INFO")
        self.output_formats = tuple(
            fmt.strip().lower()
            for fmt in os.getenv("OUTPUT_FORMAT", "csv,json").split(",")
            if fmt.strip()
        )
        self.raw_output_formats = tuple(
            fmt.strip().lower()
            for fmt in os.getenv("SCRAPER_OUTPUT_FORMATS", "").split(",")
            if fmt.strip()
        )
        self.date_filter_window = os.getenv("DATE_FILTER_WINDOW", "Past Month")

        self.JOB_TITLES = self._env_list("JOB_TITLES", self.JOB_TITLES_DEFAULT)
        self.HIRING_KEYWORDS = self._env_list(
            "HIRING_KEYWORDS", self.HIRING_KEYWORDS_DEFAULT
        )
        self.search_keywords = self.HIRING_KEYWORDS
        self.USA_LOCATIONS = {
            key: tuple(self._env_list(f"USA_{key.upper()}", default))
            for key, default in self.USA_LOCATIONS_DEFAULT.items()
        }
        self.SEARCH_QUERIES = self._env_list(
            "SEARCH_QUERIES", self.SEARCH_QUERIES_DEFAULT
        )
        self.EXCLUDE_KEYWORDS = self._env_list(
            "EXCLUDE_KEYWORDS", self.EXCLUDE_KEYWORDS_DEFAULT
        )
        self.tech_keywords = self._env_list(
            "TECH_KEYWORDS", self.TECH_KEYWORDS_DEFAULT
        )
        self.tech_stack = self._env_list("TECH_STACK", self.TECH_STACK_DEFAULT)
        self.min_confidence_score = float(
            os.getenv("MIN_CONFIDENCE_SCORE", "0.7")
        )

        self.schedule_frequency = os.getenv("SCHEDULE_FREQUENCY", "daily").lower()
        self.schedule_time = os.getenv("SCHEDULE_TIME", "09:00")
        self.schedule_day = os.getenv("SCHEDULE_DAY", "monday").lower()
        self.email_enabled = self._env_bool("EMAIL_NOTIFICATIONS", False)
        self.email_sender = os.getenv("EMAIL_SENDER", "")
        recipients = os.getenv("EMAIL_RECIPIENTS", "")
        self.email_recipients = [addr.strip() for addr in recipients.split(",") if addr.strip()]
        self.smtp_server = os.getenv("SMTP_SERVER", "")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_username = os.getenv("SMTP_USERNAME", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")

    @property
    def raw_data_dir(self) -> Path:
        return self._raw_dir

    @property
    def processed_data_dir(self) -> Path:
        return self._processed_dir

    @staticmethod
    def _env_bool(name: str, default: bool) -> bool:
        raw = os.getenv(name)
        if raw is None:
            return default
        return raw.strip().lower() in {"1", "true", "yes", "on"}

    @staticmethod
    def _env_list(name: str, default: Sequence[str]) -> Tuple[str, ...]:
        raw = os.getenv(name)
        if not raw:
            return tuple(default)
        tokens: List[str] = [token.strip() for token in raw.split(",") if token.strip()]
        return tuple(tokens or default)


def load_config() -> Config:
    """Backward compatible helper that instantiates a Config object."""

    return Config()


ScraperConfig = Config
