import json

from langgraph.types import interrupt

from langchain_core.messages import (
    AIMessage,
    ToolMessage
)

from backend.app.agent.state import GenieState


def parse_tool_result(content):

    if isinstance(content, dict):
        return content

    if isinstance(content, str):
        return json.loads(content)

    if isinstance(content, list):

        for block in content:

            if isinstance(block, dict):

                if block.get("type") == "text":

                    try:
                        data = json.loads(
                            block["text"]
                        )

                        if isinstance(data, dict):
                            return data

                    except (ValueError, KeyError):
                        continue

    raise ValueError("Invalid tool response")


def get_latest_order_preview(state: GenieState):

    # Inspect only the latest batch of tool results
    for message in reversed(state["messages"]):

        if not isinstance(message, ToolMessage):
            break

        if message.name != "preview_order":
            continue

        if getattr(message, "status", None) == "error":
            continue

        try:

            preview = parse_tool_result(
                message.content
            )

        except ValueError:
            continue

        required_fields = {
            "confirmation_id",
            "items",
            "total_amount",
            "requires_additional_confirmation",
            "expires_at"
        }

        if required_fields.issubset(preview):
            return preview

    return None


def route_after_tools(state: GenieState):

    from backend.app.agent.cancellation import (
        get_cancellation_request
    )

    if get_latest_order_preview(state) is not None:

        return "human_confirmation"

    if get_cancellation_request(state) is not None:

        return "cancellation_confirmation"

    if state.get("force_final_response", False):

        return "final_response"

    return "agent"

def human_confirmation_node(state: GenieState):

    preview = get_latest_order_preview(state)

    if preview is None:

        return {
            "pending_order": None,
            "order_confirmed": False,
            "additional_confirmation": False
        }

    # First confirmation
    approval = interrupt({
        "type": "order_confirmation",
        "message": "Do you confirm this order?",
        "items": preview["items"],
        "total_amount": preview["total_amount"],
        "expires_at": preview["expires_at"]
    })

    if approval is not True:

        return {
            "pending_order": None,
            "order_confirmed": False,
            "additional_confirmation": False,
            "messages": [
                AIMessage(
                    content=(
                        "Order placement declined. "
                        "Your cart remains unchanged."
                    )
                )
            ]
        }

    additional_confirmation = False

    # Second confirmation for high-value orders
    if preview["requires_additional_confirmation"]:

        second_approval = interrupt({
            "type": "high_value_confirmation",
            "message": (
                "Your order exceeds Rs.2000. "
                "Do you want to confirm again?"
            ),
            "total_amount": preview["total_amount"]
        })

        if second_approval is not True:

            return {
                "pending_order": None,
                "order_confirmed": False,
                "additional_confirmation": False,
                "messages": [
                    AIMessage(
                        content=(
                            "High-value order declined. "
                            "Your cart remains unchanged."
                        )
                    )
                ]
            }

        additional_confirmation = True

    return {
        "pending_order": preview,
        "order_confirmed": True,
        "additional_confirmation": additional_confirmation
    }


def route_after_confirmation(state: GenieState):

    if (
        state.get("order_confirmed") is True
        and state.get("pending_order") is not None
    ):
        return "execute_order"

    return "__end__"


def create_order_execution_node(place_order_tool):

    async def execute_order_node(state: GenieState):

        preview = state.get("pending_order")

        if (
            not preview
            or state.get("order_confirmed") is not True
        ):

            return {
                "messages": [
                    AIMessage(
                        content="Order confirmation is required."
                    )
                ]
            }

        try:

            from backend.app.agent.guarded_tools import (
                validate_cart_preferences
            )

            from backend.app.agent.preferences import (
                EffectivePreferences
            )

            preferences = EffectivePreferences(
                **state["effective_preferences"]
            )

            validate_cart_preferences(
                user_id=state["saved_profile"]["user_id"],
                preferences=preferences
            )

            result = await place_order_tool.ainvoke({
                "confirmation_id": preview["confirmation_id"],
                "confirmed": True,
                "additional_confirmation": (
                    state.get(
                        "additional_confirmation",
                        False
                    )
                )
            })

            order = parse_tool_result(result)

            if (
                not order.get("order_id")
                or order.get("status") != "placed"
            ):

                raise ValueError(
                    "Order placement could not be verified"
                )

            response = (
                "Your order has been placed successfully!\n\n"
                f"Order ID: {order['order_id']}\n"
                f"Total amount: Rs.{order['total_amount']}\n"
                f"Status: {order['status']}\n\n"
                "You can now track your order."
            )

        except Exception as exc:

            print(f"[Order execution error] {exc}")

            response = (
                "I could not verify successful order placement. "
                "Please check your order history before retrying."
            )

        return {
            "pending_order": None,
            "order_confirmed": False,
            "additional_confirmation": False,
            "messages": [
                AIMessage(content=response)
            ]
        }

    return execute_order_node