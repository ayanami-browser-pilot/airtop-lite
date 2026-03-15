"""Top-level Airtop client classes."""

from __future__ import annotations

import os

from ._http import AsyncHttpClient, SyncHttpClient
from .profiles import AsyncProfilesResource, ProfilesResource
from .sessions import AsyncSessionsResource, SessionsResource

_DEFAULT_BASE_URL = "https://api.airtop.ai/api"
_ENV_API_KEY = "AIRTOP_API_KEY"


class AirtopCloud:
    """Synchronous Airtop cloud-browser client.

    Parameters
    ----------
    api_key:
        Airtop API key. Falls back to the ``AIRTOP_API_KEY`` env var.
    base_url:
        Override the default API base URL.
    timeout:
        HTTP request timeout in seconds.
    max_retries:
        Maximum number of retries for transient errors.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = _DEFAULT_BASE_URL,
        timeout: float = 60.0,
        max_retries: int = 2,
    ) -> None:
        resolved_key = api_key or os.environ.get(_ENV_API_KEY)
        if not resolved_key:
            raise ValueError(
                "api_key is required -- pass it directly or set the AIRTOP_API_KEY env var"
            )
        self._api_key = resolved_key
        self._http = SyncHttpClient(
            base_url=base_url,
            api_key=resolved_key,
            timeout=timeout,
            max_retries=max_retries,
        )

    @property
    def api_key(self) -> str:
        """The API key (needed for CDP WebSocket auth headers)."""
        return self._api_key

    @property
    def sessions(self) -> SessionsResource:
        return SessionsResource(self._http)

    @property
    def profiles(self) -> ProfilesResource:
        return ProfilesResource(self._http)

    @property
    def contexts(self) -> None:
        return None

    @property
    def capabilities(self) -> list[str]:
        return ["proxy", "profile", "captcha", "extensions"]

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> AirtopCloud:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


class AsyncAirtopCloud:
    """Asynchronous Airtop cloud-browser client.

    Parameters
    ----------
    api_key:
        Airtop API key. Falls back to the ``AIRTOP_API_KEY`` env var.
    base_url:
        Override the default API base URL.
    timeout:
        HTTP request timeout in seconds.
    max_retries:
        Maximum number of retries for transient errors.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = _DEFAULT_BASE_URL,
        timeout: float = 60.0,
        max_retries: int = 2,
    ) -> None:
        resolved_key = api_key or os.environ.get(_ENV_API_KEY)
        if not resolved_key:
            raise ValueError(
                "api_key is required -- pass it directly or set the AIRTOP_API_KEY env var"
            )
        self._api_key = resolved_key
        self._http = AsyncHttpClient(
            base_url=base_url,
            api_key=resolved_key,
            timeout=timeout,
            max_retries=max_retries,
        )

    @property
    def api_key(self) -> str:
        """The API key (needed for CDP WebSocket auth headers)."""
        return self._api_key

    @property
    def sessions(self) -> AsyncSessionsResource:
        return AsyncSessionsResource(self._http)

    @property
    def profiles(self) -> AsyncProfilesResource:
        return AsyncProfilesResource(self._http)

    @property
    def contexts(self) -> None:
        return None

    @property
    def capabilities(self) -> list[str]:
        return ["proxy", "profile", "captcha", "extensions"]

    async def close(self) -> None:
        await self._http.close()

    async def __aenter__(self) -> AsyncAirtopCloud:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()


# Backward-compat aliases
Airtop = AirtopCloud
AsyncAirtop = AsyncAirtopCloud
