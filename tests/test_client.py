from datetime import datetime, time, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio

from caldiy_client.caldiy import Client
from caldiy_client.caldiy.models.bookings import (
    Attendee,
    Booking,
    BookingCreateInput,
    BookingRescheduleInput,
)
from caldiy_client.caldiy.models.schedules import (
    Schedule,
    ScheduleCreateInput,
    WorkingHours,
)
from caldiy_client.caldiy.resources.bookings import BookingsResource
from caldiy_client.caldiy.core.exceptions import (
    BookingCouldNotBeCancelledError,
    BookingCouldNotBeCreatedError,
    BookingCouldNotBeRescheduledError,
    EventTypeCouldNotBeCreatedError,
    EventTypeCouldNotBeDeletedError,
    EventTypeCouldNotBeUpdatedError,
    EventTypeNotFoundError,
    ExceptionHandler,
)


# ---------------------------------------------------------------------------
# Fake HTTP response helpers
# ---------------------------------------------------------------------------

def _sync_json_resp(payload):
    class FakeResponse:
        def __init__(self, data):
            self._data = data

        def json(self):
            return self._data

    return FakeResponse(payload)


def _async_json_resp(payload):
    class FakeResponse:
        def __init__(self, data):
            self._data = data

        async def json(self):
            return self._data

    return FakeResponse(payload)


# ---------------------------------------------------------------------------
# Helper: valid Booking dict (as would appear inside the "data" wrapper)
# ---------------------------------------------------------------------------

def _make_booking_payload(
    id=1,
    uid="abc-123",
    title="30 Min Meeting",
    start="2026-07-15T14:30:00+00:00",
    end="2026-07-15T15:00:00+00:00",
    duration=30,
    event_type_id=1,
    attendee_name="Bob",
    attendee_email="bob@example.com",
    attendee_tz="UTC",
):
    """Return a Python dict that deserializes into a valid Booking."""
    return {
        "id": id,
        "uid": uid,
        "title": title,
        "hosts": [{"id": 1, "name": "Host"}],
        "start": start,
        "end": end,
        "duration": duration,
        "eventTypeId": event_type_id,
        "attendees": [
            {
                "name": attendee_name,
                "email": attendee_email,
                "timeZone": attendee_tz,
                "language": "en",
            }
        ],
        "createdAt": "2026-07-15T14:00:00+00:00",
        "updatedAt": "2026-07-15T14:00:00+00:00",
    }


# ---------------------------------------------------------------------------
# Helper: response payloads in the shape the resource methods expect
# ---------------------------------------------------------------------------

def _make_create_response(booking_payload=None):
    """create() extracts response["data"] and passes it to Booking(**data)."""
    if booking_payload is None:
        booking_payload = _make_booking_payload()
    return {"data": booking_payload}


def _make_list_response(booking_payloads=None):
    """get_bookings() / get_all_bookings() extract response["data"] (a list)."""
    if booking_payloads is None:
        booking_payloads = [_make_booking_payload()]
    return {"data": booking_payloads}


def _make_delete_response(status="success"):
    """delete_booking() checks response["status"] == "success"."""
    return {"status": status}


def _make_reschedule_response(booking_payload=None):
    """reschedule() extracts response["data"] and passes it to Booking(**data)."""
    if booking_payload is None:
        booking_payload = _make_booking_payload()
    return {"data": booking_payload}


# ---------------------------------------------------------------------------
# Helper: error response (triggers the resource's own error-raising logic)
# ---------------------------------------------------------------------------

def _make_error_response(message="Something went wrong"):
    """Return a response dict that has an 'error' key (truthy)."""
    return {"error": {"message": message}}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def client():
    c = Client(base_url="https://cal.example.com/api/v2/", api_key="test-api-key")
    yield c
    await c._http_handler.close()


# ===========================================================================
# Unit tests
# ===========================================================================

class TestClientInit:
    @pytest.mark.asyncio
    async def test_creates_resource_attributes(self):
        c = Client(base_url="https://cal.example.com", api_key="sk-123")
        assert hasattr(c, "bookings")
        assert hasattr(c, "schedules")
        assert hasattr(c, "event_types")
        assert hasattr(c, "slots")
        await c._http_handler.close()


# ---------------------------------------------------------------------------
# TestBookingsResource – create / get_bookings / get_all_bookings / delete
# ---------------------------------------------------------------------------

