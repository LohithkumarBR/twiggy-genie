from contextvars import ContextVar

from sqlalchemy.orm import Session
from fastapi import HTTPException

from backend.app.models import User
from backend.app.core.security import hash_access_token


mcp_user_id: ContextVar[str | None] = ContextVar(
    "mcp_user_id",
    default=None
)


def authenticate_mcp_token(
    db: Session,
    token: str
):
    token_hash = hash_access_token(token)

    user = (
        db.query(User)
        .filter(User.token_hash == token_hash)
        .first()
    )

    return user


def get_mcp_current_user(db: Session):

    user_id = mcp_user_id.get()

    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail="MCP authentication required"
        )

    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid MCP user"
        )

    return user