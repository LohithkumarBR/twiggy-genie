from fastapi import FastAPI
from contextlib import asynccontextmanager

from backend.app.routers.restaurant import router as restaurant_router
from backend.app.routers.auth import router as auth_router
from backend.app.routers.cart import router as cart_router
from backend.app.routers.order import router as order_router

from backend.app.mcp_server.server import mcp

from backend.app.mcp_server.middleware import (
    MCPAuthMiddleware
)

from backend.app.routers import genie

from pathlib import Path
from fastapi.responses import FileResponse
from backend.app.routers import account

# Create MCP HTTP application
mcp_app = mcp.streamable_http_app()


# Define lifespan before initializing FastAPI
@asynccontextmanager
async def lifespan(app: FastAPI):

    async with mcp.session_manager.run():
        yield


# Initialize FastAPI
app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering backend",
    lifespan=lifespan,
    version="1.0.0"
)


# Register REST API routers
app.include_router(restaurant_router)
app.include_router(auth_router)
app.include_router(cart_router)
app.include_router(order_router)
app.include_router(genie.router)
app.include_router(account.router)

@app.get("/")
def root():
    return {
        "message": "Welcome to Twiggy Genie API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


# Mount MCP server
mcp_app = mcp.streamable_http_app()

app.mount(
    "/mcp",
    MCPAuthMiddleware(mcp_app)
)

BASE_DIR = Path(__file__).resolve().parents[2]


@app.get("/genie", include_in_schema=False)
def genie_frontend():
    return FileResponse(
        BASE_DIR / "frontend" / "index.html"
    )