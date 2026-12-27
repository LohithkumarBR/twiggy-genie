from pydantic import BaseModel, Field


class AddToCartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, gt=0)


class CartItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int
    subtotal: int

class CartResponse(BaseModel):
    items: list[CartItemResponse]
    total_items: int
    total_amount: int

class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(gt=0)

