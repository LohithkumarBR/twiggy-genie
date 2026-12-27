from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload

from backend.app.models import User, CartItem, Dish

from backend.app.services.guardrail_service import (
    validate_dish,
    validate_budget
)

from datetime import datetime, timedelta, timezone

from backend.app.models import OrderConfirmation

from backend.app.models import Order, OrderItem

import math

from backend.app.services.delivery_service import (
    calculate_delivery_eta
)


def validate_cart_for_order(
    db: Session,
    current_user: User
):

    cart_items = (
        db.query(CartItem)
        .options(
            joinedload(CartItem.dish)
            .joinedload(Dish.restaurant)
        )
        .filter(
            CartItem.user_id == current_user.id
        )
        .order_by(CartItem.dish_id)
        .all()
    )

    if not cart_items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    items = []
    total_amount = 0
    total_items = 0

    for cart_item in cart_items:

        dish = cart_item.dish

        validate_dish(current_user, dish)
        if not dish.restaurant.is_open:
            raise HTTPException(409, "Restaurant is currently closed")
        if dish.restaurant.city.casefold() != current_user.city.casefold():
            raise HTTPException(409, "Restaurant is outside the delivery city")

        subtotal = dish.price * cart_item.quantity

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "restaurant_id": dish.restaurant_id,
            "restaurant_name": dish.restaurant.name,
            "quantity": cart_item.quantity,
            "unit_price": dish.price,
            "subtotal": subtotal
        })

        total_amount += subtotal
        total_items += cart_item.quantity

    validate_budget(current_user, total_amount)
    delivery = calculate_delivery_eta([item.dish for item in cart_items], current_user)

    return {
        **delivery,
        "items": items,
        "total_items": total_items,
        "total_amount": total_amount,
        "requires_additional_confirmation": total_amount > 2000
    }

def preview_order(
    db: Session,
    current_user: User
):
    db.query(User).filter(
        User.id == current_user.id
    ).with_for_update().one()
    
    # Validate the entire cart
    validated_cart = validate_cart_for_order(
        db=db,
        current_user=current_user
    )

    # Confirmation expires after 5 minutes
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=5
    )

    # Store the validated cart snapshot
    confirmation = OrderConfirmation(
        user_id=current_user.id,
        cart_snapshot=validated_cart,
        total_amount=validated_cart["total_amount"],
        expires_at=expires_at,
        used=False
    )

    db.add(confirmation)
    db.commit()
    db.refresh(confirmation)

    return {
        "confirmation_id": confirmation.confirmation_id,
        "eta_minutes": validated_cart["eta_minutes"],
        "distance_km": validated_cart["distance_km"],
        "eta_basis": validated_cart["eta_basis"],
        "items": validated_cart["items"],
        "total_items": validated_cart["total_items"],
        "total_amount": validated_cart["total_amount"],
        "requires_additional_confirmation": (
            validated_cart["requires_additional_confirmation"]
        ),
        "expires_at": confirmation.expires_at,
        "message": "Please confirm your order before placing it."
    }

