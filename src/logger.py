"""Central logging utilities for the LinkedIn scraper."""
from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

LOG_DIR = Path(__file__).resolve().parents[1] / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
_LOGGER: Optional[logging.Logger] = None

LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
DEFAULT_LOG_FILE = LOG_DIR / "scraper.log"


def _normalize_level(level_name: str | int | None) -> int:
    if isinstance(level_name, int):
        return level_name
    if isinstance(level_name, str):
        normalized = level_name.strip().upper()
        return getattr(logging, normalized, logging.INFO)
    return logging.INFO


def configure_logging(level: str | int = "INFO") -> logging.Logger:
    """Configure the shared logger instance if not already initialized."""

    global _LOGGER
    if _LOGGER is None:
        logger = logging.getLogger("linkedin_scraper")
        logger.setLevel(logging.DEBUG)

        formatter = logging.Formatter(LOG_FORMAT)

        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        logger.addHandler(stream_handler)

        file_handler = RotatingFileHandler(
            DEFAULT_LOG_FILE,
            maxBytes=2 * 1024 * 1024,
            backupCount=5,
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        _LOGGER = logger

    level_value = _normalize_level(level)
    if _LOGGER is not None:
        _LOGGER.setLevel(level_value)
        for handler in _LOGGER.handlers:
            handler.setLevel(level_value)
    return _LOGGER


def get_logger(name: str | None = None, level: str | int = "INFO") -> logging.Logger:
    """Return a child logger configured with shared handlers."""

    root_logger = configure_logging(level)
    if not name:
        return root_logger
    return root_logger.getChild(name)
