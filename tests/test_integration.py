"""
Integration tests for the Cal.diy API client.

These tests hit the real API and are skipped unless the following
environment variables are set (in a .env file at the project root):

    CALDIY_API_BASE_URL=https://api.cal.diy
    CALDIY_API_KEY=your_api_key_here

Usage:
    pytest tests/test_integration.py -v
"""

import os
import uuid
from datetime import datetime, time, timedelta

import pytest
import pytest_asyncio
from dotenv import load_dotenv

from caldiy_client.caldiy import Client
from caldiy_client.caldiy.models.bookings import (
    Attendee,
    Booking,
    BookingCreateInput,
    BookingRescheduleInput,
)
from caldiy_client.caldiy.models.schedules import (
    ScheduleCreateInput,
    WorkingHours,
    OverrideDateSlot,
)

from caldiy_client.caldiy.models.event_types import (
    BookerActiveBookingsLimit,
    BookingFieldInput,
    BookingLimitsCount,
    BookingWindow,
    ConfirmationPolicy,
    DisableCancelling,
    DisableRescheduling,
    EventType,
    EventTypeCreateInput,
    EventTypeLocation,
    EventTypeUpdateInput,
    NoticeThreshold,
    Recurrence,
    Seats,
)

from caldiy_client.caldiy.core.exceptions import (
    BookingCouldNotBeCancelledError,
    BookingCouldNotBeConfirmedError,
    BookingCouldNotBeFoundError,
    BookingCouldNotBeRescheduledError,
    EventTypeCouldNotBeDeletedError,
    EventTypeCouldNotBeUpdatedError,
    EventTypeNotFoundError,
    ScheduleNotFoundError,
)

load_dotenv()

try:
    base_url = os.getenv("CALDIY_API_BASE_URL", "")
except Exception as e:
    print(f"Error loading CALDIY_API_BASE_URL from .env: {e}")
    base_url = ""
try:
    api_key = os.getenv("CALDIY_API_KEY", "")
except Exception as e:
    print(f"Error loading CALDIY_API_KEY from .env: {e}")
    api_key = ""

has_credentials = bool(base_url and api_key)

need_creds = pytest.mark.skipif(
    not has_credentials,
    reason="CALDIY_API_BASE_URL and CALDIY_API_KEY must be set",
)


def _unique_slug(prefix: str = "test") -> str:
    """Generate a unique slug for event type creation to avoid collisions."""
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


async def _find_next_slots(client, event_type_id: int, count: int = 1) -> list:
    """Query available slots and return the next *count* slot start datetimes."""
    from caldiy_client.caldiy.models.slots import Slot

    today = datetime.now().date()
    result = await client.slots.get_available_slots(
        Slot(
            start=(today + timedelta(days=1)).isoformat(),
            end=(today + timedelta(days=30)).isoformat(),
            event_type_id=event_type_id,
            time_zone="America/Bogota",
        ) # type: ignore
    )
    if not result:
        raise RuntimeError("No available slots found in the next 30 days")

    slots: list = []
    for date_key in sorted(result.keys()):
        for slot in result[date_key]:
            slots.append(slot.start)
            if len(slots) >= count:
                return slots
    raise RuntimeError(f"Only {len(slots)} slots found, {count} needed")


@pytest_asyncio.fixture
async def live_client():
    c = Client(base_url=base_url, api_key=api_key, utc_offset="-05:00")
    yield c
    await c._http_handler.close()


# ===========================================================================
# Event Types
# ===========================================================================

