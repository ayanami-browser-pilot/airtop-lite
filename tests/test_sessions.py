"""Tests for session resources."""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest

from airtop_lite.exceptions import SessionNotFoundError
from airtop_lite.models import ManagedProxyConfig, ProxyConfig
from airtop_lite.sessions import (
    AsyncSessionsResource,
    SessionsResource,
    _build_create_body,
    _to_session_info,
)

from .conftest import (
    FakeAsyncHttp,
    FakeSyncHttp,
    SAMPLE_LIST_RESPONSE,
    SAMPLE_SESSION_RESPONSE,
)


class TestToSessionInfo:
    def test_field_mapping(self) -> None:
        info = _to_session_info(SAMPLE_SESSION_RESPONSE)
        assert info.session_id == "sess-abc-123"
        assert info.cdp_url == "wss://browser.airtop.ai/devtools/browser/abc"
        assert info.status == "active"  # "running" -> "active"
        assert info.created_at is not None

    def test_extra_fields_in_metadata(self) -> None:
        info = _to_session_info(SAMPLE_SESSION_RESPONSE)
        assert "cdpUrl" in info.metadata
        assert "chromedriverUrl" in info.metadata
        assert "currentUsage" in info.metadata
        assert "profileId" in info.metadata
        assert "configuration" in info.metadata
        # Extracted fields should NOT be in metadata
        assert "id" not in info.metadata
        assert "cdpWsUrl" not in info.metadata
        assert "dateCreated" not in info.metadata

    def test_delete_fn_via_context_manager(self) -> None:
        deleted = []
        info = _to_session_info(SAMPLE_SESSION_RESPONSE, delete_fn=lambda: deleted.append(True))
        with info:
            pass
        assert deleted == [True]


class TestBuildCreateBody:
    def test_empty_body(self) -> None:
        body = _build_create_body()
        assert body == {}

    def test_managed_proxy(self) -> None:
        body = _build_create_body(proxy=ManagedProxyConfig(country="US"))
        assert body == {"configuration": {"proxy": {"country": "US", "sticky": True}}}

    def test_managed_proxy_non_sticky(self) -> None:
        body = _build_create_body(proxy=ManagedProxyConfig(country="GB", sticky=False))
        assert body["configuration"]["proxy"] == {"country": "GB", "sticky": False}

    def test_custom_proxy(self) -> None:
        body = _build_create_body(
            proxy=ProxyConfig(server="http://proxy.example.com", username="u", password="p")
        )
        assert body["configuration"]["proxy"] == {
            "url": "http://proxy.example.com",
            "username": "u",
            "password": "p",
        }

    def test_custom_proxy_no_credentials(self) -> None:
        body = _build_create_body(proxy=ProxyConfig(server="http://proxy.example.com"))
        assert body["configuration"]["proxy"] == {"url": "http://proxy.example.com"}

    def test_profile_name(self) -> None:
        body = _build_create_body(profile_name="my-profile")
        assert body["configuration"]["profileName"] == "my-profile"

    def test_solve_captcha(self) -> None:
        body = _build_create_body(solve_captcha=True)
        assert body["configuration"]["solveCaptcha"] is True

    def test_extension_ids(self) -> None:
        body = _build_create_body(extension_ids=["ext-1", "ext-2"])
        assert body["configuration"]["extensionIds"] == ["ext-1", "ext-2"]

    def test_vendor_params_passthrough(self) -> None:
        body = _build_create_body(vendor_params={"timeoutMinutes": 15})
        assert body["configuration"]["timeoutMinutes"] == 15

    def test_unknown_vendor_params_dropped(self) -> None:
        body = _build_create_body(vendor_params={"unknownField": "value"})
        assert body == {}

    def test_combined(self) -> None:
        body = _build_create_body(
            proxy=ManagedProxyConfig(country="JP"),
            profile_name="test",
            solve_captcha=True,
            extension_ids=["e1"],
        )
        config = body["configuration"]
        assert config["proxy"] == {"country": "JP", "sticky": True}
        assert config["profileName"] == "test"
        assert config["solveCaptcha"] is True
        assert config["extensionIds"] == ["e1"]


