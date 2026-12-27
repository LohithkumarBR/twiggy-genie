
import csv
from pathlib import Path
from sqlalchemy.dialects.postgresql import insert

from backend.app.database.connection import SessionLocal
from backend.app.models import Restaurant, Dish

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset" / "twiggy_genie_v1"

RESTAURANTS_CSV = DATASET_DIR / "restaurants.csv"
DISHES_CSV = DATASET_DIR / "dishes.csv"


def load_restaurants():
    restaurants = []

    with open(RESTAURANTS_CSV, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            restaurant = {
                "id": row["id"],
                "name": row["name"],
                "city": row["city"],
                "cuisine": row["cuisine"],
                "description": row["description"],
                "lat": float(row["lat"]),
                "lng": float(row["lng"]),
                "rating": float(row["rating"]),
                "open_hours": row["open_hours"],
                "is_open": row["is_open"].strip().lower() == "true",
                "price_band": int(row["price_band"]),
            }

            restaurants.append(restaurant)

    return restaurants


def load_dishes():
    dishes = []

    with open(DISHES_CSV, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            dish = {
                "id": row["id"],
                "restaurant_id": row["restaurant_id"],
                "name": row["name"],
                "veg_type": row["veg_type"],
                "jain_friendly": row["jain_friendly"].strip().lower() == "true",
                "spice_level": int(row["spice_level"]),
                "allergens": [
                    item.strip()
                    for item in row["allergens"].split(";")
                    if item.strip()
                ],
                "price": int(row["price"]),
                "prep_minutes": int(row["prep_minutes"]),
                "rating": float(row["rating"]),
            }

            dishes.append(dish)

    return dishes


def seed_database():
    restaurants = load_restaurants()
    dishes = load_dishes()

    with SessionLocal.begin() as session:

        # Insert or update restaurants
        restaurant_stmt = insert(Restaurant).values(restaurants)

        restaurant_stmt = restaurant_stmt.on_conflict_do_update(
            index_elements=["id"],
            set_={
                "name": restaurant_stmt.excluded.name,
                "city": restaurant_stmt.excluded.city,
                "cuisine": restaurant_stmt.excluded.cuisine,
                "description": restaurant_stmt.excluded.description,
                "lat": restaurant_stmt.excluded.lat,
                "lng": restaurant_stmt.excluded.lng,
                "rating": restaurant_stmt.excluded.rating,
                "open_hours": restaurant_stmt.excluded.open_hours,
                "is_open": restaurant_stmt.excluded.is_open,
                "price_band": restaurant_stmt.excluded.price_band,
            }
        )

        session.execute(restaurant_stmt)

        print("Restaurants inserted/updated successfully!")

        # Insert or update dishes
        dish_stmt = insert(Dish).values(dishes)

        dish_stmt = dish_stmt.on_conflict_do_update(
            index_elements=["id"],
            set_={
                "restaurant_id": dish_stmt.excluded.restaurant_id,
                "name": dish_stmt.excluded.name,
                "veg_type": dish_stmt.excluded.veg_type,
                "jain_friendly": dish_stmt.excluded.jain_friendly,
                "spice_level": dish_stmt.excluded.spice_level,
                "allergens": dish_stmt.excluded.allergens,
                "price": dish_stmt.excluded.price,
                "prep_minutes": dish_stmt.excluded.prep_minutes,
                "rating": dish_stmt.excluded.rating,
            }
        )

        session.execute(dish_stmt)

        print("Dishes inserted/updated successfully!")


if __name__ == "__main__":
    try:
        seed_database()
    except Exception as error:
        print("\nDATABASE ERROR:")
        print(type(error).__name__)

        if hasattr(error, "orig"):
            print(error.orig)
        else:
            print(error)



# if __name__ == "__main__":
#     restaurants = load_restaurants()
#     dishes = load_dishes()

#     print("Restaurants loaded:", len(restaurants))
#     print("Dishes loaded:", len(dishes))

#     print("\nSample restaurant:")
#     print(restaurants[0])

#     print("\nSample dish:")
#     print(dishes[0])
