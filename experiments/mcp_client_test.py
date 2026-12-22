from fastmcp import Client
from pathlib import Path
import asyncio


def format_tool_response(response):
    parts = []
    for item in response.content:
        if item.type == "text":
            parts.append(str(item.text))
    return "".join(parts)


async def main():
    async with Client(
        Path("mcp_servers/knowledgeBase/knowledgeBaseServer.py")
    ) as client:
        tools = await client.list_tools()
        print(tools)
        response = await client.call_tool(
            "search_knowledge_base", {"query": "company policy"}
        )
        print(format_tool_response(response))


asyncio.run(main())
