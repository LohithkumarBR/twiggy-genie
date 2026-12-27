
from sqlalchemy.orm import Session
from sqlalchemy import exists, select

from backend.app.models import Restaurant, Dish


def search_restaurants(
    db: Session,
    city: str | None = None,
    cuisine: str | None = None,
    veg_only: bool = False,
    min_rating: float | None = None,
    max_price_band: int | None = None,
):
    query = db.query(Restaurant)

    if city:
        query = query.filter(Restaurant.city.ilike(city))

    if cuisine:
        query = query.filter(Restaurant.cuisine.ilike(cuisine))

    if veg_only:
        query = query.filter(
            exists(
                select(Dish.id).where(
                    Dish.restaurant_id == Restaurant.id,
                    Dish.veg_type == "veg"
                )
            )
        )

    if min_rating is not None:
        query = query.filter(
            Restaurant.rating >= min_rating
        )

    if max_price_band is not None:
        query = query.filter(
            Restaurant.price_band <= max_price_band
        )

    return query.order_by(
        Restaurant.rating.desc()
    ).all()
