"""The MCP server offers read-only tools with the user's access rights."""

import asyncio

import pytest
from mcp import Client

from app.mcp_server import build_server


def call(server, name, arguments):
    async def run():
        async with Client(server) as client:
            names = {t.name for t in (await client.list_tools()).tools}
            result = await client.call_tool(name, arguments)
            return names, result.content[0].text

    return asyncio.run(run())


@pytest.mark.req("FR-11")
def test_only_read_tools_are_offered(services, users):
    names, text = call(
        build_server(services, users["asha"]),
        "search_documents",
        {"query": "annual leave days"},
    )
    assert names == {"search_documents", "list_my_tickets"}
    assert "24 days" in text


@pytest.mark.req("FR-02")
def test_mcp_keeps_access_rights(services, users):
    _, text = call(
        build_server(services, users["asha"]),
        "search_documents",
        {"query": "vendor payment approval limit"},
    )
    assert "500000" not in text
