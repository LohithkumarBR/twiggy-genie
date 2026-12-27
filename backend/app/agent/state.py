from langgraph.graph import MessagesState
from typing import Any


class GenieState(MessagesState):

    pending_order: dict[str, Any] | None

    order_confirmed: bool

    additional_confirmation: bool