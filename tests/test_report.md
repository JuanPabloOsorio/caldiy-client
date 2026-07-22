# Test Report: Cal.diy Client — EventTypes Resource Test Suite

**Date:** 2026-07-08
**Scope:** Unit and integration tests for the `EventTypesResource` methods (`get_all_event_types`, `get_event_type_by_id`, `create_event_type`, `update_event_type`, `delete_event_type`) including custom exception classes and `ExceptionHandler` behavior.
**Status:** Unit tests: **41 new tests added, all 41 pass**. Integration tests: **8 new tests added** (require live API credentials). Existing pre-existing failures unchanged (19).

---

## 0. Current Test Results (Updated 2026-07-08)

### Unit Tests (`tests/test_client.py`)

```
============================ 78 passed, 19 failed in 1.57s =============================
```

**New EventTypes tests: 41 passed (0 failed).**

**Failure breakdown (pre-existing, unchanged):**

| Category                                   | Count | Root Cause |
|--------------------------------------------|-------|------------|
| `delete_booking` -> `cancel` rename       | 6     | Tests call `client.bookings.delete_booking()` (method renamed to `cancel`) |
| Exception constructor mismatch             | 6     | `BookingCouldNotBeCreatedError()`, `BookingCouldNotBeCancelledError()`, `BookingCouldNotBeRescheduledError()` now require `error_status` as first positional arg; tests construct without it |
| ExceptionHandler re-raise behavior         | 6     | Tests expect fallback strings for API errors, but ExceptionHandler now re-raises CaldiyAPIError subclasses |
| `ScheduleNotFoundError` constructor        | 1     | Test calls `ScheduleNotFoundError(schedule_id=99, message="Gone")` missing required `error_status` arg; falls through to generic Exception handler |

---

## 1. Summary of `EventTypesResource` Methods

### `caldiy/resources/event_types.py`

| #  | Method                     | HTTP   | Path                        | Return Type         | Decorator                |
|----|----------------------------|--------|-----------------------------|---------------------|--------------------------|
| 1  | `get_all_event_types()`    | GET    | `/v2/event-types`           | `List[EventType]`   | `@ExceptionHandler`      |
| 2  | `get_event_type_by_id()`   | GET    | `/v2/event-types/{id}`      | `EventType`         | `@ExceptionHandler`      |
| 3  | `create_event_type()`      | POST   | `/v2/event-types`           | `EventType`         | `@ExceptionHandler`      |
| 4  | `update_event_type()`      | PUT    | `/v2/event-types/{id}`      | `EventType`         | `@ExceptionHandler`      |
| 5  | `delete_event_type()`      | DELETE | `/v2/event-types/{id}`      | `bool`              | `@ExceptionHandler`      |

All methods use the `cal-api-version` header (default: `"2024-06-14"`, sourced from `EVENT_TYPE_API_VERSION` env var).

### Related exception classes

| Exception Class                      | Constructor Signature                                                          | Re-raised by ExceptionHandler? |
|--------------------------------------|-------------------------------------------------------------------------------|-------------------------------|
| `EventTypeNotFoundError`             | `(error_status, event_type_id, message="Event type not found")`               | Yes                           |
| `EventTypeCouldNotBeCreatedError`    | `(error_status, message="Event type could not be created")`                   | Yes                           |
| `EventTypeCouldNotBeUpdatedError`    | `(error_status, event_type_id, message="Event type could not be updated")`     | Yes                           |
| `EventTypeCouldNotBeDeletedError`    | `(error_status, event_type_id, message="Event type could not be deleted")`     | Yes                           |

---

## 2. Unit Test Results — `tests/test_client.py`

### 2.1 New Test Classes

| Class                                  | Tests | Description                                                         | Status |
|----------------------------------------|-------|----------------------------------------------------------------------|--------|
| `TestEventTypesResource`               | 28    | Success/error/malformed paths for all 5 methods                      | 28 pass |
| `TestEventTypesExceptionHandling`      | 13    | Exception class constructors + ExceptionHandler re-raise behavior    | 13 pass |

### 2.2 `TestEventTypesResource` — 28 tests

