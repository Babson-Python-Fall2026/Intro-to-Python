import json
from pathlib import Path

import requests
from actions import actions, set_stations

def load_data():
    DATA = (Path(__file__).parent.parent / "data").resolve()
    with open(DATA / "menus.json", "r", encoding="utf-8") as file:
        menus = json.load(file)

    # Convert action names into function references.
    for menu in menus.values():
        for option in menu["options"]:
            name = option.get("action")
            if name is not None:
                option["action"] = actions[name]

    base = "https://gbfs.bluebikes.com/gbfs/en/"
    response = requests.get(base + "station_information.json", timeout=20)
    response.raise_for_status()
    station_info = response.json()["data"]["stations"]

    response = requests.get(base + "station_status.json", timeout=20)
    response.raise_for_status()
    station_status = response.json()["data"]["stations"]

    status_by_id = {s["station_id"]: s for s in station_status}
    combined = []
    for s in station_info:
        status = status_by_id.get(s["station_id"])
        if status is None:
            continue
        combined.append({
            "name": s["name"],
            "lat": s["lat"],
            "lon": s["lon"],
            "bikes": status.get("num_bikes_available", 0),
            "ebikes": status.get("num_ebikes_available", 0),
            "is_renting": status.get("is_renting", 0),
        })
    set_stations(combined)
    return menus
