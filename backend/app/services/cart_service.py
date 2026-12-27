from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.models import Dish, CartItem, User

from backend.app.services.guardrail_service import (
    validate_dish,
    validate_budget
)

from sqlalchemy import func

from backend.app.models import OrderConfirmation

def add_item_to_cart(
    db: Session,
    current_user: User,
    dish_id: str,
    quantity: int
):

    try:

        if quantity <= 0:
            raise HTTPException(
                status_code=400,
                detail="Quantity must be greater than zero"
            )

        lock_user_for_cart(db, current_user)

        dish = db.get(Dish, dish_id)

        if not dish:
            raise HTTPException(
                status_code=404,
                detail="Dish not found"
            )

        # Validate diet, allergens and restaurant availability
        validate_dish(current_user, dish)

        # Validate projected cart budget
        current_total = calculate_cart_total(
            db, current_user
        )

        projected_total = (
            current_total + dish.price * quantity
        )

        validate_budget(
            current_user,
            projected_total
        )

        cart_item = (
            db.query(CartItem)
            .filter(
                CartItem.user_id == current_user.id,
                CartItem.dish_id == dish_id
            )
            .first()
        )

        if cart_item:
            cart_item.quantity += quantity

        else:
            cart_item = CartItem(
                user_id=current_user.id,
                dish_id=dish_id,
                quantity=quantity
            )

            db.add(cart_item)

        invalidate_cart_confirmations(
            db, current_user
        )

        db.commit()

        return get_user_cart(db, current_user)

    except Exception:
        db.rollback()
        raise


def get_user_cart(
    db: Session,
    current_user: User
):
    
    cart_items = (
        db.query(CartItem)
        .filter(CartItem.user_id == current_user.id)
        .all()
    )

    items = []
    total_amount = 0
    total_items = 0

    for cart_item in cart_items:
        dish = cart_item.dish

        subtotal = dish.price * cart_item.quantity

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": cart_item.quantity,
            "unit_price": dish.price,
            "subtotal": subtotal
        })

        total_amount += subtotal
        total_items += cart_item.quantity

    return {
        "items": items,
        "total_items": total_items,
        "total_amount": total_amount
    }

def update_cart_item(
    db: Session,
    current_user: User,
    dish_id: str,
    quantity: int
):

    try:

        if quantity <= 0:
            raise HTTPException(
                status_code=400,
                detail="Quantity must be greater than zero"
            )

        lock_user_for_cart(db, current_user)

        cart_item = (
            db.query(CartItem)
            .filter(
                CartItem.user_id == current_user.id,
                CartItem.dish_id == dish_id
            )
            .first()
        )

        if not cart_item:
            raise HTTPException(
                status_code=404,
                detail="Cart item not found"
            )

        dish = db.get(Dish, dish_id)

        if quantity > cart_item.quantity:

            validate_dish(current_user, dish)

            current_total = calculate_cart_total(
                db, current_user
            )

            old_subtotal = (
                cart_item.quantity * dish.price
            )

            new_subtotal = quantity * dish.price

            projected_total = (
                current_total
                - old_subtotal
                + new_subtotal
            )

            validate_budget(
                current_user,
                projected_total
            )

        cart_item.quantity = quantity

        invalidate_cart_confirmations(
            db, current_user
        )

        db.commit()

        return get_user_cart(db, current_user)

    except Exception:
        db.rollback()
        raise

def remove_cart_item(
    db: Session,
    current_user: User,
    dish_id: str
):
    lock_user_for_cart(db, current_user)

    cart_item = (
        db.query(CartItem)
        .filter(
            CartItem.user_id == current_user.id,
            CartItem.dish_id == dish_id
        )
        .first()
    )

    if not cart_item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found"
        )

    invalidate_cart_confirmations(
        db, current_user
    )

    db.delete(cart_item)
    db.commit()

    return {
        "message": "Item removed from cart successfully",
        "dish_id": dish_id
    }

def clear_user_cart(
    db: Session,
    current_user: User
):
    lock_user_for_cart(db, current_user)

    deleted_count = (
        db.query(CartItem)
        .filter(CartItem.user_id == current_user.id)
        .delete(synchronize_session=False)
    )

    invalidate_cart_confirmations(
        db, current_user
    )

    db.commit()

    return {
        "message": "Cart cleared successfully",
        "deleted_items": deleted_count
    }

def lock_user_for_cart(db: Session, current_user: User):
    db.query(User).filter(
        User.id == current_user.id
    ).with_for_update().one()

def calculate_cart_total(db: Session, current_user: User):

    total = (
        db.query(
            func.sum(CartItem.quantity * Dish.price)
        )
        .join(Dish, CartItem.dish_id == Dish.id)
        .filter(
            CartItem.user_id == current_user.id
        )
        .scalar()
    )

    return int(total or 0)

def invalidate_cart_confirmations(
    db: Session,
    current_user: User
):

    db.query(OrderConfirmation).filter(
        OrderConfirmation.user_id == current_user.id,
        OrderConfirmation.used.is_(False)
    ).delete(synchronize_session=False)