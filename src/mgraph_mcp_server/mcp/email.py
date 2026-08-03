"""Email MCP tools: read and list messages from a mailbox via Microsoft Graph."""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from typing import Literal

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field, model_validator

from ..config import ConfigError, load_settings
from ..graph_client import GraphClient, GraphError

# Settings and the Graph client are built once at import time and reused across
# tool invocations so MSAL's in-memory token cache stays warm.
_settings = load_settings()
_client = GraphClient(_settings)


def _yesterday_start():
    """Midnight UTC of the previous day."""
    return datetime.combine(datetime.now(UTC).date() - timedelta(days=1), time.min, tzinfo=UTC)


def _today_end():
    """Last microsecond UTC of the current day."""
    return datetime.combine(datetime.now(UTC).date(), time.max, tzinfo=UTC)


class GetEmailsInRangeInput(BaseModel):
    """Input schema for :func:`get_emails_in_range`."""

    user_from: str = Field(
        min_length=1,
        description="Mailbox to read, as a user id or userPrincipalName (email).",
    )
    user_to: str | None = Field(
        default=None,
        description=(
            "Recipient to filter by, as a user id or userPrincipalName (email). "
            "If omitted, messages are returned regardless of recipient."
        ),
    )
    date_from: datetime = Field(
        default_factory=_yesterday_start,
        description="Start of the received-time range (inclusive), ISO 8601. Defaults to yesterday.",
    )
    date_to: datetime = Field(
        default_factory=_today_end,
        description="End of the received-time range (inclusive), ISO 8601. Defaults to today.",
    )
    sort: Literal["asc", "desc"] = Field(
        default="desc",
        description="Sort by received time: 'asc' oldest-first, 'desc' newest-first.",
    )
    cap: int = Field(
        default=10,
        ge=1,
        le=1000,
        description="Maximum number of messages to return.",
    )

    @model_validator(mode="after")
    def _check_range(self):
        if self.date_from > self.date_to:
            raise ValueError("date_from must not be after date_to.")
        return self


class ReadEmailInput(BaseModel):
    """Input schema for :func:`read_email`."""

    user: str = Field(
        min_length=1,
        description="Mailbox that owns the message (user id or userPrincipalName).",
    )
    message_id: str = Field(description="The Graph message id to retrieve.")


async def get_emails_in_range(params: GetEmailsInRangeInput):
    """Return up to ``cap`` messages received within a date range.

    Returns a list of message summaries (id, subject, sender, received time,
    read state, and a short body preview), sorted by received time per ``sort``.
    """
    try:
        return await _client.get_emails_in_range(
            user_from=params.user_from,
            user_to=params.user_to,
            date_from=params.date_from,
            date_to=params.date_to,
            sort=params.sort,
            cap=params.cap,
        )
    except (GraphError, ConfigError) as exc:
        raise ToolError(str(exc)) from exc


async def read_email(params: ReadEmailInput):
    """Return the full content of a single message.

    Returns the message including recipients and full body content.
    """
    try:
        return await _client.read_email(message_id=params.message_id, user=params.user)
    except (GraphError, ConfigError) as exc:
        raise ToolError(str(exc)) from exc


EMAIL_TOOLS = [get_emails_in_range, read_email]

