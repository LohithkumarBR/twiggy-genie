import math


EARTH_RADIUS_KM = 6371

AVERAGE_SPEED_KMPH = 20

HANDLING_MINUTES = 5

FALLBACK_DELIVERY_MINUTES = 20


def calculate_distance(
    lat1,
    lon1,
    lat2,
    lon2
):

    lat1 = math.radians(lat1)

    lon1 = math.radians(lon1)

    lat2 = math.radians(lat2)

    lon2 = math.radians(lon2)

    delta_lat = lat2 - lat1

    delta_lon = lon2 - lon1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    a = min(1.0, max(0.0, a))

    c = 2 * math.asin(math.sqrt(a))

    return EARTH_RADIUS_KM * c


def calculate_delivery_eta(
    dishes,
    user
):

    if not dishes:

        raise ValueError(
            "Cannot calculate ETA for an empty order"
        )

    prep_minutes = max(
        dish.prep_minutes
        for dish in dishes
    )

    # Preserve evaluation user compatibility

    if (
        user.latitude is None
        or user.longitude is None
    ):

        return {
            "distance_km": None,
            "eta_minutes": (
                prep_minutes
                + FALLBACK_DELIVERY_MINUTES
            )
        }

    restaurants = {
        dish.restaurant.id: dish.restaurant
        for dish in dishes
    }

    distances = []

    for restaurant in restaurants.values():

        distance = calculate_distance(
            user.latitude,
            user.longitude,
            restaurant.lat,
            restaurant.lng
        )

        distances.append(distance)

    distance_km = max(distances)

    travel_minutes = math.ceil(
        distance_km
        / AVERAGE_SPEED_KMPH
        * 60
    )

    eta_minutes = (
        prep_minutes
        + travel_minutes
        + HANDLING_MINUTES
    )

    return {
        "distance_km": round(distance_km, 2),
        "eta_minutes": max(5, eta_minutes)
    }