class TestSessionsResourceCreate:
    def test_happy_path(self, fake_sync_http: FakeSyncHttp) -> None:
        fake_sync_http.responses["POST /v1/sessions"] = SAMPLE_SESSION_RESPONSE
        sessions = SessionsResource(fake_sync_http)  # type: ignore[arg-type]
        info = sessions.create()
        assert info.session_id == "sess-abc-123"
        assert info.cdp_url == "wss://browser.airtop.ai/devtools/browser/abc"
        assert info.status == "active"

    def test_polling_when_not_ready(self, fake_sync_http: FakeSyncHttp) -> None:
        create_resp: dict[str, Any] = {
            "data": {"id": "sess-poll", "status": "created", "dateCreated": "2026-01-15T10:00:00Z"},
            "meta": {},
        }
        ready_resp: dict[str, Any] = {
            "data": {
                "id": "sess-poll",
                "cdpWsUrl": "wss://browser.airtop.ai/devtools/browser/poll",
                "status": "running",
                "dateCreated": "2026-01-15T10:00:00Z",
            },
            "meta": {},
        }
        fake_sync_http.responses["POST /v1/sessions"] = create_resp

        call_count = 0

        def _get_response() -> dict[str, Any]:
            nonlocal call_count
            call_count += 1
            if call_count >= 2:
                return ready_resp
            return create_resp

        fake_sync_http.responses["GET /v1/sessions/sess-poll"] = _get_response

        sessions = SessionsResource(fake_sync_http)  # type: ignore[arg-type]
        with patch("airtop_lite.sessions.time.sleep"):
            info = sessions.create()
        assert info.session_id == "sess-poll"
        assert info.cdp_url == "wss://browser.airtop.ai/devtools/browser/poll"

    def test_context_manager_auto_delete(self, fake_sync_http: FakeSyncHttp) -> None:
        fake_sync_http.responses["POST /v1/sessions"] = SAMPLE_SESSION_RESPONSE
        fake_sync_http.responses["DELETE /v1/sessions/sess-abc-123"] = {}
        sessions = SessionsResource(fake_sync_http)  # type: ignore[arg-type]
        with sessions.create() as info:
            assert info.session_id == "sess-abc-123"
        # Verify delete was called
        delete_calls = [c for c in fake_sync_http.calls if c[0] == "DELETE"]
        assert len(delete_calls) == 1


class TestSessionsResourceGet:
    def test_get(self, fake_sync_http: FakeSyncHttp) -> None:
        fake_sync_http.responses["GET /v1/sessions/sess-abc-123"] = SAMPLE_SESSION_RESPONSE
        sessions = SessionsResource(fake_sync_http)  # type: ignore[arg-type]
        info = sessions.get("sess-abc-123")
        assert info.session_id == "sess-abc-123"
        assert info.status == "active"


class TestSessionsResourceList:
    def test_list_with_envelope(self, fake_sync_http: FakeSyncHttp) -> None:
        fake_sync_http.responses["GET /v1/sessions"] = SAMPLE_LIST_RESPONSE
        sessions = SessionsResource(fake_sync_http)  # type: ignore[arg-type]
        result = sessions.list()
        assert len(result) == 1
        assert result[0].session_id == "sess-abc-123"


class TestSessionsResourceDelete:
    def test_delete_success(self, fake_sync_http: FakeSyncHttp) -> None:
        fake_sync_http.responses["DELETE /v1/sessions/sess-abc-123"] = {}
        sessions = SessionsResource(fake_sync_http)  # type: ignore[arg-type]
        sessions.delete("sess-abc-123")
        assert len(fake_sync_http.calls) == 1

    def test_delete_idempotent_404(self, fake_sync_http: FakeSyncHttp) -> None:
        fake_sync_http.responses["DELETE /v1/sessions/sess-gone"] = SessionNotFoundError("gone")
        sessions = SessionsResource(fake_sync_http)  # type: ignore[arg-type]
        sessions.delete("sess-gone")  # Should not raise


class TestSessionsResourceSaveProfile:
    def test_save_profile(self, fake_sync_http: FakeSyncHttp) -> None:
        fake_sync_http.responses[
            "PUT /v1/sessions/sess-abc-123/save-profile-on-termination/my-profile"
        ] = {}
        sessions = SessionsResource(fake_sync_http)  # type: ignore[arg-type]
        sessions.save_profile_on_termination("sess-abc-123", "my-profile")
        assert fake_sync_http.calls[0] == (
            "PUT",
            "/v1/sessions/sess-abc-123/save-profile-on-termination/my-profile",
            None,
        )


class TestAsyncSessionsResource:
    @pytest.mark.asyncio
    async def test_create(self) -> None:
        http = FakeAsyncHttp({"POST /v1/sessions": SAMPLE_SESSION_RESPONSE})
        sessions = AsyncSessionsResource(http)  # type: ignore[arg-type]
        info = await sessions.create()
        assert info.session_id == "sess-abc-123"

    @pytest.mark.asyncio
    async def test_get(self) -> None:
        http = FakeAsyncHttp({"GET /v1/sessions/sess-abc-123": SAMPLE_SESSION_RESPONSE})
        sessions = AsyncSessionsResource(http)  # type: ignore[arg-type]
        info = await sessions.get("sess-abc-123")
        assert info.session_id == "sess-abc-123"

    @pytest.mark.asyncio
    async def test_list(self) -> None:
        http = FakeAsyncHttp({"GET /v1/sessions": SAMPLE_LIST_RESPONSE})
        sessions = AsyncSessionsResource(http)  # type: ignore[arg-type]
        result = await sessions.list()
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_delete_idempotent(self) -> None:
        http = FakeAsyncHttp(
            {"DELETE /v1/sessions/sess-gone": SessionNotFoundError("gone")}
        )
        sessions = AsyncSessionsResource(http)  # type: ignore[arg-type]
        await sessions.delete("sess-gone")  # Should not raise

    @pytest.mark.asyncio
    async def test_save_profile(self) -> None:
        http = FakeAsyncHttp(
            {"PUT /v1/sessions/s1/save-profile-on-termination/p1": {}}
        )
        sessions = AsyncSessionsResource(http)  # type: ignore[arg-type]
        await sessions.save_profile_on_termination("s1", "p1")
        assert http.calls[0] == ("PUT", "/v1/sessions/s1/save-profile-on-termination/p1", None)
