from math import radians, sin, cos, sqrt, atan2

# Approximate neighborhood centers, not official neighborhood boundaries.
AREAS = {
    "Back Bay": (42.3503, -71.0810),
    "Financial District": (42.3565, -71.0555),
    "Beacon Hill": (42.3588, -71.0676),
    "North End": (42.3652, -71.0541),
    "South End": (42.3418, -71.0725),
    "Fenway": (42.3454, -71.0993),
    "Seaport": (42.3502, -71.0420),
    "South Boston": (42.3389, -71.0491),
}

# Fixed reference point for all displayed mileage (South Station, Boston).
SOUTH_STATION = (42.352175, -71.055547)

# Populated by load_data() once at application startup.
bike_stations = []


def set_stations(stations):
    global bike_stations
    bike_stations = stations


def distance_miles(lat1, lon1, lat2, lon2):
    """Straight-line distance between two locations (Haversine)."""
    r = 3958.8
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2)**2
    return 2 * r * atan2(sqrt(a), sqrt(1 - a))


def find_bikes(electric=False):
    print("\nSelect a Boston area:")
    names = list(AREAS)
    for i, name in enumerate(names, 1):
        print(f"{i}) {name}")

    choice = input("Area (Enter to cancel): ").strip()
    if choice == "":
        return False
    if not choice.isdigit() or not (1 <= int(choice) <= len(names)):
        print("Invalid area selection.")
        input("Press Enter to continue...")
        return False

    area = names[int(choice) - 1]
    area_lat, area_lon = AREAS[area]
    field = "ebikes" if electric else "bikes"
    results = []
    for station in bike_stations:
        if station["is_renting"] and station[field] > 0:
            area_miles = distance_miles(area_lat, area_lon, station["lat"], station["lon"])
            if area_miles <= 1.0:  # select stations near the chosen neighborhood
                south_station_miles = distance_miles(
                    SOUTH_STATION[0], SOUTH_STATION[1], station["lat"], station["lon"]
                )
                results.append((south_station_miles, station))
    results.sort(key=lambda item: item[0])

    heading = "electric bikes" if electric else "bikes"
    print(f"\nStations with available {heading} near {area} (within 1 mile of area center):")
    print("Distances shown are from South Station, Boston.")
    print(f"{'Station':45} {'Available':>9} {'Miles':>7}")
    print("-" * 65)
    if not results:
        print("No qualifying stations found.")
    for miles, station in results[:10]:
        print(f"{station['name'][:45]:45} {station[field]:>9} {miles:>7.2f}")
    print("\nDistances are straight-line estimates. Availability may change.")
    input("Press Enter to return to the menu...")
    return True


def nearest_bike():
    return find_bikes(electric=False)


def nearest_ebike():
    return find_bikes(electric=True)


actions = {
    "nearest_bike": nearest_bike,
    "nearest_ebike": nearest_ebike,
}
