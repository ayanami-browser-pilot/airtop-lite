"""Tests for the top-level client classes."""

import os

import pytest

from airtop_lite import Airtop, AsyncAirtop
from airtop_lite.client import AirtopCloud, AsyncAirtopCloud


class TestAirtopCloud:
    def test_init_with_key(self) -> None:
        client = AirtopCloud(api_key="test-key")
        assert client.api_key == "test-key"
        client.close()

    def test_init_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AIRTOP_API_KEY", "env-key")
        client = AirtopCloud()
        assert client.api_key == "env-key"
        client.close()

    def test_raises_without_key(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("AIRTOP_API_KEY", raising=False)
        with pytest.raises(ValueError, match="api_key is required"):
            AirtopCloud()

    def test_contexts_is_none(self) -> None:
        client = AirtopCloud(api_key="k")
        assert client.contexts is None
        client.close()

    def test_capabilities(self) -> None:
        client = AirtopCloud(api_key="k")
        assert client.capabilities == ["proxy", "profile", "captcha", "extensions"]
        client.close()

    def test_context_manager(self) -> None:
        with AirtopCloud(api_key="k") as client:
            assert client.api_key == "k"

    def test_custom_base_url(self) -> None:
        client = AirtopCloud(api_key="k", base_url="https://custom.example.com")
        assert str(client._http._client.base_url) == "https://custom.example.com"
        client.close()

    def test_sessions_property(self) -> None:
        client = AirtopCloud(api_key="k")
        from airtop_lite.sessions import SessionsResource
        assert isinstance(client.sessions, SessionsResource)
        client.close()

    def test_profiles_property(self) -> None:
        client = AirtopCloud(api_key="k")
        from airtop_lite.profiles import ProfilesResource
        assert isinstance(client.profiles, ProfilesResource)
        client.close()


class TestAsyncAirtopCloud:
    def test_init(self) -> None:
        client = AsyncAirtopCloud(api_key="test-key")
        assert client.api_key == "test-key"

    def test_raises_without_key(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("AIRTOP_API_KEY", raising=False)
        with pytest.raises(ValueError, match="api_key is required"):
            AsyncAirtopCloud()

    def test_contexts_is_none(self) -> None:
        client = AsyncAirtopCloud(api_key="k")
        assert client.contexts is None

    def test_capabilities(self) -> None:
        client = AsyncAirtopCloud(api_key="k")
        assert "captcha" in client.capabilities

    @pytest.mark.asyncio
    async def test_async_context_manager(self) -> None:
        async with AsyncAirtopCloud(api_key="k") as client:
            assert client.api_key == "k"

    def test_sessions_property(self) -> None:
        client = AsyncAirtopCloud(api_key="k")
        from airtop_lite.sessions import AsyncSessionsResource
        assert isinstance(client.sessions, AsyncSessionsResource)

    def test_profiles_property(self) -> None:
        client = AsyncAirtopCloud(api_key="k")
        from airtop_lite.profiles import AsyncProfilesResource
        assert isinstance(client.profiles, AsyncProfilesResource)


class TestBackwardCompatibility:
    def test_airtop_alias(self) -> None:
        assert Airtop is AirtopCloud

    def test_async_airtop_alias(self) -> None:
        assert AsyncAirtop is AsyncAirtopCloud
