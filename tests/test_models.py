"""Tests for data models."""

from datetime import datetime, timezone

from airtop_lite.models import (
    ContextAttach,
    FingerprintConfig,
    ManagedProxyConfig,
    ProxyConfig,
    RecordingConfig,
    SessionInfo,
    ViewportConfig,
    _STATUS_MAP,
    map_status,
)


class TestStatusMapping:
    def test_running_maps_to_active(self) -> None:
        assert map_status("running") == "active"

    def test_created_maps_to_active(self) -> None:
        assert map_status("created") == "active"

    def test_awaiting_capacity_maps_to_active(self) -> None:
        assert map_status("awaiting_capacity") == "active"

    def test_terminated_maps_to_closed(self) -> None:
        assert map_status("terminated") == "closed"

    def test_error_maps_to_error(self) -> None:
        assert map_status("error") == "error"

    def test_timed_out_maps_to_error(self) -> None:
        assert map_status("timed_out") == "error"

    def test_unknown_passes_through(self) -> None:
        assert map_status("some_new_status") == "some_new_status"

    def test_status_map_has_expected_entries(self) -> None:
        assert len(_STATUS_MAP) == 6


class TestSessionInfo:
    def test_required_fields(self) -> None:
        info = SessionInfo(session_id="s1")
        assert info.session_id == "s1"
        assert info.cdp_url is None
        assert info.status == "active"
        assert info.created_at is None
        assert info.inspect_url is None
        assert info.metadata == {}

    def test_all_fields(self) -> None:
        dt = datetime(2026, 1, 15, tzinfo=timezone.utc)
        info = SessionInfo(
            session_id="s2",
            cdp_url="wss://example.com",
            status="closed",
            created_at=dt,
            inspect_url="https://inspect.example.com",
            metadata={"key": "val"},
        )
        assert info.cdp_url == "wss://example.com"
        assert info.status == "closed"
        assert info.created_at == dt
        assert info.metadata == {"key": "val"}

    def test_context_manager_calls_delete(self) -> None:
        deleted = []
        info = SessionInfo(session_id="s3")
        info.set_delete_fn(lambda: deleted.append(True))
        with info:
            pass
        assert deleted == [True]

    def test_context_manager_without_delete_fn(self) -> None:
        info = SessionInfo(session_id="s4")
        with info:
            pass  # Should not raise

    def test_delete_called_on_exception(self) -> None:
        deleted = []
        info = SessionInfo(session_id="s5")
        info.set_delete_fn(lambda: deleted.append(True))
        try:
            with info:
                raise RuntimeError("boom")
        except RuntimeError:
            pass
        assert deleted == [True]


class TestProxyModels:
    def test_managed_proxy_defaults(self) -> None:
        p = ManagedProxyConfig(country="US")
        assert p.country == "US"
        assert p.sticky is True

    def test_managed_proxy_non_sticky(self) -> None:
        p = ManagedProxyConfig(country="GB", sticky=False)
        assert p.sticky is False

    def test_proxy_config(self) -> None:
        p = ProxyConfig(server="http://proxy.example.com:8080")
        assert p.server == "http://proxy.example.com:8080"
        assert p.username is None
        assert p.password is None

    def test_proxy_config_with_credentials(self) -> None:
        p = ProxyConfig(server="http://proxy.example.com", username="user", password="pass")
        assert p.username == "user"
        assert p.password == "pass"


class TestConfigModels:
    def test_recording_config_default(self) -> None:
        r = RecordingConfig()
        assert r.enabled is True

    def test_viewport_defaults(self) -> None:
        v = ViewportConfig()
        assert v.width == 1920
        assert v.height == 1080
        assert v.device_scale_factor == 1.0
        assert v.is_mobile is False

    def test_fingerprint_all_none(self) -> None:
        f = FingerprintConfig()
        assert f.user_agent is None
        assert f.viewport is None
        assert f.locale is None

    def test_context_attach_defaults(self) -> None:
        c = ContextAttach(context_id="ctx-1")
        assert c.mode == "read_write"

    def test_context_attach_explicit_mode(self) -> None:
        c = ContextAttach(context_id="ctx-1", mode="read")
        assert c.mode == "read"
