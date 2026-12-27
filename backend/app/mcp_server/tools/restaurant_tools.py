"""Catalogue discovery with shared safety and delivery constraints."""
from typing_extensions import TypedDict
from backend.app.database.connection import SessionLocal
from backend.app.models import Restaurant, Dish
from backend.app.mcp_server.auth import get_mcp_current_user
from backend.app.services.guardrail_service import normalize_allergens
from backend.app.services.delivery_service import calculate_delivery_eta


class DishResult(TypedDict):
    dish_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float
    distance_km: float | None
    eta_minutes: int
    eta_basis: str


class RestaurantResult(TypedDict):
    restaurant_id: str
    name: str
    city: str
    cuisine: str
    rating: float
    is_open: bool
    price_band: int
    open_hours: str
    matching_dish_count: int
    min_matching_price: int
    min_matching_eta_minutes: int
    eta_basis: str


class SearchResult(TypedDict):
    city: str
    count: int
    restaurants: list[RestaurantResult]


class MenuResult(TypedDict):
    restaurant_id: str
    restaurant_name: str
    count: int
    applied_filters: dict
    dishes: list[DishResult]


def apply_diet_filter(query, diet):
    if diet == "veg":
        return query.filter(Dish.veg_type == "veg")
    if diet == "jain":
        return query.filter(Dish.veg_type == "veg", Dish.jain_friendly.is_(True))
    if diet == "eggetarian":
        return query.filter(Dish.veg_type.in_(["veg", "egg"]))
    if diet == "nonveg":
        return query
    raise ValueError("Invalid profile diet")


def matching_dishes(query, user, *, max_price=None, min_spice_level=None,
                    max_spice_level=None, veg_type=None, jain_friendly=None,
                    exclude_allergens=None, max_eta_minutes=None):
    if max_price is not None and max_price <= 0:
        raise ValueError("max_price must be greater than zero")
    for spice in (min_spice_level, max_spice_level):
        if spice is not None and not 0 <= spice <= 5:
            raise ValueError("Spice level must be between 0 and 5")
    if min_spice_level is not None and max_spice_level is not None and min_spice_level > max_spice_level:
        raise ValueError("Minimum spice cannot exceed maximum spice")
    if veg_type not in (None, "veg", "egg", "nonveg"):
        raise ValueError("Invalid veg_type")
    if max_eta_minutes is not None and max_eta_minutes <= 0:
        raise ValueError("max_eta_minutes must be positive")
    budget = min(max_price, user.budget) if max_price is not None else user.budget
    blocked = normalize_allergens(user.allergens) | normalize_allergens(exclude_allergens)
    query = apply_diet_filter(query.filter(Dish.price <= budget), user.diet)
    if veg_type is not None:
        query = query.filter(Dish.veg_type == veg_type)
    if jain_friendly is not None:
        query = query.filter(Dish.jain_friendly == jain_friendly)
    if min_spice_level is not None:
        query = query.filter(Dish.spice_level >= min_spice_level)
    if max_spice_level is not None:
        query = query.filter(Dish.spice_level <= max_spice_level)
    matches = []
    for dish in query.order_by(Dish.rating.desc(), Dish.id).all():
        if blocked.intersection(normalize_allergens(dish.allergens)):
            continue
        delivery = calculate_delivery_eta([dish], user)
        if max_eta_minutes is not None and delivery["eta_minutes"] > max_eta_minutes:
            continue
        matches.append((dish, delivery))
    return matches, budget, blocked


