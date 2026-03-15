"""Tests for the exception hierarchy."""

from airtop_lite.exceptions import (
    AuthenticationError,
    CloudBrowserError,
    NetworkError,
    ProviderError,
    QuotaExceededError,
    SessionNotFoundError,
    TimeoutError,
)


class TestExceptionHierarchy:
    def test_base_is_exception(self) -> None:
        assert issubclass(CloudBrowserError, Exception)

    def test_all_subclasses(self) -> None:
        for cls in (
            AuthenticationError,
            QuotaExceededError,
            SessionNotFoundError,
            ProviderError,
            TimeoutError,
            NetworkError,
        ):
            assert issubclass(cls, CloudBrowserError)

    def test_catch_all_with_base(self) -> None:
        try:
            raise AuthenticationError("bad key")
        except CloudBrowserError as exc:
            assert str(exc) == "bad key"

    def test_quota_exceeded_with_retry_after(self) -> None:
        exc = QuotaExceededError("slow down", retry_after=60)
        assert exc.retry_after == 60
        assert str(exc) == "slow down"

    def test_quota_exceeded_without_retry_after(self) -> None:
        exc = QuotaExceededError()
        assert exc.retry_after is None

    def test_provider_error_attributes(self) -> None:
        exc = ProviderError("fail", status_code=502, request_id="req-abc")
        assert exc.status_code == 502
        assert exc.request_id == "req-abc"

    def test_provider_error_defaults(self) -> None:
        exc = ProviderError()
        assert exc.status_code is None
        assert exc.request_id is None

    def test_simple_exceptions_preserve_message(self) -> None:
        for cls in (AuthenticationError, SessionNotFoundError, TimeoutError, NetworkError):
            exc = cls("test message")
            assert str(exc) == "test message"
