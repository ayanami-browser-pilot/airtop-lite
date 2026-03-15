"""Internal HTTP client wrappers with retry logic for Airtop API."""

from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx

from .exceptions import (
    AuthenticationError,
    CloudBrowserError,
    NetworkError,
    ProviderError,
    QuotaExceededError,
    SessionNotFoundError,
    TimeoutError,
)

_RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}
_DEFAULT_BACKOFF_BASE = 0.5
_DEFAULT_BACKOFF_MAX = 3.0


def _parse_retry_after(response: httpx.Response) -> float | None:
    """Extract ``Retry-After`` header as seconds, or *None*."""
    raw = response.headers.get("retry-after")
    if raw is None:
        return None
    try:
        return float(raw)
    except (ValueError, TypeError):
        return None


def _raise_for_status(response: httpx.Response) -> None:
    """Map HTTP error codes to SDK exceptions."""
    code = response.status_code
    if 200 <= code < 300:
        return

    request_id = response.headers.get("x-request-id")

    if code in (401, 403):
        raise AuthenticationError(response.text)
    if code == 404:
        raise SessionNotFoundError(response.text)
    if code == 429:
        retry_after = _parse_retry_after(response)
        raise QuotaExceededError(
            response.text,
            retry_after=int(retry_after) if retry_after is not None else None,
        )
    if 500 <= code < 600:
        raise ProviderError(response.text, status_code=code, request_id=request_id)

    raise CloudBrowserError(f"HTTP {code}: {response.text}")


class SyncHttpClient:
    """Synchronous HTTP client with automatic retries."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        timeout: float = 60.0,
        max_retries: int = 2,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "x-airtop-sdk-source": "python-lite",
            },
            timeout=timeout,
        )
        self._max_retries = max_retries

    def request(
        self,
        method: str,
        path: str,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        last_exc: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.request(method, path, json=json, params=params)
            except httpx.TimeoutException as exc:
                raise TimeoutError(str(exc)) from exc
            except httpx.ConnectError as exc:
                raise NetworkError(str(exc)) from exc

            if response.status_code not in _RETRYABLE_STATUS_CODES or attempt == self._max_retries:
                _raise_for_status(response)
                if response.status_code == 204 or not response.content:
                    return {}
                return response.json()  # type: ignore[no-any-return]

            retry_after = _parse_retry_after(response)
            wait = retry_after if retry_after is not None else self._backoff_delay(attempt)
            last_exc = CloudBrowserError(f"HTTP {response.status_code}")
            time.sleep(wait)

        raise last_exc  # type: ignore[misc]

    @staticmethod
    def _backoff_delay(attempt: int) -> float:
        return min(_DEFAULT_BACKOFF_BASE * 2**attempt, _DEFAULT_BACKOFF_MAX)

    def close(self) -> None:
        self._client.close()


class AsyncHttpClient:
    """Asynchronous HTTP client with automatic retries."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        timeout: float = 60.0,
        max_retries: int = 2,
    ) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "x-airtop-sdk-source": "python-lite",
            },
            timeout=timeout,
        )
        self._max_retries = max_retries

    async def request(
        self,
        method: str,
        path: str,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        last_exc: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                response = await self._client.request(method, path, json=json, params=params)
            except httpx.TimeoutException as exc:
                raise TimeoutError(str(exc)) from exc
            except httpx.ConnectError as exc:
                raise NetworkError(str(exc)) from exc

            if response.status_code not in _RETRYABLE_STATUS_CODES or attempt == self._max_retries:
                _raise_for_status(response)
                if response.status_code == 204 or not response.content:
                    return {}
                return response.json()  # type: ignore[no-any-return]

            retry_after = _parse_retry_after(response)
            wait = retry_after if retry_after is not None else self._backoff_delay(attempt)
            last_exc = CloudBrowserError(f"HTTP {response.status_code}")
            await asyncio.sleep(wait)

        raise last_exc  # type: ignore[misc]

    @staticmethod
    def _backoff_delay(attempt: int) -> float:
        return min(_DEFAULT_BACKOFF_BASE * 2**attempt, _DEFAULT_BACKOFF_MAX)

    async def close(self) -> None:
        await self._client.aclose()
