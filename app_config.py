"""Load user-editable photo organizer settings."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


DEFAULT_CATEGORIES = (
    "\uc5ec\ud589",
    "\uc74c\uc2dd",
    "\ucde8\ubbf8",
    "\uc601\uc218\uc99d",
    "\ud559\ud68c",
)
DEFAULT_FALLBACK_CATEGORY = "\uae30\ud0c0"
DEFAULT_FALLBACK_FEATURE = "\ubbf8\ubd84\ub958"
DEFAULT_CONFIDENCE_THRESHOLD = 0.55


@dataclass(frozen=True)
class AppConfig:
    """User-editable classification settings."""

    categories: tuple[str, ...]
    fallback_category: str
    fallback_feature: str
    confidence_threshold: float


def load_app_config(config_path: Path) -> AppConfig:
    """Load config from JSON, falling back to defaults when it does not exist."""
    if not config_path.exists():
        return get_default_config()

    raw_config = json.loads(config_path.read_text(encoding="utf-8"))
    return parse_app_config(raw_config)


def get_default_config() -> AppConfig:
    """Return built-in defaults."""
    return AppConfig(
        categories=DEFAULT_CATEGORIES,
        fallback_category=DEFAULT_FALLBACK_CATEGORY,
        fallback_feature=DEFAULT_FALLBACK_FEATURE,
        confidence_threshold=DEFAULT_CONFIDENCE_THRESHOLD,
    )


def parse_app_config(raw_config: dict[str, Any]) -> AppConfig:
    """Parse config JSON into AppConfig."""
    raw_categories = raw_config.get("categories", DEFAULT_CATEGORIES)
    categories = tuple(str(category).strip() for category in raw_categories if str(category).strip())
    if not categories:
        categories = DEFAULT_CATEGORIES

    fallback_category = str(
        raw_config.get("fallback_category", DEFAULT_FALLBACK_CATEGORY)
    ).strip() or DEFAULT_FALLBACK_CATEGORY
    fallback_feature = str(
        raw_config.get("fallback_feature", DEFAULT_FALLBACK_FEATURE)
    ).strip() or DEFAULT_FALLBACK_FEATURE

    try:
        confidence_threshold = float(
            raw_config.get("confidence_threshold", DEFAULT_CONFIDENCE_THRESHOLD)
        )
    except (TypeError, ValueError):
        confidence_threshold = DEFAULT_CONFIDENCE_THRESHOLD

    return AppConfig(
        categories=categories,
        fallback_category=fallback_category,
        fallback_feature=fallback_feature,
        confidence_threshold=confidence_threshold,
    )
