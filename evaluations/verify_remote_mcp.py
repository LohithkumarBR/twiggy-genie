"""Read-only discovery and a rejected checkout check using a fresh eval user."""
import argparse
import asyncio
import json
import sys
import uuid

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

REQUIRED = {
    "search_restaurants", "get_menu", "add_to_cart", "view_cart",
    "preview_order", "place_order", "track_order", "cancel_order",
}


def unpack(result):
    if result.isError:
        raise RuntimeError(str(result.content))
    data = getattr(result, "structuredContent", None)
    if isinstance(data, dict):
        return data.get("result", data)
    for part in result.content:
        if getattr(part, "type", None) == "text":
            try:
                return json.loads(part.text)
            except ValueError:
                continue
    raise ValueError("Tool did not return a JSON object")


async def verify(base):
    profile = {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}
    url = base.rstrip("/")
    async with httpx.AsyncClient(timeout=90, follow_redirects=True) as client:
        r = await client.post(url + "/api/eval/token", json=profile)
        r.raise_for_status()
        token = r.json()["token"]
        print("PASS: Fresh eval token obtained (not printed)")
        initialize = {"jsonrpc": "2.0", "method": "initialize", "id": 1,
                      "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                                 "clientInfo": {"name": "twiggy-auth-check", "version": "1"}}}
        r = await client.post(url + "/mcp", json=initialize,
                              headers={"Accept": "application/json, text/event-stream"})
        if r.status_code not in (401, 403):
            raise RuntimeError(f"Unauthenticated MCP returned {r.status_code}, expected 401/403")
        print("PASS: Unauthenticated MCP rejected")
    async with httpx.AsyncClient(
        headers={"Authorization": f"Bearer {token}"},
        timeout=httpx.Timeout(90, read=180),
        follow_redirects=True,
    ) as client:
        async with streamable_http_client(url + "/mcp", http_client=client) as (read, write, _):
            async with ClientSession(read, write) as session:
                initialized = await session.initialize()
                print("PASS: MCP initialized:", initialized.serverInfo.name)
                listed = await session.list_tools()
                names = {t.name for t in listed.tools}
                missing = REQUIRED - names
                if missing:
                    raise RuntimeError(f"Missing contract tools: {sorted(missing)}")
                print("PASS: Required tools exposed:", ", ".join(sorted(REQUIRED)))
                if "get_user_profile" in names:
                    p = unpack(await session.call_tool("get_user_profile", {}))
                    assert p["diet"] == "veg" and "peanut" in p["allergens"]
                    print("PASS: Authenticated user profile restrictions")
                restaurants = unpack(await session.call_tool("search_restaurants", {
                    "city": "Bengaluru", "is_open": True, "max_price": 300,
                    "min_spice_level": 4, "max_eta_minutes": 30, "limit": 3,
                }))
                choices = restaurants.get("restaurants", [])
                if not choices:
                    print("No restaurant matched tight constraints; checking a broader safe menu")
                    restaurants = unpack(await session.call_tool("search_restaurants", {
                        "city": "Bengaluru", "is_open": True, "limit": 3,
                    }))
                    choices = restaurants.get("restaurants", [])
                    menu_filters = {"max_price": 500}
                else:
                    menu_filters = {"max_price": 300, "min_spice_level": 4, "max_eta_minutes": 30}
                assert choices, "No safe restaurant found"
                menu = unpack(await session.call_tool("get_menu", {
                    "restaurant_id": choices[0]["restaurant_id"], "limit": 5, **menu_filters,
                }))
                dishes = menu.get("dishes", [])
                assert dishes, "No dishes returned for safe restaurant"
                for dish in dishes:
                    assert dish["veg_type"] == "veg"
                    assert not ({"peanut", "peanuts"} & {str(a).lower() for a in dish["allergens"]})
                    assert dish["price"] <= menu_filters["max_price"]
                    if "max_eta_minutes" in menu_filters:
                        assert dish["eta_minutes"] <= menu_filters["max_eta_minutes"]
                        assert dish["spice_level"] >= menu_filters["min_spice_level"]
                print(f"PASS: Verified {len(dishes)} returned menu dishes")
                cart = unpack(await session.call_tool("view_cart", {}))
                assert not cart.get("items"), "Fresh user cart must be empty"
                print("PASS: New evaluation user's cart is empty")
                # No real order can be placed on this empty fresh user account.
                invalid = await session.call_tool("place_order", {
                    "confirmation_id": str(uuid.uuid4()), "confirmed": True,
                })
                if not invalid.isError:
                    value = unpack(invalid)
                    if not isinstance(value, dict) or not (
                        value.get("error") or value.get("success") is False
                    ):
                        raise RuntimeError("Invalid-confirmation call was not explicitly rejected")
                print("PASS: Checkout without a valid confirmation was rejected")
    print("Remote MCP smoke checks passed. No order was placed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="https://twiggy-genie-tc9y.onrender.com")
    args = parser.parse_args()
    try:
        asyncio.run(verify(args.base_url))
    except Exception as error:
        print("FAIL:", str(error), file=sys.stderr)
        sys.exit(1)
