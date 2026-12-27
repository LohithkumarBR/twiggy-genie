from fastapi import FastAPI
from contextlib import asynccontextmanager, suppress
import asyncio
import logging
from backend.app.database.connection import SessionLocal
from backend.app.services.order_service import advance_order_statuses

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
from backend.app.routers import account, voice

# Create MCP HTTP application
mcp_app = mcp.streamable_http_app()


logger = logging.getLogger(__name__)

def advance_orders_once():
    with SessionLocal() as db:
        advance_order_statuses(db)

async def run_order_simulator():
    while True:
        try:
            await asyncio.to_thread(advance_orders_once)
        except Exception:
            logger.exception("Order simulator update failed")
        await asyncio.sleep(10)

# Define lifespan before initializing FastAPI
@asynccontextmanager
async def lifespan(app: FastAPI):

    async with mcp.session_manager.run():
        simulator = asyncio.create_task(run_order_simulator())
        try:
            yield
        finally:
            simulator.cancel()
            with suppress(asyncio.CancelledError):
                await simulator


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
app.include_router(voice.router)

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