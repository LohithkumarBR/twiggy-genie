import asyncio
import uuid

from dataclasses import dataclass, field
from typing import Any

from backend.app.agent.graph import (
    build_genie_agent
)


@dataclass
class GenieSession:

    session_id: str

    user_id: str

    graph: Any

    config: dict

    lock: asyncio.Lock = field(
        default_factory=asyncio.Lock
    )


sessions: dict[str, GenieSession] = {}


async def create_session(
    user_id: str,
    token: str
):

    session_id = str(uuid.uuid4())

    graph = await build_genie_agent(token)

    config = {
        "configurable": {
            "thread_id": session_id
        },
        "recursion_limit": 25
    }

    session = GenieSession(
        session_id=session_id,
        user_id=user_id,
        graph=graph,
        config=config
    )

    sessions[session_id] = session

    return session


def get_session(
    session_id: str,
    user_id: str
):

    session = sessions.get(session_id)

    if session is None:
        return None

    if session.user_id != user_id:
        return None

    return session