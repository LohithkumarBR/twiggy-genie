from langchain_mcp_adapters.client import (
    MultiServerMCPClient
)

from backend.app.agent.config import MCP_SERVER_URL


def get_mcp_client(token: str):

    client = MultiServerMCPClient(
        {
            "twiggy_genie": {
                "transport": "streamable_http",
                "url": MCP_SERVER_URL,
                "headers": {
                    "Authorization": f"Bearer {token}"
                }
            }
        }
    )

    return client


async def get_mcp_tools(token: str):

    client = get_mcp_client(token)

    tools = await client.get_tools()

    return tools