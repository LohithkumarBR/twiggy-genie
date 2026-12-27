import asyncio
import json
import httpx

from mcp import ClientSession

from mcp.client.streamable_http import (
    streamablehttp_client
)


BASE_URL = "http://127.0.0.1:8000"


async def call_tool(session, name, arguments=None):

    result = await session.call_tool(
        name,
        arguments=arguments or {}
    )

    if result.isError:
        raise RuntimeError(str(result.content))

    data = json.loads(result.content[0].text)

    print(f"\n{name}:")
    print(json.dumps(data, indent=2))

    return data


async def main():

    # Create a fresh user
    async with httpx.AsyncClient() as client:

        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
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

            # List available tools
            tools = await session.list_tools()

            print("\nAvailable tools:")

            for tool in tools.tools:
                print(tool.name)

            print(f"\nTotal tools: {len(tools.tools)}")

            # Test 1: Add dish
            await call_tool(
                session,
                "add_to_cart",
                {
                    "dish_id": "D0001",
                    "quantity": 1
                }
            )

            # Test 2: View cart
            await call_tool(
                session,
                "view_cart"
            )

            # Test 3: Preview order
            preview = await call_tool(
                session,
                "preview_order"
            )

            confirmation_id = preview["confirmation_id"]

            # Test 4: Obtain human confirmation
            answer = await asyncio.to_thread(
                input,
                "\nDo you confirm this order? (yes/no): "
            )

            if answer.strip().lower() != "yes":
                print("Order placement aborted.")
                return

            additional_confirmation = False

            if preview["requires_additional_confirmation"]:

                answer = await asyncio.to_thread(
                    input,
                    "Order exceeds Rs.2000. Confirm again? "
                    "(yes/no): "
                )

                if answer.strip().lower() != "yes":
                    print("Order placement aborted.")
                    return

                additional_confirmation = True

            # Test 5: Place order
            order = await call_tool(
                session,
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "confirmed": True,
                    "additional_confirmation": additional_confirmation
                }
            )

            order_id = order["order_id"]

            assert order["status"] == "placed"

            # Test 6: Verify cart is empty
            cart = await call_tool(
                session,
                "view_cart"
            )

            assert cart["total_items"] == 0

            # Test 7: Track order
            await call_tool(
                session,
                "track_order",
                {
                    "order_id": order_id
                }
            )

            # Test 8: Order history
            history = await call_tool(
                session,
                "get_order_history"
            )

            assert history["count"] == 1

            # Test 9: Cancel order
            cancelled = await call_tool(
                session,
                "cancel_order",
                {
                    "order_id": order_id
                }
            )

            assert cancelled["status"] == "cancelled"

            # Test 10: Verify cancellation
            tracked = await call_tool(
                session,
                "track_order",
                {
                    "order_id": order_id
                }
            )

            assert tracked["status"] == "cancelled"

            print("\nAll MCP order workflow tests passed!")


if __name__ == "__main__":
    asyncio.run(main())