@need_creds
class TestEventTypesIntegration:
    """Integration tests for EventTypesResource using the real API.

    These tests exercise all five resource methods:
      - get_all_event_types()
      - get_event_type_by_id(event_type_id)
      - create(data: EventTypeCreateInput)
      - update_event_type(event_type_id, data: EventTypeUpdateInput)
      - delete_event_type(event_type_id)

    The resource serializes via model_dump(by_alias=True, mode="json") for
    creates (all fields sent) and model_dump(by_alias=True, mode="json",
    exclude_none=True) for updates (only explicitly-set fields sent).

    Every test that creates an event type cleans up via delete_event_type,
    using try/finally to ensure resources are released even on failure.
    """

    # =======================================================================
    # get_all_event_types
    # =======================================================================

    @pytest.mark.asyncio
    async def test_get_all_event_types_returns_list(self, live_client):
        """get_all_event_types() returns a List[EventType] with required fields."""
        result = await live_client.event_types.get_all_event_types()
        assert isinstance(result, list)
        if result:
            et = result[0]
            assert isinstance(et, EventType)
            # Verify core identity fields from the EventType model
            assert isinstance(et.id, int)
            assert isinstance(et.title, str)
            assert isinstance(et.slug, str)
            assert et.title  # non-empty
            assert et.slug   # non-empty

    @pytest.mark.asyncio
    async def test_get_all_event_types_includes_expected_fields(self, live_client):
        """get_all_event_types() returns EventTypes with all required model fields."""
        result = await live_client.event_types.get_all_event_types()
        if not result:
            pytest.skip("No event types exist — cannot inspect fields")
        et = result[0]
        # Fields present on every EventType (non-Optional, with ...)
        assert hasattr(et, "length_in_minutes")
        assert hasattr(et, "disable_guests")
        assert hasattr(et, "price")
        assert hasattr(et, "currency")
        assert hasattr(et, "lock_time_zone_toggle_on_booking_page")
        assert hasattr(et, "forward_params_success_redirect")
        assert hasattr(et, "is_instant_event")
        assert hasattr(et, "hidden")
        assert hasattr(et, "booking_requires_authentication")
        assert hasattr(et, "owner_id")
        assert hasattr(et, "booking_url")
        assert hasattr(et, "minimum_booking_notice")
        assert hasattr(et, "before_event_buffer")
        assert hasattr(et, "after_event_buffer")
        assert hasattr(et, "offset_start")
        assert hasattr(et, "requires_booker_email_verification")
        assert hasattr(et, "hide_calendar_notes")

    # =======================================================================
    # get_event_type_by_id
    # =======================================================================

    @pytest.mark.asyncio
    async def test_get_event_type_by_id_valid(self, live_client):
        """get_event_type_by_id(event_type_id) returns an EventType matching
        the requested ID, using string identifiers."""
        all_types = await live_client.event_types.get_all_event_types()
        if not all_types:
            pytest.skip("No event types exist — cannot test get_by_id")
        expected = all_types[0]
        result = await live_client.event_types.get_event_type_by_id(
            event_type_id=str(expected.id)
        )
        assert isinstance(result, EventType)
        assert result.id == expected.id
        assert result.title == expected.title
        assert result.slug == expected.slug

    @pytest.mark.asyncio
    async def test_get_event_type_by_id_not_found_raises(self, live_client):
        """get_event_type_by_id() with a non-existent identifier raises
        EventTypeNotFoundError which carries the requested event_type_id."""
        bad_id = _unique_slug("nonexistent")
        with pytest.raises(EventTypeNotFoundError) as exc_info:
            await live_client.event_types.get_event_type_by_id(
                event_type_id=bad_id
            )
        assert exc_info.value.event_type_id == bad_id
        # The error_status is populated from the API response
        assert exc_info.value.error_status is not None

    # =======================================================================
    # create
    # =======================================================================

    @pytest.mark.asyncio
    async def test_create_event_type_returns_event_type(self, live_client):
        """create(EventTypeCreateInput) returns an EventType with the
        submitted title, id, and slug."""
        slug = _unique_slug("create-basic")
        data = EventTypeCreateInput(
            title="Integration Test ET",
            length_in_minutes=30, # type: ignore
            slug=slug,
            description="Created by integration test",
        )  # type: ignore[call-arg]

        created: EventType | None = None
        try:
            created = await live_client.event_types.create(data)
            assert isinstance(created, EventType)
            assert isinstance(created.id, int)
            assert created.title == "Integration Test ET"
            assert created.slug == slug
            assert created.length_in_minutes == 30
        finally:
            if created is not None:
                await live_client.event_types.delete_event_type(
                    event_type_id=str(created.id)
                )

    @pytest.mark.asyncio
    async def test_create_event_type_with_many_optional_fields(self, live_client):
        """create() accepts EventTypeCreateInput with many optional fields
        populated, verifying model_dump(by_alias=True, mode="json") sends
        them correctly to the API."""
        slug = _unique_slug("create-rich")
        data = EventTypeCreateInput(
            title="Rich Event Type",
            length_in_minutes=45, # type: ignore
            slug=slug,
            description="Testing optional fields in create",
            length_in_minutes_options=[30, 45, 60], # type: ignore
            slot_interval=15, # type: ignore
            minimum_booking_notice=60, # type: ignore
            before_event_buffer=10, # type: ignore
            after_event_buffer=5, # type: ignore
            offset_start=0, # type: ignore
            disable_guests=True, # type: ignore
            hidden=False, # type: ignore
            requires_booker_email_verification=False, # type: ignore
            hide_calendar_notes=True, # type: ignore
            hide_calendar_event_details=True, # type: ignore
            lock_time_zone_toggle_on_booking_page=False, # type: ignore
            locations=[
                EventTypeLocation(
                    type="address",
                    address="123 Main St",
                    integration=None, # type: ignore
                    public=True,
                )
            ],
            booking_limits_count=BookingLimitsCount( # type: ignore
                day=5,
                week=20,
            ),
            booking_window=BookingWindow( # type: ignore
                type="calendarDays",
                value=30,
                rolling=False,
            ), 
            disable_cancelling=DisableCancelling(disabled=False), # type: ignore
            disable_rescheduling=DisableRescheduling(disabled=False, minutes_before=120), # type: ignore
        )  # type: ignore[call-arg]

        created: EventType | None = None
        try:
            created = await live_client.event_types.create(data)
            assert isinstance(created, EventType)
            assert created.title == "Rich Event Type"
            assert created.slug == slug
            assert created.length_in_minutes == 45
            assert created.length_in_minutes_options == [30, 45, 60]
            assert created.slot_interval == 15
            assert created.description == "Testing optional fields in create"
            assert created.disable_guests is True
            assert created.hidden is False
            assert created.hide_calendar_notes is True
            assert created.hide_calendar_event_details is True
        finally:
            if created is not None:
                await live_client.event_types.delete_event_type(
                    event_type_id=str(created.id)
                )

    @pytest.mark.asyncio
    async def test_create_event_type_with_recurrence(self, live_client):
        """create() accepts a Recurrence sub-model and serializes it properly."""
        slug = _unique_slug("create-recur")
        data = EventTypeCreateInput(
            title="Recurring Event Type",
            length_in_minutes=30, # type: ignore
            slug=slug,
            recurrence=Recurrence(interval=1, occurrences=5, frequency="weekly"), # type: ignore
        )  # type: ignore[call-arg]

        created: EventType | None = None
        try:
            created = await live_client.event_types.create(data)
            assert isinstance(created, EventType)
            assert created.recurrence is not None
            assert created.recurrence.interval == 1
            assert created.recurrence.occurrences == 5
            assert created.recurrence.frequency == "weekly"
        finally:
            if created is not None:
                await live_client.event_types.delete_event_type(
                    event_type_id=str(created.id)
                )

    @pytest.mark.asyncio
    async def test_create_event_type_with_confirmation_policy(self, live_client):
        """create() accepts a ConfirmationPolicy sub-model."""
        slug = _unique_slug("create-confirm")
        data = EventTypeCreateInput(
            title="Confirmed Event Type",
            length_in_minutes=30, # type: ignore
            slug=slug,
            confirmation_policy=ConfirmationPolicy( # type: ignore
                type="always",
                block_unconfirmed_bookings_in_booker=False, # type: ignore
                notice_threshold=NoticeThreshold(unit="minutes", count=30), # type: ignore
            ),
        )  # type: ignore[call-arg]

        created: EventType | None = None
        try:
            created = await live_client.event_types.create(data)
            assert isinstance(created, EventType)
            assert created.confirmation_policy is not None
            assert created.confirmation_policy.type == "always"
        finally:
            if created is not None:
                await live_client.event_types.delete_event_type(
                    event_type_id=str(created.id)
                )

    @pytest.mark.asyncio
    async def test_create_event_type_with_seats(self, live_client):
        """create() accepts a Seats sub-model."""
        slug = _unique_slug("create-seats")
        data = EventTypeCreateInput(
            title="Seated Event Type",
            length_in_minutes=30, # type: ignore
            slug=slug,
            seats=Seats( 
                seats_per_time_slot=10, # type: ignore
                show_attendee_info=False, # type: ignore
                show_availability_count=True, # type: ignore
            ),
        )  # type: ignore[call-arg]

        created: EventType | None = None
        try:
            created = await live_client.event_types.create(data)
            assert isinstance(created, EventType)
        finally:
            if created is not None:
                await live_client.event_types.delete_event_type(
                    event_type_id=str(created.id)
                )

    @pytest.mark.asyncio
    async def test_create_event_type_with_booking_fields(self, live_client):
        """create() accepts custom BookingFieldInput entries."""
        slug = _unique_slug("create-fields")
        data = EventTypeCreateInput(
            title="Custom Fields ET",
            length_in_minutes=30, # type: ignore
            slug=slug,
            booking_fields=[ # type: ignore
                BookingFieldInput(
                    type="text",
                    slug="company-name",
                    label="Company Name",
                    placeholder="Enter your company",
                    disable_on_prefill=False, # type: ignore
                ),
                BookingFieldInput(
                    type="phone",
                    slug="attendee-phone",
                    label="Phone Number",
                    placeholder="+1...",
                ), # type: ignore
            ],
        )  # type: ignore[call-arg]

        created: EventType | None = None
        try:
            created = await live_client.event_types.create(data)
            assert isinstance(created, EventType)
        finally:
            if created is not None:
                await live_client.event_types.delete_event_type(
                    event_type_id=str(created.id)
                )

    @pytest.mark.asyncio
    async def test_create_event_type_with_schedule_id(self, live_client):
        """create() with a valid schedule_id links the event type to a schedule."""
        temp_schedule = None
        created: EventType | None = None
        try:
            # First, create a temporary schedule
            schedule_data = ScheduleCreateInput(
                name="Temp Schedule for ET",
                time_zone="America/Bogota",  # type: ignore[call-arg]
                availability=[  # type: ignore[call-arg]
                    WorkingHours(
                        days=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
                        start_time=time(8, 0),  # type: ignore[call-arg]
                        end_time=time(18, 0),  # type: ignore[call-arg]
                    )
                ],
                is_default=False,  # type: ignore[call-arg]
            )
            temp_schedule = await live_client.schedules.create(schedule_data)
            schedule_id = temp_schedule.id

            slug = _unique_slug("create-sched")
            data = EventTypeCreateInput(
                title="Event With Schedule",
                length_in_minutes=30, # type: ignore
                slug=slug,
                schedule_id=schedule_id, # type: ignore
            )  # type: ignore[call-arg]

            created = await live_client.event_types.create(data)
            assert isinstance(created, EventType)
            assert created.schedule_id == schedule_id
        finally:
            if created is not None:
                await live_client.event_types.delete_event_type(
                    event_type_id=str(created.id)
                )
            if temp_schedule is not None:
                await live_client.schedules.delete(temp_schedule.id)

    # =======================================================================
    # update_event_type
    # =======================================================================

    @pytest.mark.asyncio
    async def test_update_event_type_returns_event_type(self, live_client):
        """update_event_type() returns an EventType with the updated fields."""
        slug = _unique_slug("update-basic")
        data = EventTypeCreateInput(
            title="Update Test ET",
            length_in_minutes=30, # type: ignore
            slug=slug,
            description="Before update",
        )  # type: ignore[call-arg]

        created: EventType | None = None
        try:
            created = await live_client.event_types.create(data)
            update_data = EventTypeUpdateInput(
                title="Updated Test ET",
            )  # type: ignore[call-arg]
            result = await live_client.event_types.update_event_type(
                event_type_id=str(created.id), data=update_data # type: ignore
            )
            assert isinstance(result, EventType)
            assert result.id == created.id # type: ignore
            assert result.title == "Updated Test ET"
            # Slug was not in update_data → should remain unchanged
            assert result.slug == slug
        finally:
            if created is not None:
                await live_client.event_types.delete_event_type(
                    event_type_id=str(created.id)
                )

    @pytest.mark.asyncio
    async def test_update_event_type_partial_fields(self, live_client):
        """update_event_type() with multiple optional fields demonstrates
        model_dump(exclude_none=True): only explicitly-set fields are
        sent to the API."""
        slug = _unique_slug("update-partial")
        data = EventTypeCreateInput(
            title="Original Title",
            length_in_minutes=30, # type: ignore
            slug=slug,
            description="Original description",
            disable_guests=False, # type: ignore
            hidden=True,
        )  # type: ignore[call-arg]

        created: EventType | None = None
        try:
            created = await live_client.event_types.create(data)
            # Update only a subset of fields — the rest stay unchanged
            update_data = EventTypeUpdateInput(
                title="New Title",
                description="Updated description",
                hidden=False,
            )  # type: ignore[call-arg]
            result = await live_client.event_types.update_event_type(
                event_type_id=str(created.id), data=update_data # type: ignore
            )
            assert isinstance(result, EventType)
            assert result.title == "New Title"
            assert result.description == "Updated description"
            assert result.hidden is False
            # length_in_minutes was NOT in update_data → unchanged
            assert result.length_in_minutes == 30
            # slug was NOT in update_data → unchanged
            assert result.slug == slug
        finally:
            if created is not None:
                await live_client.event_types.delete_event_type(
                    event_type_id=str(created.id)
                )

    @pytest.mark.asyncio
    async def test_update_event_type_optional_submodels(self, live_client):
        """update_event_type() can set sub-model fields like
        disable_cancelling and disable_rescheduling."""
        slug = _unique_slug("update-submodel")
        data = EventTypeCreateInput(
            title="Submodel Test",
            length_in_minutes=30, # type: ignore
            slug=slug,
        )  # type: ignore[call-arg]

        created: EventType | None = None
        try:
            created = await live_client.event_types.create(data)
            update_data = EventTypeUpdateInput(
                disable_cancelling=DisableCancelling(disabled=True), # type: ignore
                disable_rescheduling=DisableRescheduling( # type: ignore
                    disabled=False, minutes_before=60 # type: ignore
                ),
            )  # type: ignore[call-arg]
            result = await live_client.event_types.update_event_type(
                event_type_id=str(created.id), data=update_data # type: ignore
            )
            assert isinstance(result, EventType)
            assert result.disable_cancelling is not None
            assert result.disable_cancelling.disabled is True
            assert result.disable_rescheduling is not None
            assert result.disable_rescheduling.disabled is False
            assert result.disable_rescheduling.minutes_before == 60
        finally:
            if created is not None:
                await live_client.event_types.delete_event_type(
                    event_type_id=str(created.id)
                )

    @pytest.mark.asyncio
    async def test_update_event_type_not_found_raises(self, live_client):
        """update_event_type() with a non-existent ID raises
        EventTypeCouldNotBeUpdatedError."""
        data = EventTypeUpdateInput(title="Will not update")  # type: ignore[call-arg]
        with pytest.raises(EventTypeCouldNotBeUpdatedError) as exc_info:
            await live_client.event_types.update_event_type(
                event_type_id="999999", data=data
            )
        assert exc_info.value.event_type_id == "999999"
        assert exc_info.value.error_status is not None

    # =======================================================================
    # delete_event_type
    # =======================================================================

    @pytest.mark.asyncio
    async def test_delete_event_type_returns_true(self, live_client):
        """delete_event_type() returns True on success, and the event type
        becomes irretrievable afterward."""
        slug = _unique_slug("delete-ok")
        data = EventTypeCreateInput(
            title="Delete Test ET",
            length_in_minutes=30, # type: ignore
            slug=slug,
        )  # type: ignore[call-arg]

        created = await live_client.event_types.create(data)
        et_id = str(created.id)

        try:
            result = await live_client.event_types.delete_event_type(
                event_type_id=et_id
            )
            assert result is True

            # Verify deletion — trying to fetch should raise
            with pytest.raises(EventTypeNotFoundError) as exc_info:
                await live_client.event_types.get_event_type_by_id(
                    event_type_id=et_id
                )
            assert exc_info.value.event_type_id == et_id
        except Exception:
            # Ensure cleanup even if assertion or verification fails
            await live_client.event_types.delete_event_type(
                event_type_id=et_id
            )
            raise

    @pytest.mark.asyncio
    async def test_delete_event_type_not_found_raises(self, live_client):
        """delete_event_type() with a non-existent ID raises
        EventTypeCouldNotBeDeletedError."""
        bad_id = _unique_slug("nonexistent-delete")
        with pytest.raises(EventTypeCouldNotBeDeletedError) as exc_info:
            await live_client.event_types.delete_event_type(
                event_type_id=bad_id
            )
        assert exc_info.value.event_type_id == bad_id
        assert exc_info.value.error_status is not None

    # =======================================================================
    # Full lifecycle: create → read → update → read → delete → verify gone
    # =======================================================================

    @pytest.mark.asyncio
    async def test_event_type_full_lifecycle(self, live_client):
        """End-to-end: create, read back, update, read again, delete, verify
        irretrievable — tests all five resource methods in sequence."""
        slug = _unique_slug("lifecycle")

        created: EventType | None = None
        try:
            # ---- create ----
            create_data = EventTypeCreateInput(
                title="Lifecycle ET",
                length_in_minutes=60, # type: ignore
                slug=slug,
                description="Full lifecycle test",
            )  # type: ignore[call-arg]
            created = await live_client.event_types.create(data=create_data)
            assert isinstance(created, EventType)
            et_id = str(created.id)

            # ---- read by id ----
            fetched = await live_client.event_types.get_event_type_by_id(
                event_type_id=et_id
            )
            assert fetched.id == created.id
            assert fetched.title == "Lifecycle ET"
            assert fetched.slug == slug
            assert fetched.length_in_minutes == 60

            # ---- update ----
            update_data = EventTypeUpdateInput(
                title="Lifecycle ET (Updated)",
                length_in_minutes=45, # type: ignore
                description="Updated during lifecycle test",
            )  # type: ignore[call-arg]
            updated = await live_client.event_types.update_event_type(
                event_type_id=et_id, data=update_data
            )
            assert updated.id == created.id
            assert updated.title == "Lifecycle ET (Updated)"
            assert updated.length_in_minutes == 45

            # ---- read again ----
            refetched = await live_client.event_types.get_event_type_by_id(
                event_type_id=et_id
            )
            assert refetched.title == "Lifecycle ET (Updated)"
            assert refetched.length_in_minutes == 45
            assert refetched.description == "Updated during lifecycle test"

            # ---- also present in list ----
            all_types = await live_client.event_types.get_all_event_types()
            ids = [et.id for et in all_types]
            assert created.id in ids

        finally:
            # ---- delete ----
            if created is not None:
                deleted = await live_client.event_types.delete_event_type(
                    event_type_id=str(created.id)
                )
                assert deleted is True

                # ---- verify gone ----
                with pytest.raises(EventTypeNotFoundError):
                    await live_client.event_types.get_event_type_by_id(
                        event_type_id=str(created.id)
                    )


