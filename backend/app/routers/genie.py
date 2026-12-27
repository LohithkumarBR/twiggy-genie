from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from fastapi.responses import StreamingResponse

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from langchain_core.messages import HumanMessage

from langgraph.types import Command

from backend.app.core.dependencies import (
    get_current_user
)

from backend.app.models import User

from backend.app.schemas.genie import (
    GenieSessionResponse,
    GenieChatRequest,
    GenieConfirmationRequest
)

from backend.app.agent.session_manager import (
    create_session,
    get_session
)

from backend.app.services.genie_service import (
    stream_genie
)


router = APIRouter(
    prefix="/api/genie",
    tags=["Genie AI"]
)

bearer_scheme = HTTPBearer()


def streaming_response(generator):

    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )


@router.post(
    "/session",
    response_model=GenieSessionResponse
)
async def create_genie_session(

    current_user: User = Depends(
        get_current_user
    ),

    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    )
):

    session = await create_session(
        user_id=current_user.id,
        token=credentials.credentials
    )

    return GenieSessionResponse(
        session_id=session.session_id,
        message="Genie session created successfully"
    )


@router.post("/chat")
async def genie_chat(

    request: GenieChatRequest,

    current_user: User = Depends(
        get_current_user
    ),

    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    )
):

    session = get_session(
        session_id=request.session_id,
        user_id=current_user.id
    )

    if session is None:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    message = request.message.strip()

    if not message:

        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    graph_input = {
        "messages": [
            HumanMessage(content=message)
        ]
    }

    return streaming_response(
        stream_genie(
            session=session,
            graph_input=graph_input,
            token=credentials.credentials
        )
    )


@router.post("/confirm")
async def genie_confirm(

    request: GenieConfirmationRequest,

    current_user: User = Depends(
        get_current_user
    ),

    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    )
):

    session = get_session(
        session_id=request.session_id,
        user_id=current_user.id
    )

    if session is None:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return streaming_response(
        stream_genie(
            session=session,
            graph_input=Command(
                resume=request.approved
            ),
            token=credentials.credentials,
            expected_interrupt_id=request.interrupt_id
        )
    )