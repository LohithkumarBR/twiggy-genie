import asyncio
import uuid
import json
import httpx

from langgraph.types import Command

from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    ToolMessage
)

from backend.app.agent.graph import build_genie_agent


BASE_URL = "http://127.0.0.1:8000"


async def create_test_user():

    async with httpx.AsyncClient() as client:

        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Bengaluru",
                "budget": 5000
            }
        )

        response.raise_for_status()

        return response.json()["token"]


def extract_text(content):

    if isinstance(content, str):
        return content

    if isinstance(content, list):

        text_parts = []

        for block in content:

            if isinstance(block, str):
                text_parts.append(block)

            elif isinstance(block, dict):

                if block.get("type") == "text":

                    text_parts.append(
                        block.get("text", "")
                    )

        return "\n".join(text_parts)

    return str(content)


async def stream_graph(graph, graph_input, config):

    async for event in graph.astream(
        graph_input,
        config=config,
        stream_mode="updates"
    ):

        for node_name, node_output in event.items():

            # Interrupts are handled separately
            if node_name == "__interrupt__":
                continue

            if not isinstance(node_output, dict):
                continue

            messages = node_output.get(
                "messages", []
            )

            for message in messages:

                if isinstance(message, AIMessage):

                    if message.tool_calls:

                        for call in message.tool_calls:

                            print(
                                f"\n[Tool Call] "
                                f"{call['name']}"
                            )

                            print(json.dumps(
                                call["args"],
                                indent=2
                            ))

                    else:

                        text = extract_text(
                            message.content
                        )

                        if text:
                            print(f"\nGenie: {text}")

                elif isinstance(message, ToolMessage):

                    print(
                        f"\n[Tool Result] "
                        f"{message.name}"
                    )

                    print(
                        extract_text(message.content)
                    )


async def handle_interrupts(graph, config):

    while True:

        snapshot = await graph.aget_state(config)

        pending_interrupts = [
            item
            for task in snapshot.tasks
            for item in task.interrupts
        ]

        if not pending_interrupts:
            break

        current_interrupt = pending_interrupts[0]

        details = current_interrupt.value

        print("\n" + "=" * 50)

        if details["type"] == "order_confirmation":

            print("ORDER CONFIRMATION")
            print("-" * 50)

            for item in details["items"]:

                print(
                    f"{item['dish_name']} "
                    f"x {item['quantity']} "
                    f"- Rs.{item['subtotal']}"
                )

            print("-" * 50)

            print(
                f"Total: Rs.{details['total_amount']}"
            )

            print(
                f"Expires at: {details['expires_at']}"
            )

        elif details["type"] == "high_value_confirmation":

            print("HIGH-VALUE ORDER CONFIRMATION")

            print(
                f"Order amount: "
                f"Rs.{details['total_amount']}"
            )
            
        elif details["type"] == "cancel_confirmation":

            print("ORDER CANCELLATION")

            print(
                f"Order ID: {details['order_id']}"
            )

            print(
                f"Status: {details['status']}"
            )

            print(
                f"Order amount: Rs.{details['total_amount']}"
            )

        print("\n" + details["message"])

        while True:

            answer = await asyncio.to_thread(
                input,
                "Confirm (yes/no): "
            )

            answer = answer.strip().lower()

            if answer in {"yes", "y"}:
                approved = True
                break

            if answer in {"no", "n"}:
                approved = False
                break

            print("Please enter yes or no.")

        # Resume the paused graph

        await stream_graph(
            graph,
            Command(resume=approved),
            config
        )


async def main():

    print("Initializing Twiggy Genie...")

    token = await create_test_user()

    graph = await build_genie_agent(token)

    thread_id = str(uuid.uuid4())

    config = {
        "configurable": {
            "thread_id": thread_id
        },
        "recursion_limit": 25
    }

    print("\nGenie is ready!")
    print("Type 'exit' to quit.")
    print("-" * 50)

    while True:

        user_input = await asyncio.to_thread(
            input,
            "\nYou: "
        )

        user_input = user_input.strip()

        if user_input.lower() in {"exit", "quit"}:

            print("\nGenie: Goodbye!")
            break

        if not user_input:
            continue

        try:

            await stream_graph(
                graph,
                {
                    "messages": [
                        HumanMessage(
                            content=user_input
                        )
                    ]
                },
                config
            )

            # Handle human approval if graph paused

            await handle_interrupts(
                graph,
                config
            )

        except Exception as exc:

            print(f"\nAgent error: {exc}")


if __name__ == "__main__":
    asyncio.run(main())