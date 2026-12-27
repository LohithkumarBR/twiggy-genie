from fastapi import HTTPException

from backend.app.database.connection import SessionLocal

from backend.app.mcp_server.auth import (
    get_mcp_current_user
)

from backend.app.services.cart_service import (
    add_item_to_cart,
    get_user_cart,
    update_cart_item,
    remove_cart_item,
    clear_user_cart
)


def register_cart_tools(mcp):

    @mcp.tool()
    def add_to_cart(
        dish_id: str,
        quantity: int = 1
    ) -> dict:
        """
        Add a dish to the authenticated user's cart.

        Automatically validates dietary preferences,
        allergens, restaurant availability and total budget.

        Adding an item does not place an order.
        """

        with SessionLocal() as db:

            user = get_mcp_current_user(db)

            try:

                add_item_to_cart(
                    db,
                    user,
                    dish_id,
                    quantity
                )

                return {
                    "message": "Item added successfully",
                    "cart": get_user_cart(db, user)
                }

            except HTTPException as exc:
                db.rollback()
                raise ValueError(str(exc.detail)) from exc


    @mcp.tool()
    def view_cart() -> dict:
        """
        View the authenticated user's current cart,
        including dishes, quantities and total amount.
        """

        with SessionLocal() as db:

            user = get_mcp_current_user(db)

            return get_user_cart(db, user)


    @mcp.tool()
    def update_cart(
        dish_id: str,
        quantity: int
    ) -> dict:
        """
        Set the total quantity of an existing cart item.

        Quantity must be greater than zero.
        Use remove_from_cart to remove a dish completely.
        """

        with SessionLocal() as db:

            user = get_mcp_current_user(db)

            try:

                update_cart_item(
                    db,
                    user,
                    dish_id,
                    quantity
                )

                return {
                    "message": "Cart updated successfully",
                    "cart": get_user_cart(db, user)
                }

            except HTTPException as exc:
                db.rollback()
                raise ValueError(str(exc.detail)) from exc


    @mcp.tool()
    def remove_from_cart(dish_id: str) -> dict:
        """
        Remove a specific dish from the authenticated
        user's cart.
        """

        with SessionLocal() as db:

            user = get_mcp_current_user(db)

            try:

                remove_cart_item(
                    db,
                    user,
                    dish_id
                )

                return {
                    "message": "Item removed successfully",
                    "cart": get_user_cart(db, user)
                }

            except HTTPException as exc:
                db.rollback()
                raise ValueError(str(exc.detail)) from exc


    @mcp.tool()
    def clear_cart() -> dict:
        """
        Remove all items from the authenticated user's cart.
        Does not cancel any previously placed orders.
        """

        with SessionLocal() as db:

            user = get_mcp_current_user(db)

            try:

                clear_user_cart(db, user)

                return {
                    "message": "Cart cleared successfully",
                    "cart": get_user_cart(db, user)
                }

            except HTTPException as exc:
                db.rollback()
                raise ValueError(str(exc.detail)) from exc