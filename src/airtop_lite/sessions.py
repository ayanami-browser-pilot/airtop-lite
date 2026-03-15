"""Session lifecycle resources for the Airtop lite SDK."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from ._http import AsyncHttpClient, SyncHttpClient
from .exceptions import SessionNotFoundError, TimeoutError
from .models import (
    ContextAttach,
    FingerprintConfig,
    ManagedProxyConfig,
    ProxyConfig,
    RecordingConfig,
    SessionInfo,
    map_status,
)

_CDP_POLL_INITIAL = 0.5
_CDP_POLL_MAX = 3.0
_CDP_POLL_TIMEOUT = 30.0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _to_session_info(
    raw: dict[str, Any],
    delete_fn: Any | None = None,
) -> SessionInfo:
    """Convert an Airtop API response (with envelope) to a SessionInfo."""
    data = raw.get("data", raw)

    created_at = data.get("dateCreated")
    if isinstance(created_at, str):
        created_at = created_at.replace("Z", "+00:00")

    info = SessionInfo(
        session_id=data["id"],
        cdp_url=data.get("cdpWsUrl"),
        status=map_status(data.get("status", "created")),
        created_at=created_at,
        metadata={
            k: v
            for k, v in data.items()
            if k not in ("id", "cdpWsUrl", "status", "dateCreated") and v is not None
        },
    )
    if delete_fn is not None:
        info.set_delete_fn(delete_fn)
    return info


def _build_create_body(
    *,
    browser_mode: str = "normal",
    proxy: ManagedProxyConfig | ProxyConfig | None = None,
    profile_name: str | None = None,
    solve_captcha: bool | None = None,
    extension_ids: list[str] | None = None,
    recording: RecordingConfig | None = None,
    fingerprint: FingerprintConfig | None = None,
    context: ContextAttach | None = None,
    vendor_params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the ``POST /v1/sessions`` request body."""
    config: dict[str, Any] = {}

    if isinstance(proxy, ManagedProxyConfig):
        config["proxy"] = {"country": proxy.country, "sticky": proxy.sticky}
    elif isinstance(proxy, ProxyConfig):
        proxy_body: dict[str, Any] = {"url": proxy.server}
        if proxy.username is not None:
            proxy_body["username"] = proxy.username
        if proxy.password is not None:
            proxy_body["password"] = proxy.password
        config["proxy"] = proxy_body

    if profile_name is not None:
        config["profileName"] = profile_name

    if solve_captcha is not None:
        config["solveCaptcha"] = solve_captcha

    if extension_ids is not None:
        config["extensionIds"] = extension_ids

    # Pass through known vendor params in camelCase.
    if vendor_params:
        _PASSTHROUGH = {"timeoutMinutes", "baseProfileId", "persistProfile"}
        for key in _PASSTHROUGH:
            if key in vendor_params:
                config[key] = vendor_params[key]

    body: dict[str, Any] = {}
    if config:
        body["configuration"] = config
    return body


# ---------------------------------------------------------------------------
# Sync resource
# ---------------------------------------------------------------------------


class SessionsResource:
    """Synchronous session lifecycle operations."""

    def __init__(self, http: SyncHttpClient) -> None:
        self._http = http

    def create(
        self,
        *,
        browser_mode: str = "normal",
        proxy: ManagedProxyConfig | ProxyConfig | None = None,
        profile_name: str | None = None,
        solve_captcha: bool | None = None,
        extension_ids: list[str] | None = None,
        recording: RecordingConfig | None = None,
        fingerprint: FingerprintConfig | None = None,
        context: ContextAttach | None = None,
        **vendor_params: Any,
    ) -> SessionInfo:
        """Create a new browser session and wait for it to be ready."""
        body = _build_create_body(
            browser_mode=browser_mode,
            proxy=proxy,
            profile_name=profile_name,
            solve_captcha=solve_captcha,
            extension_ids=extension_ids,
            recording=recording,
            fingerprint=fingerprint,
            context=context,
            vendor_params=vendor_params,
        )
        raw = self._http.request("POST", "/v1/sessions", json=body)
        data = raw.get("data", raw)

        # Poll if not yet running or cdpWsUrl not available.
        if data.get("status") != "running" or not data.get("cdpWsUrl"):
            raw = self._poll_for_cdp_url(data["id"])

        info = _to_session_info(raw, delete_fn=lambda: self.delete(data["id"]))
        return info

    def get(self, session_id: str) -> SessionInfo:
        """Get session details by ID."""
        raw = self._http.request("GET", f"/v1/sessions/{session_id}")
        return _to_session_info(raw)

    def list(self, **filters: Any) -> list[SessionInfo]:
        """List sessions, optionally filtered."""
        raw = self._http.request("GET", "/v1/sessions", params=filters or None)
        data = raw.get("data", raw)
        sessions = data.get("sessions", []) if isinstance(data, dict) else data
        return [_to_session_info({"data": s}) for s in sessions]

    def delete(self, session_id: str) -> None:
        """Terminate a session. Idempotent -- ignores 404."""
        try:
            self._http.request("DELETE", f"/v1/sessions/{session_id}")
        except SessionNotFoundError:
            pass

    def save_profile_on_termination(self, session_id: str, profile_name: str) -> None:
        """Mark session to save its profile when it terminates."""
        self._http.request(
            "PUT",
            f"/v1/sessions/{session_id}/save-profile-on-termination/{profile_name}",
        )

    def _poll_for_cdp_url(self, session_id: str) -> dict[str, Any]:
        """Poll until the session is running and has a cdpWsUrl."""
        deadline = time.monotonic() + _CDP_POLL_TIMEOUT
        delay = _CDP_POLL_INITIAL
        while True:
            raw = self._http.request("GET", f"/v1/sessions/{session_id}")
            data = raw.get("data", raw)
            if data.get("status") == "running" and data.get("cdpWsUrl"):
                return raw
            if time.monotonic() + delay > deadline:
                raise TimeoutError(
                    f"Session {session_id} did not become ready within {_CDP_POLL_TIMEOUT}s"
                )
            time.sleep(delay)
            delay = min(delay * 2, _CDP_POLL_MAX)


