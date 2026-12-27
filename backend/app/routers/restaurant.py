
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.database.connection import get_db
from backend.app.schemas.restaurant import RestaurantResponse
from backend.app.services.restaurant_service import search_restaurants

from fastapi import HTTPException
from backend.app.schemas.dish import DishResponse
from backend.app.services.dish_service import (get_restaurant_menu, filter_dishes)
from backend.app.models import Restaurant

router = APIRouter(
    prefix="/api/restaurants",
    tags=["Restaurants"]
)


@router.get("/", response_model=list[RestaurantResponse])
def get_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    veg_only: bool = False,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    max_price_band: int | None = Query(default=None, ge=1, le=4),
    db: Session = Depends(get_db)
):
    return search_restaurants(
        db=db,
        city=city,
        cuisine=cuisine,
        veg_only=veg_only,
        min_rating=min_rating,
        max_price_band=max_price_band
    )

@router.get("/{restaurant_id}/menu", response_model=list[DishResponse])
def get_menu(
    restaurant_id: str,
    db: Session = Depends(get_db)
):
    dishes = get_restaurant_menu(db, restaurant_id)

    if dishes is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )
    return dishes

@router.get("/{restaurant_id}/dishes", response_model=list[DishResponse])
def get_filtered_dishes(
    restaurant_id: str,
    veg_type: str | None = Query(default=None, pattern="^(veg|egg|nonveg)$"),
    jain_friendly: bool | None = None,
    max_price: int | None = Query(default=None, gt=0),
    max_spice_level: int | None = Query(default=None, ge=0, le=5),
    exclude_allergens: str | None = None,
    db: Session = Depends(get_db)
):
    if not db.get(Restaurant, restaurant_id):
        raise HTTPException(status_code=404, detail="Restaurant not found")

    allergens = (
        [item.strip().lower() for item in exclude_allergens.split(",") if item.strip()]
        if exclude_allergens else None
    )

    return filter_dishes(
        db=db,
        restaurant_id=restaurant_id,
        veg_type=veg_type,
        jain_friendly=jain_friendly,
        max_price=max_price,
        max_spice_level=max_spice_level,
        exclude_allergens=allergens
    )