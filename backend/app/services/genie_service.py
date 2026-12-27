import json
import logging
from backend.app.agent.usage import UsageTracker

from langchain_core.messages import (
    AIMessage,
    ToolMessage
)

from backend.app.agent.confirmation import (
    parse_tool_result
)

from backend.app.agent.mcp_client import (
    get_mcp_tools
)


logger = logging.getLogger(__name__)


def create_sse_event(
    event_type: str,
    data: dict
):

    payload = json.dumps(
        data,
        ensure_ascii=False,
        default=str
    )

    return (
        f"event: {event_type}\n"
        f"data: {payload}\n\n"
    )


def extract_text(content):

    if isinstance(content, str):
        return content

    if isinstance(content, list):

        parts = []

        for block in content:

            if isinstance(block, str):

                parts.append(block)

            elif isinstance(block, dict):

                if block.get("type") == "text":

                    parts.append(
                        block.get("text", "")
                    )

        return "\n".join(parts)

    return str(content)


async def get_pending_interrupts(session):

    snapshot = await session.graph.aget_state(
        session.config
    )

    return [
        item
        for task in snapshot.tasks
        for item in task.interrupts
    ]


async def stream_genie(
    session,
    graph_input,
    token: str,
    expected_interrupt_id: str | None = None
):

    async with session.lock:

        try:

            pending = await get_pending_interrupts(
                session
            )

            # Prevent normal messages during approval

            if expected_interrupt_id is None:

                if pending:

                    yield create_sse_event(
                        "error",
                        {
                            "message": (
                                "Please respond to the "
                                "pending confirmation first."
                            )
                        }
                    )

                    yield create_sse_event(
                        "confirmation_required",
                        {
                            "interrupt_id": pending[0].id,
                            **pending[0].value
                        }
                    )

                    return

            # Validate confirmation against current interrupt

            else:

                if (
                    not pending
                    or pending[0].id
                    != expected_interrupt_id
                ):

                    yield create_sse_event(
                        "error",
                        {
                            "message": (
                                "Confirmation is invalid "
                                "or no longer pending."
                            )
                        }
                    )

                    return

            yield create_sse_event(
                "start",
                {
                    "session_id": session.session_id
                }
            )

            usage = UsageTracker()
            config = {**session.config, "callbacks": [*(session.config.get("callbacks") or []), usage]}
            async for event in session.graph.astream(
                graph_input,
                config=config,
                stream_mode="updates"
            ):

                for node_name, node_output in (
                    event.items()
                ):

                    if node_name == "__interrupt__":
                        continue

                    if not isinstance(node_output, dict):
                        continue

                    # Stream effective preferences

                    if "effective_preferences" in node_output:

                        yield create_sse_event(
                            "preferences",
                            node_output[
                                "effective_preferences"
                            ]
                        )

                    messages = node_output.get(
                        "messages", []
                    )

                    for message in messages:

                        if isinstance(message, AIMessage):

                            if message.tool_calls:

                                for call in message.tool_calls:

                                    yield create_sse_event(
                                        "tool_call",
                                        {
                                            "name": call["name"],
                                            "arguments": call["args"],
                                            "tool_call_id": call["id"]
                                        }
                                    )

                            else:

                                text = extract_text(
                                    message.content
                                )

                                if text:

                                    yield create_sse_event(
                                        "message",
                                        {
                                            "content": text
                                        }
                                    )

                        elif isinstance(message, ToolMessage):

                            try:

                                result = parse_tool_result(
                                    message.content
                                )

                            except (ValueError, TypeError):

                                result = extract_text(
                                    message.content
                                )

                            yield create_sse_event(
                                "tool_result",
                                {
                                    "name": message.name,
                                    "result": result,
                                    "status": message.status
                                }
                            )

            # Check for HITL interruptions

            pending = await get_pending_interrupts(
                session
            )

            if pending:

                current = pending[0]

                yield create_sse_event(
                    "confirmation_required",
                    {
                        "interrupt_id": current.id,
                        **current.value
                    }
                )

            # Fetch authoritative cart for frontend

            try:

                tools = await get_mcp_tools(token)

                view_cart = next(
                    tool
                    for tool in tools
                    if tool.name == "view_cart"
                )

                result = await view_cart.ainvoke({})

                cart = parse_tool_result(result)

                snapshot = await session.graph.aget_state(
                    session.config
                )

                preferences = snapshot.values.get(
                    "effective_preferences", {}
                )

                if "budget" in preferences:

                    cart["effective_budget"] = (
                        preferences["budget"]
                    )

                    cart["remaining_budget"] = (
                        preferences["budget"]
                        - cart["total_amount"]
                    )

                yield create_sse_event(
                    "cart",
                    cart
                )

            except Exception:

                logger.exception(
                    "Could not refresh cart"
                )

                yield create_sse_event(
                    "warning",
                    {
                        "message": (
                            "Cart refresh failed."
                        )
                    }
                )

            yield create_sse_event("usage", usage.snapshot())

            yield create_sse_event(
                "done",
                {
                    "session_id": session.session_id,
                    "awaiting_confirmation": bool(pending)
                }
            )

        except Exception:

            logger.exception(
                "Genie streaming error"
            )

            yield create_sse_event(
                "error",
                {
                    "message": (
                        "Genie could not complete "
                        "your request. Please try again."
                    )
                }
            )