class TestBookingsResource:
    """Unit tests for the BookingsResource helpers."""

    # -- create ------------------------------------------------------------

    @pytest.mark.asyncio
    async def test_create_returns_booking(self, client):
        """create() extracts response["data"] and returns a Booking instance."""
        booking = _make_booking_payload(id=42, uid="abc123")
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_create_response(booking))
        )

        data = BookingCreateInput(
            start=datetime(2026, 7, 15, 14, 30),
            attendee=Attendee(
                name="Alice",
                email="alice@example.com",
                time_zone="America/New_York",  # type: ignore
            ),
        )  # type: ignore

        result = await client.bookings.create(data)

        assert isinstance(result, Booking)
        assert result.id == 42
        assert result.uid == "abc123"
        assert result.title == "30 Min Meeting"
        assert result.duration == 30

    @pytest.mark.asyncio
    async def test_create_uses_base_url_plus_bookings_path(self, client):
        """create() constructs URL as base_url + '/bookings'."""
        client._http_handler.base_url = "https://cal.example.com/api/v2/"
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_create_response())
        )

        data = BookingCreateInput(
            start=datetime(2026, 7, 15, 14, 30),
            attendee=Attendee(
                name="A", email="a@b.com", time_zone="UTC"  # type: ignore
            ),
        )  # type: ignore

        await client.bookings.create(data)

        called_url = client._http_handler.post.call_args.args[0]
        assert called_url == "https://cal.example.com/api/v2//bookings"

    @pytest.mark.asyncio
    async def test_create_applies_utc_offset_in_payload(self, client):
        """The JSON payload sent to create() has the UTC offset applied to start."""
        c = Client(
            base_url="https://cal.example.com/api/v2/",
            api_key="test-api-key",
            utc_offset="-05:00",
        )
        try:
            c._http_handler.post = AsyncMock(
                return_value=_async_json_resp(_make_create_response())
            )

            data = BookingCreateInput(
                start=datetime(2026, 7, 15, 14, 30),
                attendee=Attendee(
                    name="A", email="a@b.com", time_zone="UTC"  # type: ignore
                ),
            )  # type: ignore

            await c.bookings.create(data)

            sent_payload = c._http_handler.post.call_args.kwargs["json"]
            assert sent_payload["start"].endswith("-05:00")
            assert "2026-07-15T14:30:00" in sent_payload["start"]
        finally:
            await c._http_handler.close()

    @pytest.mark.asyncio
    async def test_create_passes_cal_api_version_header(self, client):
        """create() sends the cal-api-version header."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_create_response())
        )

        data = BookingCreateInput(
            start=datetime(2026, 7, 15, 14, 30),
            attendee=Attendee(
                name="A", email="a@b.com", time_zone="UTC"  # type: ignore
            ),
        )  # type: ignore

        await client.bookings.create(data)

        sent_headers = client._http_handler.post.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers
        assert sent_headers["cal-api-version"] in ("2024-08-13", "2026-02-25")

    # -- get_bookings ------------------------------------------------------

    @pytest.mark.asyncio
    async def test_get_bookings_returns_list_of_bookings(self, client):
        """get_bookings() now uses await response.json() and returns List[Booking]
        from response["data"]."""
        b = _make_booking_payload(attendee_name="Bob")
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_list_response([b]))
        )

        results = await client.bookings.get_bookings(
            start_date="2026-07-01", end_date="2026-07-31"
        )

        assert isinstance(results, list)
        assert len(results) == 1
        assert isinstance(results[0], Booking)
        assert results[0].id == 1
        assert results[0].attendees[0].name == "Bob"  # type: ignore[index]

    @pytest.mark.asyncio
    async def test_get_bookings_uses_afterdate_beforedate_status_params(self, client):
        """get_bookings() includes afterDate, beforeDate, and status in the URL."""
        client._http_handler.base_url = "https://cal.example.com/api/v2/"
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_list_response())
        )

        await client.bookings.get_bookings(
            start_date="2026-07-01", end_date="2026-07-31"
        )

        called_url = client._http_handler.get.call_args.args[0]
        expected = (
            "https://cal.example.com/api/v2//bookings"
            "?afterDate=2026-07-01&beforeDate=2026-07-31&status=upcoming"
        )
        assert called_url == expected

    @pytest.mark.asyncio
    async def test_get_bookings_passes_custom_status(self, client):
        """get_bookings() passes the status parameter in the query string."""
        client._http_handler.base_url = "https://cal.example.com/api/v2/"
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_list_response())
        )

        await client.bookings.get_bookings(
            start_date="2026-07-01",
            end_date="2026-07-31",
            status="cancelled",
        )

        called_url = client._http_handler.get.call_args.args[0]
        assert "status=cancelled" in called_url

    @pytest.mark.asyncio
    async def test_get_bookings_passes_cal_api_version_header(self, client):
        """get_bookings() sends the cal-api-version header."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_list_response())
        )

        await client.bookings.get_bookings(
            start_date="2026-07-01", end_date="2026-07-31"
        )

        sent_headers = client._http_handler.get.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers

    # -- get_all_bookings --------------------------------------------------

    @pytest.mark.asyncio
    async def test_get_all_bookings_returns_list_of_bookings(self, client):
        """get_all_bookings(user) returns a List[Booking] from response["data"]."""
        b = _make_booking_payload(attendee_name="Alice")
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_list_response([b]))
        )

        results = await client.bookings.get_all_bookings(user="alice")

        assert isinstance(results, list)
        assert len(results) == 1
        assert isinstance(results[0], Booking)
        assert results[0].attendees[0].name == "Alice"  # type: ignore[index]

    @pytest.mark.asyncio
    async def test_get_all_bookings_returns_empty_list(self, client):
        """get_all_bookings(user) returns an empty list when data is empty."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp({"data": []})
        )

        results = await client.bookings.get_all_bookings(user="alice")

        assert isinstance(results, list)
        assert len(results) == 0

    @pytest.mark.asyncio
    async def test_get_all_bookings_uses_user_query_param(self, client):
        """get_all_bookings() constructs URL with ?user=<value>."""
        client._http_handler.base_url = "https://cal.example.com/api/v2/"
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_list_response())
        )

        await client.bookings.get_all_bookings(user="testuser")

        called_url = client._http_handler.get.call_args.args[0]
        expected = "https://cal.example.com/api/v2//bookings?user=testuser"
        assert called_url == expected

    @pytest.mark.asyncio
    async def test_get_all_bookings_passes_cal_api_version_header(self, client):
        """get_all_bookings() sends the cal-api-version header."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_list_response())
        )

        await client.bookings.get_all_bookings(user="alice")

        sent_headers = client._http_handler.get.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers

    # -- delete_booking (NEW) ----------------------------------------------

    @pytest.mark.asyncio
    async def test_delete_booking_returns_true_on_success(self, client):
        """delete_booking() returns True when status == 'success'."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_delete_response("success"))
        )

        result = await client.bookings.delete_booking(booking_id=42)

        assert result is True

    @pytest.mark.asyncio
    async def test_delete_booking_returns_false_on_failure_status(self, client):
        """delete_booking() returns False when status is not 'success'."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp({"status": "error"})
        )

        result = await client.bookings.delete_booking(booking_id=42)

        assert result is False

    @pytest.mark.asyncio
    async def test_delete_booking_uses_correct_url(self, client):
        """delete_booking() sends POST to /bookings/{id}/cancel."""
        client._http_handler.base_url = "https://cal.example.com/api/v2/"
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_delete_response())
        )

        await client.bookings.delete_booking(booking_id=99)

        called_url = client._http_handler.post.call_args.args[0]
        expected = "https://cal.example.com/api/v2//bookings/99/cancel"
        assert called_url == expected

    @pytest.mark.asyncio
    async def test_delete_booking_sends_cancellation_payload(self, client):
        """delete_booking() sends cancellationReason and cancelSubsequentBookings."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_delete_response())
        )

        await client.bookings.delete_booking(
            booking_id=42,
            reason="No longer needed",
            is_recurring_booking=True,
        )

        sent_payload = client._http_handler.post.call_args.kwargs["json"]
        assert sent_payload["cancellationReason"] == "No longer needed"
        assert sent_payload["cancelSubsequentBookings"] is True

    @pytest.mark.asyncio
    async def test_delete_booking_default_payload_values(self, client):
        """delete_booking() uses sensible defaults for reason and is_recurring_booking."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_delete_response())
        )

        await client.bookings.delete_booking(booking_id=42)

        sent_payload = client._http_handler.post.call_args.kwargs["json"]
        assert sent_payload["cancellationReason"] == "User requested cancellation"
        assert sent_payload["cancelSubsequentBookings"] is False

    @pytest.mark.asyncio
    async def test_delete_booking_passes_cal_api_version_header(self, client):
        """delete_booking() sends the cal-api-version header."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_delete_response())
        )

        await client.bookings.delete_booking(booking_id=42)

        sent_headers = client._http_handler.post.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers

    # -- reschedule (NEW) ---------------------------------------------------

    @pytest.mark.asyncio
    async def test_reschedule_returns_booking(self, client):
        """reschedule() extracts response["data"] and returns a Booking instance."""
        booking = _make_booking_payload(
            id=42, uid="rescheduled-abc",
            start="2026-08-01T10:00:00+00:00",
            end="2026-08-01T10:30:00+00:00",
        )
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_reschedule_response(booking))
        )

        reschedule_input = BookingRescheduleInput(
            start=datetime(2026, 8, 1, 10, 0),
            rescheduled_by="admin@example.com",
            rescheduling_reason="Schedule conflict",
        )  # type: ignore

        result = await client.bookings.reschedule(
            booking_id=42, reschedule_input=reschedule_input
        )

        assert isinstance(result, Booking)
        assert result.id == 42
        assert result.uid == "rescheduled-abc"
        assert result.title == "30 Min Meeting"
        assert result.duration == 30

    @pytest.mark.asyncio
    async def test_reschedule_uses_correct_url(self, client):
        """reschedule() sends POST to /bookings/{id}/reschedule."""
        client._http_handler.base_url = "https://cal.example.com/api/v2/"
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_reschedule_response())
        )

        reschedule_input = BookingRescheduleInput(
            start=datetime(2026, 8, 1, 10, 0),
            rescheduled_by="admin@example.com",
            rescheduling_reason="Schedule conflict",
        )  # type: ignore

        await client.bookings.reschedule(
            booking_id=99, reschedule_input=reschedule_input
        )

        called_url = client._http_handler.post.call_args.args[0]
        expected = "https://cal.example.com/api/v2//bookings/99/reschedule"
        assert called_url == expected

    @pytest.mark.asyncio
    async def test_reschedule_sends_payload_with_aliases(self, client):
        """reschedule() sends the reschedule payload with field aliases."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_reschedule_response())
        )

        reschedule_input = BookingRescheduleInput(
            start=datetime(2026, 8, 1, 10, 0),
            rescheduled_by="admin@example.com",
            rescheduling_reason="Schedule conflict",
            email_verification_code="654321",
            allow_conflicts=True,
            allow_booking_out_of_bounds=True,
        )  # type: ignore

        await client.bookings.reschedule(
            booking_id=42, reschedule_input=reschedule_input
        )

        sent_payload = client._http_handler.post.call_args.kwargs["json"]
        assert sent_payload["rescheduledBy"] == "admin@example.com"
        assert sent_payload["reschedulingReason"] == "Schedule conflict"
        assert sent_payload["emailVerificationCode"] == "654321"
        assert sent_payload["allowConflicts"] is True
        assert sent_payload["allowBookingOutOfBounds"] is True

    @pytest.mark.asyncio
    async def test_reschedule_applies_utc_offset_to_start(self, client):
        """The JSON payload sent to reschedule() has the UTC offset applied to start."""
        c = Client(
            base_url="https://cal.example.com/api/v2/",
            api_key="test-api-key",
            utc_offset="-05:00",
        )
        try:
            c._http_handler.post = AsyncMock(
                return_value=_async_json_resp(_make_reschedule_response())
            )

            reschedule_input = BookingRescheduleInput(
                start=datetime(2026, 8, 1, 10, 0),
                rescheduled_by="admin@example.com",
                rescheduling_reason="Schedule conflict",
            )  # type: ignore

            await c.bookings.reschedule(
                booking_uid=42, reschedule_input=reschedule_input
            )

            sent_payload = c._http_handler.post.call_args.kwargs["json"]
            assert sent_payload["start"].endswith("-05:00")
            assert "2026-08-01T10:00:00" in sent_payload["start"]
        finally:
            await c._http_handler.close()

    @pytest.mark.asyncio
    async def test_reschedule_passes_cal_api_version_header(self, client):
        """reschedule() sends the cal-api-version header."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_reschedule_response())
        )

        reschedule_input = BookingRescheduleInput(
            start=datetime(2026, 8, 1, 10, 0),
            rescheduled_by="admin@example.com",
            rescheduling_reason="Schedule conflict",
        )  # type: ignore

        await client.bookings.reschedule(
            booking_id=42, reschedule_input=reschedule_input
        )

        sent_headers = client._http_handler.post.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers
        assert sent_headers["cal-api-version"] in ("2024-08-13", "2026-02-25")


# ---------------------------------------------------------------------------
# TestBookingsUtcOffset – the private _apply_utc_offset helper
# ---------------------------------------------------------------------------

class TestBookingsUtcOffset:
    """Unit tests for BookingsResource._apply_utc_offset()."""

    @staticmethod
    def _make_resource(utc_offset="+00:00"):
        return BookingsResource(http_handler=MagicMock(), utc_offset=utc_offset)

    def test_default_offset_returns_plus_00_00(self):
        dt = datetime(2026, 7, 15, 14, 30, 0)
        result = self._make_resource("+00:00")._apply_utc_offset(dt)
        assert result == "2026-07-15T14:30:00+00:00"

    def test_negative_offset(self):
        dt = datetime(2026, 7, 15, 14, 30, 0)
        result = self._make_resource("-05:00")._apply_utc_offset(dt)
        assert result == "2026-07-15T14:30:00-05:00"

    def test_positive_offset_with_minutes(self):
        dt = datetime(2026, 7, 15, 14, 30, 0)
        result = self._make_resource("+05:30")._apply_utc_offset(dt)
        assert result == "2026-07-15T14:30:00+05:30"

    def test_strips_trailing_z_suffix(self):
        dt = datetime(2026, 7, 15, 14, 30, 0, tzinfo=timezone.utc)
        result = self._make_resource()._apply_utc_offset(dt)
        assert result == "2026-07-15T14:30:00+00:00"

    def test_strips_existing_offset(self):
        import zoneinfo
        ny_tz = zoneinfo.ZoneInfo("America/New_York")
        dt = datetime(2026, 7, 15, 14, 30, 0, tzinfo=ny_tz)
        result = self._make_resource()._apply_utc_offset(dt)
        assert result == "2026-07-15T14:30:00+00:00"

    def test_offset_without_colon(self):
        dt = datetime(2026, 7, 15, 14, 30, 0)
        result = self._make_resource("+0530")._apply_utc_offset(dt)
        assert result == "2026-07-15T14:30:00+0530"

    def test_microseconds_are_included_from_datetime(self):
        dt = datetime(2026, 7, 15, 14, 30, 0, 123456)
        result = self._make_resource()._apply_utc_offset(dt)
        assert result == "2026-07-15T14:30:00.123456+00:00"


# ---------------------------------------------------------------------------
# TestBookingsExceptionHandling (NEW) – ExceptionHandler + custom error classes
# ---------------------------------------------------------------------------

class TestBookingsExceptionHandling:
    """Tests that verify:
      - The custom booking error classes are raised under expected conditions.
      - The ExceptionHandler decorator properly catches generic exceptions
        and returns the fallback string.
    """

    # -- BookingCouldNotBeCreatedError -------------------------------------

    def test_booking_could_not_be_created_error_default_message(self):
        err = BookingCouldNotBeCreatedError()
        assert err.message == "Booking could not be created"
        assert str(err) == "Booking could not be created"

    def test_booking_could_not_be_created_error_custom_message(self):
        err = BookingCouldNotBeCreatedError(message="Slot unavailable")
        assert err.message == "Slot unavailable"
        assert str(err) == "Slot unavailable"

    # -- BookingCouldNotBeCancelledError -----------------------------------

    def test_booking_could_not_be_cancelled_error_default_message(self):
        err = BookingCouldNotBeCancelledError()
        assert err.message == "Booking could not be cancelled"
        assert str(err) == "Booking could not be cancelled"

    def test_booking_could_not_be_cancelled_error_custom_message(self):
        err = BookingCouldNotBeCancelledError(message="Already cancelled")
        assert err.message == "Already cancelled"
        assert str(err) == "Already cancelled"

    # -- BookingCouldNotBeRescheduledError ----------------------------------

    def test_booking_could_not_be_rescheduled_error_default_message(self):
        err = BookingCouldNotBeRescheduledError()
        assert err.message == "Booking could not be rescheduled"
        assert str(err) == "Booking could not be rescheduled"

    def test_booking_could_not_be_rescheduled_error_custom_message(self):
        err = BookingCouldNotBeRescheduledError(message="Time slot conflict")
        assert err.message == "Time slot conflict"
        assert str(err) == "Time slot conflict"

    # -- ExceptionHandler: create with API error response ------------------

    @pytest.mark.asyncio
    async def test_create_with_api_error_response_returns_fallback(self, client):
        """When the API returns {'error': ...}, the resource raises
        BookingCouldNotBeCreatedError, which is caught by ExceptionHandler
        and returns the generic error string (the fallback_value param is unused)."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_error_response("Slot taken"))
        )

        data = BookingCreateInput(
            start=datetime(2026, 7, 15, 14, 30),
            attendee=Attendee(name="A", email="a@b.com", time_zone="UTC"),  # type: ignore
        )  # type: ignore

        result = await client.bookings.create(data)

        # ExceptionHandler catches all Exception subclasses (except
        # ScheduleNotFoundError) and returns a formatted error string.
        assert isinstance(result, str)
        assert "An unexpected error occurred" in result
        assert "Slot taken" in result

    @pytest.mark.asyncio
    async def test_create_with_malformed_data_returns_fallback(self, client):
        """When response["data"] is missing required Booking fields,
        Pydantic ValidationError is caught by ExceptionHandler."""
        # "data" is an empty dict — missing all required Booking fields
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp({"data": {}})
        )

        data = BookingCreateInput(
            start=datetime(2026, 7, 15, 14, 30),
            attendee=Attendee(name="A", email="a@b.com", time_zone="UTC"),  # type: ignore
        )  # type: ignore

        result = await client.bookings.create(data)

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result

    @pytest.mark.asyncio
    async def test_create_with_missing_data_key_returns_fallback(self, client):
        """When the response has no 'data' key, response.get('data', {})
        returns {} and Booking validation fails."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp({"status": "ok"})  # no "data" key
        )

        data = BookingCreateInput(
            start=datetime(2026, 7, 15, 14, 30),
            attendee=Attendee(name="A", email="a@b.com", time_zone="UTC"),  # type: ignore
        )  # type: ignore

        result = await client.bookings.create(data)

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result

    # -- ExceptionHandler: get_bookings with API error ---------------------

    @pytest.mark.asyncio
    async def test_get_bookings_with_api_error_returns_fallback(self, client):
        """get_bookings() with error response → BookingCouldNotBeCreatedError
        → ExceptionHandler returns generic error string."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_error_response("Invalid date"))
        )

        result = await client.bookings.get_bookings(
            start_date="2026-07-01", end_date="2026-07-31"
        )

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result
        assert "Invalid date" in result

    # -- ExceptionHandler: get_all_bookings with API error -----------------

    @pytest.mark.asyncio
    async def test_get_all_bookings_with_api_error_returns_fallback(self, client):
        """get_all_bookings() with error response → BookingCouldNotBeCreatedError
        → ExceptionHandler returns generic error string."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_error_response("User not found"))
        )

        result = await client.bookings.get_all_bookings(user="alice")

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result
        assert "User not found" in result

    @pytest.mark.asyncio
    async def test_get_all_bookings_with_invalid_data_item_returns_fallback(self, client):
        """When a data item is missing required Booking fields,
        ExceptionHandler catches ValidationError and returns fallback."""
        bad_item = {"id": 1, "uid": "x"}  # missing many required fields
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp({"data": [bad_item]})
        )

        result = await client.bookings.get_all_bookings(user="alice")

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result

    # -- ExceptionHandler: delete_booking with API error -------------------

    @pytest.mark.asyncio
    async def test_delete_booking_with_api_error_returns_fallback(self, client):
        """delete_booking() with error response raises BookingCouldNotBeCancelledError,
        which is caught by ExceptionHandler (generic Exception branch) → generic error string."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_error_response("Not found"))
        )

        result = await client.bookings.delete_booking(booking_id=42)

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result
        assert "Not found" in result

    @pytest.mark.asyncio
    async def test_delete_booking_malformed_response_no_error_key(self, client):
        """When the delete response has no 'error' key, no exception is raised;
        response.get('status') returns None, so it returns False (None != 'success')."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp({"unexpected": "shape"})
        )

        result = await client.bookings.delete_booking(booking_id=42)

        # No exception → ExceptionHandler not triggered; method returns bool
        assert result is False

    # -- ExceptionHandler: reschedule with API error ------------------------

    @pytest.mark.asyncio
    async def test_reschedule_with_api_error_returns_fallback(self, client):
        """reschedule() with error response raises BookingCouldNotBeRescheduledError,
        which is caught by ExceptionHandler (generic Exception branch) → generic error string."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_error_response("Time slot unavailable"))
        )

        reschedule_input = BookingRescheduleInput(
            start=datetime(2026, 8, 1, 10, 0),
            rescheduled_by="admin@example.com",
            rescheduling_reason="Schedule conflict",
        )  # type: ignore

        result = await client.bookings.reschedule(
            booking_id=42, reschedule_input=reschedule_input
        )

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result
        assert "Time slot unavailable" in result

    @pytest.mark.asyncio
    async def test_reschedule_with_malformed_data_returns_fallback(self, client):
        """When reschedule response['data'] is missing required Booking fields,
        Pydantic ValidationError is caught by ExceptionHandler."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp({"data": {}})
        )

        reschedule_input = BookingRescheduleInput(
            start=datetime(2026, 8, 1, 10, 0),
            rescheduled_by="admin@example.com",
            rescheduling_reason="Schedule conflict",
        )  # type: ignore

        result = await client.bookings.reschedule(
            booking_id=42, reschedule_input=reschedule_input
        )

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result

    @pytest.mark.asyncio
    async def test_reschedule_with_missing_data_key_returns_fallback(self, client):
        """When the reschedule response has no 'data' key, response.get('data', {})
        returns {} and Booking validation fails."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp({"status": "ok"})
        )

        reschedule_input = BookingRescheduleInput(
            start=datetime(2026, 8, 1, 10, 0),
            rescheduled_by="admin@example.com",
            rescheduling_reason="Schedule conflict",
        )  # type: ignore

        result = await client.bookings.reschedule(
            booking_id=42, reschedule_input=reschedule_input
        )

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result

    # -- ExceptionHandler: generic unexpected exception --------------------

    @pytest.mark.asyncio
    async def test_create_with_http_failure_returns_fallback(self, client):
        """When the HTTP call itself raises an exception (e.g. network error),
        ExceptionHandler catches it and returns the fallback."""
        client._http_handler.post = AsyncMock(
            side_effect=ConnectionError("Network unreachable")
        )

        data = BookingCreateInput(
            start=datetime(2026, 7, 15, 14, 30),
            attendee=Attendee(name="A", email="a@b.com", time_zone="UTC"),  # type: ignore
        )  # type: ignore

        result = await client.bookings.create(data)

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result

    # -- ExceptionHandler does NOT catch ScheduleNotFoundError -------------

    @pytest.mark.asyncio
    async def test_exception_handler_re_raises_schedule_not_found(self):
        """ExceptionHandler re-raises ScheduleNotFoundError (does not return fallback)."""
        from caldiy_client.caldiy.core.exceptions import ScheduleNotFoundError

        @ExceptionHandler.handle_exception(fallback_value="should not appear")
        async def _raise_schedule_error():
            raise ScheduleNotFoundError(
                error_status="500", schedule_id=99, message="Gone"
            )

        with pytest.raises(ScheduleNotFoundError) as exc_info:
            await _raise_schedule_error()
        assert exc_info.value.schedule_id == 99
        assert exc_info.value.error_status == "500"
        assert exc_info.value.message == "Gone"


