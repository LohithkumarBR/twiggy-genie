"""Consistent, estimated delivery ETA for discovery and checkout."""
import math

EARTH_RADIUS_KM = 6371
AVERAGE_SPEED_KMPH = 20
HANDLING_MINUTES = 5
FALLBACK_DELIVERY_MINUTES = 20

# Approximate city-centre coordinates used only for evaluation profiles
# that do not have an address, never represented as their actual location.
CITY_CENTRES = {
    "bengaluru": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
}

def calculate_distance(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = (math.sin((lat2-lat1)/2)**2 +
         math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2)
    return EARTH_RADIUS_KM * 2 * math.asin(math.sqrt(min(1, max(0, a))))

def location_for(user):
    lat, lng = getattr(user, "latitude", None), getattr(user, "longitude", None)
    if lat is not None and lng is not None:
        return (float(lat), float(lng)), "saved_address"
    city = (getattr(user, "city", "") or "").strip().lower()
    centre = CITY_CENTRES.get(city)
    return centre, "city_centre_estimate" if centre else "fixed_fallback"

def calculate_delivery_eta(dishes, user):
    if not dishes:
        raise ValueError("Cannot calculate ETA for an empty order")
    prep = max(d.prep_minutes for d in dishes)
    point, basis = location_for(user)
    if point is None:
        return {"distance_km": None, "eta_minutes": prep + FALLBACK_DELIVERY_MINUTES,
                "eta_basis": basis}
    restaurants = {d.restaurant.id: d.restaurant for d in dishes}
    distance = max(calculate_distance(*point, r.lat, r.lng) for r in restaurants.values())
    travel = math.ceil(distance / AVERAGE_SPEED_KMPH * 60)
    return {"distance_km": round(distance, 2),
            "eta_minutes": max(5, prep + travel + HANDLING_MINUTES),
            "eta_basis": basis}
