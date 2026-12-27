from langchain_google_genai import ChatGoogleGenerativeAI

from backend.app.agent.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL
)


def get_llm():

    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is missing")

    if not GEMINI_MODEL:
        raise ValueError("GEMINI_MODEL is missing")

    llm = ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,
        google_api_key=GEMINI_API_KEY,
        temperature=0,
        max_retries=2
    )

    return llm