# ---------------------------------------------------------------------------
# TestSchedulesResource
# ---------------------------------------------------------------------------

class TestSchedulesResource:
    @pytest.mark.asyncio
    async def test_create_sends_post_and_returns_schedule(self, client):
        client._http_handler.post = AsyncMock(return_value=_async_json_resp({
            "data": {
                "id": 10,
                "name": "Work hours",
                "ownerId": 5,
                "availability": [
                    {"days": [1, 2, 3, 4, 5], "startTime": 480, "endTime": 1020}
                ],
                "timeZone": "America/Bogota",
                "overrides": [],
                "isDefault": True,
            }
        }))

        data = ScheduleCreateInput(
            name="Work hours",
            time_zone="America/Bogota",  # type: ignore
            availability=[  # type: ignore
                WorkingHours(
                    days=[1, 2, 3, 4, 5],
                    start_time=time(8, 0),  # type: ignore
                    end_time=time(17, 0),  # type: ignore
                )
            ],
        )
        result = await client.schedules.create(data)

        assert isinstance(result, Schedule)
        assert result.id == 10
        assert result.name == "Work hours"
        assert result.time_zone == "America/Bogota"

    @pytest.mark.asyncio
    async def test_list_schedules_returns_list(self, client):
        client._http_handler.get = AsyncMock(return_value=_async_json_resp({
            "data": [
                {
                    "id": 1,
                    "name": "Default",
                    "ownerId": 1,
                    "availability": [
                        {"days": [1, 2, 3, 4, 5], "startTime": 480, "endTime": 1020}
                    ],
                    "timeZone": "UTC",
                    "overrides": [],
                    "isDefault": True,
                },
            ]
        }))

        results = await client.schedules.list_schedules()

        assert isinstance(results, list)
        assert len(results) == 1
        assert results[0].name == "Default"

    @pytest.mark.asyncio
    async def test_get_by_id_returns_schedule(self, client):
        client._http_handler.get = AsyncMock(return_value=_async_json_resp({
            "data": {
                "id": 10,
                "name": "Work hours",
                "ownerId": 5,
                "availability": [],
                "timeZone": "America/Bogota",
                "overrides": [],
                "isDefault": True,
            },
            "error": None,
        }))

        result = await client.schedules.get_by_id(schedule_id=10)

        assert isinstance(result, Schedule)
        assert result.id == 10


# ---------------------------------------------------------------------------
# TestEventTypesResource
# ---------------------------------------------------------------------------

def _make_event_type_payload(
    id=1,
    title="30 Min Meeting",
    slug="30-min",
    length_in_minutes=30,
):
    """Return a minimal Python dict that deserializes into a valid EventType."""
    return {
        "id": id,
        "title": title,
        "slug": slug,
        "lengthInMinutes": length_in_minutes,
        "description": "A quick catch-up",
        "disableGuests": False,
        "price": 0,
        "currency": "USD",
        "lockTimeZoneToggleOnBookingPage": False,
        "forwardParamsSuccessRedirect": True,
        "isInstantEvent": False,
        "hidden": False,
        "bookingRequiresAuthentication": False,
        "ownerId": 1,
        "bookingUrl": f"https://cal.example.com/{slug}",
        "minimumBookingNotice": 0,
        "beforeEventBuffer": 0,
        "afterEventBuffer": 0,
        "offsetStart": 0,
        "hideCalendarNotes": False,
        "requiresBookerEmailVerification": False,
    }


def _make_event_type_list_response(event_types=None):
    """get_all_event_types() extracts response["data"] (a list)."""
    if event_types is None:
        event_types = [_make_event_type_payload()]
    return {"data": event_types}


def _make_event_type_single_response(event_type_payload=None):
    """get_event_type_by_id() / create / update extract response["data"]."""
    if event_type_payload is None:
        event_type_payload = _make_event_type_payload()
    return {"data": event_type_payload}


def _make_event_type_delete_response(status="success"):
    """delete_event_type() checks response["status"] == "success"."""
    return {"status": status}


def _make_event_type_error_response(message="Something went wrong", status_code=400):
    """Return a response dict that has an 'error' key."""
    return {"error": {"message": message, "details": {"statusCode": status_code}}}


