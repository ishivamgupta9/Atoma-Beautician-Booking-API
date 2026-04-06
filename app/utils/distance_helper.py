from math import asin, cos, radians, sin, sqrt


def calculate_distance_in_kilometers(
    from_lat: float,
    from_lng: float,
    to_lat: float,
    to_lng: float,
) -> float:
    lat_diff = radians(to_lat - from_lat)
    lng_diff = radians(to_lng - from_lng)

    from_lat_rad = radians(from_lat)
    to_lat_rad = radians(to_lat)

    haversine = (
        sin(lat_diff / 2) ** 2
        + cos(from_lat_rad)
        * cos(to_lat_rad)
        * sin(lng_diff / 2) ** 2
    )

    earth_radius_km = 6371
    return 2 * earth_radius_km * asin(sqrt(haversine))
