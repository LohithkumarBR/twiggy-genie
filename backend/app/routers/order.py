from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.connection import get_db
from backend.app.core.dependencies import get_current_user
from backend.app.models import User

from backend.app.schemas.order import OrderPreviewResponse
from backend.app.services.order_service import preview_order

from backend.app.schemas.order import (
    PlaceOrderRequest,
    PlaceOrderResponse
)

from backend.app.services.order_service import place_order

from backend.app.schemas.order import (
    OrderTrackingResponse,
    CancelOrderResponse
)

from backend.app.services.order_service import (
    track_order,
    get_order_history,
    cancel_order
)

router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"]
)


@router.post("/preview", response_model=OrderPreviewResponse)
def preview_order_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return preview_order(
        db=db,
        current_user=current_user
    )

@router.post("/place", response_model=PlaceOrderResponse)
def place_order_endpoint(
    request: PlaceOrderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return place_order(
        db=db,
        current_user=current_user,
        confirmation_id=request.confirmation_id,
        confirmed=request.confirmed,
        additional_confirmation=request.additional_confirmation
    )

@router.get("/", response_model=list[OrderTrackingResponse])
def order_history_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return get_order_history(db, current_user)


@router.get("/{order_id}", response_model=OrderTrackingResponse)
def track_order_endpoint(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return track_order(
        db,
        current_user,
        order_id
    )


@router.post(
    "/{order_id}/cancel",
    response_model=CancelOrderResponse
)
def cancel_order_endpoint(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return cancel_order(
        db,
        current_user,
        order_id
    )