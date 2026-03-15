"""airtop-lite -- Minimal cloud browser SDK for Airtop.

Quick start
-----------

    from airtop_lite import AirtopCloud

    client = AirtopCloud(api_key="at_...")

    with client.sessions.create() as session:
        print(session.cdp_url)   # wss://...
        # Connect via Playwright, Puppeteer, etc.

CDP WebSocket authentication
----------------------------
Airtop requires a Bearer token on CDP WebSocket connections::

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(
            session.cdp_url,
            headers={"Authorization": f"Bearer {client.api_key}"},
        )
        page = browser.contexts[0].pages[0]
        page.goto("https://example.com")

Capabilities
------------
+--------------------+----------------------------------+
| Feature            | Notes                            |
+====================+==================================+
| Managed proxy      | Country-targeted, sticky IP      |
| Custom proxy       | URL + optional credentials       |
| Profile persistence| Server-side browser profiles     |
| CAPTCHA solving    | Automatic via ``solve_captcha``  |
| Chrome extensions  | Injected via ``extension_ids``   |
+--------------------+----------------------------------+
"""

from .client import Airtop, AirtopCloud, AsyncAirtop, AsyncAirtopCloud
from .exceptions import (
    AuthenticationError,
    CloudBrowserError,
    NetworkError,
    ProviderError,
    QuotaExceededError,
    SessionNotFoundError,
    TimeoutError,
)
from .models import (
    ContextAttach,
    FingerprintConfig,
    ManagedProxyConfig,
    ProxyConfig,
    RecordingConfig,
    SessionInfo,
    ViewportConfig,
)

__all__ = [
    # Clients
    "AirtopCloud",
    "AsyncAirtopCloud",
    "Airtop",
    "AsyncAirtop",
    # Models
    "SessionInfo",
    "ContextAttach",
    "FingerprintConfig",
    "ViewportConfig",
    "ProxyConfig",
    "ManagedProxyConfig",
    "RecordingConfig",
    # Exceptions
    "CloudBrowserError",
    "AuthenticationError",
    "QuotaExceededError",
    "SessionNotFoundError",
    "ProviderError",
    "TimeoutError",
    "NetworkError",
]