class TestEventTypesResource:
    """Unit tests for the EventTypesResource helpers."""

    # -- get_all_event_types ------------------------------------------------

    @pytest.mark.asyncio
    async def test_get_all_returns_list_of_event_types(self, client):
        """get_all_event_types() returns a List[EventType] from response['data']."""
        from caldiy_client.caldiy.models.event_types import EventType

        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(
                _make_event_type_list_response([_make_event_type_payload()])
            )
        )

        results = await client.event_types.get_all_event_types()

        assert isinstance(results, list)
        assert len(results) == 1
        assert isinstance(results[0], EventType)
        assert results[0].id == 1
        assert results[0].title == "30 Min Meeting"
        assert results[0].slug == "30-min"

    @pytest.mark.asyncio
    async def test_get_all_returns_empty_list_when_no_data(self, client):
        """get_all_event_types() returns an empty list when data is empty."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp({"data": []})
        )

        results = await client.event_types.get_all_event_types()

        assert isinstance(results, list)
        assert len(results) == 0

    @pytest.mark.asyncio
    async def test_get_all_uses_correct_url(self, client):
        """get_all_event_types() sends GET to /v2/event-types."""
        client._http_handler.base_url = "https://cal.example.com/api/"
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_event_type_list_response())
        )

        await client.event_types.get_all_event_types()

        called_url = client._http_handler.get.call_args.args[0]
        assert called_url == "https://cal.example.com/api//v2/event-types"

    @pytest.mark.asyncio
    async def test_get_all_passes_cal_api_version_header(self, client):
        """get_all_event_types() sends the cal-api-version header."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_event_type_list_response())
        )

        await client.event_types.get_all_event_types()

        sent_headers = client._http_handler.get.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers
        assert sent_headers["cal-api-version"] == "2024-06-14"

    # -- get_event_type_by_id -----------------------------------------------

    @pytest.mark.asyncio
    async def test_get_by_id_returns_event_type(self, client):
        """get_event_type_by_id() returns an EventType from response['data']."""
        from caldiy_client.caldiy.models.event_types import EventType

        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(
                _make_event_type_single_response(_make_event_type_payload(id=5, slug="caffeine"))
            )
        )

        result = await client.event_types.get_event_type_by_id(event_type_id="caffeine")

        assert isinstance(result, EventType)
        assert result.id == 5
        assert result.slug == "caffeine"

    @pytest.mark.asyncio
    async def test_get_by_id_uses_correct_url(self, client):
        """get_event_type_by_id() sends GET to /v2/event-types/{id}."""
        client._http_handler.base_url = "https://cal.example.com/api/"
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_event_type_single_response())
        )

        await client.event_types.get_event_type_by_id(event_type_id="99")

        called_url = client._http_handler.get.call_args.args[0]
        assert called_url == "https://cal.example.com/api//v2/event-types/99"

    @pytest.mark.asyncio
    async def test_get_by_id_passes_cal_api_version_header(self, client):
        """get_event_type_by_id() sends the cal-api-version header."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_event_type_single_response())
        )

        await client.event_types.get_event_type_by_id(event_type_id="1")

        sent_headers = client._http_handler.get.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers
        assert sent_headers["cal-api-version"] == "2024-06-14"

    # -- create_event_type --------------------------------------------------

    @pytest.mark.asyncio
    async def test_create_returns_event_type(self, client):
        """create_event_type() returns an EventType from response['data']."""
        from caldiy_client.caldiy.models.event_types import EventType, EventTypeCreateInput

        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(
                _make_event_type_single_response(_make_event_type_payload(id=42, slug="custom"))
            )
        )

        data = EventTypeCreateInput(
            title="Custom Event Type",
            length_in_minutes=60,
        )  # type: ignore

        result = await client.event_types.create_event_type(data)

        assert isinstance(result, EventType)
        assert result.id == 42
        assert result.slug == "custom"

    @pytest.mark.asyncio
    async def test_create_uses_correct_url(self, client):
        """create_event_type() sends POST to /v2/event-types."""
        from caldiy_client.caldiy.models.event_types import EventTypeCreateInput

        client._http_handler.base_url = "https://cal.example.com/api/"
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_event_type_single_response())
        )

        data = EventTypeCreateInput(
            title="Test",
            length_in_minutes=30,
        )  # type: ignore

        await client.event_types.create_event_type(data)

        called_url = client._http_handler.post.call_args.args[0]
        assert called_url == "https://cal.example.com/api//v2/event-types"

    @pytest.mark.asyncio
    async def test_create_sends_payload_with_alias(self, client):
        """create_event_type() sends payload with model_dump(by_alias=True, mode='json')."""
        from caldiy_client.caldiy.models.event_types import EventTypeCreateInput

        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_event_type_single_response())
        )

        data = EventTypeCreateInput(
            title="Alias Test",
            length_in_minutes=45,
            slot_interval=15,
            requires_booker_email_verification=True,
        )  # type: ignore

        await client.event_types.create_event_type(data)

        sent_payload = client._http_handler.post.call_args.kwargs["json"]
        assert sent_payload["title"] == "Alias Test"
        assert sent_payload["lengthInMinutes"] == 45
        assert sent_payload["slotInterval"] == 15
        assert sent_payload["requiresBookerEmailVerification"] is True
        # model_dump(mode="json") includes None fields — slug, description etc. appear as null
        assert sent_payload.get("slug") is None

    @pytest.mark.asyncio
    async def test_create_passes_cal_api_version_header(self, client):
        """create_event_type() sends the cal-api-version header."""
        from caldiy_client.caldiy.models.event_types import EventTypeCreateInput

        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_event_type_single_response())
        )

        data = EventTypeCreateInput(title="H", length_in_minutes=30)  # type: ignore

        await client.event_types.create_event_type(data)

        sent_headers = client._http_handler.post.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers
        assert sent_headers["cal-api-version"] == "2024-06-14"

    def test_recurrence_and_active_bookings_limit_are_mutually_exclusive(self):
        """Event type inputs should reject recurrence together with active bookings limit."""
        from pydantic import ValidationError

        from caldiy_client.caldiy.models.event_types import (
            BookerActiveBookingsLimit,
            EventTypeCreateInput,
            EventTypeUpdateInput,
            Recurrence,
        )

        with pytest.raises(ValidationError, match="mutually exclusive"):
            EventTypeCreateInput(
                title="Test",
                length_in_minutes=30,
                slug="test",
                recurrence=Recurrence(interval=1, occurrences=5, frequency="weekly"),
                booker_active_bookings_limit=BookerActiveBookingsLimit(
                    maximum_active_bookings=2
                ),
            )

        with pytest.raises(ValidationError, match="mutually exclusive"):
            EventTypeUpdateInput(
                title="Test",
                length_in_minutes=30,
                slug="test",
                recurrence=Recurrence(interval=1, occurrences=5, frequency="weekly"),
                booker_active_bookings_limit=BookerActiveBookingsLimit(
                    maximum_active_bookings=2
                ),
            )

    # -- update_event_type --------------------------------------------------

    @pytest.mark.asyncio
    async def test_update_returns_event_type(self, client):
        """update_event_type() returns an EventType from response['data']."""
        from caldiy_client.caldiy.models.event_types import EventType, EventTypeUpdateInput

        client._http_handler.patch = AsyncMock(
            return_value=_async_json_resp(
                _make_event_type_single_response(_make_event_type_payload(id=1, title="Updated"))
            )
        )

        data = EventTypeUpdateInput(title="Updated")  # type: ignore
        result = await client.event_types.update_event_type(event_type_id="1", data=data)

        assert isinstance(result, EventType)
        assert result.id == 1
        assert result.title == "Updated"

    @pytest.mark.asyncio
    async def test_update_uses_correct_url(self, client):
        """update_event_type() sends PATCH to /v2/event-types/{id}."""
        from caldiy_client.caldiy.models.event_types import EventTypeUpdateInput

        client._http_handler.base_url = "https://cal.example.com/api/"
        client._http_handler.patch = AsyncMock(
            return_value=_async_json_resp(_make_event_type_single_response())
        )

        data = EventTypeUpdateInput(title="X")  # type: ignore
        await client.event_types.update_event_type(event_type_id="my-event", data=data)

        called_url = client._http_handler.patch.call_args.args[0]
        assert called_url == "https://cal.example.com/api//v2/event-types/my-event"

    @pytest.mark.asyncio
    async def test_update_excludes_none_fields_from_payload(self, client):
        """update_event_type() uses exclude_none=True so only set fields are sent."""
        from caldiy_client.caldiy.models.event_types import EventTypeUpdateInput

        client._http_handler.patch = AsyncMock(
            return_value=_async_json_resp(_make_event_type_single_response())
        )

        data = EventTypeUpdateInput(title="New Title")  # type: ignore
        await client.event_types.update_event_type(event_type_id="1", data=data)

        sent_payload = client._http_handler.patch.call_args.kwargs["json"]
        assert sent_payload == {"title": "New Title"}
        # lengthInMinutes should NOT be sent because it was None and exclude_none=True
        assert "lengthInMinutes" not in sent_payload

    @pytest.mark.asyncio
    async def test_update_passes_cal_api_version_header(self, client):
        """update_event_type() sends the cal-api-version header."""
        from caldiy_client.caldiy.models.event_types import EventTypeUpdateInput

        client._http_handler.patch = AsyncMock(
            return_value=_async_json_resp(_make_event_type_single_response())
        )

        data = EventTypeUpdateInput(title="H")  # type: ignore
        await client.event_types.update_event_type(event_type_id="1", data=data)

        sent_headers = client._http_handler.patch.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers

    # -- delete_event_type --------------------------------------------------

    @pytest.mark.asyncio
    async def test_delete_returns_true_on_success(self, client):
        """delete_event_type() returns True when status == 'success'."""
        client._http_handler.delete = AsyncMock(
            return_value=_async_json_resp(_make_event_type_delete_response("success"))
        )

        result = await client.event_types.delete_event_type(event_type_id="1")

        assert result is True

    @pytest.mark.asyncio
    async def test_delete_raises_when_status_not_success(self, client):
        """delete_event_type() raises EventTypeCouldNotBeDeletedError when
        status is not 'success' (even without an explicit error key)."""
        client._http_handler.delete = AsyncMock(
            return_value=_async_json_resp({"status": "error"})
        )

        # status == "error" != "success" triggers the error branch.
        # error_status defaults to "Unknown" (no error key with details).
        # ExceptionHandler re-raises EventTypeCouldNotBeDeletedError.
        with pytest.raises(EventTypeCouldNotBeDeletedError) as exc_info:
            await client.event_types.delete_event_type(event_type_id="1")
        assert exc_info.value.event_type_id == "1"
        assert exc_info.value.error_status == "Unknown"

    @pytest.mark.asyncio
    async def test_delete_uses_correct_url(self, client):
        """delete_event_type() sends DELETE to /v2/event-types/{id}."""
        client._http_handler.base_url = "https://cal.example.com/api/"
        client._http_handler.delete = AsyncMock(
            return_value=_async_json_resp(_make_event_type_delete_response())
        )

        await client.event_types.delete_event_type(event_type_id="99")

        called_url = client._http_handler.delete.call_args.args[0]
        assert called_url == "https://cal.example.com/api//v2/event-types/99"

    @pytest.mark.asyncio
    async def test_delete_passes_cal_api_version_header(self, client):
        """delete_event_type() sends the cal-api-version header."""
        client._http_handler.delete = AsyncMock(
            return_value=_async_json_resp(_make_event_type_delete_response())
        )

        await client.event_types.delete_event_type(event_type_id="1")

        sent_headers = client._http_handler.delete.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers
        assert sent_headers["cal-api-version"] == "2024-06-14"

    # -- error response: API returns {"error": ...} → CaldiyAPIError re-raised

    @pytest.mark.asyncio
    async def test_get_all_with_api_error_raises(self, client):
        """When the API returns an error, EventTypeNotFoundError is re-raised
        with the API's error message preserved."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(
                _make_event_type_error_response("Event types not found")
            )
        )

        with pytest.raises(EventTypeNotFoundError) as exc_info:
            await client.event_types.get_all_event_types()
        assert exc_info.value.event_type_id == "all"
        assert exc_info.value.message == "Event types not found"

    @pytest.mark.asyncio
    async def test_get_by_id_with_api_error_raises(self, client):
        """get_event_type_by_id() with error response re-raises EventTypeNotFoundError."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(
                _make_event_type_error_response("Event type not found", 404)
            )
        )

        with pytest.raises(EventTypeNotFoundError) as exc_info:
            await client.event_types.get_event_type_by_id(event_type_id="missing")
        assert exc_info.value.event_type_id == "missing"
        assert exc_info.value.error_status == 404

    @pytest.mark.asyncio
    async def test_create_with_api_error_raises(self, client):
        """create_event_type() with error response re-raises EventTypeCouldNotBeCreatedError."""
        from caldiy_client.caldiy.models.event_types import EventTypeCreateInput

        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(
                _make_event_type_error_response("Title already taken", 409)
            )
        )

        data = EventTypeCreateInput(title="Duplicate", length_in_minutes=30)  # type: ignore

        with pytest.raises(EventTypeCouldNotBeCreatedError) as exc_info:
            await client.event_types.create_event_type(data)
        assert exc_info.value.error_status == 409
        assert "Title already taken" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_update_with_api_error_raises(self, client):
        """update_event_type() with error response re-raises EventTypeCouldNotBeUpdatedError."""
        from caldiy_client.caldiy.models.event_types import EventTypeUpdateInput

        client._http_handler.patch = AsyncMock(
            return_value=_async_json_resp(
                _make_event_type_error_response("Event type not found", 404)
            )
        )

        data = EventTypeUpdateInput(title="X")  # type: ignore

        with pytest.raises(EventTypeCouldNotBeUpdatedError) as exc_info:
            await client.event_types.update_event_type(event_type_id="missing", data=data)
        assert exc_info.value.event_type_id == "missing"
        assert exc_info.value.error_status == 404

    @pytest.mark.asyncio
    async def test_delete_with_api_error_raises(self, client):
        """delete_event_type() with error response re-raises EventTypeCouldNotBeDeletedError."""
        client._http_handler.delete = AsyncMock(
            return_value=_async_json_resp(
                _make_event_type_error_response("Not found", 404)
            )
        )

        with pytest.raises(EventTypeCouldNotBeDeletedError) as exc_info:
            await client.event_types.delete_event_type(event_type_id="missing")
        assert exc_info.value.event_type_id == "missing"

    # -- malformed response: generic Exception → fallback string ------------

    @pytest.mark.asyncio
    async def test_get_by_id_with_malformed_data_returns_fallback(self, client):
        """When response['data'] is missing required EventType fields,
        Pydantic ValidationError is caught by ExceptionHandler."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp({"data": {}})  # empty dict
        )

        result = await client.event_types.get_event_type_by_id(event_type_id="1")

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result

    @pytest.mark.asyncio
    async def test_create_with_malformed_data_returns_fallback(self, client):
        """create_event_type() with missing data key → ValidationError → fallback string."""
        from caldiy_client.caldiy.models.event_types import EventTypeCreateInput

        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp({"data": {}})
        )

        data = EventTypeCreateInput(title="Test", length_in_minutes=30)  # type: ignore
        result = await client.event_types.create_event_type(data)

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result

    @pytest.mark.asyncio
    async def test_update_with_malformed_data_returns_fallback(self, client):
        """update_event_type() with malformed response → ValidationError → fallback string."""
        from caldiy_client.caldiy.models.event_types import EventTypeUpdateInput

        client._http_handler.patch = AsyncMock(
            return_value=_async_json_resp({"data": {}})
        )

        data = EventTypeUpdateInput(title="Test")  # type: ignore
        result = await client.event_types.update_event_type(event_type_id="1", data=data)

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result

    @pytest.mark.asyncio
    async def test_get_all_with_http_failure_returns_fallback(self, client):
        """When the HTTP call raises an exception (e.g., network error),
        ExceptionHandler catches it and returns the fallback string."""
        client._http_handler.get = AsyncMock(
            side_effect=ConnectionError("Network unreachable")
        )

        result = await client.event_types.get_all_event_types()

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result
        assert "Network unreachable" in result


