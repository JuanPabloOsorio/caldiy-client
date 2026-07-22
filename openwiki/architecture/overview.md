---
type: "Reference"
title: "Architecture Overview"
openwiki_generated: true
---

# Architecture Overview

## Design Principles

The CalDiy Client follows a **resource-oriented architecture** with clear separation of concerns:

```
┌─────────────────────────────────────────────────────────────┐
│                         Client                              │
│  (Orchestrates HTTP handler + resource instances)           │
└─────────────────────────────────────────────────────────────┘
           │                    │                    │
           ▼                    ▼                    ▼
┌──────────────────┐   ┌───────────────────┐   ┌─────────────────┐
│ BookingsResource │   │ EventTypesResource│   │  SlotsResource  │
└──────────────────┘   └───────────────────┘   └─────────────────┘
           │                    │                    │
           └────────────────────┼────────────────────┘
                                ▼
                    ┌─────────────────────┐
                    │    HttpHandler      │
                    │ (async, retry, auth)│
                    └─────────────────────┘
```

## Core Components

### 1. Client (`caldiy/client.py`)

The main entry point. Initializes all resources with a shared HTTP handler.

```python
class Client:
    def __init__(self, base_url: str, api_key: str, utc_offset: str = "+00:00"):
        self._http_handler = HttpHandler(base_url, api_key)
        self.bookings = BookingsResource(self._http_handler, utc_offset)
        self.schedules = SchedulesResource(self._http_handler)
        self.event_types = EventTypesResource(self._http_handler)
        self.slots = SlotsResource(self._http_handler)
```

### 2. HttpHandler (`caldiy/core/http_handler.py`)

Centralized HTTP layer with:
- **Bearer token auth** via `Authorization` header
- **Exponential retry** with configurable attempts/backoff
- **Request tracing** for debugging retries
- **All HTTP verbs**: GET, POST, PUT, PATCH, DELETE

```python
# Default retry config
retry=3        # Number of attempts
backoff=3      # Initial backoff in seconds
timeout=30      # Max timeout per request
```

### 3. Resources (`caldiy/resources/`)

Domain-specific API namespaces. Each resource:
- Holds its own `HttpHandler` reference
- Sets API version via `cal-api-version` header
- Uses Pydantic models for request/response validation
- Has exception handling decorator

### 4. Models (`caldiy/models/`)

Pydantic v2 models for:
- **Request validation** (e.g., `BookingCreateInput`)
- **Response parsing** (e.g., `Booking`)
- **Field aliases** for API compatibility (camelCase ↔ snake_case)

### 5. Exceptions (`caldiy/core/exceptions.py`)

Hierarchical exception system:
```
CaldiyAPIError (base)
├── ScheduleNotFoundError
├── BookingCouldNotBeCreatedError
├── EventTypeNotFoundError
├── SlotCouldNotBeReservedError
└── ...
```

All wrapped by `ExceptionHandler` decorator for logging.

## Data Flow

```
1. User calls: client.bookings.create(input)
               │
2. Resource validates input via Pydantic model
               │
3. HTTPHandler sends async POST with:
   - Bearer token auth
   - JSON payload
   - Retry logic (on failure)
               │
4. API responds with JSON
               │
5. Response parsed into Pydantic model
               │
6. Exception raised on error, logged by ExceptionHandler
```

## Async Pattern

All network calls are `async` and use `aiohttp`:
```python
async def create(self, new_booking: BookingCreateInput) -> Booking:
    response = await self._http_handler.post(url, json=payload)
    data = await response.json()
    return Booking(**data)
```

## Logging

Uses singleton `_Logger` class in `logger/logger.py`:
- Writes to `logger/app.log`
- Includes caller filename and line number
- Log levels: DEBUG, INFO, WARN, ERROR
