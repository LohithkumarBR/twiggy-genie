from starlette.requests import Request
from starlette.responses import JSONResponse

from backend.app.database.connection import SessionLocal

from backend.app.mcp_server.auth import (
    authenticate_mcp_token,
    mcp_user_id
)


class MCPAuthMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope)

        authorization = request.headers.get(
            "Authorization", ""
        )

        scheme, _, token = authorization.partition(" ")

        if scheme.lower() != "bearer" or not token.strip():

            response = JSONResponse(
                status_code=401,
                content={
                    "detail": "Bearer token is required"
                },
                headers={
                    "WWW-Authenticate": "Bearer"
                }
            )

            await response(scope, receive, send)
            return

        db = SessionLocal()

        try:
            user = authenticate_mcp_token(
                db,
                token.strip()
            )

            user_id = user.id if user else None

        finally:
            db.close()

        if user_id is None:

            response = JSONResponse(
                status_code=401,
                content={
                    "detail": "Invalid bearer token"
                },
                headers={
                    "WWW-Authenticate": "Bearer"
                }
            )

            await response(scope, receive, send)
            return

        context_token = mcp_user_id.set(user_id)

        try:
            await self.app(scope, receive, send)

        finally:
            mcp_user_id.reset(context_token)