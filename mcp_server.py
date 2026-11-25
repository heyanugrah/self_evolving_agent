"""
Optional entrypoint to run the dynamically populated FastMCP server
so external MCP clients (Claude Desktop, Cursor, etc.) can invoke
the tools your agent has learned.
"""
from mcp_registry import load_existing_tools, mcp

if __name__ == "__main__":
    load_existing_tools()
    # Runs over stdio by default; change to mcp.run(transport="sse") for HTTP/SSE
    mcp.run()
