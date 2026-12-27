from langgraph.graph import (
    StateGraph,
    START,
    END
)

from langgraph.prebuilt import (
    ToolNode,
    tools_condition
)

from langgraph.checkpoint.memory import InMemorySaver

from backend.app.agent.state import GenieState
from backend.app.agent.llm import get_llm
from backend.app.agent.mcp_client import get_mcp_tools
from backend.app.agent.nodes import create_agent_node

from backend.app.agent.confirmation import (
    human_confirmation_node,
    route_after_tools,
    route_after_confirmation,
    create_order_execution_node
)


ALLOWED_TOOLS = {
    "get_user_profile",
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "update_cart",
    "remove_from_cart",
    "clear_cart",
    "preview_order",
    "track_order",
    "get_order_history"
}


async def build_genie_agent(token: str):

    llm = get_llm()

    mcp_tools = await get_mcp_tools(token)

    tools_by_name = {
        tool.name: tool
        for tool in mcp_tools
    }

    # Tools accessible to Gemini
    tools = [
        tool for tool in mcp_tools
        if tool.name in ALLOWED_TOOLS
    ]

    # Restricted tool
    place_order_tool = tools_by_name["place_order"]

    llm_with_tools = llm.bind_tools(tools)

    workflow = StateGraph(GenieState)

    # Register nodes

    workflow.add_node(
        "agent",
        create_agent_node(llm_with_tools)
    )

    workflow.add_node(
        "tools",
        ToolNode(
            tools,
            handle_tool_errors=True
        )
    )

    workflow.add_node(
        "human_confirmation",
        human_confirmation_node
    )

    workflow.add_node(
        "execute_order",
        create_order_execution_node(
            place_order_tool
        )
    )

    # Start graph

    workflow.add_edge(
        START,
        "agent"
    )

    # LLM routing

    workflow.add_conditional_edges(
        "agent",
        tools_condition,
        {
            "tools": "tools",
            END: END
        }
    )

    # Tool result routing

    workflow.add_conditional_edges(
        "tools",
        route_after_tools,
        {
            "agent": "agent",
            "human_confirmation": "human_confirmation"
        }
    )

    # Human approval routing

    workflow.add_conditional_edges(
        "human_confirmation",
        route_after_confirmation,
        {
            "execute_order": "execute_order",
            END: END
        }
    )

    workflow.add_edge(
        "execute_order",
        END
    )

    memory = InMemorySaver()

    graph = workflow.compile(
        checkpointer=memory
    )

    return graph