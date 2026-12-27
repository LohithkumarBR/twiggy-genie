import asyncio
import httpx

from backend.app.agent.llm import get_llm

from backend.app.agent.mcp_client import (
    get_mcp_tools
)


BASE_URL = "http://127.0.0.1:8000"


async def main():

    # Test 1: Create user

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

    print("User created successfully")

    # Test 2: Initialize Gemini

    llm = get_llm()

    response = await llm.ainvoke(
        "Reply with: Genie is ready"
    )

    print("\nLLM response:")
    print(response.content)

    # Test 3: Load MCP tools

    tools = await get_mcp_tools(token)

    print(f"\nTotal MCP tools: {len(tools)}")

    for tool in tools:
        print(tool.name)

    # Test 4: Execute an MCP tool

    profile_tool = next(
        tool for tool in tools
        if tool.name == "get_user_profile"
    )

    result = await profile_tool.ainvoke({})

    print("\nUser profile:")
    print(result)

    # Test 5: Bind read-only tools to Gemini

    read_only_tools = [
        tool for tool in tools
        if tool.name in {
            "get_user_profile",
            "search_restaurants",
            "get_menu",
            "view_cart"
        }
    ]

    llm_with_tools = llm.bind_tools(read_only_tools)

    response = await llm_with_tools.ainvoke(
        "Use the search_restaurants tool to find "
        "open restaurants in Bengaluru."
    )

    print("\nLLM tool calls:")
    print(response.tool_calls)

    print("\nGenie integration test completed!")


if __name__ == "__main__":
    asyncio.run(main())