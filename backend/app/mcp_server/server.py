from mcp.server.fastmcp import FastMCP
from backend.app.database.connection import SessionLocal
from backend.app.mcp_server.auth import get_mcp_current_user
from backend.app.mcp_server.tools.restaurant_tools import (
    register_restaurant_tools
)
from backend.app.mcp_server.tools.cart_tools import (
    register_cart_tools
)
from backend.app.mcp_server.tools.order_tools import (
    register_order_tools
)

mcp = FastMCP(
    name="Twiggy Genie",
    instructions=(
        "Twiggy Genie is a food ordering platform. "
        "Use the available tools to search restaurants, "
        "browse menus, manage carts and place orders. "
        "Never place an order without explicit user confirmation."
    ),
    stateless_http=True,
    json_response=True,
    streamable_http_path="/"
)


@mcp.tool()
def health_check() -> dict:
    """Check whether the Twiggy Genie MCP server is running."""

    return {
        "status": "healthy",
        "service": "Twiggy Genie MCP Server",
        "transport": "streamable-http"
    }

@mcp.tool()
def get_user_profile() -> dict:
    """Return the authenticated customer's food preferences."""

    db = SessionLocal()

    try:
        user = get_mcp_current_user(db)

        return {
            "user_id": user.id,
            "diet": user.diet,
            "allergens": user.allergens,
            "city": user.city,
            "budget": user.budget
        }

    finally:
        db.close()

register_restaurant_tools(mcp)
register_cart_tools(mcp)

register_order_tools(mcp)