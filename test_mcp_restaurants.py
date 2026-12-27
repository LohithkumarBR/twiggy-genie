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


async def main():

    async with httpx.AsyncClient() as client:

        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Bengaluru",
                "budget": 500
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

            # List tools
            tools = await session.list_tools()

            print("\nAvailable tools:")

            for tool in tools.tools:
                print(tool.name)

            # Search restaurants
            result = await session.call_tool(
                "search_restaurants",
                arguments={
                    "city": "Bengaluru",
                    "is_open": True,
                    "rating_min": 4.0,
                    "limit": 5
                }
            )

            restaurants = parse_result(result)

            print("\nRestaurant search results:")

            print(json.dumps(
                restaurants,
                indent=2
            ))

            if not restaurants["restaurants"]:
                print("No matching restaurants found")
                return

            restaurant_id = restaurants[
                "restaurants"
            ][0]["restaurant_id"]

            # Get restaurant menu
            result = await session.call_tool(
                "get_menu",
                arguments={
                    "restaurant_id": restaurant_id,
                    "max_price": 400,
                    "max_spice_level": 2,
                    "limit": 10
                }
            )

            menu = parse_result(result)

            print("\nMenu results:")

            print(json.dumps(menu, indent=2))

            # Validate returned dishes
            for dish in menu["dishes"]:

                assert dish["veg_type"] == "veg"
                assert dish["price"] <= 400
                assert dish["spice_level"] <= 2

                assert not {
                    "peanut", "peanuts"
                }.intersection(dish["allergens"] or [])

            if menu["dishes"]:
                print("\nAll returned dishes passed validation!")
            else:
                print("\nNo matching dishes. Try another restaurant.")


if __name__ == "__main__":
    asyncio.run(main())