"""Tests for the HTTP client layer."""

from unittest.mock import patch

import httpx
import pytest

from airtop_lite._http import (
    SyncHttpClient,
    _parse_retry_after,
    _raise_for_status,
)
from airtop_lite.exceptions import (
    AuthenticationError,
    CloudBrowserError,
    NetworkError,
    ProviderError,
    QuotaExceededError,
    SessionNotFoundError,
    TimeoutError,
)


def _make_response(
    status_code: int,
    *,
    text: str = "",
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    """Build an httpx.Response for testing."""
    resp = httpx.Response(
        status_code=status_code,
        text=text,
        headers=headers or {},
        request=httpx.Request("GET", "https://test.example.com"),
    )
    return resp


class TestParseRetryAfter:
    def test_present(self) -> None:
        resp = _make_response(429, headers={"retry-after": "30"})
        assert _parse_retry_after(resp) == 30.0

    def test_absent(self) -> None:
        resp = _make_response(429)
        assert _parse_retry_after(resp) is None

    def test_invalid(self) -> None:
        resp = _make_response(429, headers={"retry-after": "not-a-number"})
        assert _parse_retry_after(resp) is None


class TestRaiseForStatus:
    def test_success_no_raise(self) -> None:
        _raise_for_status(_make_response(200))

    def test_401_authentication(self) -> None:
        with pytest.raises(AuthenticationError):
            _raise_for_status(_make_response(401, text="unauthorized"))

    def test_403_authentication(self) -> None:
        with pytest.raises(AuthenticationError):
            _raise_for_status(_make_response(403, text="forbidden"))

    def test_404_session_not_found(self) -> None:
        with pytest.raises(SessionNotFoundError):
            _raise_for_status(_make_response(404, text="not found"))

    def test_429_quota_exceeded_with_retry(self) -> None:
        with pytest.raises(QuotaExceededError) as exc_info:
            _raise_for_status(_make_response(429, text="slow", headers={"retry-after": "60"}))
        assert exc_info.value.retry_after == 60

    def test_500_provider_error(self) -> None:
        with pytest.raises(ProviderError) as exc_info:
            _raise_for_status(
                _make_response(500, text="fail", headers={"x-request-id": "req-xyz"})
            )
        assert exc_info.value.status_code == 500
        assert exc_info.value.request_id == "req-xyz"

    def test_502_provider_error(self) -> None:
        with pytest.raises(ProviderError) as exc_info:
            _raise_for_status(_make_response(502))
        assert exc_info.value.status_code == 502

    def test_422_generic_error(self) -> None:
        with pytest.raises(CloudBrowserError, match="HTTP 422"):
            _raise_for_status(_make_response(422, text="bad"))


class TestSyncHttpClient:
    def test_auth_header(self) -> None:
        client = SyncHttpClient(base_url="https://test.example.com", api_key="test-key")
        headers = client._client.headers
        assert headers["authorization"] == "Bearer test-key"
        assert headers["x-airtop-sdk-source"] == "python-lite"
        client.close()

    def test_successful_request(self) -> None:
        client = SyncHttpClient(base_url="https://test.example.com", api_key="k")
        with patch.object(
            client._client,
            "request",
            return_value=_make_response(200, text='{"ok": true}'),
        ):
            result = client.request("GET", "/test")
            assert result == {"ok": True}
        client.close()

    def test_retries_on_500(self) -> None:
        client = SyncHttpClient(base_url="https://test.example.com", api_key="k", max_retries=1)
        responses = [
            _make_response(500, text="fail"),
            _make_response(200, text='{"ok": true}'),
        ]
        with patch.object(client._client, "request", side_effect=responses):
            with patch("airtop_lite._http.time.sleep") as mock_sleep:
                result = client.request("GET", "/test")
                assert result == {"ok": True}
                mock_sleep.assert_called_once()
        client.close()

    def test_timeout_exception(self) -> None:
        client = SyncHttpClient(base_url="https://test.example.com", api_key="k")
        with patch.object(
            client._client, "request", side_effect=httpx.TimeoutException("timed out")
        ):
            with pytest.raises(TimeoutError):
                client.request("GET", "/test")
        client.close()

    def test_connect_error(self) -> None:
        client = SyncHttpClient(base_url="https://test.example.com", api_key="k")
        with patch.object(
            client._client, "request", side_effect=httpx.ConnectError("refused")
        ):
            with pytest.raises(NetworkError):
                client.request("GET", "/test")
        client.close()

    def test_204_returns_empty_dict(self) -> None:
        client = SyncHttpClient(base_url="https://test.example.com", api_key="k")
        with patch.object(client._client, "request", return_value=_make_response(204)):
            result = client.request("DELETE", "/test")
            assert result == {}
        client.close()

    def test_429_retry_with_retry_after(self) -> None:
        client = SyncHttpClient(base_url="https://test.example.com", api_key="k", max_retries=1)
        responses = [
            _make_response(429, text="slow", headers={"retry-after": "1"}),
            _make_response(200, text='{"ok": true}'),
        ]
        with patch.object(client._client, "request", side_effect=responses):
            with patch("airtop_lite._http.time.sleep") as mock_sleep:
                result = client.request("GET", "/test")
                assert result == {"ok": True}
                mock_sleep.assert_called_once_with(1.0)
        client.close()
