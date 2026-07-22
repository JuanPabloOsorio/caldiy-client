# CalDiy Client SDK - Quickstart

A Python async client library for interacting with the Cal.diy scheduling API. This SDK provides a convenient interface for managing bookings, event types, schedules, and slots. if you need an specific feature, feel free to open an issue or submit a pull request.

## Installation

```bash
pip install caldiy-client
```

# Using uv (recommended)
uv add caldiy-client
```

# OpenWiki Documentation

This is the OpenWiki documentation for the CalDiy Client SDK. [openWiki Docs](openwiki/quickstart.md)

# Project structure

```toml
caldiy-client/
│
├── src/caldiy/
│   ├── __init__.py           # Exports the main CalDiy Client
│   ├── client.py             # Base client orchestrator
│   │
│   ├── core/
│   │   ├── http.py           # HTTP wrapper, auth, and retry logic
│   │   └── exceptions.py     # Custom API exceptions (e.g., CalDiyAPIError)
│   │
│   ├── models/               # Data validation & type definitions
│   │   ├── bookings.py
│   │   └── event_types.py
│   │
│   └── resources/            # Domain-specific API namespaces
│       ├── bookings.py
│       └── event_types.py
│
├── tests/                    # Unit and integration tests using mocks
├── README.md                 # Setup, self-hosting configurations, and usage examples
└── pyproject.toml / package.json
```