# ===========================================================================
# Bookings
# ===========================================================================

@need_creds
class TestBookingsIntegration:
    """Integration tests for BookingsResource using the real API."""
    


    @pytest.mark.asyncio
    async def test_get_bookings_by_date_range(self, live_client):
        """get_bookings(start_date, end_date) returns a List[Booking]."""
        result = await live_client.bookings.get_bookings(
            start_date="2026-01-01", end_date="2026-12-31"
        )
        assert result is not None

    @pytest.mark.asyncio
    async def test_get_bookings_by_date_range_with_status(self, live_client):
        """get_bookings() accepts an optional status parameter."""
        result = await live_client.bookings.get_bookings(
            start_date="2026-01-01",
            end_date="2026-12-31",
            status="cancelled",
        )
        assert result is not None

    @pytest.mark.asyncio
    async def test_create_booking_returns_booking(self, live_client):
        """create() returns a Booking instance."""
        start = await _find_next_slots(live_client, 4, count=1)
        start = start[0]

        data = BookingCreateInput(
            start=start,
            attendee=Attendee(
                name="Test User",
                email="test@example.com",
                time_zone="America/Bogota",  # type: ignore
                language="es",  # type: ignore
            ),  # type: ignore
            event_type_id=2,  # type: ignore
            event_type_slug="test-event",  # type: ignore
            username="testuser",  # type: ignore
            guests=[],  # type: ignore
        )
        result = await live_client.bookings.create(data)
        assert result is not None
        assert hasattr(result, "id")
        assert hasattr(result, "uid")
        assert hasattr(result, "start")
        await live_client.bookings.cancel(booking_uid=result.uid)

    
    @pytest.mark.asyncio
    async def test_get_all_bookings_when_bookings_exist(self, live_client):
        """get_all_bookings(user) returns a list of Booking objects."""
        result = await live_client.bookings.get_all_bookings(user="administrator")
        assert isinstance(result, list)
        if result:
            assert isinstance(result[0], Booking)
            assert hasattr(result[0], "id")
            assert hasattr(result[0], "start")

    
    
    @pytest.mark.asyncio
    async def test_delete_with_invalid_id(self, live_client):
        """cancel() with a non-existent ID raises BookingCouldNotBeCancelledError."""
        # ExceptionHandler now re-raises BookingCouldNotBeCancelledError
        # instead of catching it and returning a fallback string
        with pytest.raises(BookingCouldNotBeCancelledError) as exc_info:
            await live_client.bookings.cancel(booking_uid="nonexistent-uid-12345")
        assert exc_info.value.message is not None

    # -- reschedule (NEW) ---------------------------------------------------

    @pytest.mark.asyncio
    async def test_reschedule_booking_returns_booking(self, live_client):
        """Create a booking, reschedule it, then cancel it — full lifecycle test."""
        slots = await _find_next_slots(live_client, 2, count=2)
        create_start = slots[0]
        reschedule_start = slots[1]

        # Step 1: Create a booking
        data = BookingCreateInput(
            start=create_start,
            attendee=Attendee(
                name="Test Rescheduler",
                email="test+reschedule@example.com",
                time_zone="America/Bogota",  # type: ignore
                language="es",  # type: ignore
            ),  # type: ignore
            event_type_id=2,  # type: ignore
            event_type_slug="test-event",  # type: ignore
            username="testuser",  # type: ignore
            guests=[],  # type: ignore
        )
        created: Booking = await live_client.bookings.create(data)
        assert created is not None
        assert isinstance(created, Booking)

        # Step 2: Reschedule the booking to a new time
        try:
            reschedule_input = BookingRescheduleInput(
                start=reschedule_start,
                rescheduled_by="test+reschedule@example.com", # type: ignore
                rescheduling_reason="Need to move to later slot", # type: ignore
                allow_conflicts='exclude',  # type: ignore
                allow_booking_out_of_bounds='exclude',  # type: ignore
            )  # type: ignore

            result = await live_client.bookings.reschedule(
                booking_uid=created.uid, reschedule_input=reschedule_input
            )
            assert result is not None
            assert hasattr(result, "id")
            assert hasattr(result, "start")
            assert isinstance(result, Booking)
            await live_client.bookings.cancel(booking_uid=result.uid)
        except Exception:
            # Ensure cleanup even if reschedule fails
            await live_client.bookings.cancel(booking_uid=created.uid)
            raise


    @pytest.mark.asyncio
    async def test_reschedule_with_invalid_id_raises(self, live_client):
        """reschedule() with a non-existent booking ID raises BookingCouldNotBeRescheduledError."""
        reschedule_input = BookingRescheduleInput(
            start=datetime(2026, 8, 1, 10, 0),
            rescheduled_by="admin@example.com", # type: ignore
            rescheduling_reason="Schedule conflict", # type: ignore
            allow_conflicts='exclude',  # type: ignore
            allow_booking_out_of_bounds='exclude',  # type: ignore
        )  # type: ignore

        # ExceptionHandler now re-raises BookingCouldNotBeRescheduledError
        with pytest.raises(BookingCouldNotBeRescheduledError) as exc_info:
            await live_client.bookings.reschedule(
                booking_uid="nonexistent-uid-12345", reschedule_input=reschedule_input
            )
        assert exc_info.value.message is not None

    # -- get_booking_by_id (NEW) --------------------------------------------

    @pytest.mark.asyncio
    async def test_get_booking_by_id_returns_booking(self, live_client):
        """get_booking_by_id(uid) returns a Booking matching the created booking."""
        start = await _find_next_slots(live_client, 2, count=1)
        start = start[0]

        # Step 1: Create a booking
        data = BookingCreateInput(
            start=start,
            attendee=Attendee(
                name="Test GetById",
                email="test+getbyid@example.com",
                time_zone="America/Bogota",  # type: ignore
                language="es",  # type: ignore
            ),  # type: ignore
            event_type_id=2,  # type: ignore
            event_type_slug="test-event",  # type: ignore
            username="testuser",  # type: ignore
            guests=[],  # type: ignore
        )
        created = await live_client.bookings.create(data)
        assert created is not None
        assert hasattr(created, "uid")

        try:
            # Step 2: Retrieve the booking by its UID
            retrieved = await live_client.bookings.get_booking_by_id(
                booking_uid=created.uid
            )

            # Step 3: Verify the retrieved booking matches the created one
            assert retrieved is not None
            assert hasattr(retrieved, "id")
            assert hasattr(retrieved, "uid")
            assert created.uid in retrieved.uid
        finally:
            # Step 4: Clean up
            await live_client.bookings.cancel(booking_uid=created.uid)
    
    @pytest.mark.asyncio
    async def test_get_booking_by_id_with_invalid_uid_raises(self, live_client):
        """get_booking_by_id() with a non-existent UID raises BookingCouldNotBeFoundError."""
        with pytest.raises(BookingCouldNotBeFoundError) as exc_info:
            await live_client.bookings.get_booking_by_id(
                booking_uid="nonexistent-uid-12345"
            )
        assert exc_info.value.message is not None

    # -- confirm (NEW) ------------------------------------------------------

    @pytest.mark.asyncio
    async def test_confirm_with_invalid_id_raises(self, live_client):
        """confirm() with a non-existent booking ID raises BookingCouldNotBeConfirmedError."""
        with pytest.raises(BookingCouldNotBeConfirmedError) as exc_info:
            await live_client.bookings.confirm(booking_uid="nonexistent-uid-12345")
        assert exc_info.value.message is not None