#### `get_all_event_types()` (4 tests)
| Test                                                | Verifies                                                        |
|-----------------------------------------------------|------------------------------------------------------------------|
| `test_get_all_returns_list_of_event_types`          | Returns `List[EventType]` from `response["data"]`               |
| `test_get_all_returns_empty_list_when_no_data`      | Returns `[]` when `data` is empty                               |
| `test_get_all_uses_correct_url`                     | URL = `base_url + "/v2/event-types"`                            |
| `test_get_all_passes_cal_api_version_header`        | `cal-api-version: 2024-06-14` header sent                       |

#### `get_event_type_by_id()` (3 tests)
| Test                                                | Verifies                                                        |
|-----------------------------------------------------|------------------------------------------------------------------|
| `test_get_by_id_returns_event_type`                 | Returns `EventType` from `response["data"]`                     |
| `test_get_by_id_uses_correct_url`                   | URL = `base_url + "/v2/event-types/{id}"`                       |
| `test_get_by_id_passes_cal_api_version_header`      | `cal-api-version` header sent                                   |

#### `create_event_type()` (4 tests)
| Test                                                | Verifies                                                        |
|-----------------------------------------------------|------------------------------------------------------------------|
| `test_create_returns_event_type`                    | Returns `EventType` from `response["data"]`                     |
| `test_create_uses_correct_url`                      | URL = `base_url + "/v2/event-types"`                            |
| `test_create_sends_payload_with_alias`              | `model_dump(by_alias=True, mode="json")` — camelCase aliases    |
| `test_create_passes_cal_api_version_header`         | `cal-api-version` header sent                                   |

#### `update_event_type()` (4 tests)
| Test                                                | Verifies                                                        |
|-----------------------------------------------------|------------------------------------------------------------------|
| `test_update_returns_event_type`                    | Returns `EventType` from `response["data"]`                     |
| `test_update_uses_correct_url`                      | URL = `base_url + "/v2/event-types/{id}"`                       |
| `test_update_excludes_none_fields_from_payload`     | `exclude_none=True` — only set fields sent to API               |
| `test_update_passes_cal_api_version_header`         | `cal-api-version` header sent                                   |

#### `delete_event_type()` (4 tests)
| Test                                                | Verifies                                                        |
|-----------------------------------------------------|------------------------------------------------------------------|
| `test_delete_returns_true_on_success`               | Returns `True` when `status == "success"`                       |
| `test_delete_raises_when_status_not_success`        | Raises `EventTypeCouldNotBeDeletedError` when status != success |
| `test_delete_uses_correct_url`                      | URL = `base_url + "/v2/event-types/{id}"`                       |
| `test_delete_passes_cal_api_version_header`         | `cal-api-version` header sent                                   |

#### API Error Response — Exception Re-raise (5 tests)
| Test                                                | Verifies                                                        |
|-----------------------------------------------------|------------------------------------------------------------------|
| `test_get_all_with_api_error_raises`                | `EventTypeNotFoundError` re-raised with `event_type_id="all"`   |
| `test_get_by_id_with_api_error_raises`              | `EventTypeNotFoundError` re-raised with correct `event_type_id` |
| `test_create_with_api_error_raises`                 | `EventTypeCouldNotBeCreatedError` re-raised                     |
| `test_update_with_api_error_raises`                 | `EventTypeCouldNotBeUpdatedError` re-raised                     |
| `test_delete_with_api_error_raises`                 | `EventTypeCouldNotBeDeletedError` re-raised                     |

#### Malformed/Generic Error — Fallback String (4 tests)
| Test                                                | Verifies                                                        |
|-----------------------------------------------------|------------------------------------------------------------------|
| `test_get_by_id_with_malformed_data_returns_fallback`| Pydantic `ValidationError` -> generic Exception -> fallback     |
| `test_create_with_malformed_data_returns_fallback`   | Same: missing data fields -> ValidationError -> fallback        |
| `test_update_with_malformed_data_returns_fallback`   | Same: missing data fields -> ValidationError -> fallback        |
| `test_get_all_with_http_failure_returns_fallback`    | `ConnectionError` -> generic Exception -> fallback              |

### 2.3 `TestEventTypesExceptionHandling` — 13 tests

