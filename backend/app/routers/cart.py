from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.connection import get_db
from backend.app.core.dependencies import get_current_user
from backend.app.models import User
from backend.app.schemas.cart import (
    AddToCartRequest,
    CartItemResponse
)
from backend.app.services.cart_service import add_item_to_cart

from backend.app.schemas.cart import CartResponse
from backend.app.services.cart_service import get_user_cart

from backend.app.schemas.cart import UpdateCartItemRequest
from backend.app.services.cart_service import (
    update_cart_item,
    remove_cart_item,
    clear_user_cart
)


router = APIRouter(
    prefix="/api/cart",
    tags=["Cart"]
)


@router.post("/items", response_model=CartItemResponse)
def add_cart_item(
    request: AddToCartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return add_item_to_cart(
        db=db,
        current_user=current_user,
        dish_id=request.dish_id,
        quantity=request.quantity
    )

@router.get("/", response_model=CartResponse)
def view_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return get_user_cart(
        db=db,
        current_user=current_user
    )

@router.patch("/items/{dish_id}", response_model=CartItemResponse)
def update_cart_item_endpoint(
    dish_id: str,
    request: UpdateCartItemRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return update_cart_item(
        db=db,
        current_user=current_user,
        dish_id=dish_id,
        quantity=request.quantity
    )

@router.delete("/items/{dish_id}")
def remove_cart_item_endpoint(
    dish_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return remove_cart_item(
        db=db,
        current_user=current_user,
        dish_id=dish_id
    )

@router.delete("/")
def clear_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return clear_user_cart(
        db=db,
        current_user=current_user
    )