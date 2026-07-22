---
type: "Reference"
title: "Slots Domain"
openwiki_generated: true
---

# Slots Domain

## Resource: `client.slots`

Queries available time slots and manages slot reservations.

## Key Models

### `Slot` (Query)
Used to query available slots:
```python
Slot(
    event_type_id=123,           # OR event_type_slug + username
    start=datetime(2026, 7, 15),
    end=datetime(2026, 7, 31),
    time_zone="America/New_York",
    duration=30,                 # Optional for multi-duration events
    slot_format="range"          # Optional: include end times
)
```

**Query validation:**
- If `event_type_id` is not provided, both `username` and `event_type_slug` are required
- `end` date is required when querying

### `SlotReserveInput`
Request to reserve a slot:
```python
SlotReserveInput(
    event_type_id=123,
    slot_start=datetime(2026, 7, 15, 14, 30),
    slot_duration=30             # Optional, defaults to event type length
)
```

### `ReservedSlot`
Response after reserving:
- `uid` - Reservation unique identifier (used for updates/deletes)
- `event_type_id` - Associated event type
- `slot_start` - Reserved start time
- `slot_duration` - Duration in minutes

## Operations

### Get Available Slots
```python
slots = await client.slots.get_available_slots(
    Slot(
        event_type_id=123,
        start=datetime(2026, 7, 1),
        end=datetime(2026, 7, 31)
    )
)
# Returns: Dict[str, List[Slot]] - keys are date strings
```

### Reserve a Slot
```python
reservation = await client.slots.reserve_slot(
    SlotReserveInput(
        event_type_id=123,
        slot_start=datetime(2026, 7, 15, 14, 30)
    )
)
# Returns ReservedSlot with uid for future reference
```

### Get Reservation
```python
reservation = await client.slots.get_reserved_slot(uid="reservation-uid")
```

### Update Reservation
```python
updated = await client.slots.update_reserved_slot(
    uid="reservation-uid",
    data=SlotReserveInput(
        event_type_id=123,
        slot_start=datetime(2026, 7, 16, 10, 0)
    )
)
```

### Delete Reservation
```python
result = await client.slots.delete_reserved_slot(uid="reservation-uid")
# Returns "Reserved slot successfully deleted"
```

## Error Types

| Exception | When Raised |
|-----------|--------------|
| `SlotCouldNotBeReservedError` | Slot unavailable or query failed |
| `ReservedSlotNotFoundError` | Reservation UID not found |
| `ReservedSlotCouldNotBeUpdatedError` | Update failed |
| `ReservedSlotCouldNotBeDeletedError` | Deletion failed |

## API Version
`2024-09-04`

## Response Format

### Available Slots Response
```python
{
    "2026-07-15": [Slot(start=...), Slot(start=...)],
    "2026-07-16": [Slot(start=...)],
    ...
}
```

## Use Cases

1. **Display calendar** - Show available times in a booking UI
2. **Pre-reservation** - Temporarily hold a slot before full booking
3. **Modify booking** - Change reservation time
4. **Cancel reservation** - Release held slot

## Example: Find and Reserve a Slot

```python
from datetime import datetime
from caldiy_client.caldiy.models.slots import Slot, SlotReserveInput

async def find_and_reserve():
    # Query available slots
    slots = await client.slots.get_available_slots(
        Slot(
            event_type_id=123,
            start=datetime(2026, 7, 1),
            end=datetime(2026, 7, 31)
        )
    )
    
    # Pick first available slot
    for date, slot_list in slots.items():
        if slot_list:
            chosen = slot_list[0]
            break
    
    # Reserve it
    reservation = await client.slots.reserve_slot(
        SlotReserveInput(
            event_type_id=123,
            slot_start=chosen.start
        )
    )
    
    print(f"Reserved: {reservation.uid}")
    return reservation.uid
```
