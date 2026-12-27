import asyncio
import json
import httpx

from mcp import ClientSession

from mcp.client.streamable_http import (
    streamablehttp_client
)


BASE_URL = "http://127.0.0.1:8000"


def parse_result(result):

    if result.isError:
        raise RuntimeError(str(result.content))

    return json.loads(result.content[0].text)


async def call_tool(session, name, arguments=None):

    result = await session.call_tool(
        "add_to_cart",
        arguments={
            "dish_id": "D0001",
            "quantity": -1
        }
    )

    print(result.isError)
    print(result.content)

    assert result.isError


async def main():

    # Create a fresh test user
    async with httpx.AsyncClient() as client:

        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanuts"],
                "city": "Bengaluru",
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

            print("MCP connected successfully!")

            tools = await session.list_tools()

            print("\nAvailable tools:")

            for tool in tools.tools:
                print(tool.name)

            # Test 1: Empty cart
            cart = await call_tool(
                session,
                "view_cart"
            )

            assert cart["total_items"] == 0

            # Test 2: Add dish
            result = await call_tool(
                session,
                "add_to_cart",
                {
                    "dish_id": "D0001",
                    "quantity": 1
                }
            )

            assert result["cart"]["total_items"] == 1

            # Test 3: View cart
            await call_tool(
                session,
                "view_cart"
            )

            # Test 4: Update quantity
            result = await call_tool(
                session,
                "update_cart",
                {
                    "dish_id": "D0001",
                    "quantity": 2
                }
            )

            assert result["cart"]["total_items"] == 2

            # Test 5: Remove dish
            result = await call_tool(
                session,
                "remove_from_cart",
                {
                    "dish_id": "D0001"
                }
            )

            assert result["cart"]["total_items"] == 0

            # Test 6: Add again
            await call_tool(
                session,
                "add_to_cart",
                {
                    "dish_id": "D0001",
                    "quantity": 1
                }
            )

            # Test 7: Clear cart
            result = await call_tool(
                session,
                "clear_cart"
            )

            assert result["cart"]["total_items"] == 0
            assert result["cart"]["total_amount"] == 0

            print("\nAll cart management tests passed!")


if __name__ == "__main__":
    asyncio.run(main())