"""Tests for utils module.

Coverage gaps (intentional):
- camel_to_snake / snake_to_camel: not tested
- clamp: only happy path tested, edge cases missing
- days_until: not tested
- deep_merge: not tested
- flatten_list: not tested
- group_by: not tested
- first: not tested
"""

import pytest

from src.utils import (
    slugify,
    truncate,
    safe_divide,
    percentage,
    clamp,
    flatten_list,
    deep_merge,
    camel_to_snake,
    snake_to_camel,
    group_by,
    first,
)


class TestSlugify:
    def test_basic(self):
        assert slugify("Hello World") == "hello-world"

    def test_special_chars_removed(self):
        assert slugify("Hello, World!") == "hello-world"

    def test_multiple_spaces(self):
        assert slugify("foo   bar") == "foo-bar"

    def test_leading_trailing_hyphens(self):
        assert slugify("--foo bar--") == "foo-bar"

    # MISSING: empty string, unicode characters, already-slugified input


class TestTruncate:
    def test_short_string_unchanged(self):
        assert truncate("hi", 10) == "hi"

    def test_long_string_truncated(self):
        result = truncate("Hello World", 8)
        assert result == "Hello..."
        assert len(result) == 8

    def test_custom_suffix(self):
        assert truncate("Hello World", 7, suffix="--") == "Hello--"

    def test_max_length_too_small_raises(self):
        with pytest.raises(ValueError):
            truncate("anything", 1)  # suffix "..." is 3 chars > 1

    # MISSING: exact boundary (len(text) == max_length), empty string


class TestSafeDivide:
    def test_normal_division(self):
        assert safe_divide(10, 4) == 2.5

    def test_divide_by_zero_returns_default(self):
        assert safe_divide(5, 0) == 0.0

    def test_custom_default(self):
        assert safe_divide(1, 0, default=-1) == -1

    # MISSING: negative numerator/denominator, very large numbers


class TestPercentage:
    def test_half(self):
        assert percentage(50, 100) == 50.0

    def test_zero_total(self):
        assert percentage(5, 0) == 0.0

    # MISSING: percentage > 100, floating-point inputs


class TestClamp:
    def test_within_range(self):
        assert clamp(5.0, 0.0, 10.0) == 5.0

    # MISSING: value below lo, value above hi, lo == hi, lo > hi raises ValueError


# NOTE: The following functions have ZERO test coverage:
# - camel_to_snake
# - snake_to_camel
# - days_until
# - format_datetime
# - utcnow
# - deep_merge
# - flatten_list
# - group_by
# - first