# ---------------------------------------------------------------------------
# Async resource
# ---------------------------------------------------------------------------


class AsyncSessionsResource:
    """Asynchronous session lifecycle operations."""

    def __init__(self, http: AsyncHttpClient) -> None:
        self._http = http

    async def create(
        self,
        *,
        browser_mode: str = "normal",
        proxy: ManagedProxyConfig | ProxyConfig | None = None,
        profile_name: str | None = None,
        solve_captcha: bool | None = None,
        extension_ids: list[str] | None = None,
        recording: RecordingConfig | None = None,
        fingerprint: FingerprintConfig | None = None,
        context: ContextAttach | None = None,
        **vendor_params: Any,
    ) -> SessionInfo:
        """Create a new browser session and wait for it to be ready."""
        body = _build_create_body(
            browser_mode=browser_mode,
            proxy=proxy,
            profile_name=profile_name,
            solve_captcha=solve_captcha,
            extension_ids=extension_ids,
            recording=recording,
            fingerprint=fingerprint,
            context=context,
            vendor_params=vendor_params,
        )
        raw = await self._http.request("POST", "/v1/sessions", json=body)
        data = raw.get("data", raw)

        if data.get("status") != "running" or not data.get("cdpWsUrl"):
            raw = await self._poll_for_cdp_url(data["id"])

        # Sync delete shim for context-manager compatibility.
        session_id = data["id"]

        def _sync_delete() -> None:
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(self.delete(session_id))
            except RuntimeError:
                asyncio.run(self.delete(session_id))

        info = _to_session_info(raw, delete_fn=_sync_delete)
        return info

    async def get(self, session_id: str) -> SessionInfo:
        """Get session details by ID."""
        raw = await self._http.request("GET", f"/v1/sessions/{session_id}")
        return _to_session_info(raw)

    async def list(self, **filters: Any) -> list[SessionInfo]:
        """List sessions, optionally filtered."""
        raw = await self._http.request("GET", "/v1/sessions", params=filters or None)
        data = raw.get("data", raw)
        sessions = data.get("sessions", []) if isinstance(data, dict) else data
        return [_to_session_info({"data": s}) for s in sessions]

    async def delete(self, session_id: str) -> None:
        """Terminate a session. Idempotent -- ignores 404."""
        try:
            await self._http.request("DELETE", f"/v1/sessions/{session_id}")
        except SessionNotFoundError:
            pass

    async def save_profile_on_termination(self, session_id: str, profile_name: str) -> None:
        """Mark session to save its profile when it terminates."""
        await self._http.request(
            "PUT",
            f"/v1/sessions/{session_id}/save-profile-on-termination/{profile_name}",
        )

    async def _poll_for_cdp_url(self, session_id: str) -> dict[str, Any]:
        """Poll until the session is running and has a cdpWsUrl."""
        deadline = time.monotonic() + _CDP_POLL_TIMEOUT
        delay = _CDP_POLL_INITIAL
        while True:
            raw = await self._http.request("GET", f"/v1/sessions/{session_id}")
            data = raw.get("data", raw)
            if data.get("status") == "running" and data.get("cdpWsUrl"):
                return raw
            if time.monotonic() + delay > deadline:
                raise TimeoutError(
                    f"Session {session_id} did not become ready within {_CDP_POLL_TIMEOUT}s"
                )
            await asyncio.sleep(delay)
            delay = min(delay * 2, _CDP_POLL_MAX)
