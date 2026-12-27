import asyncio
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import (
    streamablehttp_client
)


BASE_URL = "http://127.0.0.1:8000"


async def main():

    # Create a fresh test user
    async with httpx.AsyncClient() as client:

        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json={
                "diet": "jain",
                "allergens": ["milk"],
                "city": "Mysuru",
                "budget": 1000
            }
        )

        response.raise_for_status()

        token = response.json()["token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamablehttp_client(
        f"{BASE_URL}/mcp/",
        headers=headers
    ) as (read_stream, write_stream, _):

        async with ClientSession(
            read_stream,
            write_stream
        ) as session:

            await session.initialize()

            print("MCP authenticated successfully!")

            tools = await session.list_tools()

            print("\nAvailable tools:")

            for tool in tools.tools:
                print(tool.name)

            result = await session.call_tool(
                "get_user_profile",
                arguments={}
            )

            print("\nUser profile:")

            for content in result.content:
                print(content)


if __name__ == "__main__":
    asyncio.run(main())