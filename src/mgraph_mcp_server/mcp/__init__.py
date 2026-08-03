from mcp.server.mcpserver import MCPServer

from .email import EMAIL_TOOLS

TOOLS = [*EMAIL_TOOLS]

mcp_server = MCPServer("mgraph-mcp-server")

for tool in TOOLS:
    mcp_server.tool()(tool)
