"""Microsoft Graph API client."""

from __future__ import annotations

import time
from datetime import UTC

from azure.core.credentials import AccessToken
from msal.application import ConfidentialClientApplication
from msgraph.generated.users.item.messages.messages_request_builder import (
    MessagesRequestBuilder,
)
from msgraph.graph_service_client import GraphServiceClient

# The ".default" scope requests every application permission consented to for
# the app registration, as required by the client-credentials flow.
DEFAULT_SCOPE = "https://graph.microsoft.com/.default"


class GraphError(RuntimeError):
    """Raised when authentication fails or a Graph request cannot complete."""


class _MsalTokenCredential:
    """Adapts an MSAL confidential client to the azure-core credential protocol.

    The Graph SDK expects a credential exposing ``get_token``; this bridges to
    MSAL so tokens are acquired (and cached) by MSAL rather than azure-identity.
    """

    def __init__(self, settings):
        self._settings = settings
        # Built lazily on first use: constructing the MSAL app performs live
        # OIDC discovery, so we defer that network call until a token is needed.
        self._app = None

    def _get_app(self):
        if self._app is None:
            self._app = ConfidentialClientApplication(
                client_id=self._settings.client_id,
                authority=self._settings.authority,
                client_credential=self._settings.client_secret,
            )
        return self._app

    def get_token(self, *scopes, **kwargs):
        """Return an :class:`AccessToken` for the requested scopes.

        MSAL serves cached tokens when valid and only calls the token endpoint
        when a refresh is needed. Extra keyword arguments from the SDK (claims,
        enable_cae, ...) are accepted and ignored for the app-only flow.
        """
        requested = list(scopes) or [DEFAULT_SCOPE]
        result = self._get_app().acquire_token_for_client(scopes=requested)  # type: ignore[no-untyped-call]
        if "access_token" not in result:
            error = result.get("error", "unknown_error")
            description = result.get("error_description", "no description")
            raise GraphError(f"Token acquisition failed: {error}: {description}")
        # MSAL reports a relative lifetime; azure-core wants an absolute expiry.
        expires_on = int(time.time()) + int(result.get("expires_in", 0))
        return AccessToken(result["access_token"], expires_on)


class GraphClient:
    """Async wrapper over the Graph SDK's mail read operations."""

    def __init__(self, settings):
        self._settings = settings
        credential = _MsalTokenCredential(settings)
        # Scopes must match the client-credentials flow (".default").
        self._client = GraphServiceClient(credentials=credential, scopes=[DEFAULT_SCOPE])

    def _resolve_user(self, user):
        """Return the mailbox to operate on, or raise if none is given."""
        mailbox = (user or "").strip()
        if not mailbox:
            raise GraphError("A 'user' (mailbox id or userPrincipalName) is required.")
        return mailbox

    async def get_emails_in_range(self, user_from, user_to, date_from, date_to, sort, cap):
        """Return up to ``cap`` messages received within ``[date_from, date_to]``.

        Messages are ordered by received time, ascending when ``sort`` is
        ``"asc"`` and descending otherwise. Bodies are omitted to keep the
        payload small; use :meth:`read_email` for full content. When ``user_to``
        is falsy, messages are returned regardless of recipient.
        """
        # Graph caps $top at 1000; clamp to a sane range to avoid API errors.
        top = max(1, min(cap, 1000))
        mailbox = self._resolve_user(user_from)
        direction = "ASC" if sort == "asc" else "DESC"
        # Graph requires the $orderby property to also appear in $filter.
        filter_expr = (
            f"receivedDateTime ge {_graph_datetime(date_from)} "
            f"and receivedDateTime le {_graph_datetime(date_to)}"
        )
        if user_to:
            escaped_recipient = user_to.replace("'", "''")
            filter_expr += f" and toRecipients/any(r:r/emailAddress/address eq '{escaped_recipient}')"

        query = MessagesRequestBuilder.MessagesRequestBuilderGetQueryParameters(
            top=top,
            filter=filter_expr,
            orderby=[f"receivedDateTime {direction}"],
            select=[
                "id",
                "subject",
                "from",
                "receivedDateTime",
                "isRead",
                "bodyPreview",
            ],
        )
        config = MessagesRequestBuilder.MessagesRequestBuilderGetRequestConfiguration(
            query_parameters=query
        )

        response = await self._client.users.by_user_id(mailbox).messages.get(
            request_configuration=config
        )
        messages = response.value if response and response.value else []
        return [_serialize_message(message) for message in messages]

    async def read_email(self, message_id, user):
        """Return the full content of a single message by its id."""
        mailbox = self._resolve_user(user)
        message = (
            await self._client.users.by_user_id(mailbox).messages.by_message_id(message_id).get()
        )
        if message is None:
            raise GraphError(f"Message not found: {message_id}")
        return _serialize_message(message, include_body=True)


def _graph_datetime(value):
    """Format a datetime as the UTC ``...Z`` literal Graph's $filter expects.

    Naive datetimes are treated as already-UTC.
    """
    if value.tzinfo is not None:
        value = value.astimezone(UTC)
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


def _serialize_message(message, include_body=False):
    """Convert a Graph SDK message model into a plain JSON-serializable dict."""

    def _address(recipient):
        # Recipient models wrap an EmailAddress with name/address fields.
        email = recipient.email_address
        if email is None:
            return None
        return email.address

    received = message.received_date_time
    data = {
        "id": message.id,
        "subject": message.subject,
        "from": _address(message.from_) if message.from_ else None,
        # datetime is not JSON-serializable; emit ISO 8601 strings.
        "receivedDateTime": received.isoformat() if received else None,
        "isRead": getattr(message, "is_read", None),
    }
    if include_body:
        data["to"] = [
            addr
            for addr in (_address(r) for r in (message.to_recipients if message.to_recipients else []))
            if addr
        ]
        data["cc"] = [
            addr
            for addr in (_address(r) for r in (message.cc_recipients if message.cc_recipients else []))
            if addr
        ]
        body = message.body
        data["body"] = (
            {
                "contentType": body.content_type,
                "content": body.content,
            }
            if body
            else None
        )
    else:
        data["bodyPreview"] = message.body_preview
    return data