# ---------------------------------------------------------------------------
# TestBookingFieldInput — variant validation and serialization
# ---------------------------------------------------------------------------

class TestBookingFieldInput:
    """Unit tests for BookingFieldInput — 20 variants with metadata-driven
    validation, type-stripping for slug-based discriminators, and
    default application."""

    from caldiy_client.caldiy.models.event_types import BookingFieldInput

    # -- type-only variants (name, splitName, email) -------------------------

    def test_name_minimal(self):
        """name type only requires the type field."""
        bf = self.BookingFieldInput(type="name")
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out == {"type": "name"}

    def test_name_with_all_optionals(self):
        """name accepts label, placeholder, and disableOnPrefill."""
        bf = self.BookingFieldInput(
            type="name",
            label="Full Name",
            placeholder="Enter your name",
            disable_on_prefill=False,
        )
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out == {
            "type": "name",
            "label": "Full Name",
            "placeholder": "Enter your name",
            "disableOnPrefill": False,
        }

    def test_name_does_not_include_extra_fields(self):
        """Setting a slug on name still excludes it (no required_fields rule)."""
        bf = self.BookingFieldInput(type="name", slug="my-name")
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out == {"type": "name", "slug": "my-name"}

    def test_split_name_specific_fields(self):
        """splitName outputs firstNameLabel/lastNameLabel aliases."""
        bf = self.BookingFieldInput(
            type="splitName",
            first_name_label="First",
            first_name_placeholder="John",
            last_name_label="Last",
            last_name_placeholder="Doe",
            last_name_required=True,
        )
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out == {
            "type": "splitName",
            "firstNameLabel": "First",
            "firstNamePlaceholder": "John",
            "lastNameLabel": "Last",
            "lastNamePlaceholder": "Doe",
            "lastNameRequired": True,
        }

    def test_email_with_optional_fields(self):
        """email type allows required and hidden as optionals."""
        bf = self.BookingFieldInput(
            type="email", required=False, hidden=True, label="Your Email"
        )
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out == {
            "type": "email",
            "required": False,
            "hidden": True,
            "label": "Your Email",
        }

    def test_email_does_not_require_slug(self):
        """email is type-only — slug is not required."""
        bf = self.BookingFieldInput(type="email")
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out == {"type": "email"}

    # -- slug-based discriminators (type stripped from payload) --------------

    def test_slug_based_variants_strip_type(self):
        """title, location, notes, guests, rescheduleReason all strip type."""
        for variant in ("title", "location", "notes", "guests", "rescheduleReason"):
            bf = self.BookingFieldInput(type=variant)
            out = bf.model_dump(by_alias=True, exclude_none=True)
            assert "type" not in out, (
                f"{variant} must not include 'type' in serialized payload"
            )
            assert "slug" in out, (
                f"{variant} must include auto-defaulted 'slug'"
            )

    def test_title_default_slug(self):
        """title type auto-sets slug='title'."""
        bf = self.BookingFieldInput(type="title", required=True, hidden=False)
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out == {
            "slug": "title",
            "required": True,
            "hidden": False,
        }

    def test_location_minimal(self):
        """location type with only slug (minimal API payload)."""
        bf = self.BookingFieldInput(type="location")
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out == {"slug": "location"}

    def test_slug_based_explicit_slug_overrides_default(self):
        """User can override the auto-defaulted slug."""
        bf = self.BookingFieldInput(type="notes", slug="custom-notes", required=True)
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out == {"slug": "custom-notes", "required": True}

    # -- type+slug custom fields (require slug, label, required) ------------

    def test_custom_field_defaults_required_to_true(self):
        """Custom field types auto-default required to True."""
        for vt in ("phone", "address", "text", "number", "textarea",
                    "multiemail", "boolean", "url"):
            bf = self.BookingFieldInput(type=vt, slug=vt, label=vt.capitalize())
            out = bf.model_dump(by_alias=True, exclude_none=True)
            assert out["required"] is True, f"{vt} should default required=True"

    def test_custom_field_explicit_required_false(self):
        bf = self.BookingFieldInput(
            type="text", slug="optional-field", label="Optional", required=False
        )
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out["required"] is False

    def test_custom_field_full_payload(self):
        """phone sends type, slug, label, required, placeholder, hidden,
        disableOnPrefill."""
        bf = self.BookingFieldInput(
            type="phone",
            slug="attendee-phone",
            label="Phone",
            required=True,
            placeholder="+1...",
            hidden=False,
            disable_on_prefill=True,
        )
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out == {
            "type": "phone",
            "slug": "attendee-phone",
            "label": "Phone",
            "required": True,
            "placeholder": "+1...",
            "hidden": False,
            "disableOnPrefill": True,
        }

    # -- option-based variants (select, multiselect, checkbox, radio) -------

    def test_select_requires_options(self):
        bf = self.BookingFieldInput(
            type="select", slug="choice", label="Pick one",
            options=["Option 1", "Option 2"],
        )
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out["options"] == ["Option 1", "Option 2"]

    def test_select_with_placeholder(self):
        bf = self.BookingFieldInput(
            type="select", slug="lang", label="Language",
            options=["en", "es"], placeholder="Select...",
        )
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out["placeholder"] == "Select..."

    def test_radio_excludes_placeholder_by_default(self):
        """radio has no placeholder in the API schema — it stays None by
        default, excluded by exclude_none."""
        bf = self.BookingFieldInput(
            type="radio", slug="plan", label="Plan",
            options=["Basic", "Pro"],
        )
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert "placeholder" not in out

    def test_checkbox_requires_options(self):
        bf = self.BookingFieldInput(
            type="checkbox", slug="permissions", label="Permissions",
            options=["Read", "Write", "Admin"],
        )
        out = bf.model_dump(by_alias=True, exclude_none=True)
        assert out["options"] == ["Read", "Write", "Admin"]

    # -- validation: missing required fields --------------------------------

    def test_missing_slug_raises_value_error(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError, match="requires 'slug' to be set"):
            self.BookingFieldInput(type="text", label="No slug")

    def test_missing_label_raises_value_error(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError, match="requires 'label' to be set"):
            self.BookingFieldInput(type="phone", slug="my-phone")

    def test_required_auto_defaults_to_true_for_custom_fields(self):
        """For type+slug variants, required auto-defaults to True if omitted
        (because the model_validator applies the default before checking)."""
        bf = self.BookingFieldInput(type="text", slug="t", label="L")
        assert bf.required is True

    def test_required_can_be_explicitly_false(self):
        """required=False overrides the auto-default of True."""
        bf = self.BookingFieldInput(
            type="text", slug="t", label="L", required=False
        )
        assert bf.required is False

    def test_missing_options_raises_value_error(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError, match="requires 'options' to be set"):
            self.BookingFieldInput(
                type="select", slug="choice", label="Pick", required=True
            )

    def test_missing_options_for_multiselect_raises(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError, match="requires 'options' to be set"):
            self.BookingFieldInput(
                type="multiselect", slug="tags", label="Tags", required=True
            )

    def test_name_does_not_require_slug_or_required(self):
        """name is type-only — slug and required are not required fields."""
        bf = self.BookingFieldInput(type="name")
        assert bf.slug is None
        assert bf.required is None
        bf = self.BookingFieldInput(type="email")
        assert bf.slug is None
        assert bf.required is None

    # -- all 20 variants instantiate and serialize --------------------------

    def test_all_20_variants_serialize(self):
        """Every variant can be created and serialized without error."""
        variants = [
            # type-only
            ("name", {}, {"type": "name"}),
            ("splitName", {}, {"type": "splitName"}),
            ("email", {}, {"type": "email"}),
            # slug-based (type stripped)
            ("title", {}, {"slug": "title"}),
            ("location", {}, {"slug": "location"}),
            ("notes", {}, {"slug": "notes"}),
            ("guests", {}, {"slug": "guests"}),
            ("rescheduleReason", {}, {"slug": "rescheduleReason"}),
            # type+slug
            ("phone", {"slug": "p", "label": "P"}, {"type": "phone", "slug": "p", "label": "P", "required": True}),
            ("address", {"slug": "a", "label": "A"}, {"type": "address", "slug": "a", "label": "A", "required": True}),
            ("text", {"slug": "t", "label": "T"}, {"type": "text", "slug": "t", "label": "T", "required": True}),
            ("number", {"slug": "n", "label": "N"}, {"type": "number", "slug": "n", "label": "N", "required": True}),
            ("textarea", {"slug": "ta", "label": "TA"}, {"type": "textarea", "slug": "ta", "label": "TA", "required": True}),
            ("select", {"slug": "s", "label": "S", "options": ["a"]}, {"type": "select", "slug": "s", "label": "S", "required": True, "options": ["a"]}),
            ("multiselect", {"slug": "ms", "label": "MS", "options": ["a"]}, {"type": "multiselect", "slug": "ms", "label": "MS", "required": True, "options": ["a"]}),
            ("multiemail", {"slug": "me", "label": "ME"}, {"type": "multiemail", "slug": "me", "label": "ME", "required": True}),
            ("checkbox", {"slug": "cb", "label": "CB", "options": ["a"]}, {"type": "checkbox", "slug": "cb", "label": "CB", "required": True, "options": ["a"]}),
            ("radio", {"slug": "r", "label": "R", "options": ["a"]}, {"type": "radio", "slug": "r", "label": "R", "required": True, "options": ["a"]}),
            ("boolean", {"slug": "b", "label": "B"}, {"type": "boolean", "slug": "b", "label": "B", "required": True}),
            ("url", {"slug": "u", "label": "U"}, {"type": "url", "slug": "u", "label": "U", "required": True}),
        ]
        for vt, kwargs, expected in variants:
            bf = self.BookingFieldInput(type=vt, **kwargs)
            out = bf.model_dump(by_alias=True, exclude_none=True)
            assert out == expected, f"variant={vt}: expected {expected}, got {out}"


# ---------------------------------------------------------------------------
# TestEventTypesExceptionHandling — custom error classes + ExceptionHandler
# ---------------------------------------------------------------------------

