"""Unified exception hierarchy for the Airtop lite SDK."""

from __future__ import annotations


class CloudBrowserError(Exception):
    """Base exception for all cloud-browser SDK errors."""


class AuthenticationError(CloudBrowserError):
    """Invalid or missing API key."""


class QuotaExceededError(CloudBrowserError):
    """Rate-limited or quota exceeded (HTTP 429)."""

    def __init__(self, message: str = "Quota exceeded", *, retry_after: int | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class SessionNotFoundError(CloudBrowserError):
    """Session does not exist (HTTP 404)."""


class ProviderError(CloudBrowserError):
    """Upstream provider returned a server error (5xx)."""

    def __init__(
        self,
        message: str = "Provider error",
        *,
        status_code: int | None = None,
        request_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.request_id = request_id


class TimeoutError(CloudBrowserError):  # noqa: A001
    """Request or polling timed out."""


class NetworkError(CloudBrowserError):
    """Low-level connection failure."""
