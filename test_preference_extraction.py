import asyncio

from langchain_core.messages import (
    SystemMessage,
    HumanMessage
)

from backend.app.agent.llm import get_llm

from backend.app.agent.preferences import (
    ConversationPreferences
)

from backend.app.agent.preference_extractor import (
    PREFERENCE_EXTRACTION_PROMPT
)

async def main():

    llm = get_llm()

    structured_llm = llm.with_structured_output(
        ConversationPreferences
    )

    test_cases = [
        "I am also allergic to milk.",

        "My total order budget is 200 rupees.",

        "I want completely non-spicy food.",

        "I only want Jain food.",

        "I am allergic to peanuts and dairy. "
        "My total budget is 300 rupees. "
        "I want non-spicy vegetarian food.",

        "Show me my cart."
    ]

    for text in test_cases:

        response = await structured_llm.ainvoke([
            SystemMessage(
                content=PREFERENCE_EXTRACTION_PROMPT
            ),
            HumanMessage(
                content=text
            )
        ])

        print("\nUser:", text)

        print(
            response.model_dump_json(
                indent=4
            )
        )

    print("\nPreference extraction test completed!")

if __name__ == "__main__":
    asyncio.run(main())