class TestEventTypesExceptionHandling:
    """Tests that verify:
      - The custom event-type error classes accept correct arguments.
      - The ExceptionHandler decorator re-raises CaldiyAPIError subclasses
        and returns the fallback string for generic exceptions.
    """

    # -- EventTypeNotFoundError ---------------------------------------------

    def test_event_type_not_found_error_default_message(self):
        """EventTypeNotFoundError preserves the default message when none is provided."""
        err = EventTypeNotFoundError(
            error_status="404",
            event_type_id="my-slug",
        )
        assert err.error_status == "404"
        assert err.event_type_id == "my-slug"
        assert err.message == "Event type not found"
        assert str(err) == "Event type not found"

    def test_event_type_not_found_error_custom_message(self):
        """EventTypeNotFoundError preserves the custom message parameter."""
        err = EventTypeNotFoundError(
            error_status="500",
            event_type_id="xyz",
            message="Gone",
        )
        assert err.error_status == "500"
        assert err.event_type_id == "xyz"
        assert err.message == "Gone"
        assert str(err) == "Gone"

    # -- EventTypeCouldNotBeCreatedError ------------------------------------

    def test_event_type_could_not_be_created_error_default_message(self):
        err = EventTypeCouldNotBeCreatedError(error_status="400")
        assert err.error_status == "400"
        assert err.message == "Event type could not be created"
        assert str(err) == "Event type could not be created"

    def test_event_type_could_not_be_created_error_custom_message(self):
        err = EventTypeCouldNotBeCreatedError(
            error_status="409",
            message="Title conflict",
        )
        assert err.error_status == "409"
        assert err.message == "Title conflict"
        assert str(err) == "Title conflict"

    # -- EventTypeCouldNotBeUpdatedError ------------------------------------

    def test_event_type_could_not_be_updated_error_default_message(self):
        err = EventTypeCouldNotBeUpdatedError(
            error_status="404",
            event_type_id="old-event",
        )
        assert err.error_status == "404"
        assert err.event_type_id == "old-event"
        assert err.message == "Event type could not be updated"
        assert str(err) == "Event type could not be updated"

    def test_event_type_could_not_be_updated_error_custom_message(self):
        err = EventTypeCouldNotBeUpdatedError(
            error_status="403",
            event_type_id="locked",
            message="Forbidden",
        )
        assert err.error_status == "403"
        assert err.event_type_id == "locked"
        assert err.message == "Forbidden"
        assert str(err) == "Forbidden"

    # -- EventTypeCouldNotBeDeletedError ------------------------------------

    def test_event_type_could_not_be_deleted_error_default_message(self):
        err = EventTypeCouldNotBeDeletedError(
            error_status="404",
            event_type_id="stale",
        )
        assert err.error_status == "404"
        assert err.event_type_id == "stale"
        assert err.message == "Event type could not be deleted"
        assert str(err) == "Event type could not be deleted"

    def test_event_type_could_not_be_deleted_error_custom_message(self):
        err = EventTypeCouldNotBeDeletedError(
            error_status="409",
            event_type_id="in-use",
            message="Event type has active bookings",
        )
        assert err.error_status == "409"
        assert err.event_type_id == "in-use"
        assert err.message == "Event type has active bookings"
        assert str(err) == "Event type has active bookings"

    # -- ExceptionHandler: re-raises EventTypeNotFoundError -----------------

    @pytest.mark.asyncio
    async def test_exception_handler_re_raises_event_type_not_found(self):
        """ExceptionHandler re-raises EventTypeNotFoundError (does not return fallback)."""

        @ExceptionHandler.handle_exception(fallback_value="should not appear")
        async def _raise_event_type_error():
            raise EventTypeNotFoundError(
                error_status="404",
                event_type_id="gone",
                message="Event type gone",
            )

        with pytest.raises(EventTypeNotFoundError) as exc_info:
            await _raise_event_type_error()
        assert exc_info.value.error_status == "404"
        assert exc_info.value.event_type_id == "gone"
        assert exc_info.value.message == "Event type gone"

    # -- ExceptionHandler: re-raises EventTypeCouldNotBeCreatedError ---------

    @pytest.mark.asyncio
    async def test_exception_handler_re_raises_event_type_create_error(self):
        """ExceptionHandler re-raises EventTypeCouldNotBeCreatedError."""

        @ExceptionHandler.handle_exception(fallback_value="should not appear")
        async def _raise_create_error():
            raise EventTypeCouldNotBeCreatedError(
                error_status="400",
                message="Invalid payload",
            )

        with pytest.raises(EventTypeCouldNotBeCreatedError) as exc_info:
            await _raise_create_error()
        assert exc_info.value.error_status == "400"
        assert exc_info.value.message == "Invalid payload"

    # -- ExceptionHandler: re-raises EventTypeCouldNotBeUpdatedError ---------

    @pytest.mark.asyncio
    async def test_exception_handler_re_raises_event_type_update_error(self):
        """ExceptionHandler re-raises EventTypeCouldNotBeUpdatedError."""

        @ExceptionHandler.handle_exception(fallback_value="should not appear")
        async def _raise_update_error():
            raise EventTypeCouldNotBeUpdatedError(
                error_status="500",
                event_type_id="broken",
            )

        with pytest.raises(EventTypeCouldNotBeUpdatedError) as exc_info:
            await _raise_update_error()
        assert exc_info.value.error_status == "500"
        assert exc_info.value.event_type_id == "broken"

    # -- ExceptionHandler: re-raises EventTypeCouldNotBeDeletedError ---------

    @pytest.mark.asyncio
    async def test_exception_handler_re_raises_event_type_delete_error(self):
        """ExceptionHandler re-raises EventTypeCouldNotBeDeletedError."""

        @ExceptionHandler.handle_exception(fallback_value="should not appear")
        async def _raise_delete_error():
            raise EventTypeCouldNotBeDeletedError(
                error_status="403",
                event_type_id="locked",
            )

        with pytest.raises(EventTypeCouldNotBeDeletedError) as exc_info:
            await _raise_delete_error()
        assert exc_info.value.error_status == "403"
        assert exc_info.value.event_type_id == "locked"

    # -- ExceptionHandler: generic Exception → fallback string ---------------

    @pytest.mark.asyncio
    async def test_exception_handler_returns_fallback_for_generic_exception(self):
        """ExceptionHandler returns fallback string when a non-CaldiyAPIError
        exception is raised."""

        @ExceptionHandler.handle_exception(fallback_value="will not be used")
        async def _raise_value_error():
            raise ValueError("something broke")

        result = await _raise_value_error()
        assert isinstance(result, str)
        assert "An unexpected error occurred" in result
        assert "something broke" in result


# ---------------------------------------------------------------------------
# TestClientHeaders
# ---------------------------------------------------------------------------

class TestClientHeaders:
    @pytest.mark.asyncio
    async def test_sends_api_key_in_authorization_header(self):
        c = Client(base_url="https://cal.example.com/api/v2/bookings", api_key="sk-secret-42")
        assert c._http_handler.headers["Authorization"] == "Bearer sk-secret-42"
        assert c._http_handler.headers["Content-Type"] == "application/json"
        await c._http_handler.close()


# ---------------------------------------------------------------------------
# TestHttpErrors (success-path payload/content assertions)
# ---------------------------------------------------------------------------

class TestHttpErrors:
    @pytest.mark.asyncio
    async def test_passes_json_payload_to_handler(self, client):
        """create() sends correct payload with model_dump(by_alias=True, mode='json')
        and applies UTC offset."""
        client._http_handler.base_url = "https://cal.example.com/api/v2/"
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_create_response())
        )

        data = BookingCreateInput(
            start=datetime(2026, 7, 15, 14, 30),
            attendee=Attendee(name="A", email="a@b.com", time_zone="UTC"),  # type: ignore
        )  # type: ignore
        await client.bookings.create(data)

        payload = client._http_handler.post.call_args.kwargs["json"]
        assert "start" in payload
        assert payload["start"].endswith("+00:00")

    @pytest.mark.asyncio
    async def test_create_sends_headers_to_handler(self, client):
        """create() passes the cal-api-version header."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_create_response())
        )

        data = BookingCreateInput(
            start=datetime(2026, 7, 15, 14, 30),
            attendee=Attendee(name="A", email="a@b.com", time_zone="UTC"),  # type: ignore
        )  # type: ignore
        await client.bookings.create(data)

        kwargs = client._http_handler.post.call_args.kwargs
        assert "headers" in kwargs
        assert "cal-api-version" in kwargs["headers"]


# ===========================================================================
# Slots
# ===========================================================================


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_slots_response(slots_data=None):
    """Return a response dict with slots grouped by date."""
    if slots_data is None:
        slots_data = {
            "2050-09-05": [
                {"start": "2050-09-05T09:00:00.000+02:00", "end": "2050-09-05T10:00:00.000+02:00"},
                {"start": "2050-09-05T10:00:00.000+02:00", "end": "2050-09-05T11:00:00.000+02:00"},
            ],
        }
    return {"data": slots_data}


def _make_reserved_slot_response():
    """Return a response dict for reserve/get/update reserved slot."""
    return {
        "data": {
            "eventTypeId": 1,
            "slotStart": "2024-09-04T09:00:00Z",
            "slotEnd": "2024-09-04T10:00:00Z",
            "slotDuration": 30,
            "reservationUid": "e84be5a3-4696-49e3-acc7-b2f3999c3b94",
            "reservationDuration": 5,
            "reservationUntil": "2024-09-04T10:05:00Z",
        }
    }


def _make_slots_error_response(message="Something went wrong", status_code=400):
    return {"error": {"message": message, "details": {"statusCode": status_code}}}


# ---------------------------------------------------------------------------
# TestSlotModels — model creation, validation, serialization
# ---------------------------------------------------------------------------

class TestSlotModels:
    """Unit tests for the Slot, SlotReserveInput, and ReservedSlot models."""

    from caldiy_client.caldiy.models.slots import Slot, SlotReserveInput, ReservedSlot

    # -- Slot: response deserialization (range format) ----------------------

    def test_slot_response_range_format(self):
        """Slot deserializes range-format response with start and end."""
        s = self.Slot(start="2050-09-05T09:00:00+02:00", end="2050-09-05T10:00:00+02:00")
        assert isinstance(s.start, datetime)
        assert isinstance(s.end, datetime)
        assert s.start.year == 2050
        assert s.end.hour == 10  # type: ignore[union-attr]

    def test_slot_response_default_format(self):
        """Slot deserializes default format (string) via Slot(start=string)."""
        s = self.Slot(start="2050-09-05T09:00:00+02:00")
        assert isinstance(s.start, datetime)
        assert s.end is None

    def test_slot_response_does_not_trigger_query_validation(self):
        """Response Slot (only start/end, no query params) passes validation."""
        s = self.Slot(start="2050-09-05T09:00:00+02:00")
        assert s.start is not None
        assert s.end is None
        assert s.event_type_id is None
        assert s.username is None

    # -- Slot: query input validation ---------------------------------------

    def test_slot_query_with_event_type_id(self):
        """Slot accepts event_type_id without username/slug."""
        s = self.Slot(start="2050-09-05", end="2050-09-06", event_type_id=10)
        assert s.event_type_id == 10
        assert s.username is None
        assert s.event_type_slug is None

    def test_slot_query_with_username_and_slug(self):
        """Slot accepts username + event_type_slug without event_type_id."""
        s = self.Slot(start="2050-09-05", end="2050-09-06", username="bob", event_type_slug="intro")
        assert s.username == "bob"
        assert s.event_type_slug == "intro"
        assert s.event_type_id is None

    def test_slot_query_fails_missing_username_when_no_event_type_id(self):
        """When event_type_id is None, username and event_type_slug are required."""
        from pydantic import ValidationError
        with pytest.raises(ValidationError, match="both username and event_type_slug are required"):
            self.Slot(start="2050-09-05", end="2050-09-06", username="bob")

    def test_slot_query_fails_missing_slug_when_no_event_type_id(self):
        """When event_type_id is None, event_type_slug is required."""
        from pydantic import ValidationError
        with pytest.raises(ValidationError, match="both username and event_type_slug are required"):
            self.Slot(start="2050-09-05", end="2050-09-06", event_type_slug="intro")

    def test_slot_query_fails_missing_end(self):
        """end is required when querying available slots."""
        from pydantic import ValidationError
        with pytest.raises(ValidationError, match="end is required when querying available slots"):
            self.Slot(start="2050-09-05", event_type_id=10)

    # -- Slot: serialization with aliases -----------------------------------

    def test_slot_serialization_with_aliases(self):
        """model_dump(by_alias=True) maps snake_case to camelCase."""
        s = self.Slot(
            start="2050-09-05",
            end="2050-09-06",
            event_type_id=10,
            event_type_slug="intro",
            username="bob",
            team_slug="team-slug",
            organization_slug="org-slug",
            time_zone="Europe/Rome",
            duration=60,
            slot_format="range",
            booking_uid_to_reschedule="abc123",
        )
        out = s.model_dump(by_alias=True, mode="json", exclude_none=True)
        assert out["eventTypeId"] == 10
        assert out["eventTypeSlug"] == "intro"
        assert out["teamSlug"] == "team-slug"
        assert out["organizationSlug"] == "org-slug"
        assert out["timeZone"] == "Europe/Rome"
        assert out["format"] == "range"
        assert out["bookingUidToReschedule"] == "abc123"
        assert out["start"] == "2050-09-05T00:00:00"

    def test_slot_serialization_excludes_none(self):
        """exclude_none=True omits unset optional fields."""
        s = self.Slot(start="2050-09-05", end="2050-09-06", event_type_id=10)
        out = s.model_dump(by_alias=True, mode="json", exclude_none=True)
        assert "eventTypeId" in out
        assert "eventTypeSlug" not in out
        assert "username" not in out
        assert "timeZone" not in out

    # -- SlotReserveInput ---------------------------------------------------

    def test_slot_reserve_input_minimal(self):
        """SlotReserveInput requires only eventTypeId and slotStart."""
        inp = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-04T09:00:00Z",
        )
        assert inp.eventTypeId == 1
        assert inp.slotDuration is None
        assert inp.reservationDuration is None

    def test_slot_reserve_input_full(self):
        """SlotReserveInput with all optional fields."""
        inp = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-04T09:00:00Z",
            slotDuration=30,
            reservationDuration=10,
        )
        assert inp.slotDuration == 30
        assert inp.reservationDuration == 10

    def test_slot_reserve_input_serialization(self):
        """SlotReserveInput serializes with exclude_none."""
        inp = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-04T09:00:00Z",
            slotDuration=30,
        )
        out = inp.model_dump(by_alias=True, mode="json", exclude_none=True)
        assert out["eventTypeId"] == 1
        assert out["slotDuration"] == 30
        assert "reservationDuration" not in out

    # -- ReservedSlot -------------------------------------------------------

    def test_reserved_slot_from_response(self):
        """ReservedSlot deserializes from the reserve/get/update response."""
        rs = self.ReservedSlot(
            eventTypeId=1,
            slotStart="2024-09-04T09:00:00Z",
            slotEnd="2024-09-04T10:00:00Z",
            slotDuration=30,
            reservationUid="e84be5a3-4696-49e3-acc7-b2f3999c3b94",
            reservationDuration=5,
            reservationUntil="2024-09-04T10:05:00Z",
        )
        assert rs.eventTypeId == 1
        assert rs.slotStart.year == 2024
        assert rs.slotStart.month == 9
        assert rs.slotStart.day == 4
        assert rs.slotStart.hour == 9
        assert rs.reservationUid == "e84be5a3-4696-49e3-acc7-b2f3999c3b94"
        assert rs.reservationDuration == 5


# ---------------------------------------------------------------------------
# TestSlotsResource — get_available_slots
# ---------------------------------------------------------------------------

class TestSlotsResourceGetAvailable:
    """Unit tests for SlotsResource.get_available_slots()."""

    from caldiy_client.caldiy.models.slots import Slot

    @pytest.mark.asyncio
    async def test_returns_slots_dict_range_format(self, client):
        """get_available_slots() returns Dict[str, List[Slot]] for range format."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_slots_response())
        )

        query = self.Slot(start="2050-09-05", end="2050-09-06", event_type_id=10)
        result = await client.slots.get_available_slots(query)

        assert isinstance(result, dict)
        assert "2050-09-05" in result
        assert len(result["2050-09-05"]) == 2
        assert isinstance(result["2050-09-05"][0].start, datetime)
        assert isinstance(result["2050-09-05"][0].end, datetime)

    @pytest.mark.asyncio
    async def test_returns_empty_dict_when_no_data(self, client):
        """get_available_slots() returns {} when data is empty."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp({"data": {}})
        )

        query = self.Slot(start="2050-09-05", end="2050-09-06", event_type_id=10)
        result = await client.slots.get_available_slots(query)

        assert isinstance(result, dict)
        assert len(result) == 0

    @pytest.mark.asyncio
    async def test_constructs_url_with_query_params(self, client):
        """get_available_slots() builds URL with serialized query params."""
        client._http_handler.base_url = "https://cal.example.com/api/v2/"
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_slots_response())
        )

        query = self.Slot(
            start="2050-09-05",
            end="2050-09-06",
            event_type_id=10,
            time_zone="Europe/Rome",
            duration=60,
            slot_format="range",
        )
        await client.slots.get_available_slots(query)

        called_url = client._http_handler.get.call_args.args[0]
        assert called_url.startswith("https://cal.example.com/api/v2//slots?")
        assert "eventTypeId=10" in called_url
        assert "timeZone=Europe%2FRome" in called_url or "timeZone=Europe/Rome" in called_url
        assert "duration=60" in called_url
        assert "format=range" in called_url

    @pytest.mark.asyncio
    async def test_sends_cal_api_version_header(self, client):
        """get_available_slots() sends the cal-api-version header."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_slots_response())
        )

        query = self.Slot(start="2050-09-05", end="2050-09-06", event_type_id=10)
        await client.slots.get_available_slots(query)

        sent_headers = client._http_handler.get.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers
        assert sent_headers["cal-api-version"] == "2024-09-04"

    @pytest.mark.asyncio
    async def test_error_response_raises(self, client):
        """get_available_slots() raises SlotCouldNotBeReservedError on errors."""
        from caldiy_client.caldiy.core.exceptions import SlotCouldNotBeReservedError

        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_slots_error_response("Not found", 404))
        )

        query = self.Slot(start="2050-09-05", end="2050-09-06", event_type_id=999)
        with pytest.raises(SlotCouldNotBeReservedError) as exc_info:
            await client.slots.get_available_slots(query)
        assert exc_info.value.error_status == 404
        assert "Not found" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_malformed_data_returns_fallback(self, client):
        """get_available_slots() with missing data key → fallback string."""
        client._http_handler.get = AsyncMock(
            side_effect=ValueError("Unexpected response shape")
        )

        query = self.Slot(start="2050-09-05", end="2050-09-06", event_type_id=10)
        result = await client.slots.get_available_slots(query)

        assert isinstance(result, str)
        assert "An unexpected error occurred" in result


