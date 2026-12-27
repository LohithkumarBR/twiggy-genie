from langgraph.types import interrupt

from langchain_core.messages import (
    AIMessage,
    ToolMessage
)

from langchain_core.tools import StructuredTool

from backend.app.agent.confirmation import (
    parse_tool_result
)


def create_cancellation_request_tool(track_order_tool):

    async def request_cancellation(order_id: str) -> dict:
        """Retrieve an order for cancellation approval."""

        result = await track_order_tool.ainvoke({
            "order_id": order_id
        })

        order = parse_tool_result(result)

        if order.get("can_cancel") is not True:

            raise ValueError(
                "This order cannot be cancelled "
                "at its current stage."
            )

        return {
            "order_id": order["order_id"],
            "status": order["status"],
            "total_amount": order["total_amount"],
            "can_cancel": True
        }

    return StructuredTool.from_function(
        coroutine=request_cancellation,
        name="request_cancellation",
        description=(
            "Request cancellation of an existing order. "
            "Requires a valid order ID. "
            "Does not cancel the order directly."
        )
    )


def get_cancellation_request(state):

    for message in reversed(state["messages"]):

        if not isinstance(message, ToolMessage):
            break

        if message.name != "request_cancellation":
            continue

        if message.status == "error":
            continue

        try:

            result = parse_tool_result(
                message.content
            )

            if (
                result.get("can_cancel") is True
                and result.get("order_id")
            ):
                return result

        except ValueError:
            continue

    return None


def cancellation_confirmation_node(state):

    order = get_cancellation_request(state)

    if not order:

        return {
            "pending_cancellation": None,
            "cancellation_approved": False
        }

    approved = interrupt({
        "type": "cancel_confirmation",
        "message": "Do you confirm order cancellation?",
        "order_id": order["order_id"],
        "total_amount": order["total_amount"],
        "status": order["status"]
    })

    if approved is not True:

        return {
            "pending_cancellation": None,
            "cancellation_approved": False,
            "messages": [
                AIMessage(
                    content="Cancellation declined. "
                            "Your order remains active."
                )
            ]
        }

    return {
        "pending_cancellation": order,
        "cancellation_approved": True
    }


def route_after_cancellation(state):

    if (
        state.get("cancellation_approved") is True
        and state.get("pending_cancellation")
    ):
        return "execute_cancellation"

    return "__end__"


def create_cancellation_execution_node(cancel_order_tool):

    async def execute_cancellation(state):

        order = state.get("pending_cancellation")

        if (
            not order
            or state.get("cancellation_approved") is not True
        ):

            return {
                "messages": [
                    AIMessage(
                        content="Cancellation approval required."
                    )
                ]
            }

        try:

            result = await cancel_order_tool.ainvoke({
                "order_id": order["order_id"]
            })

            data = parse_tool_result(result)

            if (
                data.get("status") != "cancelled"
                or data.get("order_id") != order["order_id"]
            ):
                raise ValueError(
                    "Cancellation could not be verified"
                )

            response = (
                "Your order has been cancelled successfully.\n"
                f"Order ID: {data['order_id']}"
            )

        except Exception as exc:

            print(f"[Cancellation Error] {exc}")

            response = (
                "Cancellation could not be completed "
                "or verified. Please track your order "
                "to check its current status."
            )

        return {
            "pending_cancellation": None,
            "cancellation_approved": False,
            "messages": [
                AIMessage(content=response)
            ]
        }

    return execute_cancellation