# Project Overview
Python MCP (Model Context Protocol) server that exposes tools/resources for interacting with the Microsoft Graph API (e.g. users, mail, calendar, files, Teams — adjust to actual scope). Agents working in this repo should treat it as a server package, not a script collection: changes must keep the MCP server runnable and its tool schemas valid.
# Tech Stack
Python 3.11+
MCP server SDK (mcp Python package)
Microsoft Graph API via msgraph-sdk 
Auth: MSAL (msal package) for OAuth2 / client credentials
pydantic for request/response models and tool input schemas
# Coding Style
Follow PEP 8 (https://peps.python.org/pep-0008/) strictly: 4-space tab indentation, snake_case for functions/variables, PascalCase for classes, UPPER_SNAKE_CASE for constants, max line length 99.
Prefer f-strings over .format() or %.
One import per line; group as stdlib / third-party / local, separated by a blank line (isort-compatible ordering).
Format with black and lint with ruff.
Use built-in Python logging library.
# Comment Policy
Do not write comments that restate what the code already says.
Only comment on things that are not obvious from reading the code: non-obvious business logic, Graph API quirks, workarounds for API limitations, rate-limit handling, or why a particular auth flow was chosen.
Keep comments short — one line where possible. No comment blocks, no restating parameter names, no "step 1 / step 2" narration.
Docstrings are fine and expected for public functions/classes exposed as MCP tools (short summary + args/returns), but keep them concise — no filler.
Never leave commented-out code in commits.
# MCP-Specific Conventions
Every tool exposed to the MCP server must have:
A clear name and one-line description.
A pydantic input schema — no bare dict inputs.
Explicit error handling that returns MCP-compliant error responses rather than raising unhandled exceptions across the tool boundary.
