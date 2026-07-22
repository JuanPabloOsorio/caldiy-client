---
type: "Reference"
title: "Event Types Domain"
openwiki_generated: true
---

# Event Types Domain

## Resource: `client.event_types`

Manages event type definitions (meeting types/templates).

## Key Models

### `EventType`
Response model containing:
- `id` - Unique identifier
- `slug` - URL-friendly name
- `title` - Display title
- `duration` - Meeting length in minutes
- `description` - Event description
- `time_zone` - Default timezone
- `scheduling_url` - Booking URL
- `price` - Price (if paid events)
- `currency` - Currency code
- `is_active` - Whether accepting bookings

### `EventTypeCreateInput`
Request model for creating event types:
```python
EventTypeCreateInput(
    title="30 Minute Consultation",
    slug="consultation-30min",
    duration=30,
    description="Book a 30-minute consultation",
    # ... other fields
)
```

### `EventTypeUpdateInput`
Request model for updating event types (partial update):
```python
EventTypeUpdateInput(
    title="Updated Title",
    duration=45
)
```

## Operations

### List All Event Types
```python
event_types = await client.event_types.get_all_event_types()
```

### Get Event Type by ID
```python
event_type = await client.event_types.get_event_type_by_id("consultation-30min")
```

### Create Event Type
```python
event_type = await client.event_types.create(
    EventTypeCreateInput(
        title="30 Minute Call",
        slug="30min-call",
        duration=30
    )
)
```

### Update Event Type
```python
event_type = await client.event_types.update_event_type(
    event_type_id="30min-call",
    data=EventTypeUpdateInput(
        title="Updated Title",
        duration=45
    )
)
```

### Delete Event Type
```python
deleted = await client.event_types.delete_event_type("consultation-30min")
```

## Error Types

| Exception | When Raised |
|-----------|--------------|
| `EventTypeNotFoundError` | Event type ID/slug not found |
| `EventTypeCouldNotBeCreatedError` | Creation failed |
| `EventTypeCouldNotBeUpdatedError` | Update failed |
| `EventTypeCouldNotBeDeletedError` | Deletion failed |
| `EventTypeBadRequestError` | Validation errors (includes `errors` list) |

## API Version
`2024-06-14`

## Use Cases

1. **Build booking dropdown** - List all event types for users to choose
2. **Customize offerings** - Create/update event types programmatically
3. **Manage availability** - Associate event types with schedules
4. **Price management** - Set pricing for paid consultations