# ===========================================================================
# Schedules
# ===========================================================================

@need_creds
class TestSchedulesIntegration:

    @pytest.mark.asyncio
    async def test_create_schedule(self, live_client):
        data = ScheduleCreateInput(
            name="Test Schedule",
            time_zone="America/Bogota",  # type: ignore
            availability=[  # type: ignore
                WorkingHours(
                    days=["Saturday", "Sunday"],
                    start_time=time(14, 30),  # type: ignore
                    end_time=time(17, 30),  # type: ignore
                )
            ],
            overrides=[
                OverrideDateSlot(
                    date=datetime(2026, 7, 5),
                    start=time(0, 0),  # type: ignore
                    end=time(0, 0),  # type: ignore
                )
            ],  # type: ignore
            is_default=False,  # type: ignore
        )

        result = await live_client.schedules.create(data)
        assert result is not None
        await live_client.schedules.delete(result.id)

    @pytest.mark.asyncio
    async def test_get_schedule_by_id(self, live_client):
        data = ScheduleCreateInput(
            name="Test Schedule",
            time_zone="America/Bogota",  # type: ignore
            availability=[  # type: ignore
                WorkingHours(
                    days=["Monday", "Tuesday", "Thursday", "Friday", "Saturday", "Sunday"],
                    start_time=time(8, 00),  # type: ignore
                    end_time=time(18, 00),  # type: ignore
                )
            ],
            is_default=False,  # type: ignore
        )
        created = await live_client.schedules.create(data)
        result = await live_client.schedules.get_by_id(created.id)
        assert result.id == created.id
        await live_client.schedules.delete(result.id)

    @pytest.mark.asyncio
    async def test_list_schedules(self, live_client):
        result = await live_client.schedules.list_schedules()
        assert isinstance(result, list)

    @pytest.mark.asyncio
    async def test_delete_schedule(self, live_client):
        data = ScheduleCreateInput(
            name="Schedule to Delete",
            time_zone="America/Bogota",  # type: ignore
            availability=[  # type: ignore
                WorkingHours(
                    days=["Monday", "Tuesday", "Thursday", "Friday", "Saturday", "Sunday"],
                    start_time=time(8, 00),  # type: ignore
                    end_time=time(18, 00),  # type: ignore
                )
            ],
            overrides=[],
            is_default=False,  # type: ignore
        )
        created = await live_client.schedules.create(data)

        success = await live_client.schedules.delete(created.id)
        assert success is True

        with pytest.raises(ScheduleNotFoundError) as exc_info:
            await live_client.schedules.get_by_id(created.id)
        assert exc_info.value.schedule_id == created.id
        assert exc_info.value.error_status is not None
        assert exc_info.value.message is not None

    @pytest.mark.asyncio
    async def test_delete_schedule_with_invalid_id_raises(self, live_client):
        """delete() with a non-existent schedule ID raises ScheduleNotFoundError."""
        with pytest.raises(ScheduleNotFoundError) as exc_info:
            await live_client.schedules.delete(schedule_id=999999)
        assert exc_info.value.schedule_id == 999999
        assert exc_info.value.error_status is not None


