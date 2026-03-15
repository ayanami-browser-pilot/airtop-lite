# airtop-lite

Minimal Python SDK for [Airtop](https://www.airtop.ai/) cloud browser sessions. Only does one thing: **create a cloud browser, return a CDP URL, clean up when done**.

## Install

```bash
pip install airtop-lite
```

## Quick Start

```python
from airtop_lite import AirtopCloud

client = AirtopCloud(api_key="at_...")  # or set AIRTOP_API_KEY env var

# Create a cloud browser session
session = client.sessions.create()
print(session.cdp_url)      # wss://browser.airtop.ai/...
print(session.session_id)

# Connect with Playwright
# NOTE: Airtop's CDP WebSocket requires Authorization header for auth
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.connect_over_cdp(
        session.cdp_url,
        headers={"Authorization": f"Bearer {client.api_key}"},  # REQUIRED
    )
    page = browser.contexts[0].pages[0]
    page.goto("https://example.com")
    print(page.title())

# Clean up
client.sessions.delete(session.session_id)
```

### Context Manager (auto-cleanup)

```python
with client.sessions.create() as session:
    # use session.cdp_url ...
    pass
# session automatically deleted on exit
```

### Async

```python
from airtop_lite import AsyncAirtopCloud

async with AsyncAirtopCloud(api_key="at_...") as client:
    session = await client.sessions.create()
    print(session.cdp_url)
    await client.sessions.delete(session.session_id)
```

## API

### Client

```python
AirtopCloud(api_key=None, *, base_url=None, timeout=60.0, max_retries=2)
AsyncAirtopCloud(api_key=None, *, base_url=None, timeout=60.0, max_retries=2)
```

- `api_key` — defaults to `AIRTOP_API_KEY` env var
- `base_url` — defaults to `https://api.airtop.ai/api`

### Sessions (`client.sessions`)

| Method | Description |
|--------|-------------|
| `create(**kwargs) -> SessionInfo` | Create cloud browser, returns CDP URL |
| `get(session_id) -> SessionInfo` | Get session status |
| `list(**filters) -> list[SessionInfo]` | List sessions |
| `delete(session_id) -> None` | Close session (idempotent) |
| `save_profile_on_termination(session_id, profile_name)` | Save browser profile on session end |

### Profiles (`client.profiles`)

| Method | Description |
|--------|-------------|
| `delete(profile_names=...) -> None` | Delete profiles by name (idempotent) |

### `create()` Parameters

```python
from airtop_lite import ManagedProxyConfig, ProxyConfig

session = client.sessions.create(
    # Managed proxy — country-targeted, sticky IP
    proxy=ManagedProxyConfig(country="US"),

    # Or custom proxy with credentials
    proxy=ProxyConfig(server="http://proxy.example.com:8080", username="u", password="p"),

    # Browser profile persistence
    profile_name="my-profile",

    # Auto-solve CAPTCHAs
    solve_captcha=True,

    # Chrome extensions
    extension_ids=["ext-id-1", "ext-id-2"],

    # Vendor-specific params (camelCase, passed through)
    timeoutMinutes=15,
)
```

### SessionInfo Fields

| Field | Type | Description |
|-------|------|-------------|
| `session_id` | `str` | Unique identifier |
| `cdp_url` | `str \| None` | CDP WebSocket URL (`wss://...`) |
| `status` | `str` | `"active"`, `"closed"`, or `"error"` |
| `created_at` | `datetime \| None` | Creation timestamp |
| `inspect_url` | `str \| None` | Debug URL (if available) |
| `metadata` | `dict` | Vendor-specific data (`cdpUrl`, `chromedriverUrl`, `profileId`, etc.) |

### CDP WebSocket Authentication

Airtop's CDP WebSocket endpoint is **not a standard open WebSocket**. It requires authentication via the `Authorization: Bearer` HTTP header during the WebSocket handshake. Without this header, the connection will fail.

```python
# Playwright
browser = pw.chromium.connect_over_cdp(
    session.cdp_url,
    headers={"Authorization": f"Bearer {client.api_key}"},  # REQUIRED
)

# Raw websockets library
import websockets
ws = await websockets.connect(
    session.cdp_url,
    additional_headers={"Authorization": f"Bearer {client.api_key}"},  # REQUIRED
)

# Selenium (does NOT support custom WebSocket headers — cannot connect directly)
```

> **If your CDP client does not support custom headers on WebSocket upgrade, you cannot connect to Airtop cloud browsers directly.** Playwright and raw websockets libraries work. Selenium's CDP support does not.

### Feature Matrix

| Feature | Supported | Usage |
|---------|-----------|-------|
| Managed proxy | Yes | `proxy=ManagedProxyConfig(country="US", sticky=True)` |
| Custom proxy | Yes | `proxy=ProxyConfig(server="...", username="...", password="...")` |
| Profile persistence | Yes | `profile_name="my-profile"` + `save_profile_on_termination()` |
| CAPTCHA auto-solve | Yes | `solve_captcha=True` |
| Chrome extensions | Yes | `extension_ids=["ext-1"]` |
| Delete profiles | Yes | `profiles.delete(profile_names="name")` |
| Browser fingerprint | No | Airtop API does not accept fingerprint params |
| Session recording | No | Not exposed via session API |

### Exceptions

```
CloudBrowserError
├── AuthenticationError     # 401/403
├── QuotaExceededError      # 429 (has .retry_after)
├── SessionNotFoundError    # 404
├── ProviderError           # 5xx (has .status_code, .request_id)
├── TimeoutError            # Operation timeout
└── NetworkError            # Connection failure
```

### Backward Compatibility

```python
from airtop_lite import Airtop       # alias for AirtopCloud
from airtop_lite import AsyncAirtop  # alias for AsyncAirtopCloud
```

## License

MIT
