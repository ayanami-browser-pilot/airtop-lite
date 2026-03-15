"""Shared fixtures for airtop-lite tests."""

from __future__ import annotations

from typing import Any

import pytest

from airtop_lite.sessions import AsyncSessionsResource, SessionsResource


# ---------------------------------------------------------------------------
# Fake HTTP clients
# ---------------------------------------------------------------------------


class FakeSyncHttp:
    """Records calls and returns canned responses keyed by 'METHOD /path'."""

    def __init__(self, responses: dict[str, Any] | None = None) -> None:
        self.responses: dict[str, Any] = responses or {}
        self.calls: list[tuple[str, str, Any]] = []

    def request(
        self,
        method: str,
        path: str,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.calls.append((method, path, json))
        key = f"{method} {path}"
        val = self.responses.get(key, {})
        if isinstance(val, Exception):
            raise val
        if callable(val):
            return val()  # type: ignore[no-any-return]
        return val  # type: ignore[no-any-return]

    def close(self) -> None:
        pass


class FakeAsyncHttp:
    """Async version of FakeSyncHttp."""

    def __init__(self, responses: dict[str, Any] | None = None) -> None:
        self.responses: dict[str, Any] = responses or {}
        self.calls: list[tuple[str, str, Any]] = []

    async def request(
        self,
        method: str,
        path: str,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.calls.append((method, path, json))
        key = f"{method} {path}"
        val = self.responses.get(key, {})
        if isinstance(val, Exception):
            raise val
        if callable(val):
            return val()  # type: ignore[no-any-return]
        return val  # type: ignore[no-any-return]

    async def close(self) -> None:
        pass


# ---------------------------------------------------------------------------
# Sample responses (Airtop envelope format)
# ---------------------------------------------------------------------------

SAMPLE_SESSION_RESPONSE: dict[str, Any] = {
    "data": {
        "id": "sess-abc-123",
        "cdpWsUrl": "wss://browser.airtop.ai/devtools/browser/abc",
        "cdpUrl": "https://browser.airtop.ai/cdp/abc",
        "chromedriverUrl": "wss://browser.airtop.ai/chromedriver/abc",
        "status": "running",
        "dateCreated": "2026-01-15T10:00:00Z",
        "currentUsage": 5,
        "lastActivity": "2026-01-15T10:05:00Z",
        "profileId": "prof-xyz",
        "configuration": {"timeoutMinutes": 10},
    },
    "meta": {"requestId": "req-001"},
}

SAMPLE_LIST_RESPONSE: dict[str, Any] = {
    "data": {
        "pagination": {
            "currentLimit": 10,
            "currentPage": 1,
            "totalItems": 1,
            "hasMore": False,
        },
        "sessions": [
            {
                "id": "sess-abc-123",
                "cdpWsUrl": "wss://browser.airtop.ai/devtools/browser/abc",
                "status": "running",
                "dateCreated": "2026-01-15T10:00:00Z",
            },
        ],
    },
    "meta": {"requestId": "req-002"},
}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def sample_response() -> dict[str, Any]:
    return SAMPLE_SESSION_RESPONSE


@pytest.fixture
def fake_sync_http() -> FakeSyncHttp:
    return FakeSyncHttp()


@pytest.fixture
def fake_async_http() -> FakeAsyncHttp:
    return FakeAsyncHttp()


@pytest.fixture
def sync_sessions(fake_sync_http: FakeSyncHttp) -> SessionsResource:
    return SessionsResource(fake_sync_http)  # type: ignore[arg-type]


@pytest.fixture
def async_sessions(fake_async_http: FakeAsyncHttp) -> AsyncSessionsResource:
    return AsyncSessionsResource(fake_async_http)  # type: ignore[arg-type]