# ---------------------------------------------------------------------------
# TestSlotsResource — reserve_slot
# ---------------------------------------------------------------------------

class TestSlotsResourceReserve:
    """Unit tests for SlotsResource.reserve_slot()."""

    from caldiy_client.caldiy.models.slots import SlotReserveInput, ReservedSlot

    @pytest.mark.asyncio
    async def test_returns_reserved_slot(self, client):
        """reserve_slot() returns a ReservedSlot instance."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )

        data = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-04T09:00:00Z",
        )
        result = await client.slots.reserve_slot(data)

        assert isinstance(result, self.ReservedSlot)
        assert result.eventTypeId == 1
        assert result.reservationUid == "e84be5a3-4696-49e3-acc7-b2f3999c3b94"
        assert result.slotDuration == 30

    @pytest.mark.asyncio
    async def test_uses_correct_url(self, client):
        """reserve_slot() sends POST to /slots/reservations."""
        client._http_handler.base_url = "https://cal.example.com/api/v2/"
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )

        data = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-04T09:00:00Z",
        )
        await client.slots.reserve_slot(data)

        called_url = client._http_handler.post.call_args.args[0]
        assert called_url == "https://cal.example.com/api/v2//slots/reservations"

    @pytest.mark.asyncio
    async def test_sends_payload_excluding_none(self, client):
        """reserve_slot() excludes None fields from payload."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )

        data = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-04T09:00:00Z",
        )
        await client.slots.reserve_slot(data)

        sent_payload = client._http_handler.post.call_args.kwargs["json"]
        assert "eventTypeId" in sent_payload
        assert "slotStart" in sent_payload
        assert "slotDuration" not in sent_payload
        assert "reservationDuration" not in sent_payload

    @pytest.mark.asyncio
    async def test_sends_all_fields_when_populated(self, client):
        """reserve_slot() includes optional fields when set."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )

        data = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-04T09:00:00Z",
            slotDuration=60,
            reservationDuration=15,
        )
        await client.slots.reserve_slot(data)

        sent_payload = client._http_handler.post.call_args.kwargs["json"]
        assert sent_payload["slotDuration"] == 60
        assert sent_payload["reservationDuration"] == 15

    @pytest.mark.asyncio
    async def test_sends_cal_api_version_header(self, client):
        """reserve_slot() sends the cal-api-version header."""
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )

        data = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-04T09:00:00Z",
        )
        await client.slots.reserve_slot(data)

        sent_headers = client._http_handler.post.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers
        assert sent_headers["cal-api-version"] == "2024-09-04"

    @pytest.mark.asyncio
    async def test_error_response_raises(self, client):
        """reserve_slot() raises SlotCouldNotBeReservedError on errors."""
        from caldiy_client.caldiy.core.exceptions import SlotCouldNotBeReservedError

        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_slots_error_response("Slot taken", 409))
        )

        data = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-04T09:00:00Z",
        )
        with pytest.raises(SlotCouldNotBeReservedError) as exc_info:
            await client.slots.reserve_slot(data)
        assert exc_info.value.error_status == 409
        assert "Slot taken" in str(exc_info.value)


# ---------------------------------------------------------------------------
# TestSlotsResource — get_reserved_slot
# ---------------------------------------------------------------------------

class TestSlotsResourceGetReserved:
    """Unit tests for SlotsResource.get_reserved_slot()."""

    from caldiy_client.caldiy.models.slots import ReservedSlot

    @pytest.mark.asyncio
    async def test_returns_reserved_slot(self, client):
        """get_reserved_slot() returns a ReservedSlot instance."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )

        result = await client.slots.get_reserved_slot(uid="e84be5a3-4696-49e3-acc7-b2f3999c3b94")

        assert isinstance(result, self.ReservedSlot)
        assert result.reservationUid == "e84be5a3-4696-49e3-acc7-b2f3999c3b94"
        assert result.eventTypeId == 1

    @pytest.mark.asyncio
    async def test_uses_correct_url(self, client):
        """get_reserved_slot() sends GET to /slots/reservations/{uid}."""
        client._http_handler.base_url = "https://cal.example.com/api/v2/"
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )

        await client.slots.get_reserved_slot(uid="my-uid")

        called_url = client._http_handler.get.call_args.args[0]
        assert called_url == "https://cal.example.com/api/v2//slots/reservations/my-uid"

    @pytest.mark.asyncio
    async def test_sends_cal_api_version_header(self, client):
        """get_reserved_slot() sends the cal-api-version header."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )

        await client.slots.get_reserved_slot(uid="uid")

        sent_headers = client._http_handler.get.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers

    @pytest.mark.asyncio
    async def test_error_response_raises(self, client):
        """get_reserved_slot() raises ReservedSlotNotFoundError on errors."""
        from caldiy_client.caldiy.core.exceptions import ReservedSlotNotFoundError

        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_slots_error_response("Not found", 404))
        )

        with pytest.raises(ReservedSlotNotFoundError) as exc_info:
            await client.slots.get_reserved_slot(uid="nonexistent")
        assert exc_info.value.error_status == 404
        assert exc_info.value.reservation_uid == "nonexistent"


# ---------------------------------------------------------------------------
# TestSlotsResource — update_reserved_slot
# ---------------------------------------------------------------------------

class TestSlotsResourceUpdateReserved:
    """Unit tests for SlotsResource.update_reserved_slot()."""

    from caldiy_client.caldiy.models.slots import SlotReserveInput, ReservedSlot

    @pytest.mark.asyncio
    async def test_returns_reserved_slot_same_date(self, client):
        """update_reserved_slot() deletes and recreates when slotStart is unchanged."""
        client._http_handler.get = AsyncMock(
            side_effect=[
                _async_json_resp(_make_reserved_slot_response()),
                _async_json_resp(_make_slots_error_response("Not found", 404)),
            ]
        )
        client._http_handler.delete = AsyncMock(
            return_value=_async_json_resp({"status": "success"})
        )
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )

        data = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-04T09:00:00Z",
            reservationDuration=20,
        )
        result = await client.slots.update_reserved_slot(
            uid="e84be5a3-4696-49e3-acc7-b2f3999c3b94",
            data=data,
        )

        assert isinstance(result, self.ReservedSlot)
        assert result.reservationUid == "e84be5a3-4696-49e3-acc7-b2f3999c3b94"

    @pytest.mark.asyncio
    async def test_returns_reserved_slot_different_date(self, client):
        """update_reserved_slot() sends PATCH when slotStart is different."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )
        client._http_handler.patch = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )

        data = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-05T10:00:00Z",
            reservationDuration=20,
        )
        result = await client.slots.update_reserved_slot(
            uid="e84be5a3-4696-49e3-acc7-b2f3999c3b94",
            data=data,
        )

        assert isinstance(result, self.ReservedSlot)
        assert result.reservationUid == "e84be5a3-4696-49e3-acc7-b2f3999c3b94"

    @pytest.mark.asyncio
    async def test_uses_correct_url_same_date(self, client):
        """update_reserved_slot() with same date sends DELETE and POST to correct URLs."""
        client._http_handler.base_url = "https://cal.example.com/api/v2/"
        client._http_handler.get = AsyncMock(
            side_effect=[
                _async_json_resp(_make_reserved_slot_response()),
                _async_json_resp(_make_slots_error_response("Not found", 404)),
            ]
        )
        client._http_handler.delete = AsyncMock(
            return_value=_async_json_resp({"status": "success"})
        )
        client._http_handler.post = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )

        data = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-04T09:00:00Z",
        )
        await client.slots.update_reserved_slot(uid="my-uid", data=data)

        assert client._http_handler.delete.call_args.args[0] == \
            "https://cal.example.com/api/v2//slots/reservations/my-uid"
        assert client._http_handler.post.call_args.args[0] == \
            "https://cal.example.com/api/v2//slots/reservations"

    @pytest.mark.asyncio
    async def test_uses_correct_url_different_date(self, client):
        """update_reserved_slot() sends PATCH to /slots/reservations/{uid} when date differs."""
        client._http_handler.base_url = "https://cal.example.com/api/v2/"
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )
        client._http_handler.patch = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )

        data = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-05T10:00:00Z",
        )
        await client.slots.update_reserved_slot(uid="my-uid", data=data)

        called_url = client._http_handler.patch.call_args.args[0]
        assert called_url == "https://cal.example.com/api/v2//slots/reservations/my-uid"

    @pytest.mark.asyncio
    async def test_sends_cal_api_version_header_different_date(self, client):
        """update_reserved_slot() sends the cal-api-version header on PATCH when date differs."""
        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )
        client._http_handler.patch = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )

        data = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-05T10:00:00Z",
        )
        await client.slots.update_reserved_slot(uid="uid", data=data)

        sent_headers = client._http_handler.patch.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers

    @pytest.mark.asyncio
    async def test_error_response_raises(self, client):
        """update_reserved_slot() raises ReservedSlotCouldNotBeUpdatedError on PATCH error."""
        from caldiy_client.caldiy.core.exceptions import ReservedSlotCouldNotBeUpdatedError

        client._http_handler.get = AsyncMock(
            return_value=_async_json_resp(_make_reserved_slot_response())
        )
        client._http_handler.patch = AsyncMock(
            return_value=_async_json_resp(_make_slots_error_response("Not found", 404))
        )

        data = self.SlotReserveInput(
            eventTypeId=1,
            slotStart="2024-09-05T10:00:00Z",
        )
        with pytest.raises(ReservedSlotCouldNotBeUpdatedError) as exc_info:
            await client.slots.update_reserved_slot(uid="nonexistent", data=data)
        assert exc_info.value.error_status == 404
        assert exc_info.value.reservation_uid == "nonexistent"


