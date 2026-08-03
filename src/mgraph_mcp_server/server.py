"""MCP server exposing Microsoft Graph mail read operations."""

from __future__ import annotations

import logging

from .config import load_settings
from .logging import init_logger
from .mcp import mcp_server


def main():
    init_logger()
    settings = load_settings()
    logging.getLogger(__name__).info(
        "Server listening on http://%s:%d", settings.http_host, settings.http_port
    )
    mcp_server.run(transport="streamable-http", host=settings.http_host, port=settings.http_port)


if __name__ == "__main__":
    main()