def register_restaurant_tools(mcp):
    @mcp.tool()
    def search_restaurants(
        city: str | None = None,
        cuisine: str | None = None,
        is_open: bool = True,
        price_band: int | None = None,
        rating_min: float = 0,
        limit: int = 10,
        max_price: int | None = None,
        min_spice_level: int | None = None,
        max_spice_level: int | None = None,
        max_eta_minutes: int | None = None,
        veg_type: str | None = None,
        jain_friendly: bool | None = None,
        exclude_allergens: list[str] | None = None,
        restaurant_name: str | None = None,
    ) -> SearchResult:
        """Find restaurants with at least one matching safe dish. Filter by cuisine,
        price in rupees per dish, spice (0–5), maximum dish ETA in minutes,
        allergen restrictions, restaurant name and rating. The profile diet,
        allergens and budget always apply. Use min_spice_level=4 for spicy food.
        ETA is modeled using saved delivery coordinates or a city-centre estimate.
        No restaurant descriptions are exposed."""
        with SessionLocal() as db:
            user = get_mcp_current_user(db)
            selected_city = city or user.city
            query = db.query(Restaurant).filter(
                Restaurant.city.ilike(selected_city), Restaurant.is_open == is_open,
                Restaurant.rating >= rating_min,
            )
            if cuisine:
                query = query.filter(Restaurant.cuisine.ilike(f"%{cuisine}%"))
            if restaurant_name:
                query = query.filter(Restaurant.name.ilike(f"%{restaurant_name}%"))
            if price_band is not None:
                query = query.filter(Restaurant.price_band == price_band)
            restaurants = query.order_by(Restaurant.rating.desc(), Restaurant.id).all()
            if not restaurants:
                return {"city": selected_city, "count": 0, "restaurants": []}
            matches, _, _ = matching_dishes(
                db.query(Dish).filter(Dish.restaurant_id.in_([r.id for r in restaurants])),
                user, max_price=max_price, min_spice_level=min_spice_level,
                max_spice_level=max_spice_level, max_eta_minutes=max_eta_minutes,
                veg_type=veg_type, jain_friendly=jain_friendly,
                exclude_allergens=exclude_allergens,
            )
            groups = {}
            for dish, delivery in matches:
                groups.setdefault(dish.restaurant_id, []).append((dish, delivery))
            result = []
            for r in restaurants:
                items = groups.get(r.id)
                if not items:
                    continue
                result.append({
                    "restaurant_id": r.id, "name": r.name, "city": r.city,
                    "cuisine": r.cuisine, "rating": float(r.rating),
                    "is_open": r.is_open, "price_band": r.price_band,
                    "open_hours": r.open_hours, "matching_dish_count": len(items),
                    "min_matching_price": min(int(d.price) for d, _ in items),
                    "min_matching_eta_minutes": min(e["eta_minutes"] for _, e in items),
                    "eta_basis": items[0][1]["eta_basis"],
                })
                if len(result) >= max(1, min(limit, 50)):
                    break
            return {"city": selected_city, "count": len(result), "restaurants": result}

    @mcp.tool()
    def get_menu(
        restaurant_id: str,
        max_price: int | None = None,
        max_spice_level: int | None = None,
        veg_type: str | None = None,
        jain_friendly: bool | None = None,
        exclude_allergens: list[str] | None = None,
        limit: int = 25,
        min_spice_level: int | None = None,
        max_eta_minutes: int | None = None,
    ) -> MenuResult:
        """Retrieve safe dishes from an open restaurant, with dish-level price,
        allergens, spice (0–5), distance and delivery ETA. Extra restrictions
        narrow the authenticated user's safety limits; they cannot weaken them."""
        with SessionLocal() as db:
            user = get_mcp_current_user(db)
            restaurant = db.get(Restaurant, restaurant_id)
            if restaurant is None:
                raise ValueError("Restaurant not found")
            if not restaurant.is_open:
                raise ValueError("Restaurant is currently closed")
            matches, budget, blocked = matching_dishes(
                db.query(Dish).filter(Dish.restaurant_id == restaurant_id), user,
                max_price=max_price, min_spice_level=min_spice_level,
                max_spice_level=max_spice_level, veg_type=veg_type,
                jain_friendly=jain_friendly, exclude_allergens=exclude_allergens,
                max_eta_minutes=max_eta_minutes,
            )
            dishes = [{
                "dish_id": d.id, "name": d.name, "veg_type": d.veg_type,
                "jain_friendly": d.jain_friendly, "spice_level": d.spice_level,
                "allergens": d.allergens or [], "price": int(d.price),
                "prep_minutes": d.prep_minutes, "rating": float(d.rating), **eta,
            } for d, eta in matches[:max(1, min(limit, 100))]]
            return {"restaurant_id": restaurant.id, "restaurant_name": restaurant.name,
                    "count": len(dishes), "applied_filters": {
                        "diet": user.diet, "max_price": budget,
                        "excluded_allergens": sorted(blocked),
                        "min_spice_level": min_spice_level, "max_spice_level": max_spice_level,
                        "max_eta_minutes": max_eta_minutes,
                    }, "dishes": dishes}