def place_order(
    db: Session,
    current_user: User,
    confirmation_id: str,
    confirmed: bool,
    additional_confirmation: bool = False
):
    try:
        # 1. Check explicit confirmation
        if not confirmed:
            raise HTTPException(
                status_code=400,
                detail="Explicit order confirmation is required"
            )

        # 2. Lock the user row
        db.query(User).filter(
            User.id == current_user.id
        ).with_for_update().one()

        # 3. Find and lock the confirmation record
        confirmation = (
            db.query(OrderConfirmation)
            .filter(
                OrderConfirmation.confirmation_id == confirmation_id,
                OrderConfirmation.user_id == current_user.id
            )
            .with_for_update()
            .first()
        )

        if not confirmation:
            raise HTTPException(
                status_code=404,
                detail="Invalid confirmation ID"
            )

        # 4. Prevent confirmation reuse
        if confirmation.used:
            raise HTTPException(
                status_code=409,
                detail="Confirmation ID has already been used"
            )

        # 5. Check confirmation expiry
        if confirmation.expires_at <= datetime.now(timezone.utc):
            raise HTTPException(
                status_code=400,
                detail="Confirmation ID has expired"
            )

        # 6. Validate the current cart again
        validated_cart = validate_cart_for_order(
            db=db,
            current_user=current_user
        )

        # 7. Compare current cart with original preview
        if validated_cart != confirmation.cart_snapshot:
            raise HTTPException(
                status_code=409,
                detail="Cart has changed. Generate a new order preview."
            )

        # 8. High-value order confirmation
        if (
            validated_cart["requires_additional_confirmation"]
            and not additional_confirmation
        ):
            raise HTTPException(
                status_code=400,
                detail="Additional confirmation required for orders above ₹2000"
            )

       # 9. Create the order with distance-based ETA

        dishes = [
            db.get(Dish, item["dish_id"])
            for item in validated_cart["items"]
        ]

        delivery = calculate_delivery_eta(
            dishes,
            current_user
        )

        order = Order(
            user_id=current_user.id,
            total_amount=validated_cart["total_amount"],
            status="placed",
            eta_minutes=delivery["eta_minutes"],
            distance_km=delivery["distance_km"]
        )

        db.add(order)
        db.flush()

        # 10. Create individual order items
        for item in validated_cart["items"]:

            order_item = OrderItem(
                order_id=order.id,
                dish_id=item["dish_id"],
                dish_name=item["dish_name"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                subtotal=item["subtotal"]
            )

            db.add(order_item)

        # 11. Mark confirmation as used
        confirmation.used = True

        # 12. Clear the user's cart
        db.query(CartItem).filter(
            CartItem.user_id == current_user.id
        ).delete(synchronize_session=False)

        response = {
            "order_id": order.id,
            "status": order.status,
            "items": validated_cart["items"],
            "total_items": validated_cart["total_items"],
            "total_amount": validated_cart["total_amount"],
            "eta_minutes": order.eta_minutes,
            "distance_km": order.distance_km,
            "eta_basis": delivery["eta_basis"],
            "message": "Order placed successfully"
        }

        # 13. Commit everything together
        db.commit()

        return response

    except Exception:
        db.rollback()
        raise

def calculate_eta(db: Session, items: list[dict]):

    dish_ids = [
        item["dish_id"]
        for item in items
    ]

    dishes = (
        db.query(Dish)
        .filter(Dish.id.in_(dish_ids))
        .all()
    )

    max_prep_time = max(
        (dish.prep_minutes for dish in dishes),
        default=0
    )

    delivery_time = 20

    return max_prep_time + delivery_time

def calculate_order_status(order):

    if order.status in {
        "cancelled",
        "delivered"
    }:

        return order.status

    now = datetime.now(timezone.utc)

    elapsed_minutes = max(
        0,
        (
            now - order.created_at
        ).total_seconds() / 60
    )

    eta = max(5, order.eta_minutes)

    accepted_at = 1

    preparing_at = 2

    delivery_at = max(
        3,
        eta * 0.65
    )

    if elapsed_minutes >= eta:

        new_status = "delivered"

    elif elapsed_minutes >= delivery_at:

        new_status = "out_for_delivery"

    elif elapsed_minutes >= preparing_at:

        new_status = "preparing"

    elif elapsed_minutes >= accepted_at:

        new_status = "accepted"

    else:

        new_status = "placed"

    status_priority = {
        "placed": 0,
        "accepted": 1,
        "preparing": 2,
        "out_for_delivery": 3,
        "delivered": 4
    }

    if (
        status_priority[new_status]
        < status_priority[order.status]
    ):

        return order.status

    return new_status

def get_user_order(
    db: Session,
    current_user: User,
    order_id: str
):
    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == current_user.id
        )
        .with_for_update()
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order

def build_order_response(order: Order):

    estimated_delivery_at = (
        order.created_at
        + timedelta(minutes=order.eta_minutes)
    )

    remaining_seconds = (
        estimated_delivery_at
        - datetime.now(timezone.utc)
    ).total_seconds()

    remaining_minutes = max(
        0,
        math.ceil(remaining_seconds / 60)
    )

    if order.status in ["cancelled", "delivered"]:
        remaining_minutes = 0

    return {
        "order_id": order.id,
        "status": order.status,
        "total_amount": order.total_amount,
        "total_items": sum(
            item.quantity for item in order.items
        ),
        "items": [
            {
                "dish_id": item.dish_id,
                "dish_name": item.dish_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "subtotal": item.subtotal
            }
            for item in order.items
        ],
        "created_at": order.created_at,
        "eta_minutes": order.eta_minutes,

        # NEW: Delivery distance
        "distance_km": order.distance_km,

        "remaining_minutes": remaining_minutes,
        "estimated_delivery_at": estimated_delivery_at,
        "can_cancel": order.status in {
            "placed",
            "accepted",
            "preparing"
        }
    }

def track_order(
    db: Session,
    current_user: User,
    order_id: str
):
    order = get_user_order(
        db,
        current_user,
        order_id
    )

    order.status = calculate_order_status(order)

    response = build_order_response(order)

    db.commit()

    return response

def get_order_history(
    db: Session,
    current_user: User
):
    orders = (
        db.query(Order)
        .filter(Order.user_id == current_user.id)
        .order_by(
            Order.created_at.desc(),
            Order.id.desc()
        )
        .with_for_update()
        .all()
    )

    response = []

    for order in orders:

        order.status = calculate_order_status(order)

        response.append(
            build_order_response(order)
        )

    db.commit()

    return response

def cancel_order(
    db: Session,
    current_user: User,
    order_id: str
):

    order = get_user_order(
        db,
        current_user,
        order_id
    )

    current_status = calculate_order_status(order)

    # Allow cancellation before delivery starts
    if current_status not in {
        "placed",
        "accepted",
        "preparing"
    }:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                f"Cannot cancel order with "
                f"status '{current_status}'"
            )
        )

    order.status = "cancelled"

    response = {
        "order_id": order.id,
        "status": "cancelled",
        "message": "Order cancelled successfully"
    }

    db.commit()

    return response

def advance_order_statuses(db: Session):
    """Periodic simulator: persist elapsed-time transitions even without a reader."""
    orders = db.query(Order).filter(Order.status.in_([
        "placed", "accepted", "preparing", "out_for_delivery"
    ])).with_for_update(skip_locked=True).all()
    for order in orders:
        order.status = calculate_order_status(order)
    db.commit()
    return len(orders)
