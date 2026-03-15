"""Tests for profile resources."""

import pytest

from airtop_lite.exceptions import SessionNotFoundError
from airtop_lite.profiles import AsyncProfilesResource, ProfilesResource

from .conftest import FakeAsyncHttp, FakeSyncHttp


class TestProfilesResource:
    def test_delete_single(self) -> None:
        http = FakeSyncHttp({"DELETE /v1/profiles": {}})
        profiles = ProfilesResource(http)  # type: ignore[arg-type]
        profiles.delete(profile_names="my-profile")
        assert len(http.calls) == 1
        assert http.calls[0][0] == "DELETE"

    def test_delete_list(self) -> None:
        http = FakeSyncHttp({"DELETE /v1/profiles": {}})
        profiles = ProfilesResource(http)  # type: ignore[arg-type]
        profiles.delete(profile_names=["p1", "p2"])
        assert len(http.calls) == 1

    def test_delete_idempotent_404(self) -> None:
        http = FakeSyncHttp({"DELETE /v1/profiles": SessionNotFoundError("gone")})
        profiles = ProfilesResource(http)  # type: ignore[arg-type]
        profiles.delete(profile_names="gone-profile")  # Should not raise


class TestAsyncProfilesResource:
    @pytest.mark.asyncio
    async def test_delete_single(self) -> None:
        http = FakeAsyncHttp({"DELETE /v1/profiles": {}})
        profiles = AsyncProfilesResource(http)  # type: ignore[arg-type]
        await profiles.delete(profile_names="my-profile")
        assert len(http.calls) == 1

    @pytest.mark.asyncio
    async def test_delete_list(self) -> None:
        http = FakeAsyncHttp({"DELETE /v1/profiles": {}})
        profiles = AsyncProfilesResource(http)  # type: ignore[arg-type]
        await profiles.delete(profile_names=["p1", "p2", "p3"])
        assert len(http.calls) == 1

    @pytest.mark.asyncio
    async def test_delete_idempotent(self) -> None:
        http = FakeAsyncHttp({"DELETE /v1/profiles": SessionNotFoundError("gone")})
        profiles = AsyncProfilesResource(http)  # type: ignore[arg-type]
        await profiles.delete(profile_names="gone")  # Should not raise
