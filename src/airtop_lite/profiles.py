"""Profile management resources for the Airtop lite SDK."""

from __future__ import annotations

from ._http import AsyncHttpClient, SyncHttpClient
from .exceptions import SessionNotFoundError


class ProfilesResource:
    """Synchronous profile operations."""

    def __init__(self, http: SyncHttpClient) -> None:
        self._http = http

    def delete(self, *, profile_names: str | list[str]) -> None:
        """Delete one or more profiles by name. Idempotent -- ignores 404."""
        names = ",".join(profile_names) if isinstance(profile_names, list) else profile_names
        try:
            self._http.request("DELETE", "/v1/profiles", params={"profileNames": names})
        except SessionNotFoundError:
            pass


class AsyncProfilesResource:
    """Asynchronous profile operations."""

    def __init__(self, http: AsyncHttpClient) -> None:
        self._http = http

    async def delete(self, *, profile_names: str | list[str]) -> None:
        """Delete one or more profiles by name. Idempotent -- ignores 404."""
        names = ",".join(profile_names) if isinstance(profile_names, list) else profile_names
        try:
            await self._http.request("DELETE", "/v1/profiles", params={"profileNames": names})
        except SessionNotFoundError:
            pass
