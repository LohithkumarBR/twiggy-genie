import asyncio
import json
import httpx


BASE_URL = "http://127.0.0.1:8000"


async def consume_stream(
    client,
    endpoint,
    payload
):

    pending_confirmation = None

    event_type = None

    async with client.stream(
        "POST",
        endpoint,
        json=payload,
        timeout=180.0
    ) as response:

        response.raise_for_status()

        async for line in response.aiter_lines():

            if line.startswith("event:"):

                event_type = line[6:].strip()

            elif line.startswith("data:"):

                data = json.loads(
                    line[5:].strip()
                )

                if event_type == "message":

                    print(
                        "\nGenie:",
                        data["content"]
                    )

                elif event_type == "tool_call":

                    print(
                        "\n[Tool Call]",
                        data["name"]
                    )

                    print(data["arguments"])

                elif event_type == "tool_result":

                    print(
                        "[Tool Result]",
                        data["name"]
                    )

                    print(
                        json.dumps(
                            data["result"],
                            indent=2
                        )
                    )

                elif event_type == "cart":

                    print("\n[Cart]")

                    print(
                        json.dumps(data, indent=2)
                    )

                elif event_type == "preferences":

                    print(
                        "\n[Preferences]",
                        data
                    )

                elif event_type == "confirmation_required":

                    pending_confirmation = data

                elif event_type in {
                    "error", "warning"
                }:

                    print(
                        f"\n[{event_type}]",
                        data
                    )

    return pending_confirmation


async def main():

    async with httpx.AsyncClient(
        base_url=BASE_URL
    ) as client:

        # Create evaluation user

        response = await client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Bengaluru",
                "budget": 500
            }
        )

        response.raise_for_status()

        token = response.json()["token"]

        client.headers.update({
            "Authorization": f"Bearer {token}"
        })

        # Create conversation session

        response = await client.post(
            "/api/genie/session",
            timeout=60.0
        )

        response.raise_for_status()

        session_id = response.json()["session_id"]

        print("Session created:", session_id)

        print("\nGenie Streaming API is ready!")

        print("Type exit to quit.")

        while True:

            message = await asyncio.to_thread(
                input,
                "\nYou: "
            )

            if message.strip().lower() == "exit":
                break

            if not message.strip():
                continue

            pending = await consume_stream(
                client,
                "/api/genie/chat",
                {
                    "session_id": session_id,
                    "message": message
                }
            )

            # Handle order and cancellation approval

            while pending:

                print("\nCONFIRMATION REQUIRED")

                print(
                    json.dumps(
                        pending,
                        indent=2
                    )
                )

                while True:

                    answer = await asyncio.to_thread(
                        input,
                        "Confirm (yes/no): "
                    )

                    answer = answer.strip().lower()

                    if answer in {
                        "yes", "y", "no", "n"
                    }:
                        break

                pending = await consume_stream(
                    client,
                    "/api/genie/confirm",
                    {
                        "session_id": session_id,
                        "interrupt_id": pending[
                            "interrupt_id"
                        ],
                        "approved": answer in {
                            "yes", "y"
                        }
                    }
                )


if __name__ == "__main__":

    asyncio.run(main())