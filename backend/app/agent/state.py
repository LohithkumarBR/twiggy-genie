from langgraph.graph import MessagesState
from typing import Any

class GenieState(MessagesState):

    # User preferences
    saved_profile: dict[str, Any]

    conversation_preferences: dict[str, Any]

    effective_preferences: dict[str, Any]

    # Human-in-the-loop
    pending_order: dict[str, Any] | None

    order_confirmed: bool

    additional_confirmation: bool

    tool_rounds: int

    tool_call_cache: dict[str, Any]

    force_final_response: bool

    restriction_notices: list[str]

    pending_cancellation: dict[str, Any] | None

    cancellation_approved: bool