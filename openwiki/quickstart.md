---
type: "Reference"
title: "CalDiy Client SDK - Quickstart"
openwiki_generated: true
---

# CalDiy Client SDK - Quickstart

A Python async client library for interacting with the Cal.diy scheduling API.

## Installation

```bash
# Using pip
pip install caldiy-client

# Using uv (recommended)
uv add caldiy-client
```

## Basic Usage

```python
import asyncio
from caldiy_client import Client

async def main():
    client = Client(
        base_url="https://your-caldiy-instance.com",
        api_key="your-api-key",
        utc_offset="+00:00"
    )
    
    # Create a booking
    booking = await client.bookings.create(...)
    
    # List event types
    event_types = await client.event_types.get_all_event_types()
    
    # Get available slots
    slots = await client.slots.get_available_slots(...)
    
    await client.close()

asyncio.run(main())
```

## Repository Structure

```
caldiy_client/
├── caldiy/                  # Main package
│   ├── client.py            # Main Client orchestrator
│   ├── core/                # HTTP handler & exceptions
│   ├── models/              # Pydantic data models
│   └── resources/           # Domain API namespaces
├── logger/                  # Logging utilities
└── tests/                   # Unit & integration tests
```

## Key Resources

| Resource | Description |
|----------|-------------|
| [bookings](domains/bookings.md) | Create, list, reschedule, confirm, cancel bookings |
| [event_types](domains/event-types.md) | Manage event type definitions |
| [schedules](domains/schedules.md) | Availability schedules and working hours |
| [slots](domains/slots.md) | Query available slots and manage reservations |

## Next Steps

- [Architecture Overview](architecture/overview.md) - How the SDK is structured
- [Source Map](source-map/index.md) - File-by-file reference
- [Domain Concepts](domains/index.md) - Deep dive into each resource
- [Testing Guide](testing/index.md) - How to run and extend tests
- [Operations](operations/index.md) - Error handling and logging
