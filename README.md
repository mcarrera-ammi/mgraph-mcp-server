# mgraph-mcp-server

MCP server exposing Microsoft Graph operations.

## Tools

| Tool | Arguments | Returns |
| --- | --- | --- |
| `get_last_n_emails` | `user` (mailbox id or UPN), `count` (default 10, 1-1000) | Newest-first message summaries |
| `read_email` | `user` (mailbox id or UPN), `message_id` | Full message with recipients and body |

## Prerequisites

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/)
- An Entra (Azure AD) app registration with the **application** permission

## Configuration

Check `.env.example` for configuration options

## Install

```bash
uv sync
```

## Run

```bash
uv run mgraph-mcp-server
```
