# Test Coverage Analysis

Generated: 2026-02-19
Tool: pytest-cov 7.0 with branch coverage enabled
Test suite: 59 tests, **59 passed, 0 failed**

---

## Overall Summary

| Module | Statements | Missed | Branch coverage | Overall |
|---|---|---|---|---|
| `src/user_auth.py` | 79 | 11 | 79% | **84%** |
| `src/task_manager.py` | 101 | 20 | 65% | **78%** |
| `src/data_processor.py` | 75 | 19 | 56% | **69%** |
| `src/utils.py` | 63 | 30 | 32% | **47%** |
| **TOTAL** | **318** | **80** | **59%** | **71%** |

Branch coverage (59%) is notably lower than line coverage (75%), meaning existing tests often take only the happy path through conditional logic.

---

## Module-by-Module Analysis

### 1. `src/user_auth.py` — 84% lines / 79% branches

The best-covered module. Registration and basic login flows are well tested. However several important paths are untested.

**Bug found during analysis**
`validate_email` used the regex `[\w-]+\.[a-zA-Z]{2,}` for the domain, which rejects multi-level TLDs (e.g., `user@example.co.uk`). The regex was corrected to `([\w-]+\.)+[a-zA-Z]{2,}`.

**Uncovered lines/branches**

| Location | Lines | What is missed |
|---|---|---|
| `validate_password_strength` | 60 | "no special character" failure branch |
| `UserStore.login` — lockout check | 98–105 | The `locked_until` expiry branch: when a locked account is accessed after the 5-minute window has elapsed, state is reset and login is retried. This branch is never exercised. |
| `UserStore.deactivate` | 122–125 | Entire method is untested (0% coverage) |
| `UserStore.get_user` | 128 | Entire method is untested (0% coverage) |

**Improvement proposals**

1. **Password-strength failures** — add a parametrized test covering each of the 5 failure rules individually.
2. **Lockout expiry** — use `unittest.mock.patch('time.time', ...)` to simulate time advancing past `LOCKOUT_DURATION`. Assert that `failed_login_attempts` resets to 0 and a correct password succeeds.
3. **Account deactivation** — test happy path (user is deactivated), "user not found" error, and that a deactivated user can still be logged in (deactivation is currently not enforced in `login` — this gap in *business logic* should also be discussed).
4. **`get_user` method** — trivial to test but currently has 0% coverage; add both the "found" and "not found" cases.

---

### 2. `src/task_manager.py` — 78% lines / 65% branches

CRUD and the most common status transitions are covered. Three entire methods and most error branches are not tested.

**Uncovered lines/branches**

| Location | Lines | What is missed |
|---|---|---|
| `update_task` — unknown field guard | 87 | Passing an unknown field name should raise `TaskError`; never tested |
| `update_task` — empty title guard | 89 | `title=""` should raise `TaskError`; never tested |
| `complete_task` — guard branch | 116 | Completing a `CANCELLED` or `DONE` task should raise; only the happy path is tested |
| `cancel_task` | 124–129 | **0% coverage** — the entire method is untested |
| `filter_by_assignee` | 145 | **0% coverage** |
| `filter_by_tag` | 148 | **0% coverage** |
| `get_overdue_tasks` | 151–152 | **0% coverage** — requires time mocking |
| `get_summary` | 161–169 | **0% coverage** — returns aggregate statistics used by callers |

**Improvement proposals**

1. **`cancel_task`** — add tests for: cancelling a `TODO` task, cancelling an `IN_PROGRESS` task, and attempting to cancel a `DONE` task (should raise).
2. **State-machine completeness** — map all `(current_status, action)` pairs and ensure each invalid transition raises `TaskError`. Currently the state machine has 4 statuses × 3 transitions = 12 combinations, only ~4 are tested.
3. **Filter methods** — `filter_by_assignee` and `filter_by_tag` are trivial one-liners but have 0% coverage; add targeted tests including "no matches" empty-list cases.
4. **`get_overdue_tasks`** — mock `time.time` to create tasks with `due_date` in the past/future and assert correct inclusion/exclusion.
5. **`get_summary`** — create a mixed set of tasks and assert all keys in the returned dict are correct, including the `overdue` count.
6. **`update_task` guards** — test that passing an unrecognised field name and an empty title both raise `TaskError` with descriptive messages.

---

### 3. `src/data_processor.py` — 69% lines / 56% branches

Parsing and transformation happy paths are tested, but error branches and two entire functions are at 0%.

**Uncovered lines/branches**

| Location | Lines | What is missed |
|---|---|---|
| `parse_csv` — empty-input guard | 39 | Empty CSV string should raise `ParseError` |
| `validate_record` — `field_types` check | 65–68 | Type-mismatch validation is completely untested |
| `validate_batch` | 81 | **0% coverage** — the public batch-validation API is never called |
| `normalize_keys` | 107 | **0% coverage** |
| `deduplicate` | 119–126 | **0% coverage** — including duplicated-key suppression and already-unique lists |
| `pivot_records` error paths | 138, 142 | Both `ValidationError` raises (missing key/value field) are untested |
| `aggregate` — non-numeric skip | 160–161 | The `except (TypeError, ValueError): continue` branch is never hit |