#### Custom Error Class Constructors (8 tests)
| Test                                                                | Verifies                                  |
|---------------------------------------------------------------------|------------------------------------------|
| `test_event_type_not_found_error_default_message`                  | Constructor with defaults, note `message` bug |
| `test_event_type_not_found_error_custom_message`                   | Custom `message` parameter (overwritten — see 4.1) |
| `test_event_type_could_not_be_created_error_default_message`       | Default message `"Event type could not be created"` |
| `test_event_type_could_not_be_created_error_custom_message`        | Custom message passed through              |
| `test_event_type_could_not_be_updated_error_default_message`       | Default message                           |
| `test_event_type_could_not_be_updated_error_custom_message`        | Custom message + `event_type_id`           |
| `test_event_type_could_not_be_deleted_error_default_message`       | Default message                           |
| `test_event_type_could_not_be_deleted_error_custom_message`        | Custom message + `event_type_id`           |

#### ExceptionHandler Re-Raise Behavior (4 tests)
| Test                                                                | Verifies                                  |
|---------------------------------------------------------------------|------------------------------------------|
| `test_exception_handler_re_raises_event_type_not_found`            | `EventTypeNotFoundError` re-raised       |
| `test_exception_handler_re_raises_event_type_create_error`         | `EventTypeCouldNotBeCreatedError` re-raised |
| `test_exception_handler_re_raises_event_type_update_error`         | `EventTypeCouldNotBeUpdatedError` re-raised |
| `test_exception_handler_re_raises_event_type_delete_error`         | `EventTypeCouldNotBeDeletedError` re-raised |

#### Generic Exception Fallback (1 test)
| Test                                                                | Verifies                                  |
|---------------------------------------------------------------------|------------------------------------------|
| `test_exception_handler_returns_fallback_for_generic_exception`     | `ValueError` -> `"An unexpected error occurred: ..."` |

---

## 3. Integration Test Results — `tests/test_integration.py`

### 3.1 `TestEventTypesIntegration` — 8 tests (require live API credentials)

| Test Case                                                        | Status  | Description |
|------------------------------------------------------------------|---------|-------------|
| `test_get_all_event_types_returns_list`                          | **NEW** | `get_all_event_types()` returns `List[EventType]` with `id`, `title`, `slug` |
| `test_get_event_type_by_id_valid`                                | **NEW** | Full lifecycle: list all -> get by ID of first -> verify match |
| `test_get_event_type_by_id_not_found_raises`                     | **NEW** | Non-existent slug raises `EventTypeNotFoundError` |
| `test_create_event_type_returns_event_type`                      | **NEW** | Create -> verify -> delete (cleanup) |
| `test_create_event_type_invalid_raises`                          | **NEW** | Invalid data (empty title) raises `EventTypeCouldNotBeCreatedError` |
| `test_update_event_type_returns_event_type`                      | **NEW** | Full lifecycle: create -> update -> verify update -> delete |
| `test_update_event_type_not_found_raises`                        | **NEW** | Non-existent ID raises `EventTypeCouldNotBeUpdatedError` |
| `test_delete_event_type_returns_true`                            | **NEW** | Full lifecycle: create -> delete (returns True) -> verify gone |
| `test_delete_event_type_not_found_raises`                        | **NEW** | Non-existent ID raises `EventTypeCouldNotBeDeletedError` |

### 3.2 Exception Handling in Integration Tests

All error-path integration tests use `pytest.raises()` to verify that CaldiyAPIError subclasses are re-raised by the ExceptionHandler:

| Pattern                                                                       |
|-------------------------------------------------------------------------------|
| `with pytest.raises(EventTypeNotFoundError): await ...get_event_type_by_id()` |
| `with pytest.raises(EventTypeCouldNotBeCreatedError): await ...create()`      |
| `with pytest.raises(EventTypeCouldNotBeUpdatedError): await ...update()`      |
| `with pytest.raises(EventTypeCouldNotBeDeletedError): await ...delete()`      |

---

## 4. Key Observations

### 4.1 **BUG: `EventTypeNotFoundError` message is overwritten by parent constructor**

