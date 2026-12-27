from backend.app.database.connection import SessionLocal
from backend.app.models import Restaurant, Dish
from backend.app.mcp_server.auth import get_mcp_current_user
from backend.app.services.guardrail_service import (
    normalize_allergens
)

def apply_diet_filter(query, diet):

    if diet == "veg":
        query = query.filter(Dish.veg_type == "veg")

    elif diet == "jain":
        query = query.filter(
            Dish.veg_type == "veg",
            Dish.jain_friendly.is_(True)
        )

    elif diet == "eggetarian":
        query = query.filter(
            Dish.veg_type.in_(["veg", "egg"])
        )

    return query


def register_restaurant_tools(mcp):

    @mcp.tool()
    def search_restaurants(
        city: str | None = None,
        cuisine: str | None = None,
        is_open: bool = True,
        price_band: int | None = None,
        rating_min: float = 0,
        limit: int = 10
    ) -> dict:
        """
        Search restaurants by city, cuisine, availability,
        price band and minimum rating.

        Uses the authenticated customer's city by default.
        Only returns restaurants with matching dietary
        and allergen-safe dishes within the user's budget.
        """

        with SessionLocal() as db:

            user = get_mcp_current_user(db)

            selected_city = city or user.city

            query = db.query(Restaurant).filter(
                Restaurant.city.ilike(selected_city),
                Restaurant.is_open == is_open,
                Restaurant.rating >= rating_min
            )

            if cuisine:
                query = query.filter(
                    Restaurant.cuisine.ilike(f"%{cuisine}%")
                )

            if price_band is not None:
                query = query.filter(
                    Restaurant.price_band == price_band
                )

            safe_dishes = db.query(Dish).filter(
                Dish.price <= user.budget
            )

            safe_dishes = apply_diet_filter(
                safe_dishes,
                user.diet
            )

            user_allergens = normalize_allergens(
                user.allergens
            )

            safe_restaurant_ids = {
                dish.restaurant_id
                for dish in safe_dishes.all()
                if not user_allergens.intersection(
                    normalize_allergens(dish.allergens)
                )
            }

            restaurants = (
                query.filter(
                    Restaurant.id.in_(safe_restaurant_ids)
                )
                .order_by(Restaurant.rating.desc())
                .limit(max(1, min(limit, 50)))
                .all()
            )

            return {
                "city": selected_city,
                "count": len(restaurants),
                "restaurants": [
                    {
                        "restaurant_id": restaurant.id,
                        "name": restaurant.name,
                        "city": restaurant.city,
                        "cuisine": restaurant.cuisine,
                        "rating": restaurant.rating,
                        "is_open": restaurant.is_open,
                        "price_band": restaurant.price_band,
                        "open_hours": restaurant.open_hours
                    }
                    for restaurant in restaurants
                ]
            }


    @mcp.tool()
    def get_menu(
        restaurant_id: str,
        max_price: int | None = None,
        max_spice_level: int | None = None,
        veg_type: str | None = None,
        jain_friendly: bool | None = None,
        exclude_allergens: list[str] | None = None,
        limit: int = 25
    ) -> dict:
        """
        Retrieve a restaurant's menu.

        Automatically respects the authenticated user's
        diet, allergens and budget. Additional filters
        can narrow results but cannot override safety
        restrictions.

        Spice level ranges from 0 to 5.
        """

        with SessionLocal() as db:

            user = get_mcp_current_user(db)

            restaurant = db.get(
                Restaurant,
                restaurant_id
            )

            if restaurant is None:
                raise ValueError("Restaurant not found")

            if not restaurant.is_open:
                raise ValueError(
                    "Restaurant is currently closed"
                )

            if max_price is not None and max_price <= 0:
                raise ValueError(
                    "max_price must be greater than zero"
                )

            if (
                max_spice_level is not None
                and not 0 <= max_spice_level <= 5
            ):
                raise ValueError(
                    "Spice level must be between 0 and 5"
                )

            if veg_type not in (
                None, "veg", "egg", "nonveg"
            ):
                raise ValueError("Invalid veg_type")

            effective_budget = (
                min(max_price, user.budget)
                if max_price is not None
                else user.budget
            )

            blocked_allergens = (
                normalize_allergens(user.allergens)
                | normalize_allergens(exclude_allergens)
            )

            query = db.query(Dish).filter(
                Dish.restaurant_id == restaurant_id,
                Dish.price <= effective_budget
            )

            query = apply_diet_filter(
                query,
                user.diet
            )

            if veg_type is not None:
                query = query.filter(
                    Dish.veg_type == veg_type
                )

            if jain_friendly is not None:
                query = query.filter(
                    Dish.jain_friendly == jain_friendly
                )

            if max_spice_level is not None:
                query = query.filter(
                    Dish.spice_level <= max_spice_level
                )

            dishes = query.order_by(
                Dish.rating.desc(),
                Dish.id
            ).all()

            safe_dishes = [
                dish
                for dish in dishes
                if not blocked_allergens.intersection(
                    normalize_allergens(dish.allergens)
                )
            ]

            safe_dishes = safe_dishes[
                :max(1, min(limit, 100))
            ]

            return {
                "restaurant_id": restaurant.id,
                "restaurant_name": restaurant.name,
                "count": len(safe_dishes),
                "applied_filters": {
                    "diet": user.diet,
                    "max_price": effective_budget,
                    "excluded_allergens": sorted(
                        blocked_allergens
                    ),
                    "max_spice_level": max_spice_level
                },
                "dishes": [
                    {
                        "dish_id": dish.id,
                        "name": dish.name,
                        "veg_type": dish.veg_type,
                        "jain_friendly": dish.jain_friendly,
                        "spice_level": dish.spice_level,
                        "allergens": dish.allergens,
                        "price": dish.price,
                        "prep_minutes": dish.prep_minutes,
                        "rating": dish.rating
                    }
                    for dish in safe_dishes
                ]
            }