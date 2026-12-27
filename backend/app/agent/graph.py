from langgraph.graph import (
    StateGraph,
    START,
    END
)

from langgraph.prebuilt import tools_condition

from langgraph.checkpoint.memory import InMemorySaver

from backend.app.agent.state import GenieState

from backend.app.agent.llm import get_llm

from backend.app.agent.mcp_client import get_mcp_tools

from backend.app.agent.nodes import (
    create_agent_node,
    create_final_response_node
)

from backend.app.agent.preference_extractor import (
    create_preference_node
)

from backend.app.agent.guarded_tools import (
    create_guarded_tool_node
)

from backend.app.agent.confirmation import (
    human_confirmation_node,
    route_after_tools,
    route_after_confirmation,
    create_order_execution_node
)

from backend.app.agent.cancellation import (
    create_cancellation_request_tool,
    cancellation_confirmation_node,
    route_after_cancellation,
    create_cancellation_execution_node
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

    tools = [
        tool for tool in mcp_tools
        if tool.name in ALLOWED_TOOLS
    ]

    profile_tool = tools_by_name[
        "get_user_profile"
    ]

    place_order_tool = tools_by_name[
        "place_order"
    ]

    cancellation_request_tool = (
        create_cancellation_request_tool(
            tools_by_name["track_order"]
        )
    )

    tools.append(cancellation_request_tool)

    cancel_order_tool = tools_by_name["cancel_order"]

    llm_with_tools = llm.bind_tools(tools)

    workflow = StateGraph(GenieState)

    workflow.add_node(
        "final_response",
        create_final_response_node(llm)
    )

    workflow.add_node(
        "cancellation_confirmation",
        cancellation_confirmation_node
    )

    workflow.add_node(
        "execute_cancellation",
        create_cancellation_execution_node(
            cancel_order_tool
        )
    )

    # Preference extraction node

    workflow.add_node(
        "preferences",
        create_preference_node(
            llm,
            profile_tool
        )
    )

    # Agent reasoning node

    workflow.add_node(
        "agent",
        create_agent_node(llm_with_tools)
    )

    # Custom guarded tool execution node

    workflow.add_node(
        "tools",
        create_guarded_tool_node(tools)
    )

    # Human approval node

    workflow.add_node(
        "human_confirmation",
        human_confirmation_node
    )

    # Restricted order execution node

    workflow.add_node(
        "execute_order",
        create_order_execution_node(
            place_order_tool
        )
    )

    # Start with preference extraction

    workflow.add_edge(
        START,
        "preferences"
    )

    workflow.add_edge(
        "preferences",
        "agent"
    )

    workflow.add_conditional_edges(
        "agent",
        tools_condition,
        {
            "tools": "tools",
            END: END
        }
    )

    workflow.add_conditional_edges(
        "tools",
        route_after_tools,
        {
            "agent": "agent",
            "human_confirmation": "human_confirmation",
            "final_response": "final_response",
            "cancellation_confirmation": (
                "cancellation_confirmation"
            )
        }
    )

    workflow.add_conditional_edges(
        "cancellation_confirmation",
        route_after_cancellation,
        {
            "execute_cancellation": "execute_cancellation",
            END: END
        }
    )

    workflow.add_edge(
        "execute_cancellation",
        END
    )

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

    workflow.add_edge(
        "final_response",
        END
    )


    memory = InMemorySaver()

    return workflow.compile(
        checkpointer=memory
    )