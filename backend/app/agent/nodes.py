from langchain_core.messages import SystemMessage

from backend.app.agent.state import GenieState
from backend.app.agent.prompts import GENIE_SYSTEM_PROMPT


def create_agent_node(llm_with_tools):

    async def agent_node(state: GenieState):

        messages = [
            SystemMessage(
                content=GENIE_SYSTEM_PROMPT
            ),
            *state["messages"]
        ]

        response = await llm_with_tools.ainvoke(
            messages
        )

        return {
            "messages": [response]
        }

    return agent_node