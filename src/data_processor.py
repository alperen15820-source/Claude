"""Data processing and transformation utilities."""

from typing import Any, Optional
import json
import csv
import io


class ParseError(Exception):
    pass


class ValidationError(Exception):
    pass


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------


def parse_json(raw: str) -> Any:
    """Parse a JSON string, raising ParseError on failure."""
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ParseError(f"Invalid JSON: {exc}") from exc


def parse_csv(raw: str, delimiter: str = ",") -> list[dict[str, str]]:
    """
    Parse a CSV string into a list of dicts.

    The first row is treated as the header.
    """
    reader = csv.DictReader(io.StringIO(raw), delimiter=delimiter)
    rows = list(reader)
    if not rows and not reader.fieldnames:
        raise ParseError("CSV input is empty or has no header row.")
    return rows


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

REQUIRED_FIELDS_DEFAULT = ("id", "name")


def validate_record(
    record: dict,
    required_fields: tuple = REQUIRED_FIELDS_DEFAULT,
    field_types: Optional[dict] = None,
) -> list[str]:
    """
    Validate a single record dict.

    Returns a list of error strings (empty list = valid).
    """
    errors: list[str] = []
    for f in required_fields:
        if f not in record or record[f] is None or str(record[f]).strip() == "":
            errors.append(f"Missing required field: '{f}'.")
    if field_types:
        for field_name, expected_type in field_types.items():
            if field_name in record:
                if not isinstance(record[field_name], expected_type):
                    errors.append(
                        f"Field '{field_name}' expected {expected_type.__name__}, "
                        f"got {type(record[field_name]).__name__}."
                    )
    return errors


def validate_batch(
    records: list[dict],
    required_fields: tuple = REQUIRED_FIELDS_DEFAULT,
    field_types: Optional[dict] = None,
) -> dict[int, list[str]]:
    """Validate a list of records. Returns {index: [errors]} for invalid records."""
    return {
        i: errs
        for i, record in enumerate(records)
        if (errs := validate_record(record, required_fields, field_types))
    }


# ---------------------------------------------------------------------------
# Transformation helpers
# ---------------------------------------------------------------------------


def flatten_dict(d: dict, parent_key: str = "", sep: str = ".") -> dict:
    """Recursively flatten a nested dict."""
    items: list[tuple[str, Any]] = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def normalize_keys(d: dict) -> dict:
    """Convert all keys to lowercase and replace spaces with underscores."""
    return {k.lower().replace(" ", "_"): v for k, v in d.items()}


def chunk_list(lst: list, size: int) -> list[list]:
    """Split a list into chunks of *size*."""
    if size <= 0:
        raise ValueError("Chunk size must be a positive integer.")
    return [lst[i : i + size] for i in range(0, len(lst), size)]


def deduplicate(records: list[dict], key: str) -> list[dict]:
    """Return a deduplicated list keeping the first occurrence of each key value."""
    seen: set = set()
    result: list[dict] = []
    for record in records:
        val = record.get(key)
        if val not in seen:
            seen.add(val)
            result.append(record)
    return result


def pivot_records(records: list[dict], key_field: str, value_field: str) -> dict:
    """
    Turn [{key_field: k, value_field: v, ...}] into {k: v}.

    Raises ValidationError if key_field or value_field is missing from a record.
    """
    result: dict = {}
    for i, record in enumerate(records):
        if key_field not in record:
            raise ValidationError(
                f"Record {i} missing key field '{key_field}'."
            )
        if value_field not in record:
            raise ValidationError(
                f"Record {i} missing value field '{value_field}'."
            )
        result[record[key_field]] = record[value_field]
    return result


def aggregate(records: list[dict], group_by: str, agg_field: str) -> dict:
    """
    Group records by *group_by* field and sum *agg_field* values.

    Non-numeric values for *agg_field* are skipped.
    """
    result: dict[str, float] = {}
    for record in records:
        group_val = record.get(group_by, "__unknown__")
        try:
            agg_val = float(record.get(agg_field, 0))
        except (TypeError, ValueError):
            continue
        result[group_val] = result.get(group_val, 0.0) + agg_val
    return result