**Improvement proposals**

1. **`parse_csv` edge cases** — add tests for: truly empty string (raises `ParseError`), custom delimiter, header row with no data rows (should return `[]` without error).
2. **`validate_record` with `field_types`** — add a test that passes a record with a value of the wrong type and asserts the error message is generated correctly.
3. **`validate_batch`** — this is the primary public API for bulk validation; test with a mixed list containing both valid and invalid records, and assert the returned dict maps correct indices to error lists.
4. **`normalize_keys`** — add tests for keys with mixed case, spaces, and combinations.
5. **`deduplicate`** — test with duplicates (first occurrence kept), with an already-unique list (no change), and with an empty list.
6. **`pivot_records` error paths** — test both `ValidationError` raises (missing `key_field` and missing `value_field`).
7. **`aggregate` non-numeric handling** — add a record where `agg_field` is a non-numeric string and assert the record is silently skipped without raising.

---

### 4. `src/utils.py` — 47% lines / 32% branches

The lowest-coverage module. Several string and collection utilities have **0% coverage** — they are imported in tests but never called.

**Uncovered functions (0% coverage)**

| Function | What it does |
|---|---|
| `camel_to_snake` | Converts `camelCase` → `snake_case` |
| `snake_to_camel` | Converts `snake_case` → `camelCase` |
| `utcnow` | Returns current UTC datetime |
| `format_datetime` | Formats a datetime as a string |
| `days_until` | Returns days until a future datetime |
| `deep_merge` | Recursively merges two dicts |
| `flatten_list` | Recursively flattens nested lists |
| `group_by` | Groups list items by a key function |
| `first` | Returns first list item matching a predicate |

**Partially covered (missing branches)**

| Function | Coverage | What is missed |
|---|---|---|
| `clamp` | 60% | The `lo > hi` guard branch raises `ValueError` but is never triggered |

**Improvement proposals**

1. **Case-conversion functions** — add tests for `camel_to_snake` and `snake_to_camel` covering: already-lowercase input, PascalCase, consecutive capitals (e.g. `parseHTTPResponse`), and round-trip conversions.
2. **Date/time utilities** — add tests for `format_datetime` with a known fixed datetime, `days_until` for past (negative), future (positive), and today (0) scenarios. Mock `utcnow` where determinism is needed.
3. **`deep_merge`** — add tests for: non-overlapping keys (both sets preserved), overlapping scalar values (override wins), overlapping nested dicts (recursive merge), and `None` override values.
4. **`flatten_list`** — add tests for: already-flat list (unchanged), single level of nesting, multiple levels of nesting, and empty list.
5. **`group_by`** — test with a real key function (e.g., `lambda x: x["dept"]`), including a case where all items fall into the same group.
6. **`first`** — test with a predicate that matches (first match returned), no predicate (first item returned), no match (`None` returned), and empty list (`None` returned).
7. **`clamp` error branch** — test that `clamp(5, 10, 0)` (i.e., `lo > hi`) raises `ValueError`.

---

## Prioritised Improvement Roadmap

Priority is ordered by risk (business criticality × coverage gap):

| # | Area | Risk | Effort | Why |
|---|---|---|---|---|
| 1 | `UserStore.login` — lockout expiry | High | Low | Security-critical time-dependent logic; currently zero branch coverage |
| 2 | `TaskManager.cancel_task` | High | Low | Zero coverage on an entire state-transition method |
| 3 | `validate_password_strength` individual failures | High | Low | Each unchecked rule is a potential silent security regression |
| 4 | `validate_batch` | High | Medium | Primary public API for bulk data validation; 0% coverage |
| 5 | `TaskManager.get_summary` | Medium | Low | Aggregation logic; 0% coverage |
| 6 | `TaskManager.get_overdue_tasks` | Medium | Low | Requires time mocking; scheduling logic is untested |
| 7 | `utils.deep_merge` | Medium | Low | Used across config merging; recursive branch entirely uncovered |
| 8 | `data_processor.deduplicate` | Medium | Low | Zero coverage; simple but relied-upon transformation |
| 9 | `UserStore.deactivate` | Medium | Low | Zero coverage; deactivation is not enforced in login either |
| 10 | `utils` string/collection functions | Low | Low | Zero coverage but easy to add; improves overall project coverage to ~85% |

---

## Coverage Targets Recommended

| Phase | Target | Notes |
|---|---|---|
| Immediate | 85% line / 75% branch | Achievable by completing items 1–5 above |
| Short-term | 90% line / 85% branch | Add parametrised edge-case tests for all validators |
| Long-term | 95% line / 90% branch | Remaining `utils` + integration-level tests |
