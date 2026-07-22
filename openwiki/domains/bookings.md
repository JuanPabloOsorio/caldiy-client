---
type: "Reference"
title: "Bookings Domain"
openwiki_generated: true
---

# Bookings Domain

## Resource: `client.bookings`

Manages calendar bookings (calendar events/meetings).

## Key Models

### `BookingCreateInput`
```python
from caldiy_client.caldiy.models.bookings import BookingCreateInput, Attendee, BookingLocation
```

Required fields:
- `event_type_id` - ID of the event type to book
- `start` - Start datetime (UTC)
- `attendees` - List of `Attendee` objects

Optional:
- `location` - `BookingLocation` (address or video integration)
- `time_zone` - Attendee timezone

### `Attendee`
```python
Attendee(
    name="John Doe",
    email="john@example.com",
    time_zone="America/New_York",
    phone_number="+1234567890",  # Optional, for SMS reminders
    language="en"               # ISO 639-1 code
)
```

### `BookingLocation`
```python
BookingLocation(
    type="integration",           # or "address", "attendeePhone"
    integration="google-meet",    # video platform
    meeting_url="..."             # optional explicit URL
)
```

### `Booking` (Response)
Parsed API response with:
- `uid` - Unique booking identifier
- `title` - Event title
- `start`, `end` - Event times
- `attendees` - List of attendees
- `hosts` - Host information
- `status` - Booking status

## Operations

### Create Booking
```python
booking = await client.bookings.create(BookingCreateInput(...))
```

### Get Booking by ID
```python
booking = await client.bookings.get_booking_by_id("abc-123-uid")
```

### List Bookings by Date Range
```python
bookings = await client.bookings.get_bookings(
    start_date="2026-07-01",
    end_date="2026-07-31",
    status="upcoming"  # or "past", "cancelled", "unconfirmed"
)
```

### List All Bookings for User
```python
bookings = await client.bookings.get_all_bookings(user="user@example.com")
```

### Reschedule Booking
```python
from caldiy_client.caldiy.models.bookings import BookingRescheduleInput

booking = await client.bookings.reschedule(
    booking_uid="abc-123",
    reschedule_input=BookingRescheduleInput(start=new_datetime)
)
```

### Confirm Booking
```python
booking = await client.bookings.confirm(booking_uid="abc-123")
```

### Cancel Booking
```python
await client.bookings.cancel(booking_uid="abc-123")
```

## Error Types

| Exception | When Raised |
|-----------|--------------|
| `BookingCouldNotBeCreatedError` | Invalid input, unavailable slot |
| `BookingCouldNotBeFoundError` | Booking UID not found |
| `BookingCouldNotBeRescheduledError` | Slot no longer available |
| `BookingCouldNotBeConfirmedError` | Cannot confirm booking |
| `BookingCouldNotBeCancelledError` | Cannot cancel booking |

## Example: Full Booking Flow

```python
from datetime import datetime
from caldiy_client import Client
from caldiy_client.caldiy.models.bookings import (
    BookingCreateInput, Attendee, BookingLocation
)

async def book_meeting():
    client = Client(
        base_url="https://cal.example.com",
        api_key="api-key"
    )
    
    # Get available slots first
    slots = await client.slots.get_available_slots(...)
    
    # Create booking
    booking = await client.bookings.create(
        BookingCreateInput(
            event_type_id=slots["eventTypeId"],
            start=datetime(2026, 7, 15, 14, 30),
            attendees=[
                Attendee(
                    name="John Doe",
                    email="john@example.com",
                    time_zone="America/New_York"
                )
            ],
            location=BookingLocation(
                type="integration",
                integration="google-meet"
            )
        )
    )
    
    print(f"Booked: {booking.uid} at {booking.start}")
    await client.close()
```