In `EventTypeNotFoundError.__init__`:
```python
self.message = message                # line 63 — sets to e.g. "Event types not found"
super().__init__(error_status, f"Event type with ID {event_type_id} not found.")  # line 64
```
`CaldiyAPIError.__init__` then sets `self.message = message` (the parent's second parameter), **overwriting** the previously-set `self.message`. Result: the custom message from the API response is **lost** — `str(err)` always returns `"Event type with ID {id} not found."` regardless of what was passed.

This affects `get_all_event_types()` which tries to pass `response["error"]["message"]` — the API's error message is silently discarded.

**The same bug exists in `ScheduleNotFoundError`** (`self.message` overwritten by `super().__init__`).

**Not affected:** `EventTypeCouldNotBeUpdatedError`, `EventTypeCouldNotBeDeletedError`, and all `Booking*Error` classes (they pass the same `message` to both `self.message` and `super().__init__`).

### 4.2 `create_event_type()` sends `None` values in JSON payload

Unlike `update_event_type()` which uses `exclude_none=True`, `create_event_type()` calls `data.model_dump(by_alias=True, mode="json")` **without** `exclude_none`. This means every optional `EventTypeCreateInput` field (e.g., `slug`, `description`, `slot_interval`, etc.) appears in the POST body as `null`. This may cause the API to reject the request for some fields that don't accept `null`.

### 4.3 `delete_event_type()` error handling edge case

When the response has no `"error"` key but `status != "success"` (e.g., `{"status": "error"}`):
1. `error_status` defaults to `"Unknown"`
2. The message extraction uses `success.get("error", {}).get(...)` which returns the default safely
3. An `EventTypeCouldNotBeDeletedError` with `error_status="Unknown"` is raised
4. The ExceptionHandler re-raises it

The `KeyError` that would occur from `success["error"]["details"]` (when no `"error"` key exists) is **avoided** by the `if success.get("error") else "Unknown"` guard.

### 4.4 Response structure consistency

All EventTypes methods are **consistent** in their `response["data"]` wrapping:
- `get_all_event_types()`: `response["data"]` (list)
- `get_event_type_by_id()`: `response["data"]` (single object)
- `create_event_type()`: `response["data"]` (single object)
- `update_event_type()`: `response["data"]` (single object)
- `delete_event_type()`: **no** `data` wrapper — reads `response["status"]` directly

This is inconsistent with some booking/schedule methods that also skip the `data` wrapper for DELETE operations.

### 4.5 URL double-slash

URL construction `f"{self._http_handler.base_url}/v2/event-types"` produces double slashes when `base_url` ends with `/`. Tests verify this behavior matches the actual code.

### 4.6 `cal-api-version` header

The `cal-api-version` header defaults to `"2024-06-14"` and is sourced from the `EVENT_TYPE_API_VERSION` environment variable. All 5 resource methods send this header. This is different from the bookings resource which has no default and uses a different version.

---

## 5. Test Execution Commands

```bash
# Unit tests (all)
python3 -m pytest tests/test_client.py -v

# EventTypes unit tests only
python3 -m pytest tests/test_client.py -v -k "EventType"

# Integration tests (requires .env with CALDIY_API_BASE_URL + CALDIY_API_KEY)
python3 -m pytest tests/test_integration.py -v

# EventTypes integration tests only
python3 -m pytest tests/test_integration.py -v -k "EventType"
```

---

## 6. Test Count Summary

| Layer       | File                        | New Tests | Pre-existing Pass | Pre-existing Fail | Total |
|-------------|-----------------------------|-----------|-------------------|-------------------|-------|
| Unit        | `tests/test_client.py`      | 41        | 37                | 19                | 97    |
| Integration | `tests/test_integration.py` | 8         | 11                | 0                 | 19    |

---

## 7. Appendix: Pre-existing Test Coverage Gaps (unchanged)

The following pre-existing issues remain unresolved:

| # | Gap                                                                        |
|---|----------------------------------------------------------------------------|
| 1 | 6 tests reference `delete_booking()` which was renamed to `cancel()`       |
| 2 | 6 tests construct booking exceptions without required `error_status` arg   |
| 3 | 6 tests expect fallback strings from ExceptionHandler but get re-raised exceptions |
| 4 | `ScheduleNotFoundError` constructor test missing `error_status` arg        |
| 5 | `get_booking_by_id()` and `confirm()` lack unit tests                      |
| 6 | `schedules.delete()` lacks unit tests                                      |
| 7 | `BookingCouldNotBeConfirmedError` and `BookingCouldNotBeFoundError` lack constructor tests |
