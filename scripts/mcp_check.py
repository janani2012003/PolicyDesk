"""Start the MCP server as a separate program, as an AI tool would, and call it."""

import asyncio
import os
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

ROOT = Path(__file__).resolve().parent.parent


async def run() -> None:
    database = Path(os.environ.get("DATABASE_PATH", ROOT / "var" / "policydesk.db"))
    server = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_server"],
        env={
            **os.environ,
            "PYTHONPATH": str(ROOT),
            "DATABASE_PATH": str(database),
            "MCP_USER_EMAIL": os.environ.get("MCP_USER_EMAIL", "asha@acme.example"),
        },
    )
    async with Client(server) as client:
        tools = (await client.list_tools()).tools
        print("tools:", ", ".join(t.name for t in tools))
        result = await client.call_tool("search_documents", {"query": "annual leave days"})
        first = getattr(result.content[0], "text", "")
        print(first.split("\n")[0][:120])


if __name__ == "__main__":
    asyncio.run(run())
