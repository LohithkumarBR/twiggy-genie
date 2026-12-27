from fastapi import HTTPException

from backend.app.models import User, Dish


def validate_diet(user: User, dish: Dish):

    if user.diet == "veg":
        allowed = dish.veg_type == "veg"

    elif user.diet == "jain":
        allowed = (
            dish.veg_type == "veg"
            and dish.jain_friendly
        )

    elif user.diet == "eggetarian":
        allowed = dish.veg_type in ["veg", "egg"]

    elif user.diet == "nonveg":
        allowed = True

    else:
        allowed = False

    if not allowed:
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} does not match your dietary preferences"
        )


def validate_allergens(user, dish):

    user_allergens = normalize_allergens(
        user.allergens
    )

    dish_allergens = normalize_allergens(
        dish.allergens
    )

    restricted_allergens = (
        user_allergens.intersection(dish_allergens)
    )

    if restricted_allergens:
        raise HTTPException(
            status_code=400,
            detail=(
                f"{dish.name} contains restricted allergens: "
                f"{', '.join(sorted(restricted_allergens))}"
            )
        )


def validate_restaurant(dish: Dish):

    if not dish.restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail=f"{dish.restaurant.name} is currently closed"
        )


def validate_budget(user: User, total_amount: int):

    if total_amount > user.budget:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Cart total ₹{total_amount} exceeds "
                f"your budget of ₹{user.budget}"
            )
        )


def validate_dish(user: User, dish: Dish):

    validate_diet(user, dish)
    validate_allergens(user, dish)
    validate_restaurant(dish)


def normalize_allergens(allergens):

    aliases = {
        "peanuts": "peanut",
        "milk": "dairy",
        "tree nuts": "tree_nut",
        "tree nut": "tree_nut",
        "tree_nuts": "tree_nut",
        "eggs": "egg",
        "soybeans": "soy"
    }

    return {
        aliases.get(item.strip().lower(), item.strip().lower())
        for item in allergens or []
    }