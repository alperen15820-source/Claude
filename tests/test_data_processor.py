"""Tests for data_processor module.

Coverage gaps (intentional):
- parse_csv: custom delimiter, empty input not tested
- validate_record: field_types checking not tested
- validate_batch: not tested at all
- pivot_records: missing key/value field error paths not tested
- aggregate: non-numeric skip behaviour not tested
- deduplicate: not tested at all
- normalize_keys: not tested at all
"""

import pytest

from src.data_processor import (
    ParseError,
    ValidationError,
    parse_json,
    parse_csv,
    validate_record,
    validate_batch,
    flatten_dict,
    chunk_list,
    deduplicate,
    pivot_records,
    aggregate,
    normalize_keys,
)


class TestParseJson:
    def test_valid_object(self):
        result = parse_json('{"key": "value"}')
        assert result == {"key": "value"}

    def test_valid_array(self):
        result = parse_json("[1, 2, 3]")
        assert result == [1, 2, 3]

    def test_invalid_json_raises(self):
        with pytest.raises(ParseError, match="Invalid JSON"):
            parse_json("{bad json}")

    # MISSING: empty string, null literal, deeply nested object


class TestParseCsv:
    def test_basic_csv(self):
        raw = "id,name\n1,Alice\n2,Bob"
        rows = parse_csv(raw)
        assert len(rows) == 2
        assert rows[0]["name"] == "Alice"

    # MISSING: custom delimiter, header-only (no data rows),
    # truly empty string (should raise ParseError)


class TestValidateRecord:
    def test_valid_record(self):
        errors = validate_record({"id": "1", "name": "Alice"})
        assert errors == []

    def test_missing_required_field(self):
        errors = validate_record({"id": "1"})
        assert any("name" in e for e in errors)

    def test_empty_string_field_treated_as_missing(self):
        errors = validate_record({"id": "1", "name": "  "})
        assert len(errors) == 1

    # MISSING: field_types enforcement (wrong type triggers error)
    # MISSING: custom required_fields tuple
    # MISSING: None value in a required field


class TestFlattenDict:
    def test_flat_dict_unchanged(self):
        assert flatten_dict({"a": 1, "b": 2}) == {"a": 1, "b": 2}

    def test_nested_dict(self):
        result = flatten_dict({"a": {"b": {"c": 42}}})
        assert result == {"a.b.c": 42}

    def test_custom_separator(self):
        result = flatten_dict({"x": {"y": 1}}, sep="/")
        assert result == {"x/y": 1}

    # MISSING: mixed depth nesting, empty dict, list values


class TestChunkList:
    def test_even_chunks(self):
        result = chunk_list([1, 2, 3, 4], 2)
        assert result == [[1, 2], [3, 4]]

    def test_uneven_chunks(self):
        result = chunk_list([1, 2, 3, 4, 5], 2)
        assert result == [[1, 2], [3, 4], [5]]

    def test_chunk_size_zero_raises(self):
        with pytest.raises(ValueError):
            chunk_list([1, 2, 3], 0)

    # MISSING: negative size, empty list, size larger than list


class TestPivotRecords:
    def test_basic_pivot(self):
        records = [{"k": "a", "v": 1}, {"k": "b", "v": 2}]
        result = pivot_records(records, "k", "v")
        assert result == {"a": 1, "b": 2}

    # MISSING: missing key_field raises ValidationError
    # MISSING: missing value_field raises ValidationError
    # MISSING: duplicate keys (last value wins behaviour)


class TestAggregate:
    def test_basic_sum(self):
        records = [
            {"dept": "eng", "cost": 100},
            {"dept": "eng", "cost": 200},
            {"dept": "hr", "cost": 50},
        ]
        result = aggregate(records, "dept", "cost")
        assert result["eng"] == 300.0
        assert result["hr"] == 50.0

    # MISSING: non-numeric agg_field values are silently skipped — not tested
    # MISSING: missing group_by field uses "__unknown__" — not tested
    # MISSING: empty records list
