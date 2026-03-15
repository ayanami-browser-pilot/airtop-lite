"""Data models for the Airtop lite SDK."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Status mapping: Airtop API -> unified spec
# ---------------------------------------------------------------------------

_STATUS_MAP: dict[str, str] = {
    "running": "active",
    "created": "active",
    "awaiting_capacity": "active",
    "terminated": "closed",
    "error": "error",
    "timed_out": "error",
}


def map_status(airtop_status: str) -> str:
    """Map an Airtop session status to the unified status enum."""
    return _STATUS_MAP.get(airtop_status, airtop_status)


# ---------------------------------------------------------------------------
# Proxy configuration models
# ---------------------------------------------------------------------------


class ManagedProxyConfig(BaseModel):
    """Airtop managed proxy (country-targeted, optional sticky IP)."""

    country: str
    sticky: bool = True


class ProxyConfig(BaseModel):
    """Custom proxy with optional credentials."""

    server: str
    username: str | None = None
    password: str | None = None


# ---------------------------------------------------------------------------
# Other configuration models (interface compatibility)
# ---------------------------------------------------------------------------


class RecordingConfig(BaseModel):
    """Recording configuration placeholder."""

    enabled: bool = True


class ViewportConfig(BaseModel):
    """Browser viewport dimensions."""

    width: int = 1920
    height: int = 1080
    device_scale_factor: float = 1.0
    is_mobile: bool = False


class FingerprintConfig(BaseModel):
    """Browser fingerprint overrides."""

    user_agent: str | None = None
    viewport: ViewportConfig | None = None
    locale: str | None = None
    timezone: str | None = None
    webgl_vendor: str | None = None
    webgl_renderer: str | None = None
    platform: str | None = None


class ContextAttach(BaseModel):
    """Attach to an existing browser context."""

    context_id: str
    mode: str = "read_write"


# ---------------------------------------------------------------------------
# Session info
# ---------------------------------------------------------------------------


class SessionInfo(BaseModel):
    """Unified session information returned by all CRUD operations."""

    session_id: str
    cdp_url: str | None = None
    status: str = "active"
    created_at: datetime | None = None
    inspect_url: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    model_config = {"arbitrary_types_allowed": True}

    # Private -- not serialised, not part of equality.
    _delete_fn: Callable[[], None] | None = None

    def set_delete_fn(self, fn: Callable[[], None]) -> None:
        object.__setattr__(self, "_delete_fn", fn)

    # -- context-manager protocol ------------------------------------------

    def __enter__(self) -> SessionInfo:
        return self

    def __exit__(self, *_: object) -> None:
        if self._delete_fn is not None:
            self._delete_fn()