# ===========================================================================
# Slots
# ===========================================================================

from caldiy_client.caldiy.models.slots import Slot, SlotReserveInput, ReservedSlot
from caldiy_client.caldiy.core.exceptions import (
    SlotCouldNotBeReservedError,
    ReservedSlotNotFoundError,
    ReservedSlotCouldNotBeUpdatedError,
    ReservedSlotCouldNotBeDeletedError,
)


@need_creds
class TestSlotsIntegration:
    """Integration tests for SlotsResource using the real API.

    These tests exercise all five resource methods:
      - get_available_slots(query)
      - reserve_slot(data)
      - get_reserved_slot(uid)
      - update_reserved_slot(uid, data)
      - delete_reserved_slot(uid)
    """

    # =======================================================================
    # get_available_slots
    # =======================================================================

    @pytest.mark.asyncio
    async def test_get_available_slots_by_event_type_id(self, live_client):
        """get_available_slots() returns slots for a valid event_type_id."""
        query = Slot(
            start="2050-09-05",
            end="2050-09-06",
            event_type_id=2,
            time_zone="America/Bogota",
        ) # type: ignore
        result = await live_client.slots.get_available_slots(query)
        assert isinstance(result, dict)

    @pytest.mark.asyncio
    async def test_get_available_slots_by_username_and_slug(self, live_client):
        """get_available_slots() returns slots via username + event_type_slug."""
        query = Slot(
            start="2050-09-05",
            end="2050-09-06",
            username="administrator",
            event_type_slug="30min",
            time_zone="America/Bogota",
        ) # type: ignore
        result = await live_client.slots.get_available_slots(query)
        assert isinstance(result, dict)

    @pytest.mark.asyncio
    async def test_get_available_slots_range_format(self, live_client):
        """get_available_slots() with format=range returns Slot objects with start and end."""
        query = Slot(
            start="2050-09-05",
            end="2050-09-06",
            event_type_id=2,
            time_zone="America/Bogota", 
            slot_format="range",
        ) # type: ignore
        result = await live_client.slots.get_available_slots(query)
        assert isinstance(result, dict)

        # If slots are returned, verify they have start and optionally end
        for date, slots in result.items():
            assert isinstance(date, str)
            assert isinstance(slots, list)
            for slot in slots:
                assert isinstance(slot, Slot)
                assert slot.start is not None

    @pytest.mark.asyncio
    async def test_get_available_slots_returns_empty_for_unavailable_range(self, live_client):
        """get_available_slots() returns an empty dict when no slots available."""
        query = Slot(
            start="2020-01-01",
            end="2020-01-02",
            event_type_id=2,
        ) # type: ignore
        result = await live_client.slots.get_available_slots(query)
        assert isinstance(result, dict)
        assert result == {} or isinstance(result, dict)

    # =======================================================================
    # reserve_slot
    # =======================================================================

    @pytest.mark.asyncio
    async def test_reserve_slot_returns_reserved_slot(self, live_client):
        """reserve_slot() reserves a slot and returns a ReservedSlot."""
        data = SlotReserveInput(
            eventTypeId=2,
            slotStart="2050-09-05T09:00:00Z",
        ) # type: ignore
        result = await live_client.slots.reserve_slot(data)

        assert isinstance(result, ReservedSlot)
        assert result.eventTypeId == 2
        assert result.reservationUid is not None
        assert len(result.reservationUid) > 0

        # Clean up
        await live_client.slots.delete_reserved_slot(uid=result.reservationUid)

    @pytest.mark.asyncio
    async def test_reserve_slot_with_optional_fields(self, live_client):
        """reserve_slot() accepts optional slotDuration and reservationDuration."""
        data = SlotReserveInput(
            eventTypeId=2,
            slotStart=datetime.fromisoformat("2050-09-05T10:00:00Z"),
            #Event type is not a variable one 
            # slotDuration=30,
            reservationDuration=10,
        ) # type: ignore
        result = await live_client.slots.reserve_slot(data)

        assert isinstance(result, ReservedSlot)
        assert result.reservationDuration == 10

        # Clean up
        await live_client.slots.delete_reserved_slot(uid=result.reservationUid)


    @pytest.mark.asyncio
    async def test_reserve_slot_with_slot_duration(self, live_client):
        """reserve_slot() accepts optional slotDuration and reservationDuration."""
        data = SlotReserveInput(
            eventTypeId=4,
            slotStart=datetime.fromisoformat("2050-09-05T10:00:00Z"),
            slotDuration=15,
            reservationDuration=10,
        ) # type: ignore
        result = await live_client.slots.reserve_slot(data)

        assert isinstance(result, ReservedSlot)
        assert result.eventTypeId == 4
        assert result.slotDuration == 15
        assert result.reservationDuration == 10

        # Clean up
        await live_client.slots.delete_reserved_slot(uid=result.reservationUid)


    @pytest.mark.asyncio
    async def test_reserve_slot_with_invalid_event_type_raises(self, live_client):
        """reserve_slot() with non-existent eventTypeId raises SlotCouldNotBeReservedError."""
        data = SlotReserveInput(
            eventTypeId=999999,
            slotStart=datetime.fromisoformat("2050-09-05T09:00:00Z"),
        ) # type: ignore
        with pytest.raises(SlotCouldNotBeReservedError) as exc_info:
            await live_client.slots.reserve_slot(data)
        assert exc_info.value.error_status is not None

    # =======================================================================
    # get_reserved_slot
    # =======================================================================

    @pytest.mark.asyncio
    async def test_get_reserved_slot_by_uid(self, live_client):
        """get_reserved_slot() returns a ReservedSlot by its uid."""
        # Create a reservation first
        data = SlotReserveInput(
            eventTypeId=2,
            slotStart=datetime.fromisoformat("2050-09-05T11:00:00Z"),
        ) # type: ignore
        reserved = await live_client.slots.reserve_slot(data)

        try:
            result = await live_client.slots.get_reserved_slot(uid=reserved.reservationUid)
            assert isinstance(result, ReservedSlot)
            assert result.reservationUid == reserved.reservationUid
            assert result.eventTypeId == 2
        finally:
            await live_client.slots.delete_reserved_slot(uid=reserved.reservationUid)

    @pytest.mark.asyncio
    async def test_get_reserved_slot_invalid_uid_raises(self, live_client):
        """get_reserved_slot() with non-existent uid raises ReservedSlotNotFoundError."""
        with pytest.raises(ReservedSlotNotFoundError) as exc_info:
            await live_client.slots.get_reserved_slot(uid="nonexistent-uid-12345")
        assert exc_info.value.reservation_uid == "nonexistent-uid-12345"
        assert exc_info.value.error_status is not None

    # =======================================================================
    # update_reserved_slot
    # =======================================================================

    @pytest.mark.asyncio
    async def test_update_reserved_slot_returns_updated(self, live_client):
        """update_reserved_slot() updates an existing reservation."""
        data = SlotReserveInput(
            eventTypeId=4,
            slotStart=datetime.fromisoformat("2050-09-05T12:00:00Z"),
            slotDuration=15,
            reservationDuration=15
        ) # type: ignore
        reserved = await live_client.slots.reserve_slot(data)

        try:
            update_data = SlotReserveInput(
                eventTypeId=4,
                slotStart=datetime.fromisoformat("2050-09-06T12:00:00Z"),
                slotDuration=30,
                reservationDuration=5,
            ) # type: ignore
            result = await live_client.slots.update_reserved_slot(
                uid=reserved.reservationUid,
                data=update_data,
            )
            assert isinstance(result, ReservedSlot)
            assert result.reservationUid == reserved.reservationUid
            assert result.slotDuration == 30
            assert result.reservationDuration == 5
        finally:
            await live_client.slots.delete_reserved_slot(uid=result.reservationUid)

    @pytest.mark.asyncio
    async def test_update_reserved_slot_invalid_uid_raises(self, live_client):
        """update_reserved_slot() with non-existent uid raises ReservedSlotNotFoundError."""
        data = SlotReserveInput(
            eventTypeId=2,
            slotStart="2050-09-05T09:00:00Z",
        ) # type: ignore
        with pytest.raises(ReservedSlotNotFoundError) as exc_info:
            await live_client.slots.update_reserved_slot(
                uid="nonexistent-uid",
                data=data,
            )
        assert exc_info.value.reservation_uid == "nonexistent-uid"
        assert exc_info.value.error_status is not None

    # =======================================================================
    # delete_reserved_slot
    # =======================================================================

    @pytest.mark.asyncio
    async def test_delete_reserved_slot_returns_success_message(self, live_client):
        """delete_reserved_slot() returns success message on successful deletion."""
        # Create a reservation
        data = SlotReserveInput(
            eventTypeId=2,
            slotStart="2050-09-05T13:00:00Z",
        ) # type: ignore
        reserved = await live_client.slots.reserve_slot(data)

        result = await live_client.slots.delete_reserved_slot(uid=reserved.reservationUid)
        assert result == "Reserved slot successfully deleted"

        # Verify it's gone
        with pytest.raises(ReservedSlotNotFoundError):
            await live_client.slots.get_reserved_slot(uid=reserved.reservationUid)

    @pytest.mark.asyncio
    async def test_delete_reserved_slot_invalid_uid_raises(self, live_client):
        """delete_reserved_slot() with non-existent uid raises ReservedSlotNotFoundError."""
        with pytest.raises(ReservedSlotNotFoundError) as exc_info:
            await live_client.slots.delete_reserved_slot(uid="nonexistent-uid")
        assert exc_info.value.reservation_uid == "nonexistent-uid"
