from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv(override=False)

class ConfigError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    tenant_id: str
    client_id: str
    client_secret: str
    http_host: str
    http_port: int

    @property
    def authority(self):
        return f"https://login.microsoftonline.com/{self.tenant_id}"


def _require(name):
    """Return a required environment variable or raise ``ConfigError``."""
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigError(f"Missing required environment variable: {name}")
    return value


def _port(name, default):
    """Return an integer port from the environment, or ``default`` if unset."""
    value = os.environ.get(name, "").strip()
    if not value:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer, got: {value!r}") from exc


def load_settings():
    return Settings(
        tenant_id=_require("TENANT_ID"),
        client_id=_require("CLIENT_ID"),
        client_secret=_require("CLIENT_SECRET"),
        http_host=os.environ.get("MCP_HTTP_HOST", "127.0.0.1").strip() or "127.0.0.1",
        http_port=_port("MCP_HTTP_PORT", 8000),
    )
