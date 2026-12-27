from datetime import datetime
from pydantic import BaseModel, Field, StrictBool


class OrderPreviewItem(BaseModel):
    dish_id: str
    dish_name: str
    restaurant_id: str
    restaurant_name: str
    quantity: int
    unit_price: int
    subtotal: int


class OrderPreviewResponse(BaseModel):
    confirmation_id: str
    items: list[OrderPreviewItem]
    total_items: int
    total_amount: int
    requires_additional_confirmation: bool
    expires_at: datetime
    message: str

class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=1)
    confirmed: StrictBool
    additional_confirmation: StrictBool = False


class PlaceOrderResponse(BaseModel):
    order_id: str
    status: str
    items: list[OrderPreviewItem]
    total_items: int
    total_amount: int
    message: str

class OrderItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int
    subtotal: int


class OrderTrackingResponse(BaseModel):
    order_id: str
    status: str
    total_amount: int
    total_items: int
    items: list[OrderItemResponse]
    created_at: datetime
    eta_minutes: int
    remaining_minutes: int
    estimated_delivery_at: datetime
    can_cancel: bool
    distance_km: float | None = None


class CancelOrderResponse(BaseModel):
    order_id: str
    status: str
    message: str