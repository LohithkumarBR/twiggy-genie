from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder

from backend.app.database.connection import SessionLocal

from backend.app.mcp_server.auth import (
    get_mcp_current_user
)

from backend.app.services.order_service import (
    preview_order as preview_order_service,
    place_order as place_order_service,
    track_order as track_order_service,
    cancel_order as cancel_order_service,
    get_order_history as get_order_history_service
)


def register_order_tools(mcp):

    @mcp.tool()
    def preview_order() -> dict:
        """
        Validate the authenticated user's cart and generate
        an order preview with a confirmation ID.

        The confirmation ID expires after five minutes.

        Show the order details and total amount to the
        customer and wait for explicit confirmation.

        If additional confirmation is required, ask the
        customer to confirm the high-value order separately.

        This tool does not place an order.
        """

        with SessionLocal() as db:

            user = get_mcp_current_user(db)

            try:

                result = preview_order_service(
                    db=db,
                    current_user=user
                )

                return jsonable_encoder(result)

            except HTTPException as exc:
                db.rollback()
                raise ValueError(str(exc.detail)) from exc


    @mcp.tool()
    def place_order(
        confirmation_id: str,
        confirmed: bool,
        additional_confirmation: bool = False
    ) -> dict:
        """
        Place an order using a valid confirmation ID.

        Only call this tool after the customer explicitly
        confirms the current order preview.

        Never assume customer confirmation.

        For orders above INR 2000, obtain a separate
        additional confirmation from the customer.

        Confirmation IDs are single-use and expire
        after five minutes.
        """

        with SessionLocal() as db:

            user = get_mcp_current_user(db)

            try:

                result = place_order_service(
                    db=db,
                    current_user=user,
                    confirmation_id=confirmation_id,
                    confirmed=confirmed,
                    additional_confirmation=additional_confirmation
                )

                return jsonable_encoder(result)

            except HTTPException as exc:
                db.rollback()
                raise ValueError(str(exc.detail)) from exc


    @mcp.tool()
    def track_order(order_id: str) -> dict:
        """
        Track an order belonging to the authenticated user.

        Returns order status, ordered dishes,
        estimated delivery time and cancellation eligibility.
        """

        with SessionLocal() as db:

            user = get_mcp_current_user(db)

            try:

                result = track_order_service(
                    db=db,
                    current_user=user,
                    order_id=order_id
                )

                return jsonable_encoder(result)

            except HTTPException as exc:
                db.rollback()
                raise ValueError(str(exc.detail)) from exc


    @mcp.tool()
    def cancel_order(order_id: str) -> dict:
        """
        Cancel an eligible order belonging to the
        authenticated user.

        Only cancel when the customer requests cancellation.

        Orders that are out for delivery, delivered,
        or already cancelled cannot be cancelled.
        """

        with SessionLocal() as db:

            user = get_mcp_current_user(db)

            try:

                result = cancel_order_service(
                    db=db,
                    current_user=user,
                    order_id=order_id
                )

                return jsonable_encoder(result)

            except HTTPException as exc:
                db.rollback()
                raise ValueError(str(exc.detail)) from exc


    @mcp.tool()
    def get_order_history() -> dict:
        """
        Retrieve all orders belonging to the
        authenticated user, including their latest status.
        """

        with SessionLocal() as db:

            user = get_mcp_current_user(db)

            try:

                orders = get_order_history_service(
                    db=db,
                    current_user=user
                )

                return jsonable_encoder({
                    "count": len(orders),
                    "orders": orders
                })

            except HTTPException as exc:
                db.rollback()
                raise ValueError(str(exc.detail)) from exc