# ---------------------------------------------------------------------------
# TestSlotsResource — delete_reserved_slot
# ---------------------------------------------------------------------------

class TestSlotsResourceDeleteReserved:
    """Unit tests for SlotsResource.delete_reserved_slot()."""

    @pytest.mark.asyncio
    async def test_returns_success_message(self, client):
        """delete_reserved_slot() returns success message when slot is deleted."""
        from caldiy_client.caldiy.core.exceptions import ReservedSlotNotFoundError

        client._http_handler.delete = AsyncMock(
            return_value=_async_json_resp({"status": "success"})
        )
        client.slots.get_reserved_slot = AsyncMock(
            side_effect=ReservedSlotNotFoundError("Not Found", "uid-to-delete")
        )

        result = await client.slots.delete_reserved_slot(uid="uid-to-delete")

        assert result == "Reserved slot successfully deleted"

    @pytest.mark.asyncio
    async def test_uses_correct_url(self, client):
        """delete_reserved_slot() sends DELETE to /slots/reservations/{uid}."""
        from caldiy_client.caldiy.core.exceptions import ReservedSlotNotFoundError

        client._http_handler.base_url = "https://cal.example.com/api/v2/"
        client._http_handler.delete = AsyncMock(
            return_value=_async_json_resp({"status": "success"})
        )
        client.slots.get_reserved_slot = AsyncMock(
            side_effect=ReservedSlotNotFoundError("Not Found", "my-uid")
        )

        await client.slots.delete_reserved_slot(uid="my-uid")

        called_url = client._http_handler.delete.call_args.args[0]
        assert called_url == "https://cal.example.com/api/v2//slots/reservations/my-uid"

    @pytest.mark.asyncio
    async def test_sends_cal_api_version_header(self, client):
        """delete_reserved_slot() sends the cal-api-version header."""
        from caldiy_client.caldiy.core.exceptions import ReservedSlotNotFoundError

        client._http_handler.delete = AsyncMock(
            return_value=_async_json_resp({"status": "success"})
        )
        client.slots.get_reserved_slot = AsyncMock(
            side_effect=ReservedSlotNotFoundError("Not Found", "uid")
        )

        await client.slots.delete_reserved_slot(uid="uid")

        sent_headers = client._http_handler.delete.call_args.kwargs["headers"]
        assert "cal-api-version" in sent_headers

    @pytest.mark.asyncio
    async def test_error_response_raises(self, client):
        """delete_reserved_slot() raises ReservedSlotCouldNotBeDeletedError on errors."""
        from caldiy_client.caldiy.core.exceptions import ReservedSlotCouldNotBeDeletedError

        client._http_handler.delete = AsyncMock(
            return_value=_async_json_resp(
                _make_slots_error_response("Reservation expired", 404)
            )
        )

        with pytest.raises(ReservedSlotCouldNotBeDeletedError) as exc_info:
            await client.slots.delete_reserved_slot(uid="nonexistent")
        assert exc_info.value.error_status == 404
        assert exc_info.value.reservation_uid == "nonexistent"

    @pytest.mark.asyncio
    async def test_slot_still_exists_after_delete_raises(self, client):
        """delete_reserved_slot() raises ReservedSlotNotFoundError when slot persists after deletion."""
        from caldiy_client.caldiy.core.exceptions import ReservedSlotNotFoundError

        client._http_handler.delete = AsyncMock(
            return_value=_async_json_resp({"status": "success"})
        )
        client.slots.get_reserved_slot = AsyncMock(
            return_value=MagicMock()
        )

        with pytest.raises(ReservedSlotNotFoundError) as exc_info:
            await client.slots.delete_reserved_slot(uid="uid")
        assert exc_info.value.reservation_uid == "uid"
        assert exc_info.value.message == "Reserved slot was not deleted"


# ---------------------------------------------------------------------------
# TestSlotsExceptionHandling — custom error classes + ExceptionHandler
# ---------------------------------------------------------------------------

class TestSlotsExceptionHandling:
    """Tests for slot error classes and ExceptionHandler integration."""

    from caldiy_client.caldiy.core.exceptions import (
        SlotCouldNotBeReservedError,
        ReservedSlotNotFoundError,
        ReservedSlotCouldNotBeUpdatedError,
        ReservedSlotCouldNotBeDeletedError,
        ExceptionHandler,
    )

    # -- SlotCouldNotBeReservedError ----------------------------------------

    def test_slot_could_not_be_reserved_default_message(self):
        err = self.SlotCouldNotBeReservedError(error_status="400")
        assert err.error_status == "400"
        assert err.message == "Slot could not be reserved"
        assert str(err) == "Slot could not be reserved"

    def test_slot_could_not_be_reserved_custom_message(self):
        err = self.SlotCouldNotBeReservedError(
            error_status="409",
            message="Slot already taken",
        )
        assert err.error_status == "409"
        assert err.message == "Slot already taken"
        assert str(err) == "Slot already taken"

    # -- ReservedSlotNotFoundError ------------------------------------------

    def test_reserved_slot_not_found_default_message(self):
        err = self.ReservedSlotNotFoundError(
            error_status="404",
            reservation_uid="missing-uid",
        )
        assert err.error_status == "404"
        assert err.reservation_uid == "missing-uid"
        assert err.message == "Reserved slot not found"
        assert str(err) == "Reserved slot not found"

    def test_reserved_slot_not_found_custom_message(self):
        err = self.ReservedSlotNotFoundError(
            error_status="404",
            reservation_uid="gone",
            message="Reservation expired",
        )
        assert err.error_status == "404"
        assert err.reservation_uid == "gone"
        assert err.message == "Reservation expired"

    # -- ReservedSlotCouldNotBeUpdatedError ---------------------------------

    def test_reserved_slot_could_not_be_updated_default_message(self):
        err = self.ReservedSlotCouldNotBeUpdatedError(
            error_status="400",
            reservation_uid="uid-1",
        )
        assert err.error_status == "400"
        assert err.reservation_uid == "uid-1"
        assert err.message == "Reserved slot could not be updated"

    def test_reserved_slot_could_not_be_updated_custom_message(self):
        err = self.ReservedSlotCouldNotBeUpdatedError(
            error_status="403",
            reservation_uid="locked",
            message="Forbidden",
        )
        assert err.error_status == "403"
        assert err.reservation_uid == "locked"
        assert err.message == "Forbidden"

    # -- ReservedSlotCouldNotBeDeletedError ---------------------------------

    def test_reserved_slot_could_not_be_deleted_default_message(self):
        err = self.ReservedSlotCouldNotBeDeletedError(
            error_status="404",
            reservation_uid="uid-1",
        )
        assert err.error_status == "404"
        assert err.reservation_uid == "uid-1"
        assert err.message == "Reserved slot could not be deleted"

    def test_reserved_slot_could_not_be_deleted_custom_message(self):
        err = self.ReservedSlotCouldNotBeDeletedError(
            error_status="409",
            reservation_uid="in-use",
            message="Reservation still active",
        )
        assert err.error_status == "409"
        assert err.reservation_uid == "in-use"
        assert err.message == "Reservation still active"

    # -- ExceptionHandler: re-raise tests -----------------------------------

    @pytest.mark.asyncio
    async def test_exception_handler_re_raises_slot_reserve_error(self):
        @self.ExceptionHandler.handle_exception(fallback_value="should not appear")
        async def _raise():
            raise self.SlotCouldNotBeReservedError(
                error_status="400",
                message="Invalid payload",
            )

        with pytest.raises(self.SlotCouldNotBeReservedError) as exc_info:
            await _raise()
        assert exc_info.value.error_status == "400"
        assert exc_info.value.message == "Invalid payload"

    @pytest.mark.asyncio
    async def test_exception_handler_re_raises_reserved_slot_not_found(self):
        @self.ExceptionHandler.handle_exception(fallback_value="should not appear")
        async def _raise():
            raise self.ReservedSlotNotFoundError(
                error_status="404",
                reservation_uid="gone",
            )

        with pytest.raises(self.ReservedSlotNotFoundError) as exc_info:
            await _raise()
        assert exc_info.value.error_status == "404"
        assert exc_info.value.reservation_uid == "gone"

    @pytest.mark.asyncio
    async def test_exception_handler_re_raises_update_error(self):
        @self.ExceptionHandler.handle_exception(fallback_value="should not appear")
        async def _raise():
            raise self.ReservedSlotCouldNotBeUpdatedError(
                error_status="500",
                reservation_uid="broken",
            )

        with pytest.raises(self.ReservedSlotCouldNotBeUpdatedError) as exc_info:
            await _raise()
        assert exc_info.value.error_status == "500"
        assert exc_info.value.reservation_uid == "broken"

    @pytest.mark.asyncio
    async def test_exception_handler_re_raises_delete_error(self):
        @self.ExceptionHandler.handle_exception(fallback_value="should not appear")
        async def _raise():
            raise self.ReservedSlotCouldNotBeDeletedError(
                error_status="403",
                reservation_uid="locked",
            )

        with pytest.raises(self.ReservedSlotCouldNotBeDeletedError) as exc_info:
            await _raise()
        assert exc_info.value.error_status == "403"
        assert exc_info.value.reservation_uid == "locked"

    # -- ExceptionHandler: fallback for generic Exception -------------------

    @pytest.mark.asyncio
    async def test_exception_handler_returns_fallback_for_generic_exception(self):
        @self.ExceptionHandler.handle_exception(fallback_value="will not be used")
        async def _raise():
            raise ValueError("something broke")

        result = await _raise()
        assert isinstance(result, str)
        assert "An unexpected error occurred" in result
        assert "something broke" in result
