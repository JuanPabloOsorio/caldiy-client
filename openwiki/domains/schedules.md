---
type: "Reference"
title: "Schedules Domain"
openwiki_generated: true
---

# Schedules Domain

## Resource: `client.schedules`

Manages availability schedules (working hours and availability rules).

## Key Models

### `Schedule`
Represents an availability schedule:
- `id` - Unique identifier
- `user_id` - Owner user ID
- `name` - Schedule name
- `time_zone` - Schedule timezone
- `working_hours` - List of `WorkingHours` objects
- `override_dates` - List of `OverrideDateSlot` objects

### `ScheduleCreateInput`
```python
ScheduleCreateInput(
    name="My Availability",
    time_zone="America/New_York",
    working_hours=[
        WorkingHours(
            days=[1, 2, 3, 4, 5],  # Mon-Fri (0=Sun)
            start_time=time(9, 0),  # 09:00
            end_time=time(17, 0)    # 17:00
        )
    ]
)
```

### `WorkingHours`
Weekly recurring availability:
```python
WorkingHours(
    days=[1, 2, 3, 4, 5],      # Day numbers (0=Sunday) or names
    start_time=time(9, 0),     # Supports "HH:MM" or minutes since midnight
    end_time=time(17, 0)
)
```

### `OverrideDateSlot`
Date-specific availability override:
```python
OverrideDateSlot(
    date=datetime(2026, 7, 15),
    start=time(10, 0),
    end=time(14, 0)
)
```

## Operations

### Create Schedule
```python
schedule = await client.schedules.create(ScheduleCreateInput(...))
```

### Get Schedule by ID
```python
schedule = await client.schedules.get_by_id(schedule_id=123)
```

### List All Schedules
```python
schedules = await client.schedules.list_schedules()
```

### Delete Schedule
```python
await client.schedules.delete(schedule_id=123)
```

## Error Types

| Exception | When Raised |
|-----------|--------------|
| `ScheduleNotFoundError` | Schedule ID not found |
| `ScheduleCouldNotBeCreatedError` | Creation failed |

## API Version
`2024-06-11`

## Time Handling

The `WorkingHours` model accepts flexible time formats:

```python
# As time object
WorkingHours(start_time=time(9, 0), end_time=time(17, 0))

# As "HH:MM" string
WorkingHours(start_time="09:00", end_time="17:00")

# As minutes since midnight (int)
WorkingHours(start_time=540, end_time=1020)  # 9*60, 17*60
```

## Use Cases

1. **Define working hours** - Set weekly availability patterns
2. **Manage overrides** - Add special hours for specific dates
3. **Associate with event types** - Link schedules to event types for availability
