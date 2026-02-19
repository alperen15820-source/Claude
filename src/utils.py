"""General-purpose utility helpers."""

import re
from datetime import datetime, timezone
from typing import Any


# ---------------------------------------------------------------------------
# String utilities
# ---------------------------------------------------------------------------


def slugify(text: str) -> str:
    """Convert text to a URL-friendly slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    text = re.sub(r"^-+|-+$", "", text)
    return text


def truncate(text: str, max_length: int, suffix: str = "...") -> str:
    """Truncate *text* to *max_length* characters, appending *suffix* if cut."""
    if max_length < len(suffix):
        raise ValueError("max_length must be >= len(suffix).")
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def camel_to_snake(name: str) -> str:
    """Convert camelCase or PascalCase to snake_case."""
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


def snake_to_camel(name: str) -> str:
    """Convert snake_case to camelCase."""
    components = name.split("_")
    return components[0] + "".join(x.title() for x in components[1:])


# ---------------------------------------------------------------------------
# Number utilities
# ---------------------------------------------------------------------------


def clamp(value: float, lo: float, hi: float) -> float:
    """Clamp *value* to the inclusive range [lo, hi]."""
    if lo > hi:
        raise ValueError(f"lo ({lo}) must be <= hi ({hi}).")
    return max(lo, min(hi, value))


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Return numerator/denominator, or *default* if denominator is zero."""
    if denominator == 0:
        return default
    return numerator / denominator


def percentage(part: float, total: float) -> float:
    """Return what percentage *part* is of *total* (0–100)."""
    return safe_divide(part, total, default=0.0) * 100


# ---------------------------------------------------------------------------
# Date / time utilities
# ---------------------------------------------------------------------------


def utcnow() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


def format_datetime(dt: datetime, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format a datetime object as a string."""
    return dt.strftime(fmt)


def days_until(dt: datetime) -> int:
    """Return the number of whole days until *dt* (negative if in the past)."""
    delta = dt - utcnow()
    return delta.days


# ---------------------------------------------------------------------------
# Collection utilities
# ---------------------------------------------------------------------------


def deep_merge(base: dict, override: dict) -> dict:
    """
    Recursively merge *override* into *base*.

    Values in *override* take precedence; nested dicts are merged recursively.
    """
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def flatten_list(nested: list) -> list:
    """Recursively flatten a nested list."""
    result: list = []
    for item in nested:
        if isinstance(item, list):
            result.extend(flatten_list(item))
        else:
            result.append(item)
    return result


def group_by(items: list[Any], key_fn) -> dict:
    """Group items into a dict of lists using *key_fn* to extract the group key."""
    result: dict = {}
    for item in items:
        k = key_fn(item)
        result.setdefault(k, []).append(item)
    return result


def first(items: list[Any], predicate=None) -> Any:
    """Return the first item matching *predicate*, or None."""
    for item in items:
        if predicate is None or predicate(item):
            return item
    return None
