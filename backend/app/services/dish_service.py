from sqlalchemy.orm import Session

from backend.app.models import Restaurant, Dish


def get_restaurant_menu(db: Session, restaurant_id: str):
    restaurant = db.get(Restaurant, restaurant_id)

    if not restaurant:
        return None

    return (
        db.query(Dish)
        .filter(Dish.restaurant_id == restaurant_id)
        .order_by(Dish.name.asc())
        .all()
    )


def filter_dishes(
    db: Session,
    restaurant_id: str,
    veg_type: str | None = None,
    jain_friendly: bool | None = None,
    max_price: int | None = None,
    max_spice_level: int | None = None,
    exclude_allergens: list[str] | None = None,
):
    query = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    )

    if veg_type:
        query = query.filter(Dish.veg_type == veg_type)

    if jain_friendly is not None:
        query = query.filter(Dish.jain_friendly == jain_friendly)

    if max_price is not None:
        query = query.filter(Dish.price <= max_price)

    if max_spice_level is not None:
        query = query.filter(Dish.spice_level <= max_spice_level)

    if exclude_allergens:
        query = query.filter(
            ~Dish.allergens.overlap(exclude_allergens)
        )

    return query.order_by(Dish.rating.desc()).all()