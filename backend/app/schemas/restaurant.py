
from pydantic import BaseModel, ConfigDict


class RestaurantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    city: str
    cuisine: str
    description: str